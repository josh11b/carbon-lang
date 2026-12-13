# Safety Unit No. 46: place set members of types

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal: Separate declaration and definition of place sets**

Public member place sets can be declared before defining what they contain (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets)):

```carbon
class C {
  // Public place sets
  let ^A of i32;
  let ^B;

  // Public functions can reference public place sets
  fn F(ref self) -> ^A*;
  fn G(ref self) -> ^B i32*;

  // Private implementation details can come later.

  private ^A var x: i32;
  private ^A var y: i32;
  // ^A = ^(x, y)

  private ^B var z: i32;
  private ^B var w: bool;
  // ^B = ^(z, w)
}
```

This allows the public API of the type to appear first, without having to
reference any of the private implementation details. Public functions may only
mention public place sets.

&nbsp;

In addition, this allows a pointer to reference a later field without
constraining field layout, as in:

```carbon
class D {
  let ^A of i32;
  var p: ^A*;
  ^A var x: i32;
  ^A var y: i32;
}
```

&nbsp;

Forward-declared place sets remain sound under reverse-order destruction: if an
earlier field of type `C(^B)` has a destructor that uses `^B` and a later field
belongs to `^B`, destroying the later field invalidates `^B`, so safety checking
rejects the containing class's generated destructor (unless `C(^B)`'s destructor
does not touch `^B`). The same rule applies to globals (see
[safety unit 55](safety_55_globals.md#forward-declared-place-sets-and-destruction-order)
and
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets)).

**Acyclicity restriction:** Forward-declared and flow-sensitive place sets
forbid self-containment for unowned external place-set arguments (targeting
self, an ancestor, or a descendant) and forbid any cycle in the dependency graph
containing an unowned reference edge (including unowned pointers targeting an
`abstract` place set) or a forward-declared membership edge, enforced on
declarations, assignments, joins, pass-2 expansions, and `move`/`mix` updates
(allowing cycles only when every edge is an `unsafe owned` `abstract` edge).
This preserves the non-self-referential invariant for containers and smart
pointers such as `Optional(Rc(C(^P)))` and `buf(C(^B))` (see
[safety unit 52](safety_52_rc_ref-counted_ownership.md#smart-pointer-destruction-cycles),
[2026-05-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5),
and
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#acyclicity-of-forward-declared-place-sets)).

### **Class member declaration ordering style**

This enables us to adopt a style rule for ordering declarations within a class:

-   public place sets and fields
-   public methods
-   private place sets and fields
-   private methods

### **Forward declaration of a place set in a function body**

This approach also allows us to forward declare a place set in a function body
to solve a problem of declaring a pointer type before all the things it will
eventually point to, as in:

```carbon
fn F() {
  let ^A of i32;
  ^A var x: i32 = 0;
  var p: ^A* = &x;
  while (G()) {
    ^A var y: i32 = 1;
    if (...) {
      p = &y;
    }
    // ...
  }
}
```

This makes such pointers declarable without having to rely on flow-sensitive
place sets. The same acyclicity restriction applies across declarations,
flow-sensitive updates, and `move`/`mix` transfers: none may introduce
self-containment or a cycle containing an unowned or forward-declared edge.

## **Forward-declaring owning place sets**

Public owning place sets that alias or combine fields' owning place sets can be
forward-declared without `unsafe` using `disjoint owned ^Elts of T;` or
`may_overlap owned ^Elts of T;`, making their existence, type, and non-overlap
information part of the class's public API contract rather than private
implementation details (see
[safety unit 39](safety_39_ownership.md),
[2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
and
[decisions/ownership.md](../decisions/ownership.md#modifier-before-owned-place-sets-versus-owned-only-with-inclusion)).

**Open questions:** Concrete syntax for defining or attaching the underlying
field place sets to a forward-declared owning place set, and where `unsafe`
appears in foundational `owned` declarations (see
[decisions/ownership.md](../decisions/ownership.md#safe-owned-member-declarations-of-versus-colon)).
