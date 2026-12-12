# Safety Unit No. 35: place set associated constants

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and goals**

This unit covers place-set associated constants in interfaces. Single ownership
and ownership transfer are specified in
[safety unit 39](safety_39_ownership.md) (see
[decisions/safety_effects.md](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move));
shared ownership (`Rc`) is specified in
[safety unit 52](safety_52_rc_ref-counted_ownership.md).

## **Proposal**

### **Place set associated constants**

Syntax: `let` `^`\<id\> \[ `const` \| `mutable` \] \[ `of` \<type expression\>
\] `;` (modifier placement is open per
[safety unit 33](safety_33_place_set_parameter_declarations.md); see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment)).

_(Note: [safety unit 46](safety_46_place_set_members_of_types.md) also uses
`let ^A [of T];` to forward-declare class member and local place sets separately
from `^A var` definitions; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets).)_

&nbsp;

Example:

```carbon
interface Container {
  let T: type;
  // Owned (for example, Box or Buf), fields/subobjects, or external.
  let ^Elts of T;
  fn Front(ref self) -> ^self.Elts ref T;
}
```

&nbsp;

An associated place set is **associated with the receiver instance**, not only
the implementing type (for example, `^self.Elts` inside the interface — with
bare `^Elts` as shorthand for `^self.Elts` per
[safety unit 34](safety_34_place_set_shortcuts.md) — and `^x.(I.Elts)` on an
instance `x` of a generic type `T: I`). Associating it with the instance is
required for soundness whenever an `impl` binds the associated place set to
`^self`, `^self.fields`, or `^self.owned` and multiple instances `x: T`, `y: T`
exist in scope, so `y`'s return place set cannot convert to `^x.any`.

&nbsp;

A class can use an `alias`
([safety unit 31](safety_31_const_and_mutable.md#public-names-for-groups-of-fields))
or a forward-declared place-set member
([safety unit 46](safety_46_place_set_members_of_types.md)) to provide a public
name for a combination of (potentially private) place sets as the value of a
place-set associated constant.

&nbsp;

Per [safety unit 33b](safety_33b_place_sets_in_returns.md), an associated place
set in an interface implementation can reference:

-   `^self.any` which includes:
    -   `^self`
    -   `^self.fields.any` (fields/subobjects and transitively reachable places)
    -   `^self.owned.any` (things with their own lifetimes and transitively
        reachable places)
    -   `^self.erased_external.any` (external place sets for `self` are all
        erased in an interface, plus transitively reachable places)
-   arguments to the interface itself.

## **Open questions**

1.  **Cross-instance overlap and `disjoint` / `owned` guarantees:** Because an
    `impl` may bind an associated place set to an external place set (such as
    `Slice(^A)`'s `^A`) or `may_overlap owned`, generic code without extra
    constraints must conservatively assume `^x.(I.Elts)` may overlap `^x`,
    `^x.fields`, `^x.owned`, and `^y.(I.Elts)` for another `y: T`. Whether
    interfaces can declare an associated place set as `disjoint` or `owned` —
    or whether callers constrain `disjoint(^x, ^x.(I.Elts))` (as needed for
    generic `Core.Move` in
    [safety unit 53](safety_53_higher-order_functions.md#extension-associated-effects))
    — remains open.
2.  **Mutability (`const` / `mutable` / `maybe_const`) and modifier placement:**
    Modifier placement (`const ^A` versus `^A const`) is open per
    [safety unit 33](safety_33_place_set_parameter_declarations.md), as is how
    an omitted (`maybe_const`) associated place set interacts with
    `const ref self` versus `ref self` for views (such as `Slice(^A)`, where
    `^A` may be mutable even when `self` is `const`) compared to owners (such as
    `buf(T)`, where `^self.Elts` follows `self`'s mutability).
3.  **`^eternal` / globals:** Whether an `impl` may bind an associated place set
    to `^eternal` (or whether `const ^self.any` includes `^eternal`, matching
    [safety unit 33b](safety_33b_place_sets_in_returns.md#eternal)).
4.  **Surface syntax, `where` constraints, and `dyn` compatibility:** Exact
    syntax for receiver projection (`^x.(I.Elts)` versus `^x.Elts`), `impl`
    binding (`^self.Elts` versus `^Self.Elts`), and generic `where` constraints
    (such as `T: Container where .^Elts <= ^A`), and how associated place sets
    interact with `dyn` \<interface\> (see
    [2026-02-19](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)
    and [safety unit 36](safety_36_inheritance.md#open-questions)).
