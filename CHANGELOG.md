# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Astro + Starlight site replacing the mdbook build: splash landing page, module and class
  indexes, custom 404, Pagefind search, sitemap, robots.txt, favicon set, and an OG card.
- `src/data/stdlib.json` manifest (version, language-spec version, module/class lists) that
  drives the sidebar, landing grids, and footer stamp.
- `scripts/check-site.mjs`: post-build validation of the manifest, page set, built routes,
  internal links, page metadata, `prima` syntax highlighting, and WCAG AA token contrast.
- Generated pages carry per-page frontmatter, including a "View source" link to the `.pra`
  module at the release tag.
- "Exact & Symbolic" theme: brand-violet tokens with viridis category chips, IBM Plex Sans +
  JetBrains Mono self-hosted via Fontsource, and tool-style signature headings.

### Changed

- Regenerated the reference for v0.7.4: longer `///` docs with runnable examples, plus the new
  `iter`, `ops`, and `text` modules. Doc examples fence their code as `pra`, which the site
  already aliases to its `prima` grammar.
- `render_docs.py` keeps v0.7.4's `#### member signature` blocks attached to their class (the
  toolchain emits them when a member's docs span lines or contain a code fence), so member
  examples are no longer dropped at the end of a class page. Covered by tests.
- `generate.sh` accepts `SPEC_VERSION` to skip the spec lookup when regenerating offline.
- Refreshed the Prima logo, favicons, and social preview to match the new project icon.
- Re-derived the site palette from the new mark: petrol surfaces, mint accent ramp, and a
  matching OG card (contrast re-checked for both themes).
- Generated pages now put each definition's `///` description **below** its signature heading
  (module docs stay on top); the module-doc boundary is recovered from the `.pra` source at the
  release tag, and the pass is covered by `scripts/test_render_docs.py`.
- `scripts/generate.sh` now writes Starlight pages and the manifest through
  `scripts/render_docs.py`: fence-aware splitting, YAML-safe frontmatter, stale-page cleanup,
  diagnostics detection, and a version stamp derived from `prima --version` in `--binary` mode
  (previously `unknown`, which failed CI).
- Release polling moves from daily to every six hours.
- Deploy workflow split into `build` and `deploy` jobs; deploys run on doc regeneration, pushes
  to `main`, and manual dispatches, with one retry for the transient Pages artifact-lookup
  failure.
- GitHub Actions bumped to `checkout@v7`, `configure-pages@v6`, `upload-pages-artifact@v5`,
  `deploy-pages@v5`, `setup-node@v7`, removing Node 20 deprecation warnings.

### Removed

- `book.toml`, `src/SUMMARY.md`, `src/index.md`, and the `src/generated/` Markdown tree.

### Fixed

- Intermittent deploy failures (`No artifacts named "github-pages"`) caused by the artifact API
  not yet exposing an artifact uploaded seconds earlier in the same job.
- Landing page advertising a stale module list and a version stamp it never rendered.
- Release polling resolved the latest tag through the rate-limited REST API and could fail with
  a `403` on shared runner IPs; it now uses the `/releases/latest` redirect, with an
  authenticated API fallback.
- Palette tokens were declared inside Starlight's `@layer starlight.base`, so Starlight's
  default blue accent and grey surfaces won instead of the brand violet; the token blocks are
  now unlayered and `check-site.mjs` fails if that regresses.
