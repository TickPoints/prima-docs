---
title: "num"
description: "Number-theory and radix helpers (spec §18.4)."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.4/crates/prima-stdlib/src/modules/num.pra"
---
`num`: number-theory and radix helpers (spec §18.4).

The `@builtin` declarations below are signature-only; each binds to the Rust-hosted
implementation registered under `num::<name>`.

## `pub fn gcd(a: Integer, b: Integer) -> Integer`

Greatest common divisor of `a` and `b`.

## `pub fn lcm(a: Integer, b: Integer) -> Integer`

Least common multiple of `a` and `b`.

## `pub fn is_prime(n: Integer) -> Bool`

Whether `n` is a prime number.

## `pub fn next_prime(n: Integer) -> Integer`

The smallest prime strictly greater than `n`.

## `pub fn random_integer(a: Integer, b: Integer) -> Integer`

A uniform random integer in `[a, b]` inclusive.

## `pub fn to_base(n: Integer, radix: Integer) -> String`

Render `n` in the given `radix` (2..=36) as a string.

## `pub fn from_base(s: String, radix: Integer) -> Result<Integer, String>`

Parse `s` as an integer in the given `radix` (2..=36).

## `pub fn fibonacci(n: Integer) -> Integer`

The `n`-th Fibonacci number (spec §18.4): a layered `@builtin(O1)`. A Rust fast path is used when
`opt_level >= O1`; otherwise this `.pra` body (a simple linear recurrence) is the fallback.

## `pub fn factorial(n: Integer) -> Result<Integer, String>`

`n!` for `n >= 0`, exact (the result widens to `Integer` as needed).


```pra
import num;
println(num::factorial(5));
// expect: 120
```

## `pub fn binomial(n: Integer, k: Integer) -> Result<Integer, String>`

The binomial coefficient `C(n, k)` for `0 <= k <= n`, exact.


```pra
import num;
println(num::binomial(10, 3));
// expect: 120
```

## `pub fn divisors(n: Integer) -> Result<Array<Integer>, String>`

All positive divisors of `n > 0`, ascending.


```pra
import num;
println(num::divisors(12));
// expect: [1, 2, 3, 4, 6, 12]
```

## `pub fn integer_sqrt(n: Integer) -> Result<Integer, String>`

The floor of the non-negative square root of `n`.


```pra
import num;
println(num::integer_sqrt(17));
// expect: 4
```

## `pub fn is_square(n: Integer) -> Bool`

`true` when `n` is a perfect square (`n < 0` is `false`).


```pra
import num;
println(num::is_square(49));
// expect: true
```

## `pub fn bit_count(n: Integer) -> Result<Integer, String>`

Number of `1` bits in the non-negative binary representation of `n`.


```pra
import num;
println(num::bit_count(255));
// expect: 8
```

## `pub fn random_float(a: F64, b: F64) -> F64`

A uniform random `F64` in `[a, b)`; requires finite bounds with `a <= b`.


```pra
import num;
let x = num::random_float(0.0, 1.0);
println(x >= 0.0 && x < 1.0);
// expect: true
```

## `pub fn random_choice(values: Array<Value>) -> Result<Value, String>`

A uniformly chosen element of a non-empty array.


```pra
import num;
let x = num::random_choice([1, 2, 3]);
println(x >= 1 && x <= 3);
// expect: true
```
