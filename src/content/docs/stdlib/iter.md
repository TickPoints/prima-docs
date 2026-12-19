---
title: "iter"
description: "Array-processing helpers (chunks, windows, flattening, deduplication, rotations, search, permutations, combinations). Pure Prima; no Rust implementation."
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.6/crates/prima-stdlib/src/modules/iter.pra"
---
`iter`: array-processing helpers (chunks, windows, flattening, deduplication, rotations,
search, permutations, combinations). Pure Prima; no Rust implementation.

Functions take `Array<Value>` and return new arrays — none of them mutate their input. Operations
that need a size (`chunks`, `windows`) or a sorted input (`binary_search`) return `Result` with a
diagnostic string instead of panicking.

## `fn flatten_one(out: Array<Value>, v: Value) -> Array<Value>`

Append one element to `out`, expanding a nested array by one level.

## `fn flatten_deep_one(out: Array<Value>, v: Value) -> Array<Value>`

Append one element to `out`, expanding nested arrays recursively.

## `pub fn chunks(xs: Array<Value>, size: Integer) -> Result<Array<Array<Value>>, String>`

Split `xs` into consecutive chunks of `size`; the last chunk may be shorter.


```pra
import iter;
println(iter::chunks([1, 2, 3, 4, 5], 2));
// expect: [[1, 2], [3, 4], [5]]
```

## `pub fn windows(xs: Array<Value>, size: Integer) -> Result<Array<Array<Value>>, String>`

Every consecutive window of `size` elements from `xs`; empty when `size > len`.


```pra
import iter;
println(iter::windows([1, 2, 3, 4], 2));
// expect: [[1, 2], [2, 3], [3, 4]]
```

## `pub fn flatten(xs: Array<Value>) -> Array<Value>`

Flatten one level: array elements are expanded, non-array elements are kept.


```pra
import iter;
println(iter::flatten([1, [2, 3], 4]));
// expect: [1, 2, 3, 4]
```

## `pub fn flatten_deep(xs: Array<Value>) -> Array<Value>`

Flatten nested arrays recursively.


```pra
import iter;
println(iter::flatten_deep([1, [2, [3, 4]]]));
// expect: [1, 2, 3, 4]
```

## `pub fn unique(xs: Array<Value>) -> Array<Value>`

Remove duplicate elements, keeping each value's first occurrence.

Elements must be hashable (`Number`/`String`/`Char`/`Bool`/`Expr`/`Symbol`); an unhashable
element (array/dict/set) raises the usual `R0009` runtime error.


```pra
import iter;
println(iter::unique([3, 1, 3, 2, 1]));
// expect: [3, 1, 2]
```

## `pub fn dedup(xs: Array<Value>) -> Array<Value>`

Remove only adjacent duplicate elements.


```pra
import iter;
println(iter::dedup([1, 1, 2, 2, 1]));
// expect: [1, 2, 1]
```

## `pub fn rotate_left(xs: Array<Value>, n: Integer) -> Array<Value>`

Rotate `xs` left by `n` positions (negative `n` rotates right).


```pra
import iter;
println(iter::rotate_left([1, 2, 3, 4], 1));
// expect: [2, 3, 4, 1]
```

## `pub fn rotate_right(xs: Array<Value>, n: Integer) -> Array<Value>`

Rotate `xs` right by `n` positions (negative `n` rotates left).


```pra
import iter;
println(iter::rotate_right([1, 2, 3, 4], 1));
// expect: [4, 1, 2, 3]
```

## `pub fn take(xs: Array<Value>, n: Integer) -> Array<Value>`

The first `n` elements; `n <= 0` is empty and `n >= len` is the whole array.


```pra
import iter;
println(iter::take([1, 2, 3, 4], 2));
// expect: [1, 2]
```

## `pub fn drop(xs: Array<Value>, n: Integer) -> Array<Value>`

All but the first `n` elements; `n <= 0` is the whole array and `n >= len` is empty.


```pra
import iter;
println(iter::drop([1, 2, 3, 4], 2));
// expect: [3, 4]
```

## `pub fn binary_search(xs: Array<Value>, target: Value) -> Result<Integer, String>`

Binary-search a sorted, ascending array; returns the index of `target`.


```pra
import iter;
println(iter::binary_search([1, 3, 5, 7], 5));
// expect: 2
```

## `pub fn permutations(xs: Array<Value>, k: Integer) -> Result<Array<Array<Value>>, String>`

All ordered selections of `k` elements from `xs`.

`k == 0` yields `[[]]`; `k > len` yields `[]`; negative `k` is an error.


```pra
import iter;
println(iter::permutations([1, 2], 2));
// expect: [[1, 2], [2, 1]]
```

## `pub fn combinations(xs: Array<Value>, k: Integer) -> Result<Array<Array<Value>>, String>`

All unordered selections of `k` elements from `xs`, in lexicographic order.

`k == 0` yields `[[]]`; `k > len` yields `[]`; negative `k` is an error.


```pra
import iter;
println(iter::combinations([1, 2, 3], 2));
// expect: [[1, 2], [1, 3], [2, 3]]
```
