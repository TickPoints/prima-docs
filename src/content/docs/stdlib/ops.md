---
title: "ops"
description: "Operator-overloading interfaces (spec §18.5). impl ops::Add for T { ... } and the other operators are handled by the parser/runtime; importing this module makes the namespace explicitly available and…"
editUrl: "https://github.com/TickPoints/prima-language/blob/v0.7.4/crates/prima-stdlib/src/modules/ops.pra"
---
`ops`: operator-overloading interfaces (spec §18.5). `impl ops::Add for T { ... }` and the
other operators are handled by the parser/runtime; importing this module makes the namespace
explicitly available and documents the operator set (`Add`, `Sub`, `Mul`, `Div`, `Rem`, `Neg`,
`Eq`, `Cmp`, `Index`).


```pra
import ops;
println("ops");
// expect: ops
```
