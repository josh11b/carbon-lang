# Safety Unit No. 9: linked \-\> owned

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (open ownership questions and design principle):** Type-based
> ownership is specified in [safety unit 39](safety_39_ownership.md) and
> [proposal #8118](/proposals/p008118-memory-safety-intro.md). Recorded
> alternatives from this unit live in
> [decisions/ownership.md](../decisions/ownership.md) and
> [decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md).

## **Ownership cycles and unique ownership**

For now, Carbon enforces unique ownership without forbidding ownership cycles,
accepting memory leaks as memory-safe (see
[safety unit 39](safety_39_ownership.md) and
[decisions/ownership.md](../decisions/ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles)):

-   With a cycle `A -> B -> C -> A`, releasing `A` either clears `A`'s owning
    field before releasing it (breaking the cycle so `B`, `C`, and `A` are
    released in turn and destruction stops), or leaves `A` invalid so it cannot
    later be freed.

```carbon
impl as Core.Destroy {
  fn Op(ref self: partial Self) {
    // Optional(T).Take() is { returned var ret: Self = ~self; self = .None; return var; }
    if let .Some(var tmp: auto) = self.next.Take() {
      // Destroying `tmp` releases the rest of the chain after `self.next` is cleared.
    }
  }
}
```

## **Open questions**

### **Library ownership-transfer helpers**

Ownership transfer in structures such as linked lists may benefit from library
helpers beyond assignment (analogous to Rust's `mem::replace`, `Option::take`,
and `swap`, as in
[Too Many Linked Lists](https://rust-unofficial.github.io/too-many-lists/second-option.html)),
making it clearer that the number of owners does not change and avoiding
temporarily violating and re-establishing invariants (see
[decisions/ownership.md](../decisions/ownership.md#library-ownership-transfer-helpers-versus-assignment)).

## **Design principle: effects validate without driving `impl` selection**

As a general rule, safety effects are about validation, not selecting different
behaviors (which are keyed off static types). Overload resolution and `impl`
selection use static types and ignore effects and flow-sensitive state (see
[safety unit 28](safety_28_type_equality_and_place_sets.md),
[safety unit 29](safety_29_flow_sensitivity_and_impl_selection.md),
[safety unit 30](safety_30_points-to_and_aliasing.md),
[safety unit 31](safety_31_const_and_mutable.md),
[safety unit 47](safety_47_separate_compilation.md), and
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#overload-resolution-and-impl-selection-ignore-flow-sensitive-state)).
