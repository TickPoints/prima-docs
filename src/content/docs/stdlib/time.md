---
title: "time"
description: "Wall-clock time and durations (spec §18.4)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.6/crates/prima-stdlib/src/modules/time.pra"
---
`time`: wall-clock time and durations (spec §18.4).

The `@builtin` declarations below are signature-only; each binds to the Rust-hosted
implementation registered under `time::<name>` / `time::Duration::<name>`. Times and durations
are numbers (unix seconds; durations may be fractional).

## `pub fn now() -> Integer`

The current wall-clock time as a unix timestamp (seconds).

## `pub fn sleep(secs: F64)`

Sleep for `secs` seconds (may be fractional).

## `pub fn unix_timestamp(t: Number) -> Integer`

Convert a `Number` time to a whole-number unix timestamp.

## `pub fn format(t: Number, fmt: String) -> String`

Format a time `t` with a `strftime`-style format string.

## `pub fn parse(s: String, fmt: String) -> Result<Number, String>`

Parse a time `s` with a `strftime`-style format string.

## `pub fn Duration::from_secs(n: Integer) -> Number`

Build a duration of `n` whole seconds.


```pra
import time;
println(time::Duration::from_secs(5));
// expect: 5
```

## `pub fn Duration::from_millis(n: Integer) -> Number`

Build a duration of `n` milliseconds.
