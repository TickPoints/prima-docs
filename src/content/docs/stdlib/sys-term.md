---
title: "sys::term"
description: "Terminal size and TTY detection (spec §18.6)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.3/crates/prima-stdlib/src/modules/sys_term.pra"
---
`sys::term`: terminal size and TTY detection (spec §18.6).

The `@builtin` declarations below are signature-only; each binds to the Rust-hosted
implementation registered under `sys::term::<name>`.

## `pub fn size() -> Dict`

The terminal size as a `Dict` with keys `"rows"` and `"cols"` (`Integer`). Falls back to
`(24, 80)` when stdout is not a TTY or the size cannot be detected.

## `pub fn is_tty() -> Bool`

Whether stdout is a terminal.

## `pub fn raw_mode(enable: Bool) -> Result<Nil, String>`

Enable or disable raw mode. Repeated calls with the same value have no effect.
Explicitly disable raw mode to restore the terminal; it is not restored automatically.
Returns an error if the terminal mode cannot be changed.

## `pub fn is_raw() -> Bool`

Whether raw mode was enabled successfully and has not yet been disabled.
