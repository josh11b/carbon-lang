# Safety: Ownership

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Owners, subobjects, and copy depth](#owners-subobjects-and-copy-depth)
-   [Declaring owning place sets](#declaring-owning-place-sets)
-   [Invalidation and relocation](#invalidation-and-relocation)
-   [Ownership cycles and memory leaks](#ownership-cycles-and-memory-leaks)
-   [`^unsafe` and `Core.Box.Leak`](#unsafe-and-coreboxleak)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

In safe code in [strict Carbon](README.md#safety-modes), every object either has
an owner responsible for its lifetime or is leaked and never deallocated.
Ownership divides lifetime responsibility across specific owners -- instead of
allowing any function to invalidate arbitrary memory -- and helps the compiler
prove that owned places cannot overlap, limiting invalidations. Carbon
distinguishes subobject containment from ownership: fields share fate with their
enclosing object, whereas owned data has a decoupled lifetime.
[Single ownership](single_ownership.md) and
[multiple ownership](multiple_ownership.md) share the rules in this document:
how a type declares the places it owns, why invalidating them takes write access
to the owner, what relocating an owner invalidates, and how `^unsafe` lets the
few foundational owning types step outside this tracking.

## Owners, subobjects, and copy depth

Carbon models ownership through distinct owning types and scopes. Encoding
ownership in types makes ownership transfer explicit in function signatures
(distinguishing move-only owning operations such as `PopBack` from copyable
non-owning accessors such as `PeekBack`) and lets containers hold internal
non-owning pointers alongside owning pointers without confusing which pointers
manage lifetime. We reserve _ownership_ for cases where lifetimes are decoupled
from the enclosing object:

-   A function scope owns its local `var` bindings and ends their lifetimes on
    scope exit.
-   Heap allocation returns an owning type (`Core.Box`, `Core.Buf`, `Core.Rc`,
    and similar containers) that invalidates pointers to its heap memory on
    deallocation or reallocation.
-   Sum types (such as `Core.Optional(T)`) own their active alternative and
    invalidate pointers into that alternative when switching to another.
    Likewise, making a `MaybeUnformed(T)` object unformed (placeholder name for
    a maybe-unformed wrapper type) invalidates `T*` pointers to it.

Few types need to implement ownership directly. Those foundational owning types
may use `unsafe` operations internally so long as they export a safe API.

Ownership determines copy depth and value-acquisition immutability (detailed in
[mutability, const, and value acquisition](mutability.md)). Copying a single
owning type, if the type allows copying, cannot produce a second owner for the
same allocation, so copying is necessarily deep. Because value acquisition
creates a _copy-depth_ immutable borrow -- borrowing all data that a copy would
copy -- borrowing a single owner as a value borrows its owned data deeply. By
contrast, copying a multiple-ownership type such as `Core.Rc` copies only the
handle and increments a reference count, so both copying and value acquisition
are shallow.

| Category       | Owners | Disjoint from other owners | Copy            | Immutable borrow |
| :------------- | :----- | :------------------------- | :-------------- | :--------------- |
| Unowned        | --     | No                         | Shallow         | Shallow          |
| Single owner   | 1      | Yes                        | Deep if allowed | Deep             |
| Multiple owner | >= 1   | No\*                       | Shallow         | Shallow          |

\* By default, `Core.Rc` instances share `^DefaultRcPlaceSet` and may overlap;
passing distinct `abstract` place sets makes them disjoint (see
[multiple ownership](multiple_ownership.md)).

## Declaring owning place sets

An owning class declares an owning place set in its body with
`[disjoint | may_overlap] owned ^<id> of <type>;`. The leading modifier states
whether the owned place set may include subobjects of `self`:

```carbon
class Core.Box(T: type) {
  // Heap-allocated storage, disjoint from `^self` and `^self.fields`:
  disjoint owned ^Elt of T;
  // ...
}

class Core.Optional(T: type) {
  // Inline active alternative, overlapping `^self` and `^self.fields`:
  may_overlap owned ^Elt of T;
  // ...
}
```

Containers with an inline small-buffer optimization likewise declare
`may_overlap owned`, whereas heap-only containers declare `disjoint owned`.

A class whose public owning place set aliases or combines fields' owning place
sets can expose it without `unsafe`, either through an `alias` (such as
`alias ^Elts = ^alloc.Elts;`) or by forward-declaring
`disjoint owned ^Elts of T;` or `may_overlap owned ^Elts of T;` (see
[forward-declaring owning place sets](places.md#forward-declaring-owning-place-sets)).
Keeping composite owning place sets safe lets user-defined wrapper containers
stay in safe code, and putting `disjoint` or `may_overlap` in the forward
declaration makes existence, type, and non-overlap part of the class's public
API contract rather than private implementation details.

For any place set `^A`, `^A.owned` denotes all place sets owned by `^A` or by
`^A.fields`, including private owned place sets. Including private owned place
sets ensures private references to owned data (such as inside a method accessing
another instance of the same class) are still invalidated, and lets signatures
such as assignment `impl`s name `^self.owned` stably without changing whenever a
class adds a new owning field. For `may_overlap owned` members, `^A.owned` may
overlap `^A` and `^A.fields`.

> **Open questions:** What syntax should attach underlying fields' owning place
> sets to a forward-declared owning place set? For rare foundational owning
> types (whose implementations inevitably use `unsafe`), should `unsafe` appear
> on the `owned` declaration itself or on the operations that populate, swap, or
> free that place set? (For multiple-ownership parameters such as `Core.Rc`, see
> [`unsafe owned`](multiple_ownership.md#unsafe-owned-place-set-parameters).)
> What
> [value representation](/docs/design/values.md#value-representation-and-customization)
> should `Core.Box(T)` use (`const ref`, copying its pointer field, or matching
> `T`'s value representation), and can a value parameter `b: Core.Box(T)` yield
> a pointer or reference into `^b.Elt`?

## Invalidation and relocation

Only an owner can invalidate the places it owns, and only through a mutable
reference to that owner. A function that may invalidate owned data declares an
`invalidate(^A)` [safety effect](safety_effects.md):

```carbon
var x: Core.Buf(i32) = (1, 20, 300);
var p: i32* = &x.Ref(0);
// `PushBack` declares `invalidate(^Elts)` because it may reallocate.
x.PushBack(4000);
// ❌ Error: `p` may point into the old allocation.
Core.Print(*p);
p = &x.Ref(0);  // ✅ The owner hands out a valid pointer again.
```

`invalidate(^A)` applies only to places in `^A` that also match
[`^any`](places.md#any)`.`[`mutable`](places.md#terminology)`.owned`, and also
invalidates any place overlapping an invalidated place (such as a subobject). It
invalidates only unowned pointers and references -- never owning pointers, so
owners stay valid and can always run their destructors -- and it does not apply
to the return value of the function emitting the effect. It acts at the call,
not permanently on the type: `p` has the same type before and after `PushBack`,
and obtaining a fresh pointer from `x` yields a valid pointer even after
conservative invalidation. Under
[separate compilation](erasure.md#separate-compilation-and-invalidation),
invalidating `^A` invalidates every existing object whose type carries an
external place-set argument overlapping `^A`, even if the pointer field is
private and its methods are defined in an implementation file.

At runtime, pointers themselves are not unsafe; only an unsafe operation that
actually frees or invalidates an allocation can cause undefined behavior on
later use. In LLVM terms, pointers whose allocation is actually freed become
LLVM `poison` (`poison` itself is not undefined behavior): comparing an
invalidated pointer does not cause undefined behavior, whereas control flow on
the resulting boolean does. This model lets the optimizer move pointer
comparisons across function calls such as `abort()` while still enabling
replacement optimizations. A quarantine allocator that keeps freed addresses
valid prevents undefined behavior on pointers derived from it and requires
lowering not to turn freed pointers from that allocator into `poison`.

Relocating an object `x` (for example, when growing a `Core.Buf` containing `x`)
invalidates `^x`, `^x.fields`, and any `may_overlap owned` data (such as sum
types or inline small-buffer storage). Defining `^x` to cover everything
invalidated by relocating `x` (allowing `^x.fields` and `^x.owned` to overlap
for `may_overlap owned` members) handles inline owned storage uniformly without
introducing a separate place-set category. Owned data in `^x.owned` that is
`disjoint owned` stays valid at its existing address unless `x` is destroyed.

Callers have two ways to stop a callee or generic function from invalidating
owned data: withhold write access to the owner by passing a `const ref` or value
binding, or pass a view type (such as `Core.Slice(T)`) instead of the owning
type (`Core.Buf(T)`).

## Ownership cycles and memory leaks

For now, Carbon enforces unique ownership without forbidding ownership cycles
and accepts memory leaks as memory-safe (like Rust). Enforcing unique ownership
alone is sufficient to prevent double-free, and avoids rejecting safe
overlapping ownership transfers on recursive single-owning types (such as
swapping sibling elements of a recursive container).

Suppose `A` owns `B`, `B` owns `C`, and `C` owns `A`. Destroying `A` cannot free
anything twice. If `A`'s destructor clears its owning field before releasing
what the field held, the cycle is broken -- `B`, `C`, and then `A` are released,
and destruction stops. Otherwise `A` is already invalid when the chain comes
back to it, and it cannot be freed again. In the example below,
`impl as Core.Destroy` is placeholder destructor-interface syntax (see
[destructors](/docs/design/classes.md) for current destructor syntax):

```carbon
impl as Core.Destroy {
  fn Op(ref self: partial Self) {
    // `Take()` moves out of `self.next` and replaces it with `.None`, breaking
    // any cycle before `tmp` is destroyed.
    if let .Some(var tmp: auto) = self.next.Take() {
      // Destroying `tmp` releases the remaining nodes in turn.
    }
  }
}
```

By contrast, Carbon prevents smart-pointer destruction cycles where an unowned
pointer back to an owning smart pointer could destroy `self` during a method
call `r->Foo()` (see
[smart-pointer destruction cycles](multiple_ownership.md#smart-pointer-destruction-cycles)
and the
[acyclicity restriction](places.md#destruction-order-globals-and-acyclicity)).

## `^unsafe` and `Core.Box.Leak`

An `^unsafe` place set lets foundational owning abstractions and global pointers
step outside invalidation tracking. It has three properties:

-   A `^unsafe T*` pointer is never invalidated (so freeing its allocation does
    not stop the compiler from allowing later use-after-free).
-   A `^unsafe T*` pointer converts to any other place set with `unsafe as` (so
    the developer takes responsibility for invalidating the target place set
    when the allocation is freed).
-   An `^unsafe` place set can be unioned only with `^unsafe`, avoiding
    partially non-invalidatable place sets and keeping the type system simpler.

`Core.Box.Leak()` safely relinquishes ownership and returns an owning
`^unsafe T*`. Keeping `Leak()` safe puts `unsafe` narrowly at the actual
soundness boundaries: attaching `^unsafe` to a tracked owning place set with
`unsafe as` (where the compiler cannot verify matching invalidation on
destruction) and freeing the memory through an `unsafe` allocator API (as
`Core.Rc` does in [multiple ownership](multiple_ownership.md#corerc)). Using the
returned pointer soundly requires either leaving the memory leaked or
encapsulating both steps behind a safe API.

> **Open question:** Dereferencing a mutable `^unsafe T*` (such as
> `^unsafe Core.Buf(i32)*`) can mutate and invalidate owned subobjects
> (`^(*p).Elts`) without calling an `unsafe` allocator API. Should we allow safe
> dereferencing of `^unsafe T*` (leaning toward limiting "never invalidated" to
> `^unsafe` itself while still tracking and invalidating owned subobjects across
> `^unsafe` aliases, if viable and sound alongside `shared` global `^unsafe`
> pointers), require `unsafe` to dereference `^unsafe T*`, or make
> `Core.Box.Leak()` unsafe?

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
