#!/usr/bin/env python3
"""Render `prima doc --stdlib` output into Starlight pages and a stdlib manifest.

Input is the concatenated Markdown that `prima doc --stdlib` prints: one
`# Module `name`` section per embedded module, each followed by that module's
`//!` and `///` documentation. This script:

* splits the stream on module headers (fence-aware, so a `# Module` line inside a
  fenced block never starts a new section);
* rewrites each definition so its `///` description sits *below* the signature
  (`## `...``) heading instead of above it, which is how `prima doc` prints it.
  The module's own `//!` docs stay at the top; the boundary between them and the
  first definition's docs is recovered from the `.pra` source at the release tag;
* keeps a class's member list and any `#### member signature` blocks (emitted
  since v0.7.4 for multi-line member docs and fenced examples) attached to the
  class rather than treating the blocks as docs for the next definition;
* writes one page per module to `<docs-dir>/<slug>.md` (classes go to
  `<classes-dir>/<slug>.md`) with YAML frontmatter
  (`title`, `description`, `editUrl` pointing at the `.pra` source in
  prima-language) and the module header removed (Starlight renders the title);
* removes stale `*.md` pages left over from modules that no longer exist;
* writes `<manifest>`: the version stamp, best-effort spec version, and the
  module/class lists that drive the sidebar and the landing page.

Only `.md` files are touched, so hand-written `index.mdx` pages in the same
directory survive regeneration.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HEADER_RE = re.compile(r"^# Module `([^`]+)`\s*$")
MEMBER_PREFIXES = ("- field `", "- method `")


def split_sections(text: str) -> list[dict]:
    """Split the doc stream into `{"name", "body"}` sections, ignoring fences."""
    sections: list[dict] = []
    current: dict | None = None
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            match = HEADER_RE.match(line)
            if match:
                current = {"name": match.group(1), "body": []}
                sections.append(current)
                continue
        if current is not None:
            current["body"].append(line)
    return sections


def trim_blank(lines: list[str]) -> list[str]:
    """Drop leading and trailing blank lines."""
    start = 0
    end = len(lines)
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]


def blocks(lines: list[str]) -> list[tuple[int, int]]:
    """Return `(start, end)` ranges of blank-separated blocks, fence-aware."""
    out: list[tuple[int, int]] = []
    index, total = 0, len(lines)
    while index < total:
        if not lines[index].strip():
            index += 1
            continue
        start = index
        in_fence = False
        while index < total:
            line = lines[index]
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                index += 1
                continue
            if not in_fence and not line.strip() and index > start:
                break
            index += 1
        out.append((start, index))
    return out


def heading_positions(lines: list[str]) -> list[int]:
    """Indices of `## ` definition headings, ignoring fenced code."""
    positions: list[int] = []
    in_fence = False
    for index, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and line.startswith("## "):
            positions.append(index)
    return positions


def reorder_definitions(lines: list[str], intro_paragraphs: int) -> list[str]:
    """Move each definition's docs below its `## signature`, keeping module docs first.

    `prima doc` prints `///` docs *before* the definition heading. Here the
    paragraphs before each heading are moved after it; the paragraphs that form
    the module's `//!` documentation (the first `intro_paragraphs` paragraphs)
    stay at the top. Classes also carry a member list after their heading, which
    is kept attached to the class. When a member's docs span lines or contain a
    fenced example, `prima doc` moves them into a `#### member signature` block
    after the list (since v0.7.4); those blocks stay part of the class too.
    """
    headings = heading_positions(lines)
    if not headings or intro_paragraphs < 0:
        return lines

    first = headings[0]
    intro_blocks = [block for block in blocks(lines) if block[1] <= first]
    doc1_start = intro_blocks[intro_paragraphs][0] if intro_paragraphs < len(intro_blocks) else first

    if doc1_start >= first:
        # Nothing sits between the module docs and the first heading. Either the
        # first definition is undocumented, or the toolchain already prints
        # heading-first (no docs to move). Leave the body alone in both cases.
        return lines

    # A class owns its member list and the `#### signature` blocks that follow it
    # (block docs are used when a member has a multi-line comment or an example).
    # The stdlib emits classes last in a module, so the tail runs to the next
    # `##` heading (or EOF); see test_class_tail_keeps_following_content.
    class_tails: dict[int, tuple[int, int]] = {}
    for heading in headings:
        following = next((block for block in blocks(lines) if block[0] >= heading + 1), None)
        if following and lines[following[0]].startswith(MEMBER_PREFIXES):
            end = next((later for later in headings if later > heading), len(lines))
            class_tails[heading] = (following[0], end)

    out: list[str] = []

    def emit(block: list[str]) -> None:
        trimmed = trim_blank(block)
        if not trimmed:
            return
        if out:
            out.append("")
        out.extend(trimmed)

    emit(lines[:doc1_start])
    for index, heading in enumerate(headings):
        if index == 0:
            docs = lines[doc1_start:heading]
        else:
            previous = headings[index - 1]
            start = class_tails[previous][1] if previous in class_tails else previous + 1
            docs = lines[start:heading]
        emit(lines[heading : heading + 1])
        emit(docs)
        if heading in class_tails:
            start, end = class_tails[heading]
            emit(lines[start:end])
    return out


def count_paragraphs(doc_lines: list[str]) -> int:
    """Count blank-line-separated paragraphs in a doc-comment run."""
    count, in_paragraph = 0, False
    for text in doc_lines:
        if text.strip():
            if not in_paragraph:
                count += 1
                in_paragraph = True
        else:
            in_paragraph = False
    return count


def module_intro_paragraphs(source: str) -> int:
    """Paragraph count of the module's leading `//!` documentation."""
    doc: list[str] = []
    started = False
    for line in source.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("//!"):
            started = True
            doc.append(stripped[3:])
        elif started:
            break
        elif stripped.strip():
            return 0
    return count_paragraphs(doc)


def fetch_source(repo: str, version: str, source: str, attempts: int = 2) -> str:
    """Fetch a module's `.pra` source at the release tag."""
    url = f"https://raw.githubusercontent.com/{repo}/{version}/{source}"
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "prima-docs"})
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.read().decode("utf-8")
        except Exception as error:  # retried below; the caller reports the failure
            last = error
            time.sleep(1 + attempt)
    raise RuntimeError(f"cannot fetch {url}: {last}")


def load_sources(
    repo: str, version: str, sources: dict[str, str], sources_dir: str
) -> dict[str, str]:
    """Load every module source, from a local directory or the release tag."""
    if sources_dir:
        loaded: dict[str, str] = {}
        for name, path in sources.items():
            full = os.path.join(sources_dir, os.path.basename(path))
            try:
                with open(full, encoding="utf-8") as handle:
                    loaded[name] = handle.read()
            except OSError as error:
                raise RuntimeError(f"cannot read {full}: {error}") from error
        return loaded

    def one(item: tuple[str, str]) -> tuple[str, str]:
        name, path = item
        return name, fetch_source(repo, version, path)

    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(one, sources.items()))


def first_paragraph(lines: list[str]) -> str:
    """The first run of non-blank lines in a module body."""
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if out:
                break
            continue
        out.append(stripped)
    return " ".join(out)


def describe(name: str, lines: list[str]) -> str:
    """A one-line summary for indexes, cards and meta descriptions."""
    text = re.sub(r"\s+", " ", first_paragraph(lines)).strip()
    text = text.replace("`", "")
    # Drop a redundant leading "name: " or "The name module: " prefix.
    for prefix in (f"{name}: ", f"The {name} module: "):
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    if text:
        text = text[0].upper() + text[1:]
    if len(text) > 200:
        text = text[:200].rsplit(" ", 1)[0].rstrip(",;:.") + "…"
    return text


def slugify(name: str) -> str:
    """`sys::env` -> `sys-env`, `core::string` -> `core-string`."""
    return name.replace("::", "-").replace("/", "-").strip("-")


def source_file(name: str, modules_path: str) -> str:
    """Map a module key to its embedded `.pra` signature file."""
    stem = name[len("core::") :] if name.startswith("core::") else name
    stem = stem.replace("::", "_")
    return f"{modules_path}/{stem}.pra"


def yaml_scalar(value: str) -> str:
    """A JSON string is also a valid YAML scalar (and escapes everything)."""
    return json.dumps(value, ensure_ascii=False)


def write_atomic(path: str, content: str) -> None:
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="file with `prima doc --stdlib` output")
    parser.add_argument("--docs-dir", required=True, help="directory for module pages")
    parser.add_argument("--classes-dir", required=True, help="directory for builtin-class pages")
    parser.add_argument("--manifest", required=True, help="path of the JSON manifest to write")
    parser.add_argument("--version", required=True, help="prima release stamp, e.g. v0.7.3")
    parser.add_argument("--repo", required=True, help="GitHub owner/name of the language repo")
    parser.add_argument("--modules-path", required=True, help="path of the `.pra` modules inside the repo")
    parser.add_argument("--spec-version", default="", help="language spec version, when known")
    parser.add_argument(
        "--sources-dir",
        default="",
        help="read `.pra` modules from this local directory instead of the release tag (local runs)",
    )
    args = parser.parse_args()

    if not re.fullmatch(r"v[0-9]+(?:\.[0-9]+)+", args.version):
        print(f"error: version stamp is not in vX.Y.Z form: {args.version!r}", file=sys.stderr)
        return 1

    with open(args.input, encoding="utf-8") as handle:
        text = handle.read()

    sections = split_sections(text)
    if not sections:
        print("error: `prima doc --stdlib` produced no `# Module` sections", file=sys.stderr)
        return 1

    os.makedirs(args.docs_dir, exist_ok=True)
    os.makedirs(args.classes_dir, exist_ok=True)

    modules: list[dict] = []
    classes: list[dict] = []
    produced: dict[str, set[str]] = {args.docs_dir: set(), args.classes_dir: set()}
    seen: set[str] = set()

    sources = {section["name"]: source_file(section["name"], args.modules_path) for section in sections}
    try:
        source_texts = load_sources(args.repo, args.version, sources, args.sources_dir)
    except RuntimeError as error:
        print(f"error: {error}", file=sys.stderr)
        print(
            "error: cannot locate the module-doc boundary; refusing to write pages "
            "whose descriptions would sit above their signatures",
            file=sys.stderr,
        )
        return 1

    for section in sections:
        name = section["name"]
        if name in seen:
            print(f"error: duplicate module section `{name}`", file=sys.stderr)
            return 1
        seen.add(name)
        slug = slugify(name)
        if not slug:
            print(f"error: module `{name}` does not produce a usable slug", file=sys.stderr)
            return 1

        source = sources[name]
        intro_paragraphs = module_intro_paragraphs(source_texts[name])

        body_lines = trim_blank(section["body"])
        description = describe(name, body_lines)
        body_lines = reorder_definitions(body_lines, intro_paragraphs)
        kind = "classes" if name.startswith("core::") else "modules"

        frontmatter = [
            "---",
            f"title: {yaml_scalar(name)}",
            f"description: {yaml_scalar(description)}",
            f"editUrl: {yaml_scalar(f'https://github.com/{args.repo}/blob/{args.version}/{source}')}",
            "---",
            "",
        ]
        page = "\n".join(frontmatter) + "\n".join(body_lines) + "\n"
        page_dir = args.classes_dir if kind == "classes" else args.docs_dir
        write_atomic(os.path.join(page_dir, f"{slug}.md"), page)

        entry = {"slug": slug, "title": name, "description": description, "source": source}
        (classes if kind == "classes" else modules).append(entry)
        produced[page_dir].add(f"{slug}.md")

    # Remove pages that no longer correspond to an upstream module.
    for page_dir, keep in produced.items():
        for filename in sorted(os.listdir(page_dir)):
            if filename.endswith(".md") and filename not in keep:
                os.unlink(os.path.join(page_dir, filename))
                print(f"removed stale page {page_dir}/{filename}")

    manifest = {
        "version": args.version,
        "specVersion": args.spec_version or None,
        "repo": args.repo,
        "modules": sorted(modules, key=lambda item: item["slug"]),
        "classes": sorted(classes, key=lambda item: item["slug"]),
    }
    write_atomic(args.manifest, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    print(f"rendered {len(modules)} modules and {len(classes)} classes for {args.version}")
    print("modules: " + " ".join(item["slug"] for item in manifest["modules"]))
    print("classes: " + " ".join(item["slug"] for item in manifest["classes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
