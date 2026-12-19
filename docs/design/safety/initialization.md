# Safety: Initialization safety

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Walkthrough](#walkthrough)
    -   [Local variable initialization and loops](#local-variable-initialization-and-loops)
    -   [Temporarily unformed fields of type `T`](#temporarily-unformed-fields-of-type-t)
    -   [Explicit `Core.MaybeUnformed(T)` fields and `move_from`](#explicit-coremaybeunformedt-fields-and-move_from)
-   [Unformed state and runtime enforcement](#unformed-state-and-runtime-enforcement)
-   [Flow-sensitive tracking and uninitialized declarations](#flow-sensitive-tracking-and-uninitialized-declarations)
    -   [Assignment to unformed and maybe-unformed targets](#assignment-to-unformed-and-maybe-unformed-targets)
-   [`Core.MaybeUnformed(T)` and adapter conversions](#coremaybeunformedt-and-adapter-conversions)
-   [Initialization and move-from effects](#initialization-and-move-from-effects)
-   [Class fields, globals, and cross-thread boundaries](#class-fields-globals-and-cross-thread-boundaries)
-   [Raw-storage initialization, double-initialization, and moves](#raw-storage-initialization-double-initialization-and-moves)
    -   [Double-initialization and raw-storage initialization](#double-initialization-and-raw-storage-initialization)
    -   [Destructive and non-destructive moves](#destructive-and-non-destructive-moves)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon prevents reads of uninitialized or moved-from memory with a hybrid of
compile-time and runtime enforcement, achieving
[initialization safety](terminology.md#initialization-safety) as introduced in
[the safety overview](README.md#initialization-safety). Relying on runtime
techniques such as automatic initialization and an opt-in
[unformed state](/docs/design/README.md#unformed-state) is our main high-level
departure from Rust's memory-safety model: it lets developers declare variables
without an immediate initializer and migrate C++-style initialization patterns
without sacrificing safety.

We combine `Core.Default` (default formed initialization), `Core.UnformedInit`
(opt-in unformed initialization, an `unsafe interface` paired with
`Core.UnformedInvalid`, `Core.UnformedNoop`, `Core.IsUnformed`, and
`Core.UnformedHarden*`), `Core.DefaultOrUnformed`,
[`Core.MaybeUnformed(T)`](library_examples.md#coremaybeunformed) (valid only
when `T: Core.UnformedInit`), and
`Core.AssignUnformedWith` / `Core.AssignToUnformedWith` /
`Core.AssignDefaultOrUnformedWith` with
[flow sensitivity](flow_sensitivity.md) for local variables and temporarily
unformed fields, `init(^A)` and `move_from(^A)`
[safety effects](safety_effects.md) on function signatures, and raw-storage
initialization (`Core.Storage(T)`) for container and inline backing storage over
arbitrary `T`.

## Walkthrough

### Local variable initialization and loops

Within a function body, the compiler tracks whether each local variable is
_definitely initialized_, _definitely unformed_, or _maybe unformed_ (plus a
static-only _uninitialized_ state for `Core.DefaultOrUnformed`-only generics),
updating that state on assignments, control-flow joins, loops, and `init` or
`move_from` calls. Because `i32` implements `Core.UnformedInit` rather than
`Core.Default`, `var i: i32;` starts _definitely unformed_:

```carbon
fn DoesInit(ref i: Core.MaybeUnformed(i32)) init(^i);
fn MovesFrom(ref i: i32) move_from(^i);

fn LocalLifecycle() {
  var i: i32;
  // ❌ Error: `i` is definitely unformed.
  i += 1;

  if (RandomBool()) {
    i = 0;
  }
  // ❌ Error: `i` may still be unformed after the branch join.
  i += 1;

  DoesInit(ref i);
  i += 1;  // ✅ `init(^i)` marked `i` definitely initialized.

  MovesFrom(ref i);
  // ❌ Error: `move_from(^i)` left `i` maybe unformed.
  i += 1;
}

fn LoopMovesFrom() {
  var i: i32 = 1;
  // ❌ Error: on the loop back-edge after `MovesFrom(ref i)`, `i` may be
  // unformed when evaluating `i < 5` and `i += 1`.
  while (i < 5) {
    i += 1;
    MovesFrom(ref i);
  }
}
```

### Temporarily unformed fields of type `T`

A field declared with type `T` (not `Core.MaybeUnformed(T)`) must be formed
whenever code outside the current function can observe the enclosing object.
Inside a function body, local flow-sensitive tracking lets code move out of a
`T` field temporarily -- using `~` (placeholder move operator) -- provided it
restores the field before returning or exposing the object to another call:

```carbon
class PairOfBoxes {
  var a: box(i32);
  var b: box(i32);
}

fn Inspect(ref p: PairOfBoxes);

fn Swap(ref p: PairOfBoxes) move(^p.a, ^p.b) move(^p.b, ^p.a) {
  var q: box(i32) = ~p.a;
  p.a = ~p.b;

  // ❌ Error: calling `Inspect(ref p)` while `p.b` is unformed would expose
  // `p.b` with type `box(i32)` instead of `Core.MaybeUnformed(...)`.
  Inspect(ref p);

  p.b = ~q;
  // ✅ Both fields are formed again before `Swap` returns.
}
```

### Explicit `Core.MaybeUnformed(T)` fields and `move_from`

When a class intentionally keeps some fields unformed across method calls, it
declares them with `Core.MaybeUnformed(T)` and maintains its own invariant.
Reading an element as `i32` then requires `unsafe as i32` to discharge that
dynamic invariant:

```carbon
class ArrayOfSizeAtMost2 {
  // In the range [0, 2].
  private var size: i32;
  // Dynamic (unchecked) invariant:
  // * `data` elements in `[0, size)` are formed.
  // * `data` elements in `[size, 2)` are unformed.
  private var data: array(Core.MaybeUnformed(i32), 2);

  fn Get(self, i: i32) -> Core.Optional(i32) {
    if (i >= 0 and i < self.size) {
      return .Some(self.data[i] unsafe as i32);
    }
    return .None;
  }
}
```

Functions taking `ref Core.MaybeUnformed(T)` must still declare `move_from` when
they move from the parameter, because callers can pass an initialized `T`
through the implicit conversion `T -> Core.MaybeUnformed(T)`. Here `if let`
represents future dynamic-check syntax for types with a distinct unformed state:

```carbon
// Suppose `Handle` has a distinct unformed representation (for example, null sentinel).
class Handle;
fn MakeHandle() -> Handle;
fn Consume(var h: Handle);
fn Use(ref h: Handle);

// `move_from(^h)` is required even though `h` has type `Core.MaybeUnformed`.
fn TakeIfPresent(ref h: Core.MaybeUnformed(Handle)) move_from(^h) {
  // `^x` shares `^h`'s place set, so moving `~x` triggers `move_from(^h)`.
  if let ref x: Handle = h {
    Consume(~x);
  }
}

fn Caller() {
  var h: Handle = MakeHandle();
  // Implicitly converts `ref h` to `ref Core.MaybeUnformed(Handle)`.
  TakeIfPresent(ref h);
  // ❌ Error: `move_from(^h)` marked `h` maybe unformed.
  Use(ref h);
}
```

## Unformed state and runtime enforcement

An unformed object permits only initializing assignment (leaving a tracked
target _definitely initialized_) and optional destruction (destroying an
unformed object must be valid and equivalent to not running the destructor,
leaking no resources). Every other operation on an unformed object is an error.

Because safe code relies on a type's unformed-state invariants for sound
destruction, assignment, and field access, Carbon defines six
`unsafe interface`s in `Core` (implemented with `unsafe impl`, provisionally
ordered `extend final unsafe impl` matching `#7640`, restricted to the defining
library of `Self`'s root or `Core`, and initially limited to `final` classes
without a vtable; see
[`Core.UnformedInit`](library_examples.md#coredefault-coredefaultorunformed-and-coreunformedinit)):

-   `Core.UnformedInit` (`private let StructT: type; fn Op() ->
    Core.MaybeUnformed(Self);`) declares an unformed representation whose
    participating fields are given by `StructT`.
-   `Core.UnformedInvalid` (requiring `Core.IsUnformed`, compiler-bridged per
    implementing type to `Core.UnformedInit`) declares an invalid sentinel
    representation: `StructT` must be non-empty and have non-zero size, constant
    non-`MaybeUnformed` participating fields in `StructT` (and in
    `Core.UnformedHarden.StructT`) must have trivial destructors, compatible
    participating fields must be `private`, and all-`MaybeUnformed`
    participating fields are rejected unless distinguished by another field or
    custom `Core.IsUnformed`. When destroying a _maybe unformed_ or static
    `Core.MaybeUnformed(T)` object, compiler-generated destruction guards both
    custom `destroy` (`DestroyImpl`) and `SubobjectDestroy` (non-participating
    fields and non-polymorphic bases) behind
    `if (not self.(T.impl(Core.IsUnformed.Op))())`; when genuinely
    _definitely unformed_, destruction is skipped unconditionally.
-   `Core.UnformedNoop` (mutually exclusive with `Core.UnformedInvalid` and
    `Core.IsUnformed`, compiler-bridged per implementing type to
    `Core.UnformedInit`) declares a representation whose destruction is a no-op:
    every non-participating field, non-polymorphic base, and `unsafe adapt T;`
    target must have a trivial destructor, and every participating field's
    declared type on `Self` must be `Core.MaybeUnformed(...)`, implement
    `Core.UnformedNoop` or direct no-op `Core.UnformedInit` without
    `Core.IsUnformed` (excluding member-wise composites containing non-trivial
    `Core.IsUnformed` members), or have a trivial destructor (with
    `StructT = {}`, `Self` must have a trivial destructor and no custom
    `destroy`). Destruction runs unconditionally when _maybe unformed_ and may
    run or be skipped when genuinely _definitely unformed_.
-   `Core.IsUnformed` (`require impls Core.UnformedInit; fn Op(self:
    Core.MaybeUnformed(Self)) -> bool;`) tests membership in the unformed
    representation set (recognizing both normal and hardened values; purity and
    returning `true` on every unformed representation and `false` on every
    formed value are safety preconditions of `unsafe impl`). Compiler synthesis
    of `Core.IsUnformed` from `Core.UnformedInvalid` (declared at the first
    declaration of `Core.UnformedInvalid`, inheriting `final` and `forall`)
    applies only when:
    1.  `Core.UnformedInvalid.StructT` is non-empty and has non-zero size,
    2.  every field of `StructT` has a unique object representation (no padding
        bits and bit-exact value equivalence), uses built-in or
        compiler-synthesized `Core.Eq` (no user-defined `Core.Eq` on the field
        or transitively on its members), and neither its `StructT` type nor its
        declared field type on `Self` is `Core.MaybeUnformed(...)` or
        `Core.Storage(...)`, and
    3.  all `Core.UnformedHarden` / `Core.UnformedHardenInit` `impl`s for a type
        declared in an API file (whether public or `private`) appear in that
        same file after `Core.UnformedInvalid`'s forward declaration and before
        `Core.IsUnformed` synthesis completes (rejecting any later,
        `.impl.carbon`, or more-specific overlapping hardening `impl` unless
        custom `Core.IsUnformed` is provided), and every such hardening `impl`
        is a `Core.UnformedHarden` whose `StructT` fields satisfy condition 2
        (evaluating `Core.UnformedInvalid.StructT` fields strictly before
        hardened-only fields with short-circuiting `and`, and the normal check
        strictly before the hardened check with mandatory short-circuiting
        `or`). Otherwise synthesis is disabled and the type must forward-declare
        and implement `Core.IsUnformed` directly with `unsafe impl`.
        `Core.MaybeUnformed(T)` itself does **not** implement `Core.IsUnformed`
        (so `Core.Optional(Core.MaybeUnformed(T))` does not conflate
        `.Some(unformed)` with `.None`); callers invoke
        `value.(T.impl(Core.IsUnformed.Op))()`.
-   `Core.UnformedHardenInit` and `Core.UnformedHarden` (compiler-bridged per
    implementing type to `Core.UnformedHardenInit`, with hardened `StructT` a
    superset of `UnformedInit.StructT`) customize hardening initialization.
    Release builds harden unformed storage against exposing uninitialized memory
    by running `Core.UnformedHardenInit.Op` (when implemented) and applying
    automatic fill outside `StructT` fields.

Safe automatic unformed-state synthesis (requiring no `unsafe impl`) applies to:

-   _Eligible composites_ (tuples, structs, arrays, and `final`, non-vtable,
    custom-destructor-free `Core.Data` classes) when every member implements
    `Core.UnformedInit`: empty structs, empty tuples, and `array(T, 0)`
    synthesize `Core.UnformedNoop` and `Core.AssignUnformedWith`; all-no-op
    members synthesize `Core.UnformedNoop` (when constant-evaluable) or direct
    no-op `Core.UnformedInit`; composites with at least one non-trivial
    `Core.IsUnformed`-checked member synthesize member-wise `Core.UnformedInit`
    without whole-object `Core.IsUnformed`, destroying each member per its own
    rule. Eligible composites with no sibling-field-relative (self-referential)
    place sets also synthesize member-wise `Core.AssignUnformedWith(Self)`
    whenever every member satisfies `Core.AssignToUnformedWith` and either
    `Core.Move` or `Core.Copy` (synthesizing the consuming `var other: Self`
    variant whenever any member is not `Core.Copy`, and value `other: Self` when
    every member is `Core.Copy`, treating `self` as alive across its own member
    assignments).
-   _Safe adapters_ (`adapt T;` or `extend adapt T;`, `final`, no vtable, no
    custom `destroy`), which inherit `T`'s exact unformed and hardened state and
    cannot define a conflicting one. Safe adapters with a custom `destroy` do
    not inherit `T`'s unformed state, and customizing unformed state on an
    adapter requires `unsafe adapt T;` (using direct `unsafe impl` of
    `Core.UnformedInit` / `Core.IsUnformed`, since adapters declare no `var`
    fields).

Proposal
[#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
initially forbade passing an unformed object to a function at all. Carbon now
permits passing a maybe-unformed or unformed object when the parameter type is
`Core.MaybeUnformed(T)`, while still rejecting unformed arguments to `T`
parameters. Code can also pass a pointer `p: Core.MaybeUnformed(T)*` to an
unformed object and let a callee initialize it with `init(^*p)` (see
[var and pointer parameters](places.md#var-and-pointer-parameters)).

## Flow-sensitive tracking and uninitialized declarations

The compiler-sealed prelude interface `Core.DefaultOrUnformed` (`let ResultT:
type; fn Op() -> ResultT;`, with a `final match_first` prioritizing
`T: Core.Default` over `T: Core.UnformedInit` and a compiler-sealed destruction
witness for `ResultT` when `Self: Core.Destroy`) selects initialization for
**local** variables declared inside a function body without an initializer
(`var x: T;`; non-local package globals, `guarded` globals, and `static` class
`var` declarations do not fall back to `Core.UnformedInit`):

-   If `T impls Core.Default` holds statically, Carbon initializes `x` with
    `T.impl(Core.Default.Op)()`, and `x` starts _definitely initialized_.
-   Otherwise, if `T impls Core.UnformedInit` holds statically:
    -   For a concrete `T` (known not to implement `Core.Default`), Carbon
        initializes `x` with `T.impl(Core.UnformedInit.Op)()` (plus hardening
        when enabled), and `x` starts _definitely unformed_.
    -   In a checked generic where `T` is constrained to `Core.UnformedInit`
        without knowing whether concrete `T` also implements `Core.Default`,
        Carbon initializes `x` by way of `Core.DefaultOrUnformed` (whose
        selected arm determines runtime init and destruction per specific), and
        `x` starts **_maybe unformed_** statically so subsequent joins and
        assignments stay sound even if concrete `T` ran `Core.Default.Op()`.
-   Otherwise, if only `T impls Core.DefaultOrUnformed` holds statically (a
    checked-generic parameter constrained to `Core.DefaultOrUnformed`), Carbon
    initializes `x` by way of `Core.DefaultOrUnformed`, and `x` starts in a
    static-only **_uninitialized_** state that rejects both direct formed reads
    and `Core.MaybeUnformed(T)` conversions until assigned.
-   Otherwise, the compiler rejects the declaration.

Tracked places inside a function body -- locals, temporarily unformed `T`
fields, `Core.MaybeUnformed(T)` locals, and tracked `guarded`
`Core.MaybeUnformed(T)` places -- are tracked at every program point in three
primary states (_definitely initialized_, _definitely unformed_, _maybe
unformed_) plus static-only _uninitialized_:

-   _Local `Core.MaybeUnformed(T)` initial states:_ `var y:
    Core.MaybeUnformed(T);` always invokes `T.impl(Core.UnformedInit.Op)()` and
    starts _definitely unformed_. `var y: Core.MaybeUnformed(T) = expr;` starts
    _definitely initialized_ only when `expr` initializes a formed `T` converted
    by the built-in `T -> Core.MaybeUnformed(T)` conversion (never a user
    `Core.ImplicitAs`, which leaves `y` _maybe unformed_) or is a tracked
    _definitely initialized_ `Core.MaybeUnformed(T)`, starts _definitely
    unformed_ when initialized directly from `T.impl(Core.UnformedInit.Op)()`,
    and starts _maybe unformed_ otherwise. Parameters of static type
    `Core.MaybeUnformed(T)` start _maybe unformed_.
-   _Strict-mode formed reads:_ Direct use of a _definitely unformed_,
    _maybe unformed_, or _uninitialized_ place as a formed `T` is a
    compile-time error in strict safety mode (bypassable only with explicit
    `unsafe as T`, or checked dynamically with future `if let` syntax for
    `Core.IsUnformed` types).
-   _Transitions:_
    -   Simple assignment `=` transitions a tracked target place to _definitely
        initialized_ (see
        [assignment to unformed and maybe-unformed targets](#assignment-to-unformed-and-maybe-unformed-targets)).
    -   A call with typed `init(^param)` (with guaranteed post-state type `X`)
        transitions a tracked place `^y` of underlying non-`MaybeUnformed` type
        `T` to _definitely initialized_ only when `^param` substitutes to
        singleton `^y` and the selected `impl`'s `X == T` (never when `X` is
        `Core.MaybeUnformed(T)`).
    -   A direct singleton move `~x` transitions `x` to _definitely unformed_
        (see
        [destructive and non-destructive moves](#destructive-and-non-destructive-moves)).
    -   A call whose `move_from(^A)` effect overlaps `^x` transitions `x` to
        _maybe unformed_.
    -   _Broad demotion of _definitely unformed_ places:_ Any call or write that
        passes or writes through any mutable place set overlapping `^x`
        (including wrappers, closures, checked-generic erased external place
        sets, mutable pointers or references, non-singleton `init` calls, or
        `unsafe as` mutable or partial writes) demotes _definitely unformed_ `x`
        to _maybe unformed_, unless the operation transitions `x` to _definitely
        initialized_ by way of direct assignment or singleton typed `init`
        (`X == T`). Likewise, `Core.ThreadGuard.Unlock()` (`shared(^Guarded)`)
        demotes all tracked `Core.MaybeUnformed(T)` places overlapping
        `^Guarded` to _maybe unformed_ (while requiring non-`Core.MaybeUnformed`
        `T` places in `^Guarded` to be _definitely initialized_).
    -   _Control-flow joins and loop headers:_ Merging distinct states among
        {_definitely initialized_, _definitely unformed_, _maybe unformed_}
        yields _maybe unformed_. Merging _uninitialized_ with _definitely
        initialized_ yields _uninitialized_; merging _uninitialized_ with
        _definitely unformed_ or _maybe unformed_ yields _maybe unformed_
        (requiring `Core.AssignToUnformedWith`, never
        `Core.AssignDefaultOrUnformedWith`).
-   _Safe member-by-member initialization:_ On an eligible member-wise
    synthesized composite of static type `Composite` (not
    `Core.MaybeUnformed(Composite)`, whose member projections remain read-only)
    with statically named or constant-indexed members (structs, tuples,
    `Core.Data` classes, and constant-index arrays -- never dynamic indexing
    `a[i] = ...`), the compiler tracks each member's individual 3-state flow
    state. Initializing any proper subset of members marks the enclosing
    composite _maybe unformed_ for whole-object operations (blocking
    whole-object direct-init and whole-object `Core.MaybeUnformed(Composite)`
    conversion) while continuing to track each individual member; once all
    members are _definitely initialized_, the enclosing composite becomes
    _definitely initialized_. Leaving a temporarily unformed `T` field unformed
    at scope exit is rejected for any enclosing object that is not a
    member-wise synthesized composite (such as a class with a custom `destroy`).

### Assignment to unformed and maybe-unformed targets

Simple assignment `lhs = rhs;` (with `rhs: U`) keeps `Core.AssignWith(U)` fixed
at formed `ref self: Self` (`fn Op(ref self: Self, other: U)
invalidate(^self.owned.any);`) and uses three companion interfaces in `Core`
(assuming extended-type / move-only `var other` generalization under pending
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389); see
[`Core.AssignWith` and unformed assignment](library_examples.md#coreimplicitas-and-coreassignwith)):

-   **Safe `Core.AssignUnformedWith(U)`** (`require impls Core.UnformedInit;
    fn Op(ref self: Core.MaybeUnformed(Self), other: U) init(^self)
    invalidate(^self.owned.any);`, with `constraint Core.AssignUnformed { extend
    require impls Core.AssignUnformedWith(Self); }`): expresses uniform
    assignment valid on both unformed and formed targets. An `impl` whose `Self`
    is or can instantiate to `Core.MaybeUnformed(...)` is rejected at its
    declaration. Non-`final` `match_first` blankets in `Core` supply formed
    `T as Core.AssignWith(U)` from `Core.AssignUnformedWith(U)` and
    `(T: Core.AssignUnformed, U: Core.ImplicitAs(T))`. To keep calling those
    blankets sound on arbitrary formed `ref self: Self` (including untracked
    container elements) under separate compilation:
    1.  Implementations of `Core.AssignUnformedWith(U).Op` must keep unannotated
        `ref self` (no `^A ref self` or constraint tying `^self` to any place
        set in `U`, `Self`, or any `abstract` place set).
    2.  Inside `Op`, `^self` is function-scoped non-escaping while typed
        `Core.MaybeUnformed(Self)`: `^self` cannot widen into `Op`'s `^default`
        or `^any` or any place set surviving `Op` (blocking direct, wrapped, or
        callback escapes of mutable `Core.MaybeUnformed(Self)` pointers or
        references into `other` or globals while still permitting calls to
        non-escaping local helpers `InitHelper(ref self)`). The same soundness
        obligation applies to `unsafe` code inside `Op`.
    3.  Because `Op` declares no `move_from(^self)` -- and any operation making
        caller-reachable `^self` unformed, even temporarily before
        re-initializing, requires `move_from(^self)` -- safe code inside `Op`
        cannot expose an unformed `self` to aliased `other`.
-   **Compiler-sealed `Core.AssignToUnformedWith(U)`** (`require impls
    Core.UnformedInit & Core.AssignWith(U); fn Op(ref self:
    Core.MaybeUnformed(Self), other: U) init(^self)
    invalidate(^self.owned.any);`) with four `final match_first` arms in `Core`
    (where `U impls Core.ImplicitAs(.Self)` denotes an initializing conversion
    supporting move-only `T` with `U == T` under `#5389`):
    1.  `T: Core.AssignUnformedWith(U)` -> calls `AssignUnformedWith(U).Op`.
    2.  `T: Core.AssignUnformed, U: Core.ImplicitAs(T)` -> converts `other as T`
        and calls `AssignUnformedWith(T).Op`.
    3.  `T: Core.IsUnformed & Core.Move & Core.Destroy & Core.AssignWith(U)`
        where `U impls Core.ImplicitAs(.Self)` -> if
        `not self.(T.impl(Core.IsUnformed.Op))()`, calls formed
        `Core.AssignWith(U).Op` (preserving buffer reuse); otherwise
        materializes `new_val: T = other as T;`, re-checks
        `if (not self.(T.impl(Core.IsUnformed.Op))()) { unsafe
        Core.SelfDestruct(ref (self unsafe as T)); }` (preventing TOCTOU
        double-initialization if `other as T` mutated `self`), and initializes
        `self` from `~new_val` (eliding the temporary and re-check only when
        `other` is already a `T` initializing expression or pure bitwise copy,
        never when user-defined `Core.Copy.Op` or `Core.ImplicitAs` runs).
    4.  `T: Core.UnformedNoop & Core.Move & Core.Destroy & Core.AssignWith(U)`
        where `U impls Core.ImplicitAs(.Self)` -> materializes
        `new_val: T = other as T;` strictly before destroying `self` (a no-op
        when unformed) and move-initializing `self` from `~new_val`. Non-movable
        (`!Core.Move`) types needing _maybe unformed_ assignment implement
        `Core.AssignUnformedWith(U)` directly (arm 1). Built-in pointers `^A T*`
        get dedicated `[[overwrites(^self, ^A)]]` arms with `other: ^B T*`
        (`^B <= ^A`) across `Core.AssignWith`, `Core.AssignUnformedWith`, and
        `Core.AssignToUnformedWith` so reassigning an invalidated _maybe
        unformed_ pointer succeeds.
-   **Compiler-sealed `Core.AssignDefaultOrUnformedWith(U)`** (`require impls
    Core.DefaultOrUnformed & Core.AssignWith(U); fn Op(ref self:
    Self.(Core.DefaultOrUnformed.ResultT), other: U) init(^self)
    invalidate(^self.owned.any);`) with two `final match_first` arms
    (`T: Core.Default & Core.AssignWith(U)` and
    `T: Core.AssignToUnformedWith(U)`), used strictly for places in the
    static-only _uninitialized_ state (never moved-from places).

Unformed-preserving `=` assignment (leaving `lhs` unformed) is not supported;
every valid `lhs = rhs;` leaves a tracked `lhs` _definitely initialized_.
Simple assignment resolves witnesses in two passes without reading flow state in
Pass 1:

1.  **Typecheck pass (Pass 1):** For any `lhs: T` (tracked or untracked),
    resolves `T as Core.AssignWith(U)` (fixing types and `rhs` conversions) and
    speculatively records `T as Core.AssignToUnformedWith(U)` (if
    `T: Core.UnformedInit`) and `T as Core.AssignDefaultOrUnformedWith(U)` (if
    `T: Core.DefaultOrUnformed`) without failing Pass 1 if absent. For static
    `Core.MaybeUnformed(T)`, resolves `T as Core.AssignToUnformedWith(U)`
    directly (never `Core.MaybeUnformed(T)`).
2.  **Flow-check pass (Pass 2):** Evaluates `lhs`'s place and evaluates `rhs`
    strictly before dispatching `=`, then selects using `lhs`'s **post-`rhs`**
    flow state:
    -   _Rule 1 (`lhs: T` is _definitely initialized_):_ calls
        `Core.AssignWith(U)` (emits `invalidate(^lhs.owned.any)`).
    -   _Rule 2 (`lhs` is genuinely _definitely unformed_ and `rhs` directly
        initializes `T` with no user conversion or user-defined `Core.Copy.Op`
        that can mutate `^lhs`):_ directly initializes `lhs` in place with no
        destructor, no `Core.IsUnformed` check, no `Core.AssignWith`, and **no
        `invalidate(^lhs.owned.any)`** (allowing `SwapBoxes` and
        `Swap(PairOfBoxes)` without spurious invalidation). Direct return-slot
        initialization into `&lhs` (eliding a temporary) is permitted only when
        `rhs` cannot read or write any place overlapping `^lhs` (not even
        `const`); otherwise `rhs` is materialized into a fresh disjoint
        temporary and move-initialized into `lhs` (if `rhs` reads `const ^lhs`
        and `T` is `!Core.Move`, Rule 2 does not apply and falls back to Rule 3
        arm 1 or rejects). If a user conversion or user-defined `Core.Copy.Op`
        can mutate `^lhs`, `lhs` demotes to _maybe unformed_ and uses Rule 3.
    -   _Rule 3 (`_maybe unformed_`, static `Core.MaybeUnformed(T)` not
        genuinely _definitely unformed_, `_uninitialized_`, or non-initializing
        `U`):_ verifies the Pass-1-recorded `Core.AssignToUnformedWith(U)` (or
        `Core.AssignDefaultOrUnformedWith(U)` for `_uninitialized_`) witness
        exists, emits `invalidate(^lhs.owned.any)`, and transitions a tracked
        `lhs` to _definitely initialized_.

> **Open questions:**
>
> 1.  Should Carbon allow omitting the initializer in `var x: T;` for a type
>     implementing neither `Core.Default` nor `Core.UnformedInit` when control
>     flow definitely initializes `x` from a never-initialized state without
>     joining initialized and uninitialized paths?
> 2.  Pending
>     [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)
>     currently allows formed uses of a _maybe unformed_ `T: Core.IsUnformed`
>     with an implicit local fail-stop `Core.IsUnformed` check (Step 2) rather
>     than rejecting them at compile time as specified above. Whether strict
>     safety mode should adopt Step 2's implicit runtime check or keep
>     compile-time rejection (reserving implicit checks for permissive mode) is
>     an open question for `#7640`.

## `Core.MaybeUnformed(T)` and adapter conversions

`Core.MaybeUnformed(T)` (`fn Core.MaybeUnformed(generic T: Core.UnformedInit) ->
type`) is a compiler-recognized, idempotent, deducible built-in type constructor
valid **only when `T` implements `Core.UnformedInit`** (arbitrary-`T`
uninitialized backing storage such as `Core.Buf`, `Core.Optional` default
storage, and `OnceCell.value` uses `Core.Storage(T)` instead). It shares `T`'s
object representation with `unsafe adapt` semantics and a bit-preserving value
representation, delegates `Core.UnformedInit` (and `Core.UnformedHardenInit`
when `T` does) to `T`, implements `Core.Destroy` when `T: Core.Destroy`
(preserving `T`'s `invalidate` effects and `[[ignores]]` contracts using `T`'s
unformed-safe destruction rule), and does **not** implement `Core.IsUnformed`.
It exposes only participating `StructT` fields as read-only fields (preserving
access control and `shared` qualifiers, with no `Core.Atomic` or other
interior-mutable sentinel fields that could be mutated through `shared ref`;
member-wise composites expose read-only `Core.MaybeUnformed` member fields) and
methods opting into `Core.MaybeUnformed(Self)` on `self`. Any user `impl` whose
`Self` is or can instantiate to `Core.MaybeUnformed(...)` is rejected for
`Core.Default` (orphan-safe, since `Core.Default` has no extra type parameter
and admits no open blanket; `#7640` also rejects it for
`Core.AssignUnformedWith`, pending reconciliation of its open-blanket
interaction). `Core.AssignWith`, `Core.ImplicitAs`, and `Core.As` remain open on
`Core.MaybeUnformed(...)` so open-world blankets such as
`impl forall [T: MyInterface] T as Core.AssignWith(LocalTag)` and
`impl forall [Dest: MyInterface] MySource as Core.As(Dest)` remain valid under
separate compilation: soundness is preserved because `=` on
`Core.MaybeUnformed(T)` routes through compiler-sealed
`T as Core.AssignToUnformedWith(U)` (never `Core.AssignWith`) and
`var y: Core.MaybeUnformed(T) = expr;` marks `y` _definitely initialized_ only
for the built-in `T -> Core.MaybeUnformed(T)` conversion (never a user
`Core.ImplicitAs`). (Note that routing concrete `Core.MaybeUnformed(T)` `=` away
from `Core.AssignWith` creates a generic-vs-concrete `=` divergence trade-off
tracked with pending `#7640`.)

Directional, mutability-aware conversions govern `T` and `Core.MaybeUnformed(T)`
(assuming category-preserving extended-type conversions per pending
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389)):

-   **`T -> Core.MaybeUnformed(T)`:** Safe (implicit and category-preserving)
    for initializing expressions, `const` references and `const` pointers,
    **tracked, non-escaping mutable reference call arguments** (locals and
    temporarily unformed fields whose type has an unformed state -- in
    particular containing no transitive `Core.CppCompat.Const` subobjects -- and
    never untracked mutable references such as `*p` or container elements such
    as `items.Ref(0)`), and copyable or bit-preserving value expressions. Safe
    mutable `ref T -> ref Core.MaybeUnformed(T)` is restricted strictly to
    direct function-call arguments (forbidding local `let ref` bindings) and is
    rejected whenever the callee's return type or any other parameter's type,
    type arguments, erased external place sets, or `call` constraints can carry
    a place set overlapping the converted argument (preventing escapes through
    returns, opaque wrappers, value-passed `Core.Rc`/pointers/slices, or
    callbacks under separate compilation). Performing any operation on an object
    whose flow-sensitive state is maybe unformed requires converting it to
    `Core.MaybeUnformed(T)`. Forming a mutable `Core.MaybeUnformed(T)*` from
    `T*` (or from a `T` local) or converting an untracked or escaping mutable
    `ref T` to `ref Core.MaybeUnformed(T)` requires `unsafe as`.
-   **`Core.MaybeUnformed(T) -> T`:** A built-in language conversion (not
    `Core.ImplicitAs(T)` or `Core.As(T)`, so checked generics cannot bypass flow
    checking) available implicitly or with explicit `as T` when flow-sensitive
    state proves a tracked place is definitely initialized; static type, generic
    deduction, and `impl` lookup remain on `Core.MaybeUnformed(T)` per
    [two-type `impl` lookup](flow_sensitivity.md#impl-lookup-rules) (where
    explicit `as T` selects restrictive `impl`s). Otherwise -- including for all
    pointer conversions (`Core.MaybeUnformed(T)* -> T*`), untracked places, and
    unformed or maybe-unformed places -- converting to `T` requires an explicit
    `unsafe as T`. Applying `unsafe as T` to an object that is actually unformed
    is a bug: debug builds detect and fail-stop where tracked, and release
    builds rely on hardening initialization rather than exposing indeterminate
    memory.
-   **Unformed writes, place-set subsets, and statically typed storage:**
    `^A.(as T)` stays safe strictly as a place-set subset (such as
    `alias ^Elts = ^alloc.Elts.(as T);` in containers) without authorizing a
    safe `T*` or `ref T` conversion (see
    [type compatibility](places.md#type-compatibility-and-aas-t)). Storage
    already statically typed `Core.MaybeUnformed(T)` (such as
    `array(Core.MaybeUnformed(T), N)`) requires `T: Core.UnformedInit` (which
    already excludes `Core.CppCompat.Const(T)` and composites/adapters
    containing transitive `Core.CppCompat.Const` subobjects, preventing in-place
    destruction and reconstruction without invalidation in violation of C++
    `[basic.life]/8`). Constructing an unformed value uses
    `T.impl(Core.UnformedInit.Op)()` (or an uninitialized
    `var y: Core.MaybeUnformed(T);`); resetting an existing
    `Core.MaybeUnformed(T)` place to unformed uses provisional
    `Core.MakeUnformed[T: Core.UnformedInit & Core.Destroy](ref m:
    Core.MaybeUnformed(T)) move_from(^m) invalidate(^m.owned.any)` (destroying
    any formed `T` per `T`'s unformed-safe destruction rule and writing
    `T.impl(Core.UnformedInit.Op)()` plus hardening when enabled), since
    `Core.AssignToUnformedWith` omits unformed-preserving `=` assignment. Every
    operation that can transition a `Core.MaybeUnformed(T)` place `^P` to
    unformed (including `~` moves, `Core.MakeUnformed`, and `move_from` calls)
    also runs `T`'s destruction/overwrite invalidation
    (`invalidate(^P.owned.any)` when overwriting a possibly-formed `T`), demotes
    overlapping tracked places in `^P` to _maybe unformed_ (or _definitely
    unformed_ for a direct singleton `~`), and invalidates all overlapping
    unowned pointers, references, non-copying values, and objects carrying
    overlapping unowned external place-set arguments -- leaving valid only
    built-in `Core.MaybeUnformed(T)*` pointers and `Core.MaybeUnformed(T)`
    references (arbitrary user-defined wrappers parameterized by an external
    place set are invalidated even if their parameter is declared
    `of Core.MaybeUnformed(T)`, because
    [type compatibility](places.md#type-compatibility-and-aas-t) permits them to
    hold private `^A T*` fields). Whenever `^P` is caller-reachable (including
    non-`owned` private `Core.MaybeUnformed` fields of a parameter such as
    `self`), the function must expose `move_from` covering `^P` in its signature
    -- even if the function re-initializes `^P` before returning -- widened to a
    caller-visible enclosing place set such as `move_from(^self)` for a
    non-`owned` private field, except when `^P` is backed by an `owned` place
    set (`disjoint owned` or `may_overlap owned`) and the function emits
    `invalidate` on that owning place set to discharge invalidation of
    overlapping handles without marking the enclosing owner unformed (such as
    `RingBuffer`'s `^alloc.Elts` or `Core.Optional`'s `^Elt`; see
    [relocation, destruction, and ownership transfers](temporal_safety.md#relocation-destruction-and-ownership-transfers)).

`impl` lookup follows Carbon's
[two-type lookup rules](flow_sensitivity.md#impl-lookup-rules): a query on `T`
matches `impl`s for `T` or `Core.MaybeUnformed(T)` only when the interface has
no covariant `Self` output (explicitly excluding any interface declaring
`init(^param)` on `Core.MaybeUnformed(Self)`, so an idempotent
`impl Core.MaybeUnformed(T)` cannot discharge `init` as a no-op for a
restrictive `T` query), whereas a query on `Core.MaybeUnformed(T)` matches only
`impl`s for `Core.MaybeUnformed(T)`. An interface found through `T` can still
declare individual methods whose `self` or explicit parameter takes
`Core.MaybeUnformed(Self)`, such as
`fn Start(ref self: Core.MaybeUnformed(Self)) init(^self)`.

> **Open questions:**
>
> 1.  Should unformed state live in the type (`ref self:
>     Core.MaybeUnformed(Self)`) or in the parameter form (`unformed ref self:
>     Self`), and how should `impl` lookup prioritize `T` versus
>     `Core.MaybeUnformed(T)` when both have implementations?
> 2.  Pending
>     [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)
>     currently makes `Core.MaybeUnformed(T) -> T` an explicit built-in `as T`
>     even when flow analysis proves a tracked place is definitely initialized;
>     confirm when integrating `#7640` with memory safety whether to make that
>     flow-checked conversion implicit as specified above (matching
>     [flow_sensitivity.md](flow_sensitivity.md#conversion-between-two-types))
>     or keep it explicit `as T`.

## Initialization and move-from effects

The `init(^A)` and `move_from(^A)` [safety effects](safety_effects.md) let
developers factor initialization and moves into helper functions while keeping
function signatures explicit about which places become formed or unformed:

-   `init(^A)` declares a typed initialization guarantee on a parameter
    syntactically typed `Core.MaybeUnformed(X)` (such as
    `ref p: Core.MaybeUnformed(X)` or `p: Core.MaybeUnformed(X)*`), recording
    the guaranteed post-state type `X` and verifying in the callee body that the
    entry place is initialized to a formed `X`. At a call site, `init(^param)`
    transitions a tracked place `^y` of underlying non-`MaybeUnformed` type `T`
    to _definitely initialized_ only when `^param` substitutes to singleton `^y`
    and the selected `impl`'s substituted `X == T` (never when `X` itself is
    `Core.MaybeUnformed(T)`, closing idempotence bypasses). When `^param` is
    non-singleton or `X == Core.MaybeUnformed(T)`, `y` is not marked _definitely
    initialized_ (and a _definitely unformed_ `y` demotes to _maybe unformed_).
    As a
    [guarantee effect](safety_effects.md#interface-and-implementation-matching),
    implementations must match any `init` on an interface method and may add
    `init` when the interface omits it. Future per-branch effects could also
    gate `init` on a specific return path such as a success return (see
    [alternative return paths](safety_effects.md#future-work)).
-   `move_from(^A)` indicates that the function may leave a place in `^A`
    unformed (by destructive or non-destructive move, or by writing an unformed
    `Core.MaybeUnformed` value), leaving tracked places in `^A` maybe unformed
    and invalidating overlapping unowned pointers, references, non-copying
    values, and external-place-set wrappers (leaving valid only built-in
    `Core.MaybeUnformed(T)*` pointers and `Core.MaybeUnformed(T)` references).
    As a
    [hazard effect](safety_effects.md#interface-and-implementation-matching),
    an interface method with `move_from` permits implementations to declare it,
    and an implementation cannot add `move_from` unless the interface declares
    it.

Because `T` converts implicitly to `Core.MaybeUnformed(T)`, `move_from` is
required even on `Core.MaybeUnformed(T)` parameters so callers passing an
initialized `ref T` learn that the argument may now be unformed (as in
`TakeIfPresent` above). For open questions on `move_from` naming and whether
`unknown` includes `move_from` for mutable `Core.MaybeUnformed(T)` places, see
[safety effects](safety_effects.md).

## Class fields, globals, and cross-thread boundaries

Only the function that makes a `T` field unformed knows that it is unformed; all
other code relies on the field's declared type. A function may therefore make a
`T` field unformed temporarily inside its body, provided it restores the field
before returning or exposing the enclosing object to a call that could observe
it as `T`. Any field that can be observed unformed outside that local window
must use `Core.MaybeUnformed(T)` or raw storage (as in
[`Core.Buf`](single_ownership.md#corebuf)).

Which threads can observe a place also limits when it may be unformed; see
[unformed state and threads](data_race_safety.md#unformed-state-and-threads).
Likewise, dynamic initialization of Carbon globals must finish before the first
thread starts, with no restrictions on global-initializer effects (see
[globals](data_race_safety.md#globals)).

> **Open question:** While a `T` field of a non-`shared` object `p` is
> temporarily unformed inside a function, unrelated atomic operations on a
> separate `shared` atomic are allowed because non-`shared` objects cannot
> become reachable through `shared` globals without `unsafe`. Should the
> compiler reject other calls `G(...)` only when `G` has a parameter that can
> transitively reference `p`, or reject arbitrary calls conservatively?

## Raw-storage initialization, double-initialization, and moves

### Double-initialization and raw-storage initialization

Initializing memory a second time without first destroying the existing object
is _erroneous behavior_ (a bug diagnosed at runtime or hardened, not undefined
behavior).

Containers such as [`Core.Buf`](single_ownership.md#corebuf) and inline storage
abstractions need to initialize raw storage directly without creating and moving
from a temporary `var`. We model raw-storage initialization as a dedicated
statement and pattern operator -- placeholder syntax
`init(ref storage) = <initializing expression>;` over placeholder
[`Core.Storage(T)`](library_examples.md#corestorage) -- which initializes
`storage` directly from an initializing expression (including function or lambda
calls), produces a `ref T` binding with implicit `ref` nested pattern bindings
(like a `var` pattern), and aligns with assignment being a statement:

```carbon
fn Emplace(ref storage: Core.Storage(box(i32))) {
  // Initializes `storage` directly without moving through a temporary `var`.
  init(ref storage) = box(i32).Make(42);
}
```

Destroying raw storage uses the `Core.Destroy` interface (placeholder spelling),
and converting `ref Core.Storage(T)` to `ref T` requires `unsafe as`.

> **Open questions:**
>
> 1.  What keyword should replace `init` in `init(ref storage) = ...` so Carbon
>     does not overload "initializing expression" or collide with the `init(^A)`
>     safety effect?
> 2.  Should this pattern operator also be supported in function parameters
>     (referencing an earlier storage parameter) or in return position?

### Destructive and non-destructive moves

Carbon needs both destructive and non-destructive moves. Well-known C++ types
such as `std::unique_ptr` can take Carbon's destructive move, while the long
tail of C++ types keeps C++'s non-destructive move until migrated.

For a direct singleton move `~x`:

-   `~x` acts as a **destructive move** (requiring `T: Core.Move` without
    requiring `T: Core.UnformedInit`, leaving dead storage and skipping
    destruction unconditionally at scope exit) whenever every subsequent path
    either leaves `x` genuinely _definitely unformed_ until scope exit or
    directly re-initializes `x` by way of Rule 2 direct in-place initialization
    (with no live `Core.MaybeUnformed(T)*` pointer or reference observing `x`).
-   Whenever `x` can be observed as `Core.MaybeUnformed(T)` or enter
    _maybe unformed_ (across a control-flow join, `Core.MaybeUnformed(T)`
    conversion/call/live pointer, broad demotion, `Core.MakeUnformed`,
    `move_from`, or partial member re-initialization followed by whole-object
    assignment or unformed-safe destruction), `T: Core.UnformedInit` is required
    and `~x` must write `T.impl(Core.UnformedInit.Op)()` (plus hardening when
    enabled) into `x` before any such observation or transition.

A non-destructive move across a call is tracked by flow sensitivity and the
`move_from` effect.

> **Open question:** What are the exact move operations, how does a
> non-destructively moved-from object enter the unformed state, and how do C++
> rvalue-reference (`&&`) parameters and returns map to Carbon (see
> [translating C++ types and signatures](cpp_interop.md#translating-c-types-and-signatures))?

## Alternatives considered

-   [Require compile-time-proven initialization](/proposals/p000257-initialization-of-memory-and-variables.md#require-compile-time-proven-initialization)
-   [C and C++ uninitialized](/proposals/p000257-initialization-of-memory-and-variables.md#c-and-c-uninitialized)
-   [Allow passing unformed objects to parameters or returning them](/proposals/p000257-initialization-of-memory-and-variables.md#allow-passing-unformed-objects-to-parameters-or-returning-them)
-   [Allow assigning an unformed object to another unformed object](/proposals/p000257-initialization-of-memory-and-variables.md#allow-assigning-an-unformed-object-to-another-unformed-object)
-   [Fully destructive move (Rust)](/proposals/p000257-initialization-of-memory-and-variables.md#fully-destructive-move-rust)
-   [Completely non-destructive move (C++)](/proposals/p000257-initialization-of-memory-and-variables.md#completely-non-destructive-move-c)

TODO: Add links to additional alternatives considered.

## References

-   Proposal
    [#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
