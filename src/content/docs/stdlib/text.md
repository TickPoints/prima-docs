---
title: "text"
description: "Small text utilities (wrapping, truncation, indentation, slugs, edit distance, palindromes, whitespace normalization). Pure Prima; all operations count Unicode scalar values, not bytes, and never…"
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.6/crates/prima-stdlib/src/modules/text.pra"
---
`text`: small text utilities (wrapping, truncation, indentation, slugs, edit distance,
palindromes, whitespace normalization). Pure Prima; all operations count Unicode scalar values,
not bytes, and never panic on empty input.

## `fn split_words(text: String) -> Array<String>`

Split `text` into whitespace-separated words (runs of whitespace collapse).

## `fn leading_spaces(line: String) -> Integer`

Number of leading ASCII spaces on `line`.

## `pub fn wrap(text: String, width: Integer) -> Result<Array<String>, String>`

Greedy word wrap to `width` characters per line; words longer than `width` stay whole.


```pra
import text;
println(text::wrap("the quick brown fox", 10));
// expect: [the quick, brown fox]
```

## `pub fn truncate(text: String, max: Integer, ellipsis: String) -> Result<String, String>`

Truncate `text` to at most `max` characters, appending `ellipsis` when shortened.


```pra
import text;
println(text::truncate("hello world", 8, "..."));
// expect: hello...
```

## `pub fn indent(text: String, prefix: String) -> String`

Prefix every non-empty line with `prefix`.


```pra
import text;
println(text::indent("a", "> "));
// expect: > a
```

## `pub fn dedent(text: String) -> String`

Remove the common leading spaces shared by all non-empty lines.


```pra
import text;
println(text::dedent("    a"));
// expect: a
```

## `pub fn slugify(text: String) -> String`

Lowercase ASCII slug: alphanumeric runs become `a-z0-9`, everything else becomes `-`.


```pra
import text;
println(text::slugify("Hello, World!"));
// expect: hello-world
```

## `pub fn levenshtein(a: String, b: String) -> Integer`

Levenshtein edit distance between `a` and `b` (Unicode scalar values).


```pra
import text;
println(text::levenshtein("kitten", "sitting"));
// expect: 3
```

## `pub fn is_palindrome(text: String) -> Bool`

`true` when `text` reads the same forwards and backwards, ignoring non-alphanumeric characters
and case.


```pra
import text;
println(text::is_palindrome("A man, a plan, a canal: Panama"));
// expect: true
```

## `pub fn normalize_whitespace(text: String) -> String`

Collapse every whitespace run to a single space and trim the ends.


```pra
import text;
println(text::normalize_whitespace("  a   b\tc "));
// expect: a b c
```

## `pub fn word_count(text: String) -> Integer`

Number of whitespace-separated words; the empty string has zero words.


```pra
import text;
println(text::word_count("one two  three"));
// expect: 3
```
