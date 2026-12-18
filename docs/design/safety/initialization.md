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
(opt-in unformed initialization, whose method signature is provisional), and
[`Core.MaybeUnformed(T)`](library_examples.md#coremaybeunformed) (a wrapper
similar to Rust's `MaybeUninit`, whose constraints on `T` remain under design)
with [flow sensitivity](flow_sensitivity.md) for local variables and temporarily
unformed fields, `init(^A)` and `move_from(^A)`
[safety effects](safety_effects.md) on function signatures, and raw-storage
initialization for container and inline backing storage.

## Walkthrough

### Local variable initialization and loops

Within a function body, the compiler tracks whether each local variable is
definitely initialized or maybe unformed, updating that state on assignments,
control-flow joins, loops, and `init` or `move_from` calls. Because `i32`
implements `Core.UnformedInit` rather than `Core.Default`, `var i: i32;` starts
maybe unformed:

```carbon
fn DoesInit(ref i: Core.MaybeUnformed(i32)) init(^i);
fn MovesFrom(ref i: i32) move_from(^i);

fn LocalLifecycle() {
  var i: i32;
  // ❌ Error: `i` may be unformed.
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

An unformed object permits only assignment from a formed value and optional
destruction (destroying an unformed object must be valid and equivalent to not
running the destructor, leaking no resources). Every other operation on an
unformed object is an error.

Runtime enforcement supplies the second half of Carbon's hybrid model:

-   _Hardening initialization._ Release builds harden unformed storage against
    exposing uninitialized memory by zeroing storage (including padding bytes)
    or running a type's custom hardening routine.
-   _Queryable unformed state._ Types whose unformed representation is distinct
    from valid values can expose a runtime query so debug builds verify
    formedness without external shadow state and safe code can test whether an
    object is formed. Types without a distinct representation still receive
    local checking in debug builds and hardening across ABI boundaries.

Proposal
[#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
initially forbade passing an unformed object to a function at all. Carbon now
permits passing a maybe-unformed object when the parameter type is
`Core.MaybeUnformed(T)`, while still rejecting unformed arguments to `T`
parameters. Code can also pass a pointer `p: Core.MaybeUnformed(T)*` to an
unformed object and let a callee initialize it with `init(^*p)` (see
[var and pointer parameters](places.md#var-and-pointer-parameters)).

## Flow-sensitive tracking and uninitialized declarations

When code declares a local variable without an initializer (`var x: T;`):

-   If `T` implements `Core.Default`, Carbon initializes `x` with
    `(T as Core.Default).Op()`, and `x` starts definitely initialized.
-   Otherwise, if `T` implements `Core.UnformedInit` (including in a checked
    generic where `T` is constrained only by `Core.UnformedInit`), Carbon
    initializes `x` with `(T as Core.UnformedInit).Op()`, and `x` starts maybe
    unformed.
-   Otherwise, the compiler rejects the declaration.

Inside a function body, a maybe-unformed variable becomes definitely initialized
when assigned or initialized with a non-`Core.MaybeUnformed` value, or after a
call whose `init(^A)` effect contains its place. It becomes maybe unformed when
moved from with `~` or after a call whose `move_from(^A)` effect overlaps its
place. At control-flow joins and loop headers, merging a definitely-initialized
path with a maybe-unformed path yields maybe unformed.

> **Open questions:**
>
> 1.  Should flow-sensitive local tracking use two states ("definitely
>     initialized" and "maybe unformed") or three states (adding "definitely
>     unformed" / "uninitialized", as listed in
>     [the safety overview](README.md#initialization-safety), to move more
>     diagnostics from runtime checks to compile time)?
> 2.  Should Carbon allow omitting the initializer in `var x: T;` for a type
>     implementing neither `Core.Default` nor `Core.UnformedInit` when control
>     flow definitely initializes `x` from a never-initialized state without
>     joining initialized and uninitialized paths?

## `Core.MaybeUnformed(T)` and adapter conversions

`Core.MaybeUnformed(T)` shares `T`'s object representation with `unsafe adapt`
semantics (not an ordinary symmetric safe adapter), with directional,
mutability-aware conversions between `T` and `Core.MaybeUnformed(T)`:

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
    `array(Core.MaybeUnformed(T), N)`) may still be written unformed freely when
    `T: Core.UnformedInit`. Safe `Core.MaybeUnformed(T).MakeUnformed()`, safe
    `Core.MaybeUnformed(T) as Core.UnformedInit`, and safe in-place assignment
    to `Core.MaybeUnformed(T)` (both unformed writes and formed
    re-initialization destroying and reconstructing `T` in place) all require
    `T: Core.UnformedInit` (matching pending PR `#7640`, which constrains
    `Core.MaybeUnformed(T)` itself to `T: Core.UnformedInit`, and excluding
    types with transitive `Core.CppCompat.Const` subobjects where in-place
    destruction and reconstruction without invalidation violates C++
    `[basic.life]/8`). Every operation that can make a `Core.MaybeUnformed(T)`
    place `^P` unformed
    (including assigning a `Core.MaybeUnformed(T)` value such as
    `MakeUnformed()`, not only `~` moves) also runs `T`'s destruction/overwrite
    invalidation (`invalidate(^P.owned.any)` when overwriting a possibly-formed
    `T`), demotes overlapping tracked places in `^P` to maybe unformed, and
    invalidates all overlapping unowned pointers, references, non-copying
    values, and objects carrying overlapping unowned external place-set
    arguments -- leaving valid only built-in `Core.MaybeUnformed(T)*` pointers
    and `Core.MaybeUnformed(T)` references (arbitrary user-defined wrappers
    parameterized by an external place set are invalidated even if their
    parameter is declared `of Core.MaybeUnformed(T)`, because
    [type compatibility](places.md#type-compatibility-and-aas-t) permits them to
    hold private `^A T*` fields). Whenever `^P` is caller-reachable (including
    non-`owned` private `Core.MaybeUnformed` fields of a parameter such as
    `self`), the function must expose `move_from` covering `^P` in its signature
    (widened to a caller-visible enclosing place set such as `move_from(^self)`
    for a non-`owned` private field), except when `^P` is backed by an `owned`
    place set (`disjoint owned` or `may_overlap owned`) and the function emits
    `invalidate` on that owning place set to discharge invalidation of
    overlapping handles without marking the enclosing owner unformed (such as
    `RingBuffer`'s `^alloc.Elts` or `Core.Optional`'s `^Elt`; see
    [relocation, destruction, and ownership transfers](temporal_safety.md#relocation-destruction-and-ownership-transfers)).

`impl` lookup follows Carbon's
[two-type lookup rules](flow_sensitivity.md#impl-lookup-rules): a query on `T`
matches `impl`s for `T` or `Core.MaybeUnformed(T)`, whereas a query on
`Core.MaybeUnformed(T)` matches only `impl`s for `Core.MaybeUnformed(T)`. An
interface found through `T` can still declare individual methods whose `self` or
explicit parameter takes `Core.MaybeUnformed(Self)`, such as
`fn Start(ref self: Core.MaybeUnformed(Self)) init(^self)`.

> **Open questions:**
>
> 1.  Should `Core.MaybeUnformed(T)` be valid for all types `T` (risking
>     non-trivial destruction hazards if it implements `Core.UnformedInit` for
>     types without an unformed state), valid only when `T` has an unformed
>     state, or valid for all `T` while implementing `Core.UnformedInit` only
>     when `T` does?
> 2.  Should unformed state live in the type (`ref self:
>     Core.MaybeUnformed(Self)`) or in the parameter form (`unformed ref self:
>     Self`), and how should `impl` lookup prioritize `T` versus
>     `Core.MaybeUnformed(T)` when both have implementations?
> 3.  Pending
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

-   `init(^A)` guarantees that the function definitely initializes every place
    in `^A`. Because initializing one place in a multi-place set does not
    initialize all of them, `init` generally applies only to singleton place
    sets such as a `ref` parameter or `^*p`. As a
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
tail of C++ types keeps C++'s non-destructive move until migrated. A
non-destructive move leaves its source unformed, tracked by flow sensitivity and
the `move_from` effect.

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
