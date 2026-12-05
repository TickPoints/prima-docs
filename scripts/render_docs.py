#!/usr/bin/env python3
"""Render `prima doc --stdlib` output into Starlight pages and a stdlib manifest.

Input is the concatenated Markdown that `prima doc --stdlib` prints: one
`# Module `name`` section per embedded module, each followed by that module's
`//!` and `///` documentation. This script:

* splits the stream on module headers (fence-aware, so a `# Module` line inside a
  fenced block never starts a new section);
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

HEADER_RE = re.compile(r"^# Module `([^`]+)`\s*$")
SPEC_VERSION_RE = re.compile(r"\bv[0-9]+(\.[0-9]+)+\b")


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

        body_lines = trim_blank(section["body"])
        description = describe(name, body_lines)
        source = source_file(name, args.modules_path)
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
