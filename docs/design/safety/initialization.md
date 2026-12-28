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
    -   [Initialization hardening sites](#initialization-hardening-sites)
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
`unsafe interface`s in `Core`. Implementations use `unsafe impl` (with
modifiers ordered `extend final unsafe impl`) and initially apply only to
`final` classes without a vtable. Each implementation's first declaration must
be anchored by the root of `Self` in its declaring file, never only by a type
argument (or, for a built-in root type, declared in a single `Core` file).
Out-of-line `fn Op` bodies for custom `Core.UnformedInit`, `Core.IsUnformed`,
or `Core.UnformedHardenInit` may still appear in `.impl.carbon` unless relying
on synthesized `Core.IsUnformed`. Aside from _delegating types_ --
`Core.MaybeUnformed(T)` and `final`, non-vtable, custom-destructor-free safe
adapters inheriting its state, which delegate unformed representation and
destruction to `T` -- unformed states fall into invalid, no-op, or member-wise
composite categories:

-   **`Core.UnformedInit`** (`private let StructT: type; fn Op() ->
    Core.MaybeUnformed(Self);`): Declares an unformed representation whose
    participating fields are given by `StructT` (which may not contain
    `Core.Atomic`, `Core.AtomicInt`, `Core.Mutex`, or imported C++ atomic
    types).

-   **`Core.UnformedInvalid`** (requires `Core.IsUnformed`; compiler-bridged to
    `Core.UnformedInit` per implementing type, joining any enclosing or
    later-redeclaring `[final] match_first` block at the triggering arm's
    position): Declares an invalid sentinel representation.
    -   _Requirements:_ `StructT` must be non-empty with non-zero size and
        contain no atomic or mutex fields; constant non-delegating
        participating fields in `StructT` (and in `Core.UnformedHarden.StructT`)
        must have trivial destructors; and compatible participating fields must
        be `private`.
    -   _Destruction:_ For a _maybe unformed_ or static `Core.MaybeUnformed(T)`
        object, generated destruction guards both the custom `destroy` body and
        subobject destruction (non-participating fields and non-polymorphic
        bases) behind `if (not self.(T.impl(Core.IsUnformed.Op))())`. For a
        genuinely _definitely unformed_ object, destruction is skipped
        unconditionally.

-   **`Core.UnformedNoop`** (compiler-bridged to `Core.UnformedInit` per
    implementing type, joining any enclosing or later-redeclaring
    `[final] match_first` block at the triggering arm's position; types may not
    mix overlapping `Core.UnformedNoop` type structures with
    `Core.UnformedInvalid` or `Core.IsUnformed`, even within the same
    `[final] match_first` block): Declares an unformed representation whose
    destruction is a no-op (excluding delegating types from the no-op category
    itself).
    -   _Requirements:_ Every non-participating field, non-polymorphic base, and
        `unsafe adapt T;` target must have a trivial destructor (a delegating
        type with a non-trivial destructor never qualifies as a
        non-participating field or `unsafe adapt T;` target). Every
        participating field's declared type on `Self` must be a delegating
        type, implement `Core.UnformedNoop` or direct no-op
        `Core.UnformedInit` without `Core.IsUnformed` (excluding member-wise
        composites containing non-trivial `Core.IsUnformed` members), or have a
        trivial destructor (excluding `Core.Atomic`, `Core.AtomicInt`,
        `Core.Mutex`, and imported C++ atomic types). With `StructT = {}`,
        `Self` must have a trivial destructor and no custom `destroy`.
    -   _Destruction:_ Runs unconditionally when _maybe unformed_, and may run
        or be skipped when genuinely _definitely unformed_.

-   **`Core.IsUnformed`**
    (`require impls Core.UnformedInit; default let ^Used validity = ^self.any;
    fn Op(self: Core.MaybeUnformed(Self)) -> bool [[uses(self, ^Used)]];`):
    Tests whether an object holds any unformed representation (normal or
    hardened). Purity, honoring `^Used`, and returning `true` on every unformed
    representation and `false` on every formed value are safety preconditions
    of `unsafe impl`. Built-in `^A T*` binds `^Used = ^A` (comparing a freed
    `poison` pointer against null and branching is undefined behavior), and
    synthesized `Core.IsUnformed` for `Core.UnformedInvalid` unions
    `Core.IsUnformed.Used` across all participating fields of both
    `Core.UnformedInvalid.StructT` and `Core.UnformedHarden.StructT` (while
    `Core.Box(T)` uses a custom `Core.IsUnformed` binding `^Used = ^none`
    because its `StructT` inspects only owning `^Elt T*`, keeping
    `IsUnformed.Used` disjoint from `T`'s external place sets and
    `^Deallocator`). `Core.IsUnformed`-guarded destruction (including
    recursively across member-wise composites' members) folds every invoked
    `Core.IsUnformed.Used` into destruction validity.
    `Core.MaybeUnformed(T)` itself does **not** implement `Core.IsUnformed`
    (preventing `Core.Optional(Core.MaybeUnformed(T))` from conflating
    `.Some(unformed)` with `.None`); callers invoke
    `value.(T.impl(Core.IsUnformed.Op))()`.

    Synthesis of `Core.IsUnformed` is **all-or-nothing per root type** (the
    class or built-in type constructor at the root of `Self`):
    -   If any prior visible custom `Core.IsUnformed` `impl` exists for that
        root type, synthesis is suppressed for the entire root type (every
        `Core.UnformedInvalid` `impl` on it must satisfy
        `require impls Core.IsUnformed` through custom `impl`s whose
        `unsafe impl` contract includes matching `Core.UnformedInit`'s priority
        across overlapping `impl`s).
    -   Otherwise, at the first declaration of each `Core.UnformedInvalid`
        `impl`, the compiler declares a synthesized `Core.IsUnformed` `impl`
        with the same `final` modifier and `forall` clause, joining any
        enclosing or later-redeclaring `[final] match_first` block at the
        triggering arm's position (paralleling synthesized `Core.UnformedInit`).
        Declaring any custom `Core.IsUnformed` `impl` for that root type later
        in the file, or having any direct `Core.UnformedInit` `impl` that
        overlaps a `Core.UnformedInvalid` `impl` with synthesized
        `Core.IsUnformed`, is a compile-time error.

    Synthesis eligibility is verified when the `Core.UnformedInvalid` and any
    hardening `impl`s complete (diagnosing a compile-time error if ineligible,
    requiring a custom `Core.IsUnformed` forward-declared before the root
    type's first `Core.UnformedInvalid`), and succeeds only when all three
    conditions hold:
    1.  `Core.UnformedInvalid.StructT` is non-empty with non-zero size.
    2.  Every field of `StructT` is statically known to have a unique object
        representation (no padding bits and bit-exact value equivalence), uses
        built-in or compiler-synthesized `Core.Eq` (no user-defined `Core.Eq` on
        the field or transitively on its members), and has neither a `StructT`
        type nor a declared field type on `Self` of `Core.MaybeUnformed(`...`)`
        or `Core.Storage(`...`)`.
    3.  The `Core.UnformedInvalid` definition and all `Core.UnformedHarden` /
        `Core.UnformedHardenInit` definitions appear in the root type's
        declaring file (never deferred to `.impl.carbon`). Forward-declaring
        `Core.UnformedHarden` earlier in the same file is permitted, and all
        definitions must complete after `Core.UnformedInvalid`'s first
        declaration and before `Core.IsUnformed` synthesis completes (the
        earlier of the first point where `Core.IsUnformed.Op`'s definition is
        required and the end of the declaring file). At most one overlapping
        `Core.UnformedHarden` `impl` is allowed (matching
        `Core.UnformedInvalid`'s normalized header before `as`, including
        enclosing generic class parameters and equivalent `forall` constraints,
        with no overlapping direct `Core.UnformedHardenInit`), and its `StructT`
        fields must satisfy condition 2. The synthesized check evaluates
        `Core.UnformedInvalid.StructT` fields strictly before hardened-only
        fields with short-circuiting `and`, and the normal check strictly before
        the hardened check with mandatory short-circuiting `or`.

-   **`Core.UnformedHardenInit` and `Core.UnformedHarden`:** Customize
    hardening initialization. Each `Core.UnformedHarden` `impl` bridges to a
    synthesized `Core.UnformedHardenInit` `impl` using the same timing, `final`,
    `forall`, and `[final] match_first` arm-position rules as synthesized
    `Core.UnformedInit`. Once both `impl`s are complete, hardened `StructT`
    must be a superset of `UnformedInit.StructT` for every overlapping same-file
    `Core.UnformedInit` selectable on a shared instantiation. Hardening
    guarantees every byte of the resulting unformed object storage is
    deterministically initialized -- including padding and any bytes inside
    `StructT` fields that `Value` or `Op` leaves indeterminate -- without
    overwriting any byte initialized by `Value` or `Op`. For Carbon-defined
    runtime `Op` (including synthesized C++ `UnformedInit.Op`), hardened
    initialization invokes a hardened entry point or lowering that pre-fills
    construction storage and preserves pre-filled bytes across indeterminate
    stores, copies, and value or register returns. `Core.UnformedInit` and
    `Core.DefaultOrUnformed` witnesses carry that hardened entry point so
    checked generics dispatch concrete `Core.UnformedHardenInit` per
    instantiation. Bytes written inside a separately compiled opaque C++
    constructor require an equivalent guarantee from that C++ translation unit.

Safe automatic unformed-state synthesis (requiring no `unsafe impl`) applies to:

-   **Eligible composites (`Core.UnformedInit` and `Core.UnformedHardenInit`):**
    Tuples, structs, arrays, and `final`, non-vtable, custom-destructor-free
    `Core.Data` classes synthesize unformed state whenever every member
    implements `Core.UnformedInit` (and member-wise `Core.UnformedHardenInit`
    plus remaining/padding byte fills whenever any member implements
    `Core.UnformedHardenInit`):
    -   Empty structs, empty tuples, and `array(T, 0)` synthesize
        `Core.UnformedNoop` and `Core.AssignUnformedWith`.
    -   All-no-op members (implementing `Core.UnformedNoop`, delegating types,
        trivially destructible types, or direct no-op `Core.UnformedInit`
        without `Core.IsUnformed`) synthesize `Core.UnformedNoop` when every
        member's unformed value is a compile-time constant (including
        delegating types whose underlying `UnformedInit.Op` is constant), and
        direct no-op `Core.UnformedInit` otherwise.
    -   Composites with at least one non-trivial `Core.IsUnformed`-checked
        member synthesize member-wise `Core.UnformedInit` without whole-object
        `Core.IsUnformed`, destroying each member per its own rule.
-   **Eligible composites (`Core.AssignUnformedWithPrimitive`):** Eligible
    composites with no sibling-field-relative (self-referential) place sets also
    synthesize member-wise `Core.AssignUnformedWithPrimitive` whenever every
    member satisfies `Core.AssignToUnformedWithPrimitive` and either `Core.Move`
    or `Core.Copy` (using consuming `exttype(var Self)` if any member is not
    `Core.Copy`, or quantified `forall [^U const of Self] exttype(^U val Self)`
    if every member is `Core.Copy` -- collapsing to `exttype(val Self)` when
    `Self` has a copying value representation -- and treating `self` as alive
    across its own member assignments).
-   **Safe adapters:** `final`, non-vtable, custom-destructor-free `adapt T;`
    and `extend adapt T;` types inherit `T`'s exact unformed and hardened state
    and cannot define a conflicting one. Safe adapters with a custom `destroy`
    do not inherit `T`'s unformed state. Customizing unformed state on an
    adapter requires `unsafe adapt T;` with direct `unsafe impl` of
    `Core.UnformedInit` / `Core.IsUnformed` (since adapters declare no `var`
    fields).
-   **Excluded concurrency and C++ types:** `Core.Atomic`, `Core.AtomicInt`,
    `Core.Mutex`, imported C++ atomic types (`std::atomic<T>`,
    `std::atomic_flag`, `_Atomic`, `atomic_flag`), C++ reference types (`T&`,
    `T&&`), and C++ classes or unions with any transitive atomic,
    `const`-qualified, or reference subobject (base class, non-static data
    member, union alternative, or array element) do not implement or synthesize
    `Core.UnformedInit`. All interface queries performed by structural checks,
    composite synthesis, safe-adapter inheritance, and `Core.IsUnformed`
    synthesis poison later same-file `impl`s on both present and absent results
    (concrete and symbolic, including present-to-absent transitions).

Carbon permits passing a maybe-unformed or unformed object when the parameter
type is `Core.MaybeUnformed(T)`, while still rejecting unformed arguments to `T`
parameters. Code can also pass a pointer `p: Core.MaybeUnformed(T)*` to an
unformed object and let a callee initialize it with `init(^*p)` (see
[var and pointer parameters](places.md#var-and-pointer-parameters)).

## Flow-sensitive tracking and uninitialized declarations

The compiler-sealed prelude interface `Core.DefaultOrUnformed` (`require impls
Core.DestroyPrimitive; let ResultT: Core.DestroyPrimitive; fn Op() -> ResultT;`,
with a `final match_first` prioritizing `T: Core.Default &
Core.DestroyPrimitive` over `T: Core.UnformedInit & Core.DestroyPrimitive`)
selects initialization for **local** variables declared inside a function body
without an initializer (`var x: T;`; non-local package globals, `guarded`
globals, and `static` class `var` declarations without an initializer require
`T: Core.Default` unless explicitly declared with static type
`Core.MaybeUnformed(T)`):

-   If `T impls Core.Default` holds statically, Carbon initializes `x` with
    `T.impl(Core.Default.Op)()`, and `x` starts _definitely initialized_.
-   Otherwise, if `T impls Core.UnformedInit` holds statically:
    -   For a concrete `T` (known not to implement `Core.Default`), Carbon
        initializes `x` with `T.impl(Core.UnformedInit.Op)()` (plus hardening
        when enabled), and `x` starts _definitely unformed_.
    -   In a checked generic where `T` is constrained to
        `Core.UnformedInit & Core.DestroyPrimitive` (or `Core.Destroy`) without
        knowing whether concrete `T` also implements `Core.Default`, Carbon
        initializes `x` by way of `Core.DefaultOrUnformed` (whose selected arm
        determines runtime init and destruction per specific), and `x` starts
        **_maybe unformed_** statically so subsequent joins and assignments stay
        sound even if concrete `T` ran `Core.Default.Op()`.
-   Otherwise, if only `T impls Core.DefaultOrUnformed` holds statically (a
    checked-generic parameter constrained to `Core.DefaultOrUnformed`, which
    implies `Core.DestroyPrimitive`), Carbon initializes `x` by way of
    `Core.DefaultOrUnformed`, destroys _uninitialized_ scope exits through
    `ResultT`'s `Core.DestroyPrimitive` witness without forming
    `Core.MaybeUnformed(T)`, and starts `x` in a static-only **_uninitialized_**
    state that rejects both direct formed reads and `Core.MaybeUnformed(T)`
    conversions until assigned.
-   Otherwise, the compiler rejects the declaration.

Tracked places inside a function body -- locals, temporarily unformed `T`
fields, `Core.MaybeUnformed(T)` locals, and tracked `guarded`
`Core.MaybeUnformed(T)` places -- are tracked at every program point in three
primary states (_definitely initialized_, _definitely unformed_, _maybe
unformed_) plus static-only _uninitialized_. Define each tracked place `P`'s
_target formed type_ `F(P)` as `U` when `P`'s declared type (after stripping any
leading `partial` qualifier) is `Core.MaybeUnformed(U)`, and `P`'s declared type
otherwise. Two types _share an exact unformed state_ when related by the
equivalence relation generated by identical types, `final` safe adapters
without a vtable or custom `Core.DestroyPrimitive` (inheriting the same
unformed and hardened state), built-in pointers to compatible types with
**identical place sets and qualifiers** (`^A == ^B`, matching mutability,
`shared`, and `^unsafe`), and compatible `Core.MaybeUnformed` types (where
`Core.MaybeUnformed(X)` and `Core.MaybeUnformed(Y)` are compatible only when
`X` and `Y` share an exact unformed state). Two types are _same-layer
compatible_ when compatible under Carbon's type-compatibility rules (crossing
no `unsafe adapt` or base/derived inheritance, and requiring identical place
sets and qualifiers on pointers and external place-set parameters). The
_definitely initialized_ state proves at most **one outer `Core.MaybeUnformed`
layer**: `P` holds a formed value of `F(P)`.

-   **Initial states of `Core.MaybeUnformed(T)` and single-layer proofs:**
    -   `var y: Core.MaybeUnformed(T);` (including after stripping any leading
        `partial` qualifier) invokes `T.impl(Core.UnformedInit.Op)()` (plus
        hardening when enabled, never `Core.Default`) and starts _definitely
        unformed_.
    -   `var y: Core.MaybeUnformed(T) = expr;` starts _definitely initialized_
        only when `expr` initializes a formed `T` converted by the built-in
        `T -> Core.MaybeUnformed(T)` conversion or `Core`'s `final`
        `T: Core.Copy & Core.UnformedInit`
        `Core.ImplicitAs(Core.MaybeUnformed(T))` blanket `impl` (never a
        user-defined `Core.ImplicitAs`, which leaves `y` _maybe unformed_), or
        when `expr` is a tracked _definitely initialized_
        `Core.MaybeUnformed(T)` transferred without invoking a user-defined
        `Core.Copy` or `Core.ImplicitAs`; it starts _definitely unformed_ when
        initialized directly from `T.impl(Core.UnformedInit.Op)()` or
        `T.impl(Core.UnformedHardenInit.Op)()`, and _maybe unformed_ otherwise.
    -   Parameters of static type `Core.MaybeUnformed(T)` start _maybe
        unformed_.
    -   Any `Core.MaybeUnformed(U)` place reached through another place --
        including a field or element declared `Core.MaybeUnformed(U)` on a
        formed object, a forward compatible cast `w as Core.MaybeUnformed(U)`
        from an adapter `WrapMaybe` of `Core.MaybeUnformed(U)`, or safe `as
        Core.MaybeUnformed(U)` (or implicit conversion) on a _definitely
        initialized_ `Core.MaybeUnformed(Core.MaybeUnformed(U))` -- is tracked
        as a distinct deeper tracked place `P_inner` with target formed type
        `F(P_inner) = U`. It starts _maybe unformed_ (never inheriting the outer
        place's _definitely initialized_ state) unless independently initialized
        with a formed `U`. Any operation that may write an overlapping outer
        place demotes deeper per-place initialization proofs to _maybe
        unformed_, and invalidates overlapping live `U` handles by way of
        `Core.MaybeUnformed(U)`'s `may_overlap owned ^Elt` (covered by the
        outer write's `invalidate(^outer.owned.any)`; see
        [invalidation and `move_from` on transitions to unformed](#coremaybeunformedt-and-adapter-conversions)).
    -   Conversely, casting a tracked `m: Core.MaybeUnformed(U)` to a safe
        adapter `WrapMaybe` compatible with `Core.MaybeUnformed(U)` rather than
        `U` resolves to `P = m` (`F(m) = U`) and never proves a formed `U`: any
        mutable view, `let ref` alias, `&` pointer, `ref` call, assignment `=`,
        or `init` through `m as WrapMaybe` acts as a transition-to-unformed
        operation on `m` (transitioning `m` to _maybe unformed_, emitting
        `invalidate(^m.owned.any)` which invalidates overlapping `^m.Elt`
        handles, and requiring `move_from(^m)` when `m` is caller-reachable).
-   **Exact-unformed-state check and compatible casts while unformed:**
    -   The exact-unformed-state check applies to every safe operation on a
        reference expression of static type `T` that can read an unformed place
        as `T` or leave one unformed as `T`:
        -   converting `T` to `Core.MaybeUnformed(T)` as a non-escaping mutable
            `ref` call argument (for all `T`, including
            `Core.MaybeUnformed(U)`), or as a read-only built-in reference
            conversion when the place is tracked and not _definitely
            initialized_ (never invoking `Core.Copy.Op` or `Core.ImplicitAs`,
            and never marking a destination _definitely initialized_);
        -   assigning to a non-`Core.MaybeUnformed` `T` target whose post-`rhs`
            flow state at static type `T` is _definitely unformed_ or _maybe
            unformed_ (exempting Rule 2 destructive-move dead-storage
            direct-init on `P`'s declared type, and reverse compatible casts
            such as `m as WrapMaybe` which are formed at static type
            `WrapMaybe`);
        -   non-destructive `~`; and
        -   passing a non-`Core.MaybeUnformed` `ref T` argument to a callee
            declaring `move_from` (untracked static `Core.MaybeUnformed(T)`
            targets such as `*pub =` ... and `Core.MakeUnformed(ref *p)` remain
            permitted).
    -   Each checked operation requires a tracked underlying place `P` whose own
        declared type implements `Core.UnformedInit`, and requires `T` to share
        an exact unformed state with `P`'s declared type or `F(P)`. Resolution
        of `P` follows local `let ref` aliases, same-layer compatible casts, and
        at most a single safe `as V` unwrap to the `Core.MaybeUnformed(V)`
        tracked place being unwrapped -- stopping at the innermost tracked
        `Core.MaybeUnformed` place `P_inner` and never stepping past an outer
        `as` unwrap or an adapter-to-`Core.MaybeUnformed` cast. This excludes
        untracked places, distinct parameterized instantiations such as `C(A)`
        versus `C(B)`, cross-place-set or cross-qualifier pointer casts, and
        safe adapters with custom `Core.DestroyPrimitive`.
    -   While a non-`Core.MaybeUnformed` place `P` is _definitely unformed_ or
        _maybe unformed_, the only permitted compatible casts are: (1) a
        compatible cast to a type sharing an exact unformed state with `P`,
        solely as the operand of an unformed assignment or `Core.MaybeUnformed`
        conversion (never `&` or formed reads); and (2) a forward compatible
        cast `w as Core.MaybeUnformed(U)` from a delegating safe adapter `w` (or
        generic
        `T: Core.UnformedInit & Core.CompatibleWith(Core.MaybeUnformed(U))`)
        when `w` is not destructive-move dead storage. For checked-generic
        `T: Core.DefaultOrUnformed & Core.CompatibleWith(Core.MaybeUnformed(U))`
        (without `T: Core.UnformedInit`), `w as Core.MaybeUnformed(U)` is
        permitted only when `w` is in state _uninitialized_ (never after
        destructive `~w`).
-   **Formed reads in strict and permissive modes:**
    -   _Strict mode:_ Directly using a _definitely unformed_, _maybe unformed_,
        or _uninitialized_ place of static type `T` as a formed `T` is a
        compile-time error for all types (bypassable only with explicit
        `unsafe as T`, or checked dynamically with future explicit fail-stop
        assertions or `if let` syntax for `Core.IsUnformed` types).
    -   _Permissive mode:_
        -   Directly using a _definitely unformed_ or _uninitialized_ place
            remains a compile-time error, except when a _definitely unformed_
            place is passed directly to an explicit non-`const` C++ `T&` or `T*`
            parameter (including nullable `Core.Optional(T*)`, never implicit
            `ref self` / `this`). That call skips `Core.IsUnformed` and
            transitions the place to _maybe unformed_.
        -   Direct formed uses of a _maybe unformed_ place of **static type
            `T`** within the current function are permitted without
            `unsafe as T` for all types (static `Core.MaybeUnformed(T)` still
            requires `unsafe as T` unless _definitely initialized_). When
            `T impls Core.IsUnformed` holds statically, an implicit local
            fail-stop `Core.IsUnformed` check guards the use without changing
            flow state, except when passed to an explicit non-`const` C++ `T&`
            or `T*` parameter; otherwise the use is unchecked and relies on
            initialization hardening.
        -   Temporarily unformed `T` fields (whether _definitely unformed_ or
            _maybe unformed_) still cannot escape to callers, return, or across
            `Core.ThreadGuard.Unlock()`. Returning an unchecked _maybe unformed_
            value from a permissive function requires `unsafe return` or an
            unsafe signature (see
            [safe signatures and `unsafe return`](cpp_interop.md#safe-signatures-and-unsafe-return)).
-   **Transitions:**
    -   Simple assignment `=` proving a formed value of type `X` transitions a
        tracked target place `P` (resolving `let ref` aliases and same-layer
        compatible casts while stopping at any inner `Core.MaybeUnformed(U)`
        view `P_inner` with `F(P_inner) = U`) to _definitely initialized_
        (demoting any deeper per-place proofs on inner `Core.MaybeUnformed`
        layers) if and only if `X` is same-layer compatible with `F(P)`.
        Otherwise (for example, assigning through `m as WrapMaybe` on
        `m: Core.MaybeUnformed(U)`), the write acts as a transition-to-unformed
        operation on `P` (transitioning `P` to _maybe unformed_, emitting
        `invalidate(^P.owned.any)` to invalidate live `^P.Elt` handles, and
        requiring `move_from(^P)` when caller-reachable; see
        [assignment to unformed and maybe-unformed targets](#assignment-to-unformed-and-maybe-unformed-targets)).
    -   On a forward compatible view `w as Core.MaybeUnformed(U)` whose outer
        `F(w)` is compatible with `Core.MaybeUnformed(U)` -- a _definitely
        unformed_ or _maybe unformed_ delegating adapter `w: WrapMaybe`, an
        _uninitialized_ `T: Core.DefaultOrUnformed &
        Core.CompatibleWith(Core.MaybeUnformed(U))` generic, a formed adapter,
        or a _definitely initialized_
        `outer: Core.MaybeUnformed(Core.MaybeUnformed(U))` -- read-only uses
        leave `w`'s flow state unchanged. Any mutable operation (`=`, singleton
        typed `init`, non-`init` mutable `ref Core.MaybeUnformed(U)` call,
        mutable `let ref`, or mutable `&`) transitions `w` to _definitely
        initialized_ (so a previously _definitely unformed_ adapter's
        destructor is not skipped). It simultaneously updates `P_inner`
        (`F(P_inner) = U`) to _definitely initialized_ (for `=` or singleton
        `init` proving a type same-layer compatible with `U`) or _maybe
        unformed_ (for non-`init` mutable calls or aliases). Across the
        adapter-to-`Core.MaybeUnformed` boundary `w as Core.MaybeUnformed(U)`,
        `move_from(^P_inner)` and `~` on `P_inner` or `P_inner as U` do not
        apply `move_from` to outer `w` (keeping `w` _definitely initialized_
        without forcing `move_from(^w)`) and instead translate into
        `invalidate(^w.owned.any)` (covering the inner view's `^Elt.any`,
        demoting `P_inner`, and invalidating live inner handles).
    -   Typed `init(^param)` on `Core.MaybeUnformed(X)` proves only a formed `X`
        (one outer `Core.MaybeUnformed` layer): it transitions a tracked target
        place `P` (with the same `P_inner` resolution and forward-adapter
        handling as `=`) to _definitely initialized_ (demoting deeper per-place
        proofs on inner `Core.MaybeUnformed` layers) only when `^param`
        substitutes to singleton `^P` and the selected `impl`'s `X` is
        same-layer compatible with `F(P)`. When `^param` is non-singleton,
        _definitely unformed_ `P` transitions to _maybe unformed_; when `X` is
        not same-layer compatible with `F(P)` (such as passing
        `m: Core.MaybeUnformed(U)` converted to
        `ref Core.MaybeUnformed(Core.MaybeUnformed(U))`, or passing
        `m as WrapMaybe` converted to `ref Core.MaybeUnformed(WrapMaybe)`), the
        call acts as a transition-to-unformed operation on `P` (transitioning
        `P` to _maybe unformed_, invalidating `^P.owned.any` including `^P.Elt`,
        and requiring `move_from(^P)` when caller-reachable).
    -   Direct singleton `~x` transitions `x` to _definitely unformed_ (see
        [destructive and non-destructive moves](#destructive-and-non-destructive-moves)).
    -   A call with `move_from(^A)` overlapping `^x` transitions `x` to _maybe
        unformed_ (except across an adapter-to-`Core.MaybeUnformed` boundary
        `w as Core.MaybeUnformed(U)`, which translates into
        `invalidate(^w.owned.any)` on `w` and demotes `P_inner`).
    -   _Broad demotion of definitely unformed places:_ Any call or write
        that passes or writes through a mutable place set overlapping a
        _definitely unformed_ place `^x` (wrappers, closures, checked-generic
        erased external place sets, mutable pointers or references,
        non-singleton `init` calls, or `unsafe as` mutable/partial writes on a
        place whose declared type implements `Core.UnformedInit`) transitions
        _definitely unformed_ `x` to _maybe unformed_, unless it transitions `x`
        to _definitely initialized_ through direct assignment, singleton typed
        `init` same-layer compatible with `F(x)`, or a mutable
        `w as Core.MaybeUnformed(U)` adapter view.
    -   _Demotion of definitely initialized places:_ Ordinary mutable calls
        taking `ref T` (without `move_from`) keep _definitely initialized_ `x`
        _definitely initialized_. A _definitely initialized_ place `x` demotes
        to _maybe unformed_ on:
        -   `move_from(^A)` overlapping `^x`,
        -   for a tracked `m: Core.MaybeUnformed(U)` (whether top-level,
            parameter, alias, or deeper `P_inner`), any `invalidate(^A)` that
            invalidates `^m.Elt` under downward-only invalidation (such as
            `invalidate(^m.owned.any)` from an untracked `*p = `... write
            through `&(m as WrapMaybe)` or a method emitting
            `invalidate(^self.owned.any)` over a `Core.MaybeUnformed` field --
            whereas Rule 1 formed overwrites emitting
            `invalidate(^m.Elt.owned.any)` strictly below `^m.Elt` keep `m`
            _definitely initialized_),
        -   transition-to-unformed operations on `Core.MaybeUnformed(U)`
            (mutable `m as WrapMaybe`, mutable
            `ref Core.MaybeUnformed(U) -> ref Core.MaybeUnformed(Core.MaybeUnformed(U))`,
            or overlapping outer-place writes over a deeper tracked
            `Core.MaybeUnformed(U)`),
        -   `Core.ThreadGuard.Unlock()` on tracked `Core.MaybeUnformed(T)`
            places, or
        -   `unsafe as` mutable/partial writes on a place whose declared type
            implements `Core.UnformedInit`. When `unsafe as` is used on a
            tracked place whose own declared type does not implement
            `Core.UnformedInit` (such as a safe adapter with a custom
            `Core.DestroyPrimitive`), the place stays _definitely initialized_
            and restoring it to a formed value before observation or destruction
            is part of `unsafe as`'s unchecked contract.
    -   _Lock release:_ `Core.ThreadGuard.Unlock()` (`shared(^Guarded)`) demotes
        tracked `Core.MaybeUnformed(T)` places overlapping `^Guarded` to _maybe
        unformed_, while requiring non-`Core.MaybeUnformed` `T` places in
        `^Guarded` to be _definitely initialized_.
    -   _Joins and loop headers:_ Merging distinct states among
        {_definitely initialized_, _definitely unformed_, _maybe unformed_}
        yields _maybe unformed_. Merging _uninitialized_ with _definitely
        initialized_ yields _uninitialized_; merging _uninitialized_ with
        _definitely unformed_ or _maybe unformed_ yields _maybe unformed_
        (requiring `Core.AssignToUnformedWith`, never
        `Core.AssignDefaultOrUnformedWith`).
-   **Safe member-by-member initialization:** On an eligible member-wise
    synthesized composite of static type `Composite` (not
    `Core.MaybeUnformed(Composite)`, whose member projections are read-only)
    with statically named or constant-indexed members (structs, tuples,
    `Core.Data` classes, and constant-index arrays -- never dynamic indexing
    `a[i] =` ...), the compiler tracks each member's 3-state flow state
    individually. Initializing a proper subset marks the enclosing composite
    _maybe unformed_ for whole-object operations (blocking whole-object
    direct-init and whole-object `Core.MaybeUnformed(Composite)` conversion)
    while member tracking continues; once all members are _definitely
    initialized_, the composite becomes _definitely initialized_. Leaving a
    temporarily unformed `T` field unformed at scope exit or across calls is
    rejected whenever the actual enclosing root place's declared type is not a
    member-wise synthesized composite (such as a class with a custom `destroy`,
    or a custom-`destroy` safe adapter wrapping a composite).

### Assignment to unformed and maybe-unformed targets

Simple assignment `lhs = rhs;` (with `rhs: U`) keeps
`Core.AssignWithPrimitive(U)` fixed at formed `ref self: Self` with a defaulted
associated `Effect(^self, ^other) <= unknown = invalidate(^self.owned.any)`
(bounded `<= invalidate(^self.owned.any)` on the `Core.AssignWith(U)` named
constraint) and uses three companion primitive/constraint pairs in `Core` (using
extended-type `Core.ExtType` parameters to support both `val U` and consuming
move-only `var U` right-hand sides, and carrying fixed `init(^self)` alongside a
defaulted associated `Effect`):

-   **Safe `Core.AssignUnformedWithPrimitive(U)` /
    `Core.AssignUnformedWith(U)`**
    (`require impls Core.UnformedInit; default let implicit_from Effect(^self, ^other): Core.Effect <= unknown = invalidate(^self.Elt.owned.any); fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U) init(^self) effect(Effect(^self, ^other));`,
    bounded `<= invalidate(^self.Elt.owned.any)` on `Core.AssignUnformedWith(U)`
    and
    `constraint Core.AssignUnformed { extend require impls Core.AssignUnformedWith(Self); }`):
    Uniform assignment valid on both unformed and formed targets. After
    stripping any leading `partial` qualifier, the evaluated type structure of
    `Self` must have a concrete non-`Core.MaybeUnformed` root type (rejecting a
    type parameter, associated type, or `Core.MaybeUnformed(`...`)` at its
    declaration). Non-`final` `match_first` blankets in `Core` supply formed
    `T as Core.AssignWithPrimitive(U)` from
    `Core.AssignUnformedWithPrimitive(U)` and
    `(T: Core.AssignUnformedWithPrimitive(exttype(var T)), U: Core.ImplicitAsPrimitive(T))`.
    To keep those blankets sound on arbitrary formed `ref self: Self` (including
    untracked container elements) under separate compilation:
    1.  Implementations of `Op` must keep unannotated `ref self` (no `^A ref
        self` or constraint tying `^self` to any place set in `U`, `Self`, or
        any `abstract` place set).
    2.  Inside `Op`, `^self` is function-scoped non-escaping while typed
        `Core.MaybeUnformed(Self)`: `^self` cannot widen into `Op`'s `^default`,
        `^any`, or any place set surviving `Op` (blocking direct, wrapped, or
        callback escapes into `other` or globals while still allowing
        non-escaping local helpers `InitHelper(ref self)`). The same soundness
        obligation applies to `unsafe` code inside `Op`.
    3.  Because `Op` declares no `move_from(^self)` -- and making
        caller-reachable `^self` unformed, even temporarily before
        re-initializing, requires `move_from(^self)` -- safe code inside `Op`
        cannot expose an unformed `self` to aliased `other`.
-   **Compiler-sealed `Core.AssignToUnformedWithPrimitive(U)` /
    `Core.AssignToUnformedWith(U)`** (`require impls Core.UnformedInit &
    Core.AssignWithPrimitive(U);`, with defaulted associated `Effect` forwarding
    the selected arm's effect and bounded `<= invalidate(^self.Elt.owned.any)`
    on `Core.AssignToUnformedWith(U)`): Four `final match_first` arms in `Core`
    (where `U impls Core.ImplicitAsPrimitive(.Self)` denotes an initializing
    conversion supporting move-only `T` with `U == exttype(var T)`):
    1.  `T: Core.AssignUnformedWithPrimitive(U)` calls
        `AssignUnformedWithPrimitive(U).Op`.
    2.  `T: Core.AssignUnformedWithPrimitive(exttype(var T)), U: Core.ImplicitAsPrimitive(T)`
        converts `other as T` and calls `AssignUnformedWithPrimitive.Op`
        (composing conversion and assignment effects).
    3.  `T: Core.IsUnformed & Core.Move & Core.DestroyPrimitive & Core.AssignWithPrimitive(U)`
        where `U impls Core.ImplicitAsPrimitive(.Self)`: if
        `not self.(T.impl(Core.IsUnformed.Op))()`, calls formed
        `Core.AssignWithPrimitive(U).Op` (preserving buffer reuse). Otherwise
        materializes `new_val: T = other as T;`, re-checks
        `if (not self.(T.impl(Core.IsUnformed.Op))()) { unsafe Core.StaticDestroy(ref (self unsafe as T)); }`
        (preventing TOCTOU double-initialization if `other as T` mutated
        `self`), and initializes `self` from `~new_val` (composing conversion,
        `DestroyPrimitive.TotalEffect(^self.Elt)`, and
        `AssignWithPrimitive(U).Effect`). The temporary and re-check are elided
        only when `other` is already a `T` initializing expression or pure
        bitwise copy, never when user-defined `Core.Copy.Op` or
        `Core.ImplicitAsPrimitive` runs.
    4.  `T: Core.UnformedNoop & Core.Move & Core.DestroyPrimitive & Core.AssignWithPrimitive(U)`
        where `U impls Core.ImplicitAsPrimitive(.Self)`: materializes
        `new_val: T = other as T;` strictly before destroying `self` (a no-op
        when unformed) and move-initializing `self` from `~new_val` (composing
        conversion, `DestroyPrimitive.TotalEffect(^self.Elt)`, and
        `AssignWithPrimitive(U).Effect`).
    -   _Special cases:_ Non-movable (`!Core.Move`) types needing _maybe
        unformed_ assignment implement `Core.AssignUnformedWithPrimitive(U)`
        directly (arm 1). Built-in pointers `^A T*` get dedicated
        `[[uses(self, ^none)]] [[overwrites(self)]]` arms with `Effect = ()`
        taking `other: ^B T*` (`^B <= ^A`) across `Core.AssignWithPrimitive`,
        `Core.AssignUnformedWithPrimitive`, and
        `Core.AssignToUnformedWithPrimitive` so reassigning an invalidated
        _maybe unformed_ pointer succeeds.
-   **Compiler-sealed `Core.AssignDefaultOrUnformedWithPrimitive(U)` /
    `Core.AssignDefaultOrUnformedWith(U)`** (`require impls
    Core.DefaultOrUnformed & Core.AssignWithPrimitive(U);`, forwarding the
    selected arm's associated `Effect` and bounded
    `<= invalidate(^self.owned.any)` on `Core.AssignDefaultOrUnformedWith(U)`):
    Two `final match_first` arms (`T: Core.Default & Core.DestroyPrimitive &
    Core.AssignWithPrimitive(U)` and `T: Core.AssignToUnformedWithPrimitive(U)
    & Core.DestroyPrimitive`), used strictly for places in the static-only
    _uninitialized_ state (never moved-from places).
-   **`final match_first` forwarding on
    `Core.AssignWithPrimitive(U: Core.ExtType)`:** `Core` forwards
    `Core.MaybeUnformed(T) as Core.AssignWithPrimitive(U)` to
    `T as Core.AssignToUnformedWithPrimitive(U)` (covering both `val U` and
    move-only `var U`, with a prioritized first arm for
    `Core.MaybeUnformed(^A T*)` carrying
    `[[uses(self, ^none)]] [[overwrites(self)]]`), without
    giving `Core.AssignWithPrimitive.Op` an `init(^self)` effect. This ensures
    checked-generic `=` on `Core.MaybeUnformed(T)` matches concrete `m = u;`
    whenever `T` satisfies `Core.AssignToUnformedWithPrimitive(U)` (taking
    priority over non-`final` user blankets without subsuming them and rejecting
    conflicting concrete `impl`s on `Core.MaybeUnformed(T)`).

Unformed-preserving `=` assignment (leaving `lhs` unformed at its own type `T`)
is not supported; every valid `lhs = rhs;` produces a formed `T` (which leaves
an underlying tracked place `P` _definitely initialized_ when `T` is same-layer
compatible with `F(P)`, and otherwise acts as a transition-to-unformed demotion
on `P`). Simple assignment resolves witnesses in two passes without reading flow
state in the typecheck pass:

1.  **Typecheck pass:** For any non-`Core.MaybeUnformed` `lhs: T` (tracked or
    untracked), resolves `T as Core.AssignWithPrimitive(U)` (fixing types and
    `rhs` conversions). For a **tracked** `lhs: T`, also optionally records
    `T as Core.AssignToUnformedWithPrimitive(U)` (if `T: Core.UnformedInit`) and
    `T as Core.AssignDefaultOrUnformedWithPrimitive(U)` (if
    `T: Core.DefaultOrUnformed` without statically satisfying `Core.Default` or
    `Core.UnformedInit`) without failing the typecheck pass if absent (skipping
    this lookup on untracked non-`Core.MaybeUnformed` targets such as
    `*p = rhs;` or container elements, which are always formed). Likewise,
    compiler unformed-initialization sites unconditionally perform an optional
    pre-flow lookup of `Core.UnformedHardenInit` regardless of build mode (so
    hardened and unhardened builds accept and reject the same files), and every
    `~x` site unconditionally performs optional pre-flow lookups of both
    `Core.UnformedInit` and `Core.UnformedHardenInit` before the flow-check
    pass determines whether `~x` is destructive. Both the guard queries
    (`Core.Default`, `Core.UnformedInit`, `Core.DefaultOrUnformed`) and these
    optional pre-flow lookups (`AssignToUnformedWithPrimitive`,
    `AssignDefaultOrUnformedWithPrimitive`, `IsUnformed`, `UnformedInit`,
    `UnformedHardenInit`) poison overlapping later same-file `impl`s on both
    present and absent results (for concrete and symbolic queries, including
    present-to-absent transitions, without an unconstrained bare type parameter
    `T` poisoning unrelated concrete classes) under Carbon's `impl` declaration
    coherence rules. For static `Core.MaybeUnformed(T)` (tracked or untracked),
    resolves `T as Core.AssignToUnformedWithPrimitive(U)` directly (never
    `Core.MaybeUnformed(T)`), and for tracked `lhs: Core.MaybeUnformed(T)` also
    records `T as Core.AssignWithPrimitive(U)` (implied by
    `AssignToUnformedWithPrimitive(U)`) for Rule 1 formed overwrites.
2.  **Flow-check pass:** Evaluates `lhs`'s place and evaluates `rhs` strictly
    before dispatching `=`, selects the assignment rule from `lhs`'s
    **post-`rhs`** flow state at `lhs`'s static type (for a reverse safe-adapter
    target such as `(m as WrapMaybe) = `..., `lhs` is formed at `WrapMaybe` and
    uses Rule 1 `WrapMaybe as Core.AssignWithPrimitive(U)` while `m` is
    demoted), enforces the exact-unformed-state check on
    non-`Core.MaybeUnformed` unformed/maybe-unformed targets (exempting Rule 2
    destructive-move dead storage on `P`'s declared type), and updates the
    tracked target place `P` (using `P_inner` for inner `Core.MaybeUnformed(U)`
    views, plus updating outer `w` to _definitely initialized_ on forward
    adapter views `w as Core.MaybeUnformed(U)`) uniformly across all three rules
    (transitioning `P` to _definitely initialized_ when `lhs`'s formed type is
    same-layer compatible with `F(P)`, and otherwise applying
    transition-to-unformed demotion and `move_from` checking on `P`):
    -   _Rule 1 (untracked non-`Core.MaybeUnformed` `lhs: T`, or tracked
        _definitely initialized_ `lhs`):_ Calls
        `T as Core.AssignWithPrimitive(U)` and emits its associated
        `Effect(^lhs, ^rhs)` (by default `invalidate(^lhs.owned.any)` for
        `lhs: T`, or `invalidate(^lhs.Elt.owned.any)` on `lhs`'s formed `T`
        payload for tracked _definitely initialized_
        `lhs: Core.MaybeUnformed(T)` so live `^lhs.Elt` handles survive formed
        overwrites).
    -   _Rule 2 (genuinely definitely unformed eligible direct-init):_ Applies
        when `lhs` is genuinely _definitely unformed_, `rhs` directly
        initializes `T` with no user conversion or user-defined `Core.Copy.Op`
        that can mutate `^lhs`, and either `lhs` holds destructive-move dead
        storage (meeting the independent eligibility rule in
        [destructive and non-destructive moves](#destructive-and-non-destructive-moves))
        or `T`'s `Core.AssignToUnformedWithPrimitive(U)` witness is **statically
        known** (never an opaque generic witness) not to dispatch to a
        user-defined `Core.AssignUnformedWithPrimitive`, a composite with a
        transitively custom member `Core.AssignUnformedWithPrimitive`, or a C++
        type with a non-trivial `operator=` or non-trivial copy constructor on
        copy assignment. Rule 2 initializes `lhs` directly with no destructor,
        no `Core.IsUnformed` check, no `Core.AssignWithPrimitive`, and **no
        `invalidate(^lhs.owned.any)`** (covering built-in, trivial, transitively
        synthesized composite, and Arm 3/4
        `Core.IsUnformed`/`Core.UnformedNoop` plus `Core.Move` targets such as
        `SwapBoxes` and `Swap(PairOfBoxes)` without spurious invalidation).
        -   Direct return-slot initialization into `&lhs` is allowed only when
            `rhs` cannot read or write any place overlapping `^lhs` (not even
            `const`); otherwise `rhs` materializes into a fresh disjoint
            temporary and move-initializes `lhs` (if `rhs` reads `const ^lhs`
            and `T` is `!Core.Move`, Rule 2 falls back to Rule 3 arm 1 or
            rejects).
        -   If a user conversion or user-defined `Core.Copy.Op` can mutate
            `^lhs`, `lhs` demotes to _maybe unformed_ and uses Rule 3.
    -   _Rule 3 (untracked static `Core.MaybeUnformed(T)`, and all other tracked
        unformed/maybe-unformed/uninitialized targets):_ Covers untracked static
        `Core.MaybeUnformed(T)` (such as `*pub = `... or `self.data[i] = `...),
        _maybe unformed_ places, tracked static `Core.MaybeUnformed(T)` not
        eligible for Rule 1 or Rule 2, _uninitialized_ places, targets excluded
        from Rule 2 (opaque generic witnesses, user-defined or transitively
        custom-member `Core.AssignUnformedWithPrimitive`, or C++ non-trivial
        `operator=` / copy constructor), and non-initializing `U`. Rule 3
        verifies the typecheck-pass `Core.AssignToUnformedWithPrimitive(U)` (or
        `Core.AssignDefaultOrUnformedWithPrimitive(U)` for _uninitialized_)
        witness exists and emits its associated `Effect(^lhs, ^rhs)` (by default
        `invalidate(^lhs.Elt.owned.any)` for static `Core.MaybeUnformed(T)`, or
        `invalidate(^lhs.owned.any)` for static `lhs: T`, matching
        `Core.AssignWithPrimitive` and still covering any nested
        `Core.MaybeUnformed.Elt` inside `T`).

> **Open questions:**
>
> 1.  Should Carbon allow omitting the initializer in `var x: T;` for a type
>     implementing neither `Core.Default` nor `Core.UnformedInit` when control
>     flow definitely initializes `x` from a never-initialized state without
>     joining initialized and uninitialized paths?
> 2.  Should strict safety mode eventually relax compile-time rejection of
>     _maybe unformed_ formed uses for `T: Core.IsUnformed` to allow implicit
>     local fail-stop `Core.IsUnformed` checks (currently reserved for
>     permissive mode), or keep runtime checks explicit in strict mode (through
>     future fail-stop assertions and `if let`)?

### Initialization hardening sites

Because the compiler cannot mutate a possibly formed object at an `unsafe as`
cast, permissive use, or call site, release builds with hardening enabled apply
[initialization hardening](#unformed-state-and-runtime-enforcement) at the
unformed-initialization sites that can reach a hazard sink. The flow-check pass
determines which sites require hardening without adding cross-function hardening
effects to function signatures:

-   **Sources:** Language-generated unformed-initialization sites are local
    `var x: T;` (including `returned var`) selecting `Core.UnformedInit` (for
    `Core.DefaultOrUnformed` generics, hardening applies only to
    `Core.UnformedInit` instantiations), local `var y: Core.MaybeUnformed(T);`
    without an initializer, non-destructive `~x`, and
    `Core.MakeUnformed(ref m)`. Non-local `var g: Core.MaybeUnformed(T);`
    declarations and heap unformed factories (`Core.MakeUnformedHeapArray`,
    `Core.MakeUnformedUnsafeHeapArray`) always escape and always harden when
    hardening is enabled. Explicit calls to `T.impl(Core.UnformedInit.Op)()` are
    not rewritten by language hardening (preserving compile-time `where Value =`
    constants).
-   **Reaching unformed-init sets:** Alongside 3-state tracking, the flow-check
    pass tracks `reaching_unformed(q)` per tracked place `q` (and per member on
    member-wise synthesized composites) -- the set of local unformed-init sites
    whose unformed value may still occupy `q`:
    -   A singleton unformed-init site `S` for `p` sets
        `reaching_unformed(p) = {S}`. A non-singleton
        `Core.MakeUnformed(ref *p)` unions `{S}` into `reaching_unformed(q)` for
        every overlapping tracked `q` (never clearing prior sites) and
        immediately marks `S` hardening-required if `^*p` overlaps untracked,
        heap, global, or caller-reachable storage.
    -   At definite initialization (Rule 2/3 `=` or singleton typed `init(^p)`),
        the compiler evaluates `rhs` and checks Sink 4 on any non-exempt Rule 3
        witness or `init(^p)` callee strictly **before** clearing
        `reaching_unformed(p)` to empty. Initializing sibling fields never
        clears a `Core.MaybeUnformed` or delegating-type subobject's (or inner
        `P_inner` view's) reaching set.
    -   On a forward compatible view `P_inner = (w as Core.MaybeUnformed(U))`
        of a _definitely unformed_, _maybe unformed_, or _uninitialized_
        adapter `w`, `reaching_unformed(P_inner)` absorbs `reaching_unformed(w)`
        (checking sinks on `w` and `P_inner` before any definite-init kill;
        non-initializing mutable views such as `&`, `let ref`, or non-`init`
        calls retain those sites on `P_inner` even as `w` transitions to
        _definitely initialized_).
    -   CFG joins union incoming sets. Overlapping mutable calls, `move_from`,
        and broad demotion that do not definitely initialize `q` preserve
        `reaching_unformed(q)`. Direct or indirect (`*p`) local copies of
        `Core.MaybeUnformed(T)` propagate the union of `reaching_unformed(q)`
        for all `q` overlapping the source place set into the destination (or
        mark them hardening-required by way of Sink 4).
-   **Hazard sinks:** Whenever any tracked place `q` with non-empty
    `reaching_unformed(q)` overlaps a sink's place or place set (including
    parent-to-child and child-to-parent overlaps), every site in
    `reaching_unformed(q)` is marked hardening-required:
    1.  _Explicit `unsafe as`:_ Any `unsafe as` cast touching `q` or an
        overlapping pointer or reference (including `x unsafe as T` even on
        `Core.IsUnformed` types, `y unsafe as T`, `p unsafe as T*`,
        `x unsafe as Core.MaybeUnformed(T)`, `unsafe as` mutating a read-only
        `StructT` field, or `unsafe as` to raw storage).
    2.  _Permissive unchecked formed uses:_ Any direct formed use in permissive
        Carbon where `T` does not statically satisfy a compiler-synthesized
        `Core.IsUnformed` (covering types without `Core.IsUnformed`, member-wise
        composites without whole-object `Core.IsUnformed`, custom
        non-synthesized `Core.IsUnformed`, and opaque generic
        `T: Core.IsUnformed`).
    3.  _Permissive C++ output parameters:_ Any explicit non-`const` C++ `T&` or
        `T*` (including nullable `Core.Optional(T*)`) argument in permissive
        Carbon.
    4.  _Escapes and non-exempt observations:_ Any non-exempt call, return,
        `Core.ThreadGuard.Unlock()`, function exit on any caller-reachable place
        (including fields of `ref` or `shared ref` parameters), or store into
        untracked storage (`Core.Storage`, non-member-wise aggregates, classes,
        containers, heap, or globals) that can reach `q` through any value,
        reference, pointer, external place-set argument (explicit or erased),
        closure capture, or `Core.MaybeUnformed` subobject.
    -   _Exempt operations (not sinks):_ Rule 2 direct initialization, and
        transitively compiler-generated or trivial operations with **no**
        user-defined `Core.DestroyPrimitive`, **no** user-defined
        `Core.AssignUnformedWithPrimitive`, **no** custom (non-synthesized)
        `Core.IsUnformed`, and **no** opaque generic witness.
-   **Separate compilation and performance:** Because every unformed value
    crossing a function boundary hits Sink 4 and hardens at its creation site
    inside the creating function, hardening stays sound under separate
    compilation without exposing internal `unsafe` usage in function signatures.
    Ordinary safe code that initializes locals before use or performs
    destructive moves hits no sinks and pays zero hardening cost; after inlining
    or interprocedural analysis, dead-store elimination removes fills that are
    provably overwritten before any read. Code requiring guaranteed unhardened
    storage across an opaque call boundary uses `Core.Storage(T)` (or a future
    explicit `unsafe` opt-out; see [build modes](README.md#build-modes)).

> **Open question:** Should runtime explicit calls to
> `T.impl(Core.UnformedInit.Op)()` also participate in flow-sensitive hardening
> (keeping only compile-time `where Value =` ... initializers unhardened), or
> stay unhardened while providing a separate hardening-aware safe constructor?

## `Core.MaybeUnformed(T)` and adapter conversions

`Core.MaybeUnformed(T)` (`class Core.MaybeUnformed(T: Core.UnformedInit)`) is a
non-idempotent, injective, deducible generic class in `Core` adapting a
compiler-internal representation with `unsafe adapt` semantics, valid **only
when `T` implements `Core.UnformedInit`** (preserving checked-generic
substitution without collapsing nested
`Core.MaybeUnformed(Core.MaybeUnformed(T))`). Arbitrary-`T` uninitialized
backing storage (such as `Core.Buf`, `Core.Optional` default storage, and
`OnceCell.value`) uses `Core.Storage(T)` instead.

-   **Representation, owned payload place set, and delegated interfaces:**
    `Core.MaybeUnformed(T)` shares `T`'s object representation with
    `unsafe adapt` semantics, uses a bit-preserving value representation, and
    declares `may_overlap owned ^Elt of T;` (matching `Core.Optional(T)` and
    `Core.Storage(T)`): `^m` denotes the `Core.MaybeUnformed(T)` shell while
    `^m.Elt` (included in `^m.owned.any`) denotes the inline formed `T` payload.
    It provides `final` implementations of `Core.UnformedInit` (with
    `StructT = {}`, exposing no fields directly on
    `Core.MaybeUnformed(Core.MaybeUnformed(T))`) and `Core.UnformedHardenInit`
    (when `T` does, also with `StructT = {}`) by delegating to `T`, and does
    **not** implement `Core.IsUnformed`, `Core.UnformedInvalid`, or
    `Core.UnformedNoop`.
    -   _Destruction:_ `Core.SubobjectDestroy.Op` is a no-op gated on
        `T: Core.UnformedInit & Core.DestroyPrimitive`, so
        `Core.MaybeUnformed(T)` does not acquire `Core.DestroyPrimitive` for
        non-destructible `T`. `Core` provides `Core.DestroyPrimitive` through
        a `final match_first` block:
        -   For `T: Core.UnformedInit & Core.TrivialDestroy`, the first arm has
            a `"no_op"` runtime body binding `^Used = ^none` while still
            emitting `Effect(^self) = invalidate(^self.Elt.any)` so explicit
            `Core.StaticDestroy` and `Core.DynamicDestroyPrimitive` invalidate
            live `^self.Elt` handles.
        -   For `T: Core.UnformedInit & Core.DestroyPrimitive`, the fallback arm
            emits `invalidate(^self.Elt.any)` composed with
            `T.TotalEffect(^self.Elt)` and propagates
            `^self.Elt.(Core.DestroyPrimitive.TotalUsed)` (unioned with every
            `Core.IsUnformed.Used` invoked by `T`'s unformed-safe destruction,
            including recursively across member-wise composites) in `^Used`,
            propagating `T`'s destruction effects and validity requirements
            while satisfying `Core.Destroy` whenever `T` does because
            `^self.Elt.any <= ^self.owned.any`.
        -   `Core.MaybeUnformed(T)` explicitly implements `Core.TrivialDestroy`
            whenever `T: Core.UnformedInit & Core.TrivialDestroy` (including in
            checked generics) and preserves `T`'s unformed-safe destruction
            rule.
    -   _Implicit conversion:_ `Core` provides a standalone
        `final impl forall [T: Core.Copy & Core.UnformedInit] T as Core.ImplicitAs(Core.MaybeUnformed(T))`,
        leaving identity `T as Core.ImplicitAs(T)` non-`final` because
        `Core.MaybeUnformed` is non-idempotent.
-   **Exposed members:** Exposes only participating `StructT` fields as
    read-only fields (preserving access control and `shared` qualifiers, with no
    `Core.Atomic` or other interior-mutable sentinel fields that could mutate
    through `shared ref`), read-only `Core.MaybeUnformed(M)` access uniformly
    for every member `M` on member-wise composites (preserving checked-generic
    substitution; nominal classes wanting unnested `Core.MaybeUnformed(U)`
    access declare an explicit `StructT`), and methods opting into
    `Core.MaybeUnformed(Self)` on `self`.
-   **User `impl` rules:** After stripping any leading `partial` qualifier, the
    evaluated type structure of `Self` on any `impl` of `Core.Default` (and
    `Core.AssignUnformedWithPrimitive`) must have a concrete
    non-`Core.MaybeUnformed` root type (rejecting a type parameter, associated
    type, or `Core.MaybeUnformed(`...`)` at its declaration; orphan-safe for
    `Core.Default`, which admits no open blanket). `Core.AssignWithPrimitive`,
    `Core.ImplicitAsPrimitive`, and `Core.AsPrimitive` remain open so
    separate-compilation blankets (such as
    `impl forall [T: MyInterface] T as Core.AssignWith(LocalTag)` and
    `impl forall [Dest: MyInterface] MySource as Core.As(Dest)`) stay valid.
    Soundness holds for two reasons. First, concrete `=` on
    `Core.MaybeUnformed(T)` routes through compiler-sealed
    `T as Core.AssignToUnformedWithPrimitive(U)`. `Core`'s `final match_first`
    forwarding block on `Core.AssignWithPrimitive` aligns generic and concrete
    `=` whenever `T` satisfies `Core.AssignToUnformedWithPrimitive(U)` without
    minting _definitely initialized_ state in checked generics (and terminates
    cleanly for nested `Core.MaybeUnformed(`...`)` by strictly decreasing the
    `Core.MaybeUnformed` base-type count); otherwise, checked-generic `=` may
    dispatch to a non-subsumed `Core.AssignWithPrimitive` blanket while concrete
    `m = u;` is rejected. Second, `var y: Core.MaybeUnformed(T) = expr;` starts
    _definitely initialized_ only on built-in `T -> Core.MaybeUnformed(T)`,
    `Core`'s `final` `T: Core.Copy & Core.UnformedInit`
    `Core.ImplicitAs(Core.MaybeUnformed(T))` blanket `impl`, or a tracked
    _definitely initialized_ `Core.MaybeUnformed(T)` transferred without
    invoking a user-defined `Core.Copy` or `Core.ImplicitAs`.

Directional, mutability-aware conversions govern `T` and `Core.MaybeUnformed(T)`
using category-preserving extended-type conversions:

-   **`T -> Core.MaybeUnformed(T)`:** Safe (implicit and category-preserving)
    for initializing expressions, `const` references and `const` pointers
    (subject to the exact-unformed-state check when the place is tracked and
    not _definitely initialized_, without invoking `Core.Copy.Op` or
    `Core.ImplicitAs`), copyable or bit-preserving value expressions (only when
    formed), and **tracked, non-escaping mutable reference call arguments**
    (subject to the exact-unformed-state check, excluding untracked mutable
    references such as `*p` or container elements such as `items.Ref(0)`).
    -   Under the
        [exact-unformed-state check](#flow-sensitive-tracking-and-uninitialized-declarations)
        above, a safe adapter declaring a custom `Core.DestroyPrimitive`
        (including chained safe adapters inheriting its lack of
        `Core.UnformedInit`) cannot be unformed through `b as T` without
        `unsafe as`, distinct compatible instantiations such as `C(A)` versus
        `C(B)` with different unformed states cannot be read or written while
        unformed, and cross-place-set or cross-qualifier pointer casts are
        rejected. By contrast, a custom-destructor-free safe adapter inherits
        `T`'s exact unformed state, and an individual `Core.UnformedInit` field
        of a safe-adapted composite may still be temporarily unformed and
        restored within the function body.
    -   Safe mutable `ref T -> ref Core.MaybeUnformed(T)` applies strictly to
        direct function-call arguments (forbidding local `let ref` bindings) and
        is rejected whenever the callee's return type or any other parameter's
        type, type arguments, erased external place sets, or `call` constraints
        can carry a place set overlapping the argument (preventing escapes
        through returns, wrappers, `Core.Rc`/pointers/slices, or callbacks under
        separate compilation). Across this conversion on a tracked `b: T` passed
        as `ref m: Core.MaybeUnformed(T)`, the callee's payload place set
        `^m.Elt` maps to `^b` and `^m.Elt.owned.any` maps to `^b.owned.any` (so
        `Core.AssignUnformedWith`'s `invalidate(^self.Elt.owned.any)` matches
        `Core.AssignWith`'s `invalidate(^self.owned.any)` in `Core`'s forwarding
        blanket without invalidating `^b` itself), while `^m.owned.any`
        (`^m.Elt.any`) maps to `^b.any` (paired with `move_from(^m)` on
        transitions to unformed such as `Core.MakeUnformed`).
    -   Operating on a _maybe unformed_ object requires converting it to
        `Core.MaybeUnformed(T)`. Forming a mutable `Core.MaybeUnformed(T)*` from
        `T*` (or a `T` local) or converting an untracked or escaping mutable
        `ref T` requires `unsafe as`.
-   **`Core.MaybeUnformed(T) -> T`:** A built-in language conversion (not
    `Core.ImplicitAs(T)` or `Core.As(T)`, so checked generics cannot bypass flow
    checking) that strips **only a single outer `Core.MaybeUnformed` layer**,
    available implicitly or with `as T` when flow-sensitive state proves a
    tracked place `m` is _definitely initialized_ (yielding a place in `^m.Elt`,
    while `&m` retains shell place `^m`; when `T` is itself
    `Core.MaybeUnformed(U)`, the resulting inner `Core.MaybeUnformed(U)` view is
    tracked as a distinct deeper place `P_inner` starting _maybe unformed_).
    Static type, generic deduction, and `impl` lookup remain on
    `Core.MaybeUnformed(T)` per
    [two-type `impl` lookup](flow_sensitivity.md#impl-lookup-rules) (explicit
    `as T` selects restrictive `impl`s). Otherwise -- including all pointer
    conversions (`Core.MaybeUnformed(T)* -> T*`), untracked places, and unformed
    or maybe-unformed places -- converting to `T` requires `unsafe as T`.
    Applying `unsafe as T` to an actually unformed object is a bug: debug builds
    fail-stop where tracked, and release builds rely on hardening initialization
    rather than exposing indeterminate memory.
-   **Place-set subsets and statically typed storage:** `^A.(as T)` stays safe
    strictly as a place-set subset (for example, `alias ^Elts =
    ^alloc.Elts.(as T);`) without authorizing safe `T*` or `ref T` conversions
    (see [type compatibility](places.md#type-compatibility-and-aas-t)). Storage
    statically typed `Core.MaybeUnformed(T)` (such as
    `array(Core.MaybeUnformed(T), N)`) requires `T: Core.UnformedInit`, which
    excludes `Core.CppCompat.Const(T)` and composites/adapters containing
    transitive `Core.CppCompat.Const` subobjects (preventing in-place
    destruction and reconstruction without invalidation in violation of C++
    `[basic.life]/8`).
-   **Constructing and resetting:** Construct an unformed value with
    `T.impl(Core.UnformedInit.Op)()` or uninitialized
    `var y: Core.MaybeUnformed(T);`. Because `Core.AssignToUnformedWith` omits
    unformed-preserving `=` assignment, reset an existing
    `Core.MaybeUnformed(T)` place to unformed with provisional
    `Core.MakeUnformed[T: Core.UnformedInit & Core.DestroyPrimitive](ref m:
    Core.MaybeUnformed(T)) move_from(^m) invalidate(^m.owned.any)
    effect(T.TotalEffect(^m.Elt))` (destroying any formed `T` per `T`'s
    unformed-safe destruction rule and writing `T.impl(Core.UnformedInit.Op)()`
    plus hardening when enabled).
-   **Invalidation and `move_from` on transitions to unformed:** Because
    `Core.MaybeUnformed(T)` owns its inline formed payload in
    `may_overlap owned ^Elt of T;`, `^m.owned.any` always includes `^m.Elt` and
    `^m.Elt.owned.any` -- propagating automatically into `^w.owned.any` for safe
    adapters `WrapMaybe`, `^st.owned.any` for composites with
    `Core.MaybeUnformed` fields, and `^outer.owned.any` for nested
    `Core.MaybeUnformed(Core.MaybeUnformed(U))`.
    -   Any overwrite or unforming operation on `Core.MaybeUnformed(T)` or on an
        enclosing adapter, composite, or outer `Core.MaybeUnformed` --
        `Core.MakeUnformed`, `~`, `Core.AssignWithPrimitive` (with default
        `Effect`), `Core.DestroyPrimitive`, `move_from` calls, mutable
        views/writes through `m as WrapMaybe`, or mutable
        `ref Core.MaybeUnformed(T) -> ref Core.MaybeUnformed(Core.MaybeUnformed(T))` --
        emits `invalidate(^self.owned.any)` (covering `^Elt.any`, plus any
        additional associated `Effect` / `TotalEffect`), while
        `Core.AssignToUnformedWithPrimitive` /
        `Core.AssignUnformedWithPrimitive` on `ref self: Core.MaybeUnformed(T)`
        emit their associated `Effect` (defaulting to
        `invalidate(^self.Elt.owned.any)`, covering all owned descendants of
        `T`, including nested `Core.MaybeUnformed.Elt` inside `T`). Whenever an
        operation emits `invalidate` covering `^m.Elt`, it both invalidates all
        overlapping `^m.Elt` pointers, references, non-copying values, and
        external-place-set wrappers across function and checked-generic
        boundaries (leaving shell pointers `^m Core.MaybeUnformed(T)*` and
        `Core.MaybeUnformed(T)` references valid) and demotes any tracked
        _definitely initialized_ `m: Core.MaybeUnformed(T)` to _maybe unformed_.
        (For a non-`Core.MaybeUnformed` tracked place `^P: T` temporarily
        unformed by `~` or `move_from`, `move_from(^P)` directly invalidates
        overlapping `^P` pointers, references, non-copying values, and
        external-place-set wrappers.)
    -   Whenever a direct tracked place `^P` (either `T` or
        `Core.MaybeUnformed(T)`) is caller-reachable and transitioned to
        unformed (by `~`, `Core.MakeUnformed`, mutable `m as WrapMaybe`, or
        mutable
        `ref Core.MaybeUnformed(T) -> ref Core.MaybeUnformed(Core.MaybeUnformed(T))`),
        the function must expose `move_from` covering `^P` in its signature --
        even if it re-initializes `^P` before returning -- to demote the
        caller's flow state. Resetting a `Core.MaybeUnformed` field of `self`
        (private or public), resetting the inner view
        `w as Core.MaybeUnformed(U)` of a `WrapMaybe` adapter (translating
        `move_from(^P_inner)` into `invalidate(^w.owned.any)` without forcing
        `move_from(^w)`), or overwriting a `WrapMaybe` / composite / nested
        `Core.MaybeUnformed` value emits `invalidate(^self.owned.any)` (which
        covers the inner `may_overlap owned ^Elt.any` even when plain `adapt`
        does not expose the `^Elt` member name directly), both discharging
        handle invalidation and demoting any tracked _definitely initialized_
        inner view without forcing `move_from(^self)` onto the enclosing formed
        owner (just as `Core.Optional.Reset` emits `invalidate(^Elt.any)` and
        `RingBuffer` emits `invalidate(^alloc.Elts)`; see
        [relocation, destruction, and ownership transfers](temporal_safety.md#relocation-destruction-and-ownership-transfers)).

`impl` lookup follows Carbon's
[two-type lookup rules](flow_sensitivity.md#impl-lookup-rules): a query on `T`
matches `impl`s for `T` or `Core.MaybeUnformed(T)` only when the interface has
no covariant `Self` output (explicitly excluding `Core.AssignWithPrimitive` /
`Core.AssignWith` -- so `Core`'s `final match_first` forwarding block cannot
cycle through `Core.AssignToUnformedWith` -- and any interface declaring
`init(^param)` on `Core.MaybeUnformed(Self)`, so a `Core.MaybeUnformed(T)`
`impl` whose `init` proves only a formed `Core.MaybeUnformed(T)` cannot mint a
formed `T` for a restrictive `T` query), whereas a query on
`Core.MaybeUnformed(T)` matches only `impl`s for `Core.MaybeUnformed(T)`. An
interface found through `T` can still declare individual methods whose `self` or
explicit parameter takes `Core.MaybeUnformed(Self)`, such as
`fn Start(ref self: Core.MaybeUnformed(Self)) init(^self)`.

> **Open questions:**
>
> 1.  Should unformed state live in the type (`ref self:
>     Core.MaybeUnformed(Self)`) or in the parameter form (`unformed ref self:
>     Self`), and how should `impl` lookup prioritize `T` versus
>     `Core.MaybeUnformed(T)` when both have implementations?
> 2.  Should flow-checked `Core.MaybeUnformed(T) -> T` (when flow analysis
>     proves a tracked place is definitely initialized) be implicit as specified
>     above (matching
>     [flow_sensitivity.md](flow_sensitivity.md#conversion-between-two-types)),
>     or require explicit `as T`?

## Initialization and move-from effects

The `init(^A)` and `move_from(^A)` [safety effects](safety_effects.md) let
developers factor initialization and moves into helper functions while keeping
function signatures explicit about which places become formed or unformed:

-   `init(^A)` declares a typed initialization guarantee on a parameter
    syntactically typed `Core.MaybeUnformed(X)` (such as
    `ref p: Core.MaybeUnformed(X)` or `p: Core.MaybeUnformed(X)*`), recording
    the guaranteed post-state type `X` and verifying in the callee body that the
    entry place is initialized to a formed `X` (proving only one outer
    `Core.MaybeUnformed` layer). Because initializing one place in a
    non-singleton `^A` does not prove every place in `^A` is initialized,
    `init(^A)` applies only when `^A` names a single entry place (such as a
    `ref` parameter or entry pointer target `^*p`). At a call site,
    `init(^param)` transitions a tracked target place `P` (resolving `let ref`
    aliases and same-layer compatible casts while stopping at any inner
    `Core.MaybeUnformed(U)` view `P_inner` with `F(P_inner) = U`, and
    transitioning any enclosing forward adapter `w` to _definitely initialized_)
    to _definitely initialized_ (demoting deeper per-place proofs on inner
    `Core.MaybeUnformed` layers) only when `^param` substitutes to singleton
    `^P` and the selected `impl`'s substituted `X` is same-layer compatible with
    `P`'s target formed type `F(P)`. When `^param` is non-singleton, _definitely
    unformed_ `P` transitions to _maybe unformed_; when `X` is not same-layer
    compatible with `F(P)` (including passing `m: Core.MaybeUnformed(U)`
    converted to `ref Core.MaybeUnformed(Core.MaybeUnformed(U))`, or passing
    `m as WrapMaybe` where `WrapMaybe` adapts `Core.MaybeUnformed(U)`), the call
    acts as a transition-to-unformed operation on `P` (transitioning `P` to
    _maybe unformed_, invalidating `^P.owned.any` including `^P.Elt`, and
    requiring `move_from(^P)` when caller-reachable). As a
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
    `Core.MaybeUnformed(T)*` pointers and `Core.MaybeUnformed(T)` references;
    any live overlapping `Core.MaybeUnformed` handle keeps a
    [frozen flow-sensitive local](alias_tracking.md#freezing-flow-sensitive-locals-while-aliased)
    frozen across `~` / `move_from` and subsequent re-initialization).
    At a call site, passing a non-`Core.MaybeUnformed` mutable `ref T` argument
    to a callee declaring `move_from` requires a tracked singleton underlying
    place (excluding untracked `*p` or container elements such as
    `items.Ref(0)`); when the call goes through implicit
    `ref T -> ref Core.MaybeUnformed(T)` conversion, the conversion also
    enforces the non-escaping check in
    [`Core.MaybeUnformed(T)` and adapter conversions](#coremaybeunformedt-and-adapter-conversions).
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
> compiler reject other calls `G(`...`)` only when `G` has a parameter that can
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

Explicitly destroying an initialized object in raw storage uses
`unsafe Core.StaticDestroy` after converting `ref Core.Storage(T)` to `ref T`
with `unsafe as`.

> **Open questions:**
>
> 1.  What keyword should replace `init` in `init(ref storage) =` ... so Carbon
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
    destruction unconditionally at scope exit) whenever `x` is a root local or
    temporarily unformed field (never an inner `Core.MaybeUnformed` view
    `P_inner` or `P_inner as U`, whose formed enclosing owner destroys it at
    scope exit), `x` is never observed through a live `Core.MaybeUnformed(T)*`
    pointer or reference or a forward adapter cast `x as Core.MaybeUnformed(U)`,
    and every subsequent path either leaves `x` genuinely _definitely unformed_
    until `x`'s own scope exit (for a local variable) or directly re-initializes
    `x` at `P`'s declared type with an initializing `rhs` that directly produces
    `T` without any user conversion or user-defined `Core.Copy.Op` capable of
    mutating `^x` (and without observing `Core.MaybeUnformed(T)`); on a
    safe-adapter projection `~(b as T)`, destructive move additionally requires
    `b`'s underlying type to permit the move without bypassing a custom
    `Core.DestroyPrimitive`.
-   Whenever `x` is an inner `Core.MaybeUnformed` view (`P_inner` or
    `P_inner as U`), can be observed as `Core.MaybeUnformed(T)` or through a
    forward adapter cast `x as Core.MaybeUnformed(U)` (read-only or mutable),
    reaches a compatible-cast assignment (not at `P`'s declared type), or can
    enter _maybe unformed_ (across a control-flow join, `Core.MaybeUnformed(T)`
    conversion/call/live pointer, broad demotion, `Core.MakeUnformed`,
    `move_from`, or partial member re-initialization followed by whole-object
    assignment or unformed-safe destruction), `~x` must be **non-destructive**:
    it must satisfy the exact-unformed-state check (so `P`'s own declared type
    implements `Core.UnformedInit`) and write `T.impl(Core.UnformedInit.Op)()`
    (plus hardening when enabled) into `x` before any such observation or
    transition.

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
-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
-   (Pending) proposal
    [#7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
