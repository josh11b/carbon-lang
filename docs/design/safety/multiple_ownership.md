# Safety: Multiple ownership

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [How multiple ownership differs from single ownership](#how-multiple-ownership-differs-from-single-ownership)
-   [`Core.Rc`](#corerc)
    -   [`abstract` place sets](#abstract-place-sets)
    -   [`unsafe owned` place-set parameters](#unsafe-owned-place-set-parameters)
    -   [Partitioning with custom `abstract` place sets](#partitioning-with-custom-abstract-place-sets)
    -   [Usage](#usage)
-   [Cross-thread safety](#cross-thread-safety)
-   [Smart-pointer destruction cycles](#smart-pointer-destruction-cycles)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon models multiple ownership -- such as heap-based reference counting in
`Core.Rc` (analogous to C++'s `std::shared_ptr`) and thread-safe
[`Core.Arc`](data_race_safety.md#corearc) -- by giving each owning object a
pointer into a common `abstract` owning place set and encapsulating
reference-count coordination behind a safe API. Copying a `Core.Rc` copies only
the pointer and increments the reference count, so copying and value-acquisition
borrows are shallow. Destroying any `Core.Rc` emits `invalidate` on the common
place set and everything its payload transitively owns, invalidating unowned
references while leaving surviving `Core.Rc` objects valid. Carbon provides
`Core.Rc` and `Core.Arc` for shared-lifetime patterns and C++ migration while
encouraging [single ownership](single_ownership.md) by default, because
reference counting does not scale well across many server cores (even where
mobile CPUs hide its latency with speculative execution).

## How multiple ownership differs from single ownership

Under multiple ownership, several `Core.Rc` objects own one heap allocation, and
any of them can mutate it. Copying a `Core.Rc` copies only the `Core.Rc` itself,
so borrowing it as a value borrows it shallowly: the borrow does not extend to
the heap allocation (see
[copy depth](ownership.md#owners-subobjects-and-copy-depth)).

That leaves one hazard: if a function holds an object as an immutable value and
can also reach that same object through a `Core.Rc`, writing through the
`Core.Rc` would mutate the immutable value:

```carbon
class C {
  // Non-copying value representation; see
  // `/docs/design/values.md#value-representation-and-customization`.
  value_rep = const ref;
  var i: i32;
}

fn F(c: C, var p: Core.Rc(C)) -> i32 {
  var copy: i32 = c.i;
  // Must not affect `c`.
  ++p->i;
  // `c` is an immutable value, so this sum must always be even.
  return copy + c.i;
}

class HoldsRc {
  var p1: Core.Rc(C);
  var p2: Core.Rc(C);
}

fn CallsF(h: HoldsRc) -> i32 {
  // ❌ Error: `h.p1` and `h.p2` share the default `Core.Rc` place set, so `F`
  // may write through `p` to the place immutably borrowed by `c`.
  return F(*h.p1, h.p2);
}

fn Trouble() {
  var p: Core.Rc(C) = Core.Rc(C).Make({.i = 1});
  var h: HoldsRc = {.p1 = p, .p2 = p};
  CallsF(h);
}
```

Because `h.p1` and `h.p2` both use `Core.Rc`'s default place set, the compiler
assumes they may overlap and rejects `CallsF`. Developers who know two `Core.Rc`
objects belong to disjoint groups can tell the compiler by passing distinct
`abstract` place sets.

## `Core.Rc`

`Core.Rc` provides single-threaded, non-intrusive reference-counted ownership of
a heap-allocated `T`. Storing the reference count in a private `Data` wrapper
keeps the choice of non-atomic (`Core.Rc`) versus atomic (`Core.Arc`) counting
on the smart pointer type rather than coupling thread-sharing capability into
`T`.

The place-set parameter `^Q` is untyped and separate from `T` because `Core.Rc`
uses `^Q` for both `Data*` and `T` references. In the excerpt below (see
[standard library API examples](library_examples.md#corerc) for the full
declaration alongside `Core.Arc`), `impl as Core.Destroy` and `Allocator.Delete`
are placeholder spellings:

```carbon
private abstract ^DefaultRcPlaceSet;

class Core.Rc(
    T: Core.Destroy,
    abstract unsafe disjoint owned ^Q = abstract ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }
  private var data: ^Q Data*;

  fn Make(var t: T) -> Self {
    var db: Core.Box(Data) = .Make({.t = ~t, .refs = 1} as Data);
    // `Leak()` returns `^unsafe Data*`; attaching it to `^Q` requires
    // `unsafe as`.
    return {.data = (~db).Leak() unsafe as ^Q Data*};
  }

  impl as Core.Destroy {
    // Invalidates unowned references returned by `Deref` and anything `T`
    // transitively owns, but not `self.data` in surviving `Core.Rc` objects
    // because `^Q` is `owned`.
    fn Op(ref self) invalidate(^Q.any) {
      self.data->refs -= 1;
      if (self.data->refs == 0) {
        unsafe Allocator.Delete(self.data);
      }
    }
  }

  impl as Core.Deref where .Result = T {
    // Copy-depth immutability borrows `Core.Rc` shallowly, so `^Q` does not
    // inherit `const` from `self`.
    fn Op(self) -> ^Q ref T { return self.data->t; }
  }

  impl as Core.Copy {
    // Increments `self.data->refs` and returns a handle sharing `self.data`.
    fn Op(self) -> Self;
  }
}
```

Two type-system features make `Core.Rc` work safely behind this API: `abstract`
place sets and `unsafe owned` place-set parameters.

### `abstract` place sets

An `abstract ^A;` declaration defines an initially empty place set `^A` in the
current scope (function, class, or file scope; distinct from the general
placeholder term in [places and place sets](places.md#terminology)). Marking a
parameter `abstract` (as in `class C(abstract ^A)`) requires an `abstract`
place-set argument:

-   Non-`abstract` place sets cannot convert to `abstract`.
-   Unioning an `abstract` place set with any non-`abstract` place set produces
    a regular (non-`abstract`) place set.
-   An `abstract` place set converts implicitly to a regular place set, and
    writing its bare name `^A` yields a regular place set.

Given `abstract ^A; abstract ^B;`, `^(abstract A, abstract B)` stays `abstract`,
whereas `^(abstract A, B)` and `^A` are regular place sets. (Writing
`abstract ^A T*` on a pointer type would be nonsensical, because pointers are
meant to point to a non-empty place set.)

Requiring an `abstract` place set prevents callers from passing a local `var`'s
place set to `Core.Rc`. That prevents a `Core.Rc` from outliving a scoped `var`
whose place set it shares, keeps `Core.Rc` invalidations from invalidating
pointers to an unrelated local variable, preserves the recursive-call invariant
that distinct stack frames' locals do not overlap, and keeps returning a
`Core.Rc` from an `auto`-returning function from exposing a local variable's
place outside its scope. Because `abstract` place sets can be declared at file,
function, or class scope (for example, `abstract ^node_places` on a `Graph`
class), developers can still scope and partition multiple-ownership groups where
needed.

### `unsafe owned` place-set parameters

Marking a class place-set parameter `unsafe disjoint owned` grants two
capabilities:

-   The class treats the parameter place set as owned, allowing `Core.Destroy`
    to emit `invalidate(^Q.any)` so destroying `T` also invalidates
    `disjoint owned` storage owned by `T` and external owners mutated by `T`'s
    destructor (through untyped `^Q.erased_external`; see
    [`^x.erased_external` and `^x.any`](places.md#xerased_external-and-xany)).
-   Invalidating `^Q` (including through `invalidate(^Q.any)`) leaves class
    fields typed with `^Q` valid. When every field in a class uses only `owned`
    place sets, `^self.any` stays valid until `^self` itself is invalidated.
    Destroying one `Core.Rc` can therefore emit `invalidate(^Q.any)` to
    invalidate unowned references into `^Q.any` without invalidating
    `self.data` in surviving `Core.Rc` objects.

Because multiple objects share an `unsafe disjoint owned` place set, misusing it
can cause double-frees or use-after-free (for example, storing an arbitrary
unowned `^Q` pointer as `self.data`). Smart pointers such as `Core.Rc`
encapsulate coordinated multi-owner lifetime management behind a safe API.

Adding `shared` (`abstract shared unsafe disjoint owned ^Q`, as on
[`Core.Arc`](data_race_safety.md#corearc)) further exempts `^Q` from receiving a
`shared(^Q)` effect when a `Core.Arc` is moved across threads.

### Partitioning with custom `abstract` place sets

By default, every `Core.Rc` uses `^DefaultRcPlaceSet`, so destroying any
`Core.Rc` invalidates unowned pointers obtained from any other `Core.Rc`.
Developers who need to keep raw pointers into one group of `Core.Rc` objects
valid while destroying another group can declare a distinct `abstract ^MyGroup;`
and instantiate `Core.Rc(T, abstract ^MyGroup)`. Accessing fields directly
through a `Core.Rc` (`rc->Foo()`) requires no custom place sets because the
dereferenced reference is not held across destruction.

### Usage

```carbon
class Frog {
  var speed: i32;
  fn Make() -> Self;
  fn SetWobble(ref self, w: i32);
  fn GetWobble(self) -> i32;
}

fn WithClass(var r: Core.Rc(Frog)) -> i32 {
  r->speed += 1;
  r->SetWobble(5);
  var q: Core.Rc(Frog) = r;  // Copies `r`, incrementing `refs`.
  return q->GetWobble();
  // Destroying `q` and `r` decrements `refs` and emits
  // `invalidate(^DefaultRcPlaceSet.any)`.
}

fn F() -> bool {
  var c: Core.Rc(Frog) = .Make(Frog.Make());
  let w: i32 = WithClass(c);     // Copies `c`; copy destroyed on return.
  c->SetWobble(w);               // ✅ `c` is unaffected because `^Q` is owned.
  var d: Core.Rc(Frog) = c;      // Second owner of the same `Frog`.
  let x: i32 = WithClass(~c);    // Moves `c`; destroyed on return.
  return x == d->GetWobble();
  // Destroying `d` frees the `Frog`.
}
```

## Cross-thread safety

`Core.Rc` uses a non-atomic reference count, so two threads must never hold
copies of the same `Core.Rc`. `Core.Arc` adapts `Core.Rc` for use across
threads. See
[data-race safety](data_race_safety.md#multiple-ownership-across-threads-corerc-and-corearc)
for how Carbon prevents data races on `Core.Rc` and specifies `Core.Arc`.

## Smart-pointer destruction cycles

Invoking `r->Foo()` on a `Core.Rc` or `Core.Box` cannot destroy `r` through an
unowned self-referential pointer during the call:

```carbon
class C(^R mutable) {
  value_rep = const ref;
  var p: ^R Core.Optional(Core.Rc(C(^R)))*;
  var i: i32;
  fn DestroyMe(self) invalidate(^R.owned.any) {
    // Shallow copy-depth borrow of `self` leaves `*self.p` mutable.
    *self.p = .None;  // Would free `self` if reachable.
    self.i;           // Use-after-free.
  }
}

fn F() {
  // ❌ Impossible: `^p` cannot appear in `p`'s own type.
  var p: Core.Optional(Core.Rc(C(????))) = .None;
  p = .Some(Core.Rc(C(????)).Make({.p = &p, .i = 0}));
}
```

To destroy its own owner, `C` needs an unowned place-set parameter `^R`
containing `^p`, which forces `p`'s own type to mention `^p` before `p` exists.
Using `auto`, eliding the place set for flow-sensitive tracking, or using a
forward-declared place set does not bypass this: the
[acyclicity restriction](places.md#destruction-order-globals-and-acyclicity)
forbids cycles in the place-dependency graph across both forward-declared place
sets and flow-sensitive place-set updates, rejecting
`let ^P; ^P var p: Core.Optional(Core.Rc(C(^P)))`, flow-sensitive
`var p: Core.Optional(Core.Rc(C()))` widening to include `^p` (or forming a
mutual cycle across two variables), and the analogous `Core.Buf(C(^B))` cases.

Cyclic `Core.Rc` graphs built solely through `unsafe owned` `abstract` edges
(such as `class Node { var next: Core.Optional(Core.Rc(Node)); }`) remain
constructible and leak memory as accepted in
[ownership cycles and memory leaks](ownership.md#ownership-cycles-and-memory-leaks).
Unowned pointers targeting an `abstract` place set (such as
`Core.Rc(Outer(^Q), abstract ^Q)`, `Core.Rc(Core.Buf(Elem), abstract ^G)`, or
cross-`abstract` cycles mixing an `unsafe owned` `^G1 -> ^G2` edge with an
unowned `^G2 -> ^G1` back-pointer) are still rejected by the
[acyclicity restriction](places.md#destruction-order-globals-and-acyclicity).
In pure `Core.Rc` cycles, `r->Foo()` passes `self` in `^Q`, so destroying a
`Core.Rc` inside `Foo()` emits `invalidate(^Q.any)` and invalidates `self`;
overlap checking therefore prevents use-after-free without forbidding cycles.

## Future work

-   _Arena-backed `Core.Rc`._ When a `Core.Rc` allocates its `Data` inside an
    [arena](single_ownership.md#arenas), resetting the arena invalidates the
    arena's place set, after which the `Core.Rc` must not run its destructor. We
    expect an arena-backed `Core.Rc` to take an arena type parameter carrying
    the arena's non-owning place set and combine it with `Core.Rc`'s own `owned`
    place set on `self.data`, so resetting the arena invalidates arena-backed
    `Core.Rc` objects while destroying one `Core.Rc` still leaves others valid.
    Concrete syntax for combining both place sets on a single pointer field is
    not yet designed.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
