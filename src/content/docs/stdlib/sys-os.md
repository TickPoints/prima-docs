---
title: "sys::os"
description: "Operating-system identification and control (spec §18.4)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.3/crates/prima-stdlib/src/modules/sys_os.pra"
---
`sys::os`: operating-system identification and control (spec §18.4).

The `@builtin` declarations below are signature-only; each binds to the Rust-hosted
implementation registered under `sys::os::<name>`.

## `pub fn name() -> String`

The name of the operating system (e.g. `"linux"`, `"windows"`).

## `pub fn arch() -> String`

The CPU architecture (e.g. `"x86_64"`, `"aarch64"`).

## `pub fn exit(code: Integer)`

Terminate the process with the given exit `code`.
