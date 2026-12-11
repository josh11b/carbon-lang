# Safety Unit No. 20: examples from summit

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (motivating example and copy-depth table):** Shared ownership (`Rc`)
> is specified in [safety unit 52](safety_52_rc_ref-counted_ownership.md).
> Recorded alternatives live in
> [decisions/capabilities.md](../decisions/capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const)
> and
> [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).

## **Shared ownership using reference counting**

Motivating example (from the
[2025 summit document](safety_summit_2025_07.md#shared-ownership-using-reference-counting-motivation)):

```carbon
class C {
  value_rep = const ref;
  var i: i32;
}

fn F(c: C, var p: Rc(C)) -> i32 {
  var copy: i32 = c.i;
  // Should not affect `c`
  ++p.Get().i;
  // `c` is an immutable value, so this should always be even.
  return copy + c.i;
}

class HoldsRc {
  var p1: Rc(C);
  var p2: Rc(C);
}

fn CallsF(h: HoldsRc) -> i32 {
  // Only okay if `p1` and `p2` are not clones. The compiler assumes
  // they may overlap since their (default) place set parameters
  // overlap (and in fact are the same).
  return F(h.p1.Get(), h.p2);
  // Error: `F` may write through its `p` parameter, which may overlap
  // `h.p1.Get()` while it is immutable due to being used as the `c`
  // value parameter of `F`.
}

fn Trouble() {
  var p: Rc(C) = Rc(C).Make({.i = 1});
  var h: HoldsRc = {.p1 = p.Clone(), .p2 = p.Clone()};
  // BAD: mutates memory that should be immutable since it
  // is being referenced by a value.
  CallsF(h);
}
```

&nbsp;

Shared ownership differs from single ownership
([safety unit 39](safety_39_ownership.md)):

-   The place set is shared across owners rather than uniquely owned by a single
    instance: `Rc` takes an `abstract unsafe disjoint owned` place-set parameter
    defaulting to `private abstract ^DefaultRcPlaceSet` (see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md)).
-   Copying — and therefore value-acquisition immutability under copy-depth
    immutability
    ([proposal #8118](../README.md#protecting-immutable-borrows-from-mutation))
    — is shallow.

&nbsp;

|  | owners | disjoint | copy | immutable |
| :---- | ----- | ----- | ----- | ----- |
| **unowned** | \-- | no | shallow | shallow |
| **single owner** | exactly 1 | yes | deep if allowed | deep |
| **shared owner** | \>= 1 | no\* | shallow | shallow |

&nbsp;

-   Disjoint: associated with an owning place set that is disjoint from all
    other owning place sets.
    -   \* By default, `Rc` instances share `^DefaultRcPlaceSet` and may
        overlap; passing distinct `abstract` place sets makes them disjoint
        ([safety unit 52](safety_52_rc_ref-counted_ownership.md)).
