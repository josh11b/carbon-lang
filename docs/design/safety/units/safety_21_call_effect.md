# Safety Unit No. 21: call effect

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (`SecretCopy` caveat only):** Higher-order functions and generic
> effects in Model 3 are specified in
> [safety unit 53](safety_53_higher-order_functions.md), and `[[unknown]]` is
> cataloged in [safety unit 39](safety_39_ownership.md),
> [safety unit 40](safety_40_catalog.md), and
> [safety unit 44](safety_44_calling_cpp.md). Recorded alternatives from this
> unit live in
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#call-effects-and-effect-restriction-hierarchy).

## **Other questions & concerns**

-   Calling a function multiple times is too hard to rule out. The
    `Interface.Method` declaration could take `var self` in order to consume
    `self` when it was called _if_ we had some way of establishing that a type
    can't be copied in any way. But it is too possible to hide a way to copy.
    So callers generally have to assume that a passed-in function or interface
    method can be called multiple times.

&nbsp;

```carbon
interface Interface {
  fn Method(var self);
}

interface SecretCopy {
  fn Op(self) -> Self;
}

class C {
  var i: i32;
  impl as SecretCopy {
    fn Op(self) -> C { return {.i = self.i}; }
  }
  impl as Interface {
    fn Method(var self);
  }
}

// We humans understand SecretCopy allows Method to be called more than once even
// though its signature consumes the input `i`.
fn G[I: Interface & SecretCopy](var i: I) {
  var copy: auto = i.(SecretCopy.Op)();
  (~i).Method();
  (~copy).Method();
}
```
