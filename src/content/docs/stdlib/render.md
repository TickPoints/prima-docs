---
title: "render"
description: "Formula rendering (spec §18.6)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.3/crates/prima-stdlib/src/modules/render.pra"
---
`render`: formula rendering (spec §18.6).

The `@builtin` declarations below bind to the Rust-hosted implementation registered under
`render::<name>`. `to_svg` goes through the core LaTeX view and the RaTeX pipeline to produce a
self-contained SVG document; `to_terminal` produces Unicode terminal math text. Both accept a
symbolic `Expr` (the result of an unevaluated expression) or a `String` (LaTeX source).

## `pub fn to_svg(expr: Value) -> Result<String, String>`

Render `expr` as a standalone SVG formula image. `expr` may be a symbolic expression or a
LaTeX `String`. Errors are returned as `Err` (e.g. unparseable LaTeX).

## `pub fn to_png(expr: Value) -> Result<Array<Integer>, String>`

Render `expr` as PNG bytes in an array without writing a file. Accepts a symbolic expression
or a LaTeX `String`; rendering errors are returned as `Err`.

## `pub fn to_terminal(expr: Value) -> String`

Render `expr` as Unicode terminal math text. `expr` may be a symbolic expression or a LaTeX
`String`.
