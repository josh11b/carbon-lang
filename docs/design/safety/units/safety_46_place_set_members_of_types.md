# Safety Unit No. 46: place set members of types

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal: Separate declaration and definition of place sets**

Instead of:

```carbon
class C {
  // Fields declared first so they can be referenced
  private var x: i32;
  private var y: i32;
  private var z: i32;
  private var w: bool;

  // Public place sets have to come after the variables they reference.

  // Determined to be i32 based on the types of x and y.
  alias ^A = ^(x, y);
  // No type since z and w have different types.
  alias ^B = ^(z, w);

  // Public functions have to be after the place sets they reference.
  fn F(ref self) -> ^A*;
  fn G(ref self) -> ^B i32*;
}
```

&nbsp;

We should support declaring public member place sets before we define what they
contain:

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
reference any of the private implementation details. We should require that
public functions only mention public place sets.

&nbsp;

In addition, this allows a pointer to reference a later field, as in this
example:

```carbon
class D {
  let ^A of i32;
  var p: ^A*;
  ^A var x: i32;
  ^A var y: i32;
}
```

Without this proposed change, the pointer would have to be declared after the
variables it points to, which may be undesirable from a layout perspective.

&nbsp;

This was discussed
[2026-03-30](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.avj550ies5c).
As confirmed in the
[2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
forward-declared place sets remain sound under reverse-order destruction: if an
earlier field of type `C(^B)` has a destructor that uses `^B` and a later field
belongs to `^B`, destroying the later field invalidates `^B`, so safety checking
rejects the containing class's generated destructor (unless `C(^B)`'s destructor
does not touch `^B`). The same rule applies to globals (see
[safety unit 55](safety_55_globals.md#forward-declared-place-sets-and-destruction-order)
and
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets)).

**Acyclicity restriction:** A variable or field cannot be added to a
forward-declared place set that appears (directly or transitively) in its own
type. This preserves the non-self-referential invariant for containers and smart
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

\[UPDATE: 2026-04-02\]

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
place sets. The same acyclicity restriction applies: a local variable cannot be
added to a forward-declared place set that appears (directly or transitively) in
its own type.

## **Question: Remove the modifier before owned place sets?**

_(Status: `disjoint owned` and `may_overlap owned` are retained for
forward-declaring public owning place sets that alias or combine fields' owning
place sets without `unsafe`, making the existence, type, and non-overlap
information part of the class's public API contract rather than private
implementation details; concrete syntax for defining/attaching the contained
place sets and foundational `owned` declarations remain open. See
[2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5)
and
[decisions/ownership.md](../decisions/ownership.md#modifier-before-owned-place-sets-versus-owned-only-with-inclusion).)_

Instead of `disjoint owned ^Elts of T` or `may_overlap owned ^Elts of T`,
perhaps:

-   We only support `owned ^Elts of T` and it is only for the disjoint, separate
    allocation case.
-   For the case where the object itself provides the storage for the owned
    data, we give that storage its own owning place set. This would be used for
    things like sum types.
-   In cases like a small-sized optimized container, where the owned data could
    be in either place, we represent that as a union of the above two cases:
    `alias ^Elts = ^(Allocation, InObjectBuffer);`.

&nbsp;

\[UPDATED 2026-04-01\]

To accomplish this, one approach would be to allow you to name a place set
before an `owned` declaration to say it is included. For example:

&nbsp;

```carbon
// String with small-string optimization
class String {
  // Public place set representing data could either
  // be stored in a field or an owned allocation.
  let ^Elts of char;

  // public API uses `^Elts`
  fn data(self) -> str(^Elts);

  // ...

  // Private implementation

  // ^Allocated ⊆ ^Elts
  // QUESTION: Do we even need this? I'm not aware of any different
  // treatment of only inline storage versus storage could either be
  // inline or allocated.
  private ^Elts owned ^Allocated of char;
  private var p: slice(^Elts);

  private choice InlineStorage {
    // ^inline_buf ⊆ ^Elts
    ^Elts inline_buf: array(char, 16),
    allocated_capacity: Cpp.size_t,
  }
  private var buf_or_capacity: InlineStorage;
}

```

&nbsp;
