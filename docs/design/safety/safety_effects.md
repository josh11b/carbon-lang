# Safety: Safety effects

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Syntax and placement](#syntax-and-placement)
-   [Composition, ordering, and subsumption](#composition-ordering-and-subsumption)
    -   [Interface and implementation matching](#interface-and-implementation-matching)
    -   [The `unknown` effect](#the-unknown-effect)
-   [Catalog of safety effects](#catalog-of-safety-effects)
    -   [Effect parameters and associated effects](#effect-parameters-and-associated-effects)
-   [Other safety annotations](#other-safety-annotations)
    -   [Input constraints and declaration modifiers](#input-constraints-and-declaration-modifiers)
    -   [Operations on objects with invalidated pointers](#operations-on-objects-with-invalidated-pointers)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Safety effects are output annotations on a function's return that tell callers
how to update their local flow-sensitive safety state (see
[compile-time mechanisms](mechanisms.md)). Each effect uses its own trailing
keyword after the signature, with no separate introducer and no delimiters
between effects. The compiler checks each function body against its declared
effects, and uses those effects only to validate code -- never to drive `impl`
selection, which depends solely on static types.

## Syntax and placement

Safety effects follow the parameter list (and optional return specification) as
a space-separated sequence of `<effect-keyword>[(<args>)]` clauses:

```text
[-> <return type>] [<effect-keyword>[(<args>)] ...]
```

For example:

```carbon
fn PushBack(ref self, x: T) invalidate(^Elts);

fn PopBack(ref self)
    -> T
    invalidate(^Elts)
    mix(^Elts.owned, ^return.owned);
```

Every declaration of a function repeats its effect list, not only the first.
Because `fn` binds as tightly as possible, effects after a nested `fn` attach to
the inner function rather than the enclosing one (for example, in
`fn MakeCallback() -> fn() invalidate(^A)`, `invalidate(^A)` belongs to the
returned function type).

Effects follow the return type because they refer to names the declaration
introduces (such as parameters), ownership-transfer effects mentioning
[`^return`](places.md#return) need the return type, and effects introduce no
names that the rest of the declaration could use. Giving each effect its own
trailing keyword avoids extra wrapper punctuation or an introducer keyword and
preserves attribute syntax space (`[[...]]`) for C++ attributes. Placing effects
on trailing lines reduces clutter on the type signature, speeds up scanning for
both the return type and the effects, and keeps type-signature diffs separate
from effect diffs.

> **Open questions:** Should effect keywords use imperative or third-person
> spellings (for example, `invalidate` versus `invalidates`, and `move_from`
> versus `make_unformed`)? When effects wrap across lines, should they sit at
> column 0 (like Rust's `where`, maximizing line width) or indent by four spaces
> (matching `clang-format` after `(`)? Should terse `=>` functions place effects
> before `=>`, disallow them, or infer them from the expression?

## Composition, ordering, and subsumption

Writing multiple effects `X Y` applies both `X` and `Y`. All user-supplied
effects on a declaration are unordered with respect to one another, and all of
them take effect _before_ implied return effects such as destroying `var`
parameters when the call finishes. Keeping written effects unordered avoids
order-dependent signatures, while running them before implied return effects
lets ownership transfers such as `move(^b, ^return)` move owned data out before
`var` parameters are destroyed, making consuming, moving, and cloning signatures
more uniform.

Effects form a subsumption hierarchy in which a broader effect can replace a
narrower one at a loss of precision:

-   `destroy(^A)` is subsumed by `invalidate(^A)`.
-   `move(^A, ^B)` is subsumed by `mix(^(A, B).owned)`.
-   `mix(^A)` is subsumed by `invalidate` on a superset of `^A`.
-   `invalidate(^A)` is subsumed by `unknown`.

### Interface and implementation matching

Interface methods and their implementations match effects with opposite polarity
depending on whether an effect states a guarantee or a hazard:

-   _Guarantee effects_ (such as `init(^A)`): an effect declared on an interface
    method _must_ be matched by every implementation, whereas an implementation
    may add the effect even when the interface omits it.
-   _Hazard effects_ (such as `move_from(^A)` and `invalidate(^A)`): an effect
    declared on an interface method _allows_ implementations to have that effect
    without requiring it, whereas an implementation cannot have a hazard effect
    that the interface omits.

### The `unknown` effect

`unknown` is the broadest effect. Interface methods use it to leave their
implementations unrestricted, and calls into C++ have it by default (see
[C++ interoperability and permissive mode](cpp_interop.md)). It includes
`invalidate(`[`^any`](places.md#any)`)`. Because a function can invalidate only
places owned by an owner it can write to, `invalidate(^any)` is equivalent to
`invalidate(^any.mutable.owned)`.

> **Open question:** Should `unknown` also include `move_from` for every mutable
> place of type `MaybeUnformed(T)` (a placeholder name for a maybe-unformed
> wrapper type)?

## Catalog of safety effects

This catalog collects the function safety effects across Carbon's safety model.
Links to [initialization safety](initialization.md),
[data-race safety](data_race_safety.md), and
[C++ interoperability and permissive mode](cpp_interop.md) currently point to
skeletal design documents whose effect rules are summarized here.

| Effect | Meaning | Details |
| :-- | :-- | :-- |
| `init(^A)` | Definitely initializes every place in `^A` (generally a singleton place such as a `ref` parameter). | [Initialization safety](initialization.md) |
| `move_from(^A)` | May leave a place in `^A` unformed. Required even on `MaybeUnformed(T)` parameters because an initialized `T` converts implicitly to `MaybeUnformed(T)`. | [Initialization safety](initialization.md) |
| `invalidate(^A)` | Conservatively invalidates unowned pointers into `^A` (restricted to `^any.mutable.owned` and overlapping places) and existing objects carrying an overlapping external place-set argument. | [Ownership](ownership.md#invalidation-and-relocation) |
| `destroy(^A)` _(placeholder)_ | Marks places in `^A` as _definitely_ destroyed for definite-UB diagnostics in [permissive mode](README.md#safety-modes). Generated automatically for locals leaving scope; requires a writable owner; invalidates (without marking destroyed) owned members unless named explicitly. | [C++ interoperability and permissive mode](cpp_interop.md) |
| `mix(^A)` | Mutable owners in `^A` may have exchanged what they own. Diagnosed as an error if `^A` includes a place invalidated by the same call. | [Single ownership](single_ownership.md#conditional-transfer-with-mix) |
| `move(^A, ^B)` | Unconditionally transfers every owned member `^A.X` of mutable `^A` to the matching `^B.X` (additive on `^B`). | [Single ownership](single_ownership.md#unconditional-transfer-with-move) |
| `shared(^A)` | Marks places in `^A` and places reachable from `^A` as `shared` across threads, making later invalidation or lifetime end an error. Invalidates overlapping fixed non-`shared` place sets, updates overlapping local unnamed flow-sensitive place sets to `shared`, and makes newly derived place sets `shared`. Emitted on unowned captures into unstructured threads even if already `shared` (exempting `shared owned` parameters such as `Core.Arc`'s). | [Data-race safety](data_race_safety.md) |
| Lock acquire / release _(syntax open)_ | Updates the caller's set of currently held locks when a function locks or unlocks a guard object. | [Data-race safety](data_race_safety.md) |
| `unknown` | Broadest effect (`invalidate(^any.mutable.owned)`). | [The `unknown` effect](#the-unknown-effect) |
| `effect(E)` _(placeholder)_ | Applies a compile-time effect parameter `E` (or `E(^x)`) in a `call` constraint or trailing effect list. | [Higher-order functions](higher_order_functions.md) |

### Effect parameters and associated effects

Higher-order functions propagate unknown callback effects using compile-time
effect parameters of type `Core.Effect` (placeholder spelling), including
place-parameterized effect parameters `E(^y)` (applied to `^none` for unnamable
locals) and excluded-effect constraints such as
`Core.Effect - invalidate(^F.any)` so repeated callback invocations cannot
invalidate `^F.any` or active borrows. As a proposed extension, interfaces could
also declare associated `Core.Effect` constants instead of using broad `unknown`
effects. All of these spellings (`Core.Effect`, `effect(E)`, and
`- invalidate(...)`) are provisional; see
[higher-order functions](higher_order_functions.md) for details.

## Other safety annotations

Several safety annotations express input preconditions, declaration modifiers,
or contracts on objects with invalidated pointers rather than return-time
effects. Keeping them separate from the trailing effect list keeps input
preconditions distinct from return effects (which can vary across alternative
return paths), and placing overlap constraints after parameters lets them
reference parameter-named place sets without cluttering the parameter list.

### Input constraints and declaration modifiers

-   Overlap constraints (placeholder `[[...]]` syntax, written trailing and
    separate from the effect list): `[[may_overlap(^A, ^B)]]`,
    `[[disjoint(^A, ^B)]]`, and `[[^A <= ^B]]` (specified in
    [alias tracking](alias_tracking.md#overlap-constraints)).
-   Concurrency preconditions: lock-held requirements on functions (placeholder
    `locked(...)` and `readlocked(...)`; concrete syntax open) in
    [data-race safety](data_race_safety.md).
-   Declaration modifiers: `guarded(<path>) var` marks a local or member
    variable as guarded by the named lock object.

> **Open question:** Should input overlap constraints use their own keyword or a
> function-level `where` clause (for example,
> `fn F(...) where ^A <= ^B -> ...`), and where should they sit relative to
> trailing safety effects?

### Operations on objects with invalidated pointers

By default, an `invalidate` effect invalidates any existing object whose type
carries an overlapping external place-set argument, disallowing method calls on
invalidated `self`. An `invalidate` effect never invalidates the owner of the
places it names, so an owner with no invalidated unowned external place-set
arguments can always run its destructor.

Some operations still need to run on an object after one of its external
place-set arguments is invalidated, such as reassigning a pointer or destroying
a wrapper whose destructor ignores the invalidated field. Two placeholder
annotations describe these contracts:

-   `[[overwrites(^self, ^A)]]` guarantees that every control path overwrites
    all pointers in `^self` targeting `^A` without reading them first. The
    method may run when only `^A` has been invalidated, restoring `^self` to
    valid afterward (and replacing rather than widening a flow-sensitive local's
    place set).
-   `[[ignores(^A)]]` guarantees that the method never reads pointers targeting
    `^A`, so it may run even after `^A` is invalidated.

For example, the built-in pointer type `^A T*` uses `[[overwrites(^self, ^A)]]`
on assignment and `[[ignores(^A)]]` on destruction.

Separately,
[alias tracking](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)
also calls for a weaker, unnamed overwrite-after-destroy contract for _valid_
owning types (which cannot run on invalidated objects): guaranteeing that every
control path overwrites `lhs` after reading or destroying the old value so
assignment can replace a flow-sensitive place set rather than widening it.

> **Open question:** What surface syntax should opt a method into running with
> invalidated place-set arguments? Candidates include method annotations such as
> `[[ignores(^A)]]` and `[[overwrites(^self, ^A)]]`, an `out` parameter mode,
> or a `MaybeInvalid(T)` wrapper type (which allows only assignment to a valid
> value, using an effect like `init` for validity). `[[overwrites]]` handles
> structs where only one of several pointers was invalidated more directly.

## Future work

-   _Alternative return paths and per-branch effects._ Functions such as
    `TryAcquireLock` (locking only on success) or conditional `init(^A)` need
    different effects on different return paths. How alternative return paths
    are distinguished (for example, by name or designator rather than by type),
    how per-branch effects are written, and how error returns interact with
    effects are all open design questions.
-   _Capture-to-global effects for C++ interoperability._ We may add an effect
    such as `captures(^A, ^Cpp.my_global)` (and possibly an invalidating-capture
    variant) to model C++ functions that store pointers into `^A` in a global,
    so later `invalidate(^Cpp.my_global)` or `invalidate(^Cpp.any)` triggers
    `invalidate(^A.any)`.

## Alternatives considered

-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
