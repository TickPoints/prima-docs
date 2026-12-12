---
title: "sys::path"
description: "Filesystem path helpers (spec §18.4)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.4/crates/prima-stdlib/src/modules/sys_path.pra"
---
`sys::path`: filesystem path helpers (spec §18.4).

The `@builtin` declarations below are signature-only; each binds to the Rust-hosted
implementation registered under `sys::path::<name>`. Paths are platform-native strings.

## `pub fn join(a: String, b: String) -> String`

Join two path components with the platform separator.

## `pub fn file_name(p: String) -> Option<String>`

The final component of `p`, or `None` when it has none.

## `pub fn extension(p: String) -> Option<String>`

The extension of `p` (without the dot), or `None`.


```pra
import sys::path;
println(sys::path::extension("a.txt"));
// expect: txt
```

## `pub fn parent(p: String) -> Option<String>`

The parent directory of `p`, or `None` when there is none.

## `pub fn is_absolute(p: String) -> Bool`

Whether `p` is an absolute path.

## `pub fn canonicalize(p: String) -> Result<String, String>`

Resolve `p` to a canonical absolute path.
