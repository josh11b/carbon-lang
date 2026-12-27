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
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Safety effects are output annotations on a function's return that tell callers
how to update local flow-sensitive state (see
[compile-time mechanisms](mechanisms.md)). Each effect uses its own trailing
keyword after the signature, with no separate introducer and no delimiters
between effects. The compiler checks each function body against its declared
effects and uses them only for validation -- never to drive `impl` selection,
which depends solely on static non-safety types, categories, and
return-alternative structure (see
[erasure](erasure.md#overloading-and-impl-selection)).

Safety effects belong to a function's _extended return_ (provisional
`Core.ExtReturn`), kept separate from `Core.ExtType`. `Core.ExtType` describes
expressions, bindings, parameters, and tuple/struct products (carrying erased
`ref`/`val` place sets and qualifiers, with no effects or control alternatives),
and embeds implicitly into `Core.ExtReturn` as a single-branch, effect-free
return. Pairing a return `Core.ExtType` with a `Core.Effect` inside
`Core.ExtReturn` keeps pure `Core.ExtType` generics effect-free by default, lets
`Core.CallPrimitive` and single-method value- or reference-returning operator,
conversion, indexing, and dereferencing primitive interfaces carry and deduce
effects through their associated return output (`ResultExtReturn`), and provides
a direct path to multi-alternative returns in [Future work](#future-work).
`()`-returning and multi-method primitive interfaces (such as destruction,
assignment, increment/decrement, comparison, and iteration) use plain associated
`Core.Effect` constants instead.

## Syntax and placement

Safety effects follow the parameter list (and optional return specification) as
a space-separated sequence of `<effect-keyword>[(<args>)]` clauses:

```text
[-> <return type>] [<effect-keyword>[(<args>)] ...]
```

For example:

```carbon
fn PushBack(ref self, var x: T) invalidate(^Elts);

fn PopBack(ref self)
    -> T
    invalidate(^Elts)
    mix(^Elts.owned, ^return.owned);
```

Every declaration of a function repeats its effect list, not only the first.
Because `fn` and `call` bind as tightly as possible, effects after a nested
`call(`...`)` facet type or lambda attach to that callable rather than an
enclosing declaration (for example, in
`fn Run[^A, FT: call(p: ^A i32*) invalidate(^A)](p: ^A i32*, f: FT)`,
`invalidate(^A)` belongs to `FT`'s `call` signature rather than `Run`).

Effects follow the return type because they refer to names the declaration
introduces (such as parameters), ownership-transfer effects mentioning
[`^return`](places.md#return) need the return type, and effects introduce no
names that the rest of the declaration could use. Giving each effect its own
trailing keyword avoids extra wrapper punctuation or an introducer keyword and
preserves attribute syntax space (`[[`...`]]`) for C++ attributes. Placing
effects on trailing lines reduces clutter on the type signature, speeds up
scanning for both the return type and the effects, and keeps type-signature
diffs separate from effect diffs.

> **Open questions:** Should effect keywords use imperative or third-person
> spellings (for example, `invalidate` versus `invalidates`, and `move_from`
> versus `make_unformed`)? When effects wrap across lines, should they sit at
> column 0 (like Rust's `where`, maximizing line width) or indent by four spaces
> (matching `clang-format` after `(`)? For terse `=>` functions -- which infer
> their return `Core.ExtType` (category and place set) from the expression per
> [terse `=>` returns](places.md#terse--returns) -- should safety effects
> (`Core.ExtReturn`) go before `=>`, be disallowed, or be inferred from the
> expression?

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
[C++ interoperability and permissive mode](cpp_interop.md#safety-effects-and-capturing)).
It includes `invalidate(`[`^any`](places.md#any)`)`. Because a function can
invalidate only places owned by an owner it can write to, `invalidate(^any)`
applies to owned places reachable through mutable owners -- including mutable
external place sets (substituted from concrete arguments at generic
instantiation) and `Core.Rc`'s mutable `owned` place set even when reached
behind a shallow `const ref` or value parameter under per-constituent `.any`.
In particular, when a function's reachable mutable owners are limited to a
single `ref self`
parameter with no external mutable place sets (for example, a parameterless C++
destructor such as `Cpp.std.string` or `Cpp.std.vector(i32)`, under Carbon's
current treatment of C++ globals as
[future work](cpp_interop.md#future-work)), `invalidate(^any)` reduces to
`invalidate(^self.owned.any)`; insofar as `unknown` adds no non-invalidation
effects on `ref self: partial Self` (see the open question below), such
destructors satisfy `Core.Destroy`'s `.TotalEffect(^self) <=
invalidate(^self.owned.any)` bound while pointer-carrying C++ classes with
external mutable place sets stay on `Core.DestroyPrimitive`.

> **Open question:** Should `unknown` also include `move_from` for every mutable
> place of type
> [`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)?

## Catalog of safety effects

This catalog collects the function safety effects across Carbon's safety model.

| Effect | Meaning | Details |
| :-- | :-- | :-- |
| `init(^A)` | Definitely initializes every place in `^A` (generally a singleton place). | [Initialization safety](initialization.md#initialization-and-move-from-effects) |
| `move_from(^A)` | May leave a place in `^A` unformed (required even on `Core.MaybeUnformed(T)` parameters). | [Initialization safety](initialization.md#initialization-and-move-from-effects) |
| `invalidate(^A)` | Conservatively invalidates unowned pointers, references, non-copying values, and objects carrying an overlapping unowned external place-set argument (restricted to owned places of mutable owners in `^A`). | [Temporal safety](temporal_safety.md#invalidation-rules) |
| `destroy(^A)` _(placeholder)_ | Marks places in `^A` as _definitely_ destroyed (generated automatically for locals leaving scope; requires a writable owner) for definite-UB diagnostics in permissive mode. | [C++ interoperability and permissive mode](cpp_interop.md#the-destroy-effect) |
| `mix(^A)` | Owned places in `^A` (restricted to owned places of mutable owners) may have exchanged owners; multi-argument `mix(^A, ^B)` is shorthand for `mix(^(A, B))`. Diagnosed as an error if `^A` includes a place invalidated by the same call. | [Single ownership](single_ownership.md#conditional-transfer-with-mix) |
| `move(^A, ^B)` | Unconditionally transfers every owned member `^A.X` of mutable `^A` to the matching `^B.X` (additive on `^B`). | [Single ownership](single_ownership.md#unconditional-transfer-with-move) |
| `shared(^A)` | Marks places in `^A` and reachable places as `shared` across threads, making later invalidation or lifetime end an error; invalidates overlapping static non-`shared` place sets and transitions overlapping unnamed local place sets to `shared`. | [Data-race safety](data_race_safety.md#shared-place-sets-and-the-shared-effect) |
| Lock acquire / release _(syntax open)_ | Updates the caller's set of currently held locks when a function locks or unlocks a guard object. | [Data-race safety](data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy) |
| `unknown` | Broadest effect; includes `invalidate(^any)`. | [The `unknown` effect](#the-unknown-effect) |
| `effect(E)` _(placeholder)_ | Applies a compile-time effect parameter `E` (or `E(^x)`) in a `call` constraint or trailing effect list. | [Higher-order functions](higher_order_functions.md) |

### Effect parameters and associated effects

Higher-order functions propagate unknown callback effects using compile-time
effect parameters of type `Core.Effect` (placeholder spelling), including
place-parameterized effect parameters `E(^y)` (applied to `^none` for unnamable
locals) and excluded-effect constraints such as
`Core.Effect - invalidate(^F.any)` so repeated callback invocations cannot
invalidate `^F.any` or active borrows. `()`-returning and multi-method
primitive interfaces (such as destruction, assignment, increment/decrement,
comparison, and iteration) declare defaulted associated `Core.Effect` constants
instead of broad `unknown` effects, while their type-level named constraints
bound or pin `.Effect` so ordinary checked generics stay boilerplate-free. All
of these spellings (`Core.Effect`, `effect(E)`, and `- invalidate(`...`)`) are
provisional; see [higher-order functions](higher_order_functions.md) for
details.

## Other safety annotations

Several safety annotations express input preconditions, declaration modifiers,
or contracts on objects with invalidated pointers rather than return-time
effects. Keeping them separate from the trailing effect list keeps input
preconditions distinct from return effects (which can vary across alternative
return paths), and placing overlap constraints after parameters lets them
reference parameter-named place sets without cluttering the parameter list.

### Input constraints and declaration modifiers

-   Overlap constraints (placeholder `[[`...`]]` syntax, written trailing and
    separate from the effect list): `[[may_overlap(^A, ^B)]]`,
    `[[disjoint(^A, ^B)]]`, and `[[^A <= ^B]]` (specified in
    [alias tracking](alias_tracking.md#overlap-constraints)).
-   Concurrency preconditions: lock-held requirements on functions (placeholder
    `where locked(`...`)` and `where readlocked(`...`)`; concrete syntax open)
    in
    [data-race safety](data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy).
-   Declaration modifiers: `guarded(<path>) var` marks a local, member, or
    global variable as guarded by the named lock object (see
    [guarded variables](data_race_safety.md#corethreadguard-coremutex-and-guarded-variables)).
-   Invalidated-object opt-in contracts: by default every parameter requires
    full validity; provisional annotations `[[uses(x, ^U)]]` (and associated
    validity sets `^Used` / `^TotalUsed` on destruction) narrow entry validity
    to `^U`, while orthogonal `[[overwrites(x)]]` guarantees overwriting `x`
    with valid values on every normal exit path (see
    [operations on objects with invalidated pointers](temporal_safety.md#operations-on-objects-with-invalidated-pointers)
    and
    [overwrite contracts](alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)).

> **Open question:** Should input overlap constraints use their own keyword or a
> function-level `where` clause (for example,
> `fn F(`...`) where ^A <= ^B ->` ...), and where should they sit relative to
> trailing safety effects?

## Future work

-   _Alternative return paths and per-branch effects on `Core.ExtReturn`._
    Functions such as error-returning APIs, associative-container insertions
    that behave differently when a key is already present, `TryAcquireLock`
    (locking only on success), and conditional `init(^A)` need multiple return
    paths with different payload categories and different safety effects per
    branch. Extending `Core.ExtReturn` from a single `(Core.ExtType,
    Core.Effect)` pair to a tagged sum of `(ExtType_i, Effect_i)` alternatives
    (with unconditional effects distributing across branches and `^return` in
    each branch referring to `ExtType_i`, while the typecheck pass and lowering
    see the alternative tags and non-safety payload `<type, category, phase>`
    and the flow-check pass checks erased per-branch place sets and effects) is
    planned as future work
    on `Core.ExtReturn`. How alternative return paths are distinguished (for
    example, by name or designator rather than by type), how per-branch effects
    are written, how multi-branch `Core.ExtReturn` values reify into locals, and
    how error returns interact with effects remain open design questions.
-   _Capture-to-global effects for C++ interoperability._ We may add an effect
    such as `captures(^A, ^Cpp.my_global)` to model C++ functions that store
    addresses in globals (see
    [C++ interoperability future work](cpp_interop.md#future-work)).

## Alternatives considered

-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
