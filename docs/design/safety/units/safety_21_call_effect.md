# Safety Unit No. 21: call effect

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (Model 2 — superseded):** `call` effects, Model 2's unrestricted
> `[[unknown]]`, and the `no-free`/`no-move_from`/`no-write` effect-restriction
> hierarchy were rejected with Model 2 in
> [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)
> (Model 3 retains a narrowed `[[unknown]]` in
> [safety_39](safety_39_ownership.md), [safety_40](safety_40_catalog.md), and
> [safety_44](safety_44_calling_cpp.md); higher-order functions are re-designed
> in Model 3 in [safety_53](safety_53_higher-order_functions.md)). That removed
> Model 2 material is summarized in
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#call-effects-and-effect-restriction-hierarchy);
> the original text remains in `jj` history and the Google Doc linked in
> [index.md](index.md). The model-independent `SecretCopy` caveat is retained
> below.

## **Other questions & concerns**

-   Calling a function multiple times is too hard to rule out. The
    `Interface.Method` declaration could take `var self` in order to consume
    `self` when it was called _if_ we had some way of establishing that a type
    can't be copied in any way. But it is too possible to hide a way to copy.
    So the concrete caller will generally have to assume that the passed-in
    function mentioned in the effect can be called multiple times.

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
fn G[I: Interface & SecretCopy](i: I) [[call(Interface.Method), call(SecretCopy.Op)]] {
  var copy: auto = i.(SecretCopy.Op)();
  (~i).Method();
  (~copy).Method();
}
```
