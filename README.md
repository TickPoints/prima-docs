# prima-docs

Auto-generated reference documentation for the [Prima](https://github.com/TickPoints/prima-language)
standard library, published to GitHub Pages with [Astro](https://astro.build) +
[Starlight](https://starlight.astro.build).

**Live site:** https://tickpoints.github.io/prima-docs/

The standard library of Prima is a set of embedded `.pra` signature modules plus the builtin
value classes; `prima doc --stdlib` renders each module's `///` comments into Markdown. This repo
turns that output into a browsable site and keeps it in sync with releases:

- A scheduled GitHub Actions workflow polls the latest `prima` release every six hours. When a
  newer version appears it downloads the prebuilt `prima` binary, regenerates the reference
  pages and the manifest, commits the diff, and deploys (manual `workflow_dispatch` also
  supported).
- Pushes to `main` that touch the site deploy immediately.

## Layout

```text
astro.config.mjs            site config; sidebar derived from src/data/stdlib.json
src/
  content/docs/
    index.mdx               hand-written splash landing (imports the manifest)
    stdlib/index.mdx        module index
    classes/index.mdx       class index
    stdlib/<slug>.md        generated: frontmatter + `prima doc` body
    classes/<slug>.md       generated
    i18n/en.json            empty UI-translation override (silences a Starlight warning)
  data/stdlib.json          generated manifest: version, spec version, modules, classes
  components/               ModuleGrid, Footer, EditLink overrides
  styles/custom.css         theme tokens (dark + light), signature styling
  lib/prima.tmLanguage.json vendored `.pra` grammar (from vscode-prima)
  assets/                   brand mark and the OG-card source
  pages/404.astro           custom not-found page
public/                     favicon set, og.png, robots.txt
scripts/
  generate.sh               resolve a prima binary, run `prima doc --stdlib`
  render_docs.py            split into pages + manifest, reorder docs, clean stale pages
  test_render_docs.py       unit tests for the page-ordering pass
  check-and-generate.sh     workflow entry: regenerate only for a newer release
  check-site.mjs            post-build validator (manifest, routes, links, contrast)
.github/workflows/
  deploy.yml                scheduled + manual + push build/deploy to GitHub Pages
  ci.yml                    build + validate on PR/push
```

## Local development

Requires [Bun](https://bun.sh) (the repo pins `packageManager`) and Node 22.23+.

```bash
bun install
bun run dev            # http://localhost:4321/prima-docs/
bun run build          # -> dist/
bun run check:site     # validates dist/ against the manifest
```

## Regenerating the reference

```bash
./scripts/generate.sh --binary /path/to/prima   # uses a local binary (stamp from `prima --version`)
./scripts/generate.sh --version v0.7.4          # downloads the release binary
bun run update                                 # compare latest release to the stored stamp
```

`generate.sh` runs `prima doc --stdlib`, fails loudly on diagnostics or empty output, and hands
the stream to `render_docs.py`, which writes one page per module/class with frontmatter
(`title`, `description`, and an `editUrl` pointing at the `.pra` source at the release tag),
removes pages for modules that no longer exist, and rewrites `src/data/stdlib.json`. Output is
deterministic: a regen only produces a diff when the toolchain's documentation actually changed.

`prima doc` prints a definition's `///` docs *above* its heading; `render_docs.py` moves them
below (signature first, description second). The boundary between a module's `//!` docs and its
first definition's docs is recovered by fetching the `.pra` source at the release tag and
counting the module-doc paragraphs — pass `SOURCES_DIR` (or `--sources-dir`) to use a local
`modules/` checkout instead, and `SPEC_VERSION=v2.3` to skip the GitHub lookup offline.

Since v0.7.4, a class member whose docs span lines or contain a fenced example is emitted as a
`#### member signature` block after the class member list (flattening it onto the list line
would destroy the fence). The reorder pass keeps those blocks attached to their class instead
of treating them as docs for the next definition. `python3 scripts/test_render_docs.py` covers
both passes.

## Theme

"Exact & Symbolic": petrol-and-mint palette derived from the brand mark (`#173b4b` → `#0b1d30`, mint `#70e5c5`), viridis
(`#21918c` / `#fde725`) for module/class category chips, IBM Plex Sans for prose and JetBrains
Mono for every signature. Fonts are self-hosted through Fontsource. `src/assets/og-card.svg`
renders to `public/og.png` with:

```bash
rsvg-convert -w 1200 -h 630 src/assets/og-card.svg -o public/og.png
```

Favicons are rendered from `src/assets/prima.svg`; the `.pra` TextMate grammar is copied from
[`vscode-prima`](https://github.com/TickPoints/vscode-prima) and registered with
Expressive Code, so code fences marked `prima` (or `pra`, the language the toolchain emits in
its doc examples) are highlighted by the same rules as the editor.

## License

[MIT](./LICENSE)
