---
title: "sys::env"
description: "Process environment access (spec §18.4)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.3/crates/prima-stdlib/src/modules/sys_env.pra"
---
`sys::env`: process environment access (spec §18.4).

The `@builtin` declarations below are signature-only; each binds to the Rust-hosted
implementation registered under `sys::env::<name>`.

## `pub fn home_dir() -> Option<String>`

The current user's home directory, when known.

## `pub fn get(name: String) -> Option<String>`

The value of the environment variable `name`, when set.

## `pub fn args() -> Array<String>`

The command-line arguments of the current process.

## `pub fn current_dir() -> String`

The process's current working directory.
