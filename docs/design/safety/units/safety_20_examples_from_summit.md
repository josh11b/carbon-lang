# Safety Unit No. 20: examples from summit

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (Model 2 syntax — partially superseded):** The `[[write(^p.Elt)]]`
> annotation in `F` uses superseded Model 2 syntax (replaced by `const` in
> [proposal #8118](/proposals/p008118-memory-safety-intro.md)). The motivating
> example and copy-depth versus immutability table carry forward; see
> [Unit 52](safety_52_rc_ref-counted_ownership.md) and
> [decisions/capabilities.md](../decisions/capabilities.md#immutability-depth-for-shared-owners-copy-depth-versus-deep-const).

## **Examples**

These examples come from
[Carbon Language - Temporal memory safety (2025 summit)](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0),
annotated with the effects and aliasing annotations from
[Safety Unit No. 19: effect catalog](https://docs.google.com/document/d/1_RemG4UWRir9K5CchAzBtLfJxHdbBo0D3L80mBNqYzY/edit?tab=t.0).

### **Shared ownership using reference counting**

**SHARED OWNERSHIP HAS ITS OWN SAFETY UNIT:**
[Safety Unit No. 52: Rc (Ref-counted ownership)](https://docs.google.com/document/d/1hei7srfGmDU9Em0-MZjgwvMPGfFOa41Cx-BdmCNPAJA/edit?tab=t.0)

&nbsp;

Usage:

```carbon
class C {
  value_rep = const ref;
  var i: i32;
}

fn F(c: C, var p: Rc(C)) -> i32 [[write(^p.Elt)]] {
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

**NOTE:** Shared ownership is different from the single ownership model of
[Safety Unit No. 17: Box -\> owned](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0):

-   The place set is not owned by the instance, and so doesn't have the
    disjoint properties.
    -   Maybe it could be owned by the global place set? _(Resolved in
        [safety unit 52](safety_52_rc_ref-counted_ownership.md): `Rc` takes an
        `abstract unsafe disjoint owned` place-set parameter defaulting to
        `private abstract ^DefaultRcPlaceSet`; see
        [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).)_
-   Copying, and therefore the immutability of value acquisitions, is shallow.

&nbsp;

|  | owners | disjoint | copy | immutable |
| :---- | ----- | ----- | ----- | ----- |
| **unowned** | \-- | no | shallow | shallow |
| **single owner** | exactly 1 | yes | deep if allowed | deep |
| **shared owner** | \>= 1 | no\* | shallow | shallow\*\* |
| **mutex**\*\*\* | exactly 1 | yes | no | shallow |

&nbsp;

-   Disjoint: associated with an owning place set that is disjoint from all
    other owning place sets.
    -   \* We may parameterize shared owners like Rc with an owning place set,
        see the question in the example above.
-   \*\* We could possibly make an immutable shared owner deep from a C++ const
    reference perspective, where mutation through the shared reference could be
    forbidden even though we might observe mutation through other references.
    _(Not adopted in
    [proposal #8118](../README.md#protecting-immutable-borrows-from-mutation):
    shared-ownership pointers are borrowed shallowly under copy-depth
    immutability.)_
-   \*\*\* _(Superseded by
    [safety unit 43](safety_43_unstructured_threads_pt_2.md) and
    [proposal #8118](../README.md#data-race-safety): mutexes use `guarded` place
    sets with lock constraints and effects rather than owning their guarded
    variables; see
    [decisions/threads.md](../decisions/threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation).)_
