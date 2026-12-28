# Safety: Flow sensitivity

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Two-pass checking](#two-pass-checking)
-   [Types with an optional component](#types-with-an-optional-component)
-   [Conversion between two types](#conversion-between-two-types)
    -   [`impl` lookup rules](#impl-lookup-rules)
    -   [Methods with weaker parameter types](#methods-with-weaker-parameter-types)
-   [`auto` deduction](#auto-deduction)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Inside a function body, a local variable declaration may omit some safety
annotations, such as a pointer's place set. The compiler tracks that
flow-sensitive state itself, and its value can change from one program point to
the next. This keeps local code concise and raises precision across branches and
loops so more safe code checks without extra annotations. The compiler computes
and checks this state in a second pass after typechecking so `impl` selection
sees only static types.

## Two-pass checking

Typechecking checks a function body linearly and cannot follow backward
propagation around loops. Carbon therefore checks each function body in two
passes:

1.  The _typecheck pass_ resolves types, static place sets, and `impl`
    selections using only static information written in source.
2.  The _flow-check pass_ computes and verifies flow-sensitive state across
    branches, joins, and loops, taking the `impl`s selected in the typecheck
    pass and their [safety effects](safety_effects.md) as inputs. It runs right
    at the end of each function definition, when all information for complete
    flow analysis is available and the function's intermediate representation is
    still warm in CPU cache.

Information flows strictly in one direction:

```text
static type -> impl selection -> flow-sensitive state
```

The flow-check pass tracks a small set of local properties whose flow-sensitive
state has no source-level name:

-   Three-state initialization state (_definitely initialized_, _definitely
    unformed_, or _maybe unformed_), bridging `T` and `Core.MaybeUnformed(T)`
    alongside static-only _uninitialized_ for `Core.DefaultOrUnformed` generics.
-   Reaching unformed-initialization sets (for
    [initialization hardening sites](initialization.md#initialization-hardening-sites)).
-   Omitted place-set arguments on local variables.
-   Active immutable borrows.
-   `shared` state on local unnamed place sets.
-   Held locks.

```carbon
fn PickTarget(cond: bool, ref a: i32, ref b: i32) {
  var p: i32* = &a;  // Flow-sensitive `^*p` starts as `^a`.
  if (cond) {
    p = &b;          // On this branch, `^*p` is `^b`.
  }
  // At the join, `^*p` is the union `^(a, b)`.
  *p += 1;
}
```

As outlined in
[compile-time mechanisms](mechanisms.md#types-with-an-optional-component-and-two-type-conversions),
local flow-sensitive state interacts with static types and `impl` selection in
two ways: types with an optional component, and conversion between two types.

## Types with an optional component

A type can carry an optional safety component (such as a pointer's place-set
argument) that local variables omit for flow-sensitive tracking while class
fields and function signatures keep it static.

During the typecheck pass, `impl` lookup ignores constraints on any omitted
component, treating flow-sensitive state as satisfying all requirements. The
flow-check pass then validates the selected `impl` against the computed
flow-sensitive state (see
[two-pass place-set deduction](alias_tracking.md#two-pass-place-set-deduction)).
If selecting a specific `impl` depends on an omitted static component, the
developer writes an explicit cast specifying that component, and the flow-check
pass verifies the cast.

Keeping `impl` lookup independent of flow-sensitive state has several
advantages:

-   `impl` lookup depends only on static information present in source.
-   There are no cyclic dependencies between flow analysis and `impl` selection.
-   Checked generic code stays free of monomorphization failures because checked
    generics verify against static types without flow sensitivity.
-   Explicit casts verified in the flow-check pass give a straightforward
    fallback whenever selection needs static state that was omitted locally.
-   The two-pass design could allow limited overloading on static optional
    components (requiring explicit casts when omitted locally) without slowing
    compilation through flow-sensitive `impl` selection.

However, Carbon initially does not allow overloading `impl`s on place-set
properties (such as `shared`), because those properties may be absent due to
flow sensitivity or unavailable when called from C++ (see
[erasure](erasure.md)).

## Conversion between two types

Other safety properties use a pair of static types: a _restrictive_ type that
asserts a property holds and therefore allows more operations (such as `T` for a
definitely initialized object), and an _uncertain_ type that permits the
property to fail (such as
[`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)
in [initialization safety](initialization.md)).

Unlike types with an optional component, local variables unconditionally track
flow-sensitive state for these two-type properties:

-   Converting from the restrictive type to the uncertain type is valid for
    initializing expressions, values, `const` references and pointers, and
    tracked non-escaping mutable reference call arguments whose underlying
    tracked place's own declared type supports the uncertain state (not merely a
    safe-adapter projection). By contrast, local `let ref` bindings, mutable
    pointer conversions, and untracked or escaping mutable references require
    `unsafe as` whenever writing the uncertain state could violate the
    restrictive invariant (as with
    [`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)).
    When a local variable has the restrictive static type (`T`) but its
    flow-sensitive state is uncertain, any call observing it must convert it to
    the uncertain type (`Core.MaybeUnformed(T)`).
-   Converting from the uncertain type to the restrictive type is allowed
    implicitly or with built-in `as` (without implementing `Core.ImplicitAs` or
    `Core.As`) when flow-sensitive state proves the restriction holds on a
    tracked place. Otherwise -- including for untracked places and pointers --
    that conversion requires `unsafe as`.
-   Explicit built-in casts between the two types inside a function body are
    checked during the flow-check pass.

### `impl` lookup rules

`impl` lookup uses only static types:

-   A query with the restrictive type (`T`) can match an `impl` for either the
    restrictive type or the uncertain type (`Core.MaybeUnformed(T)`) only when
    the interface has no covariant `Self` output (explicitly excluding
    `Core.AssignWithPrimitive` / `Core.AssignWith`, whose `Core.MaybeUnformed`
    forwarding `impl` routes through `T as Core.AssignToUnformedWith`, and
    interfaces declaring `init(^param)` on `Core.MaybeUnformed(Self)`, so a
    `Core.MaybeUnformed(T)` `impl` whose `init` proves only a formed
    `Core.MaybeUnformed(T)` cannot mint a formed `T`).
-   A query with the uncertain type (`Core.MaybeUnformed(T)`) matches only
    `impl`s for the uncertain type, giving developers a way to pick the
    uncertain overload when both exist.

No explicit cast is needed when flow-sensitive state matches the static type or
when only an uncertain `impl` exists:

| Static type | Flow state  | Impl        | Result                                                                                                           |
| :---------- | :---------- | :---------- | :--------------------------------------------------------------------------------------------------------------- |
| restrictive | restrictive | restrictive | Works.                                                                                                           |
| restrictive | restrictive | uncertain   | Finds `impl`; inserts implicit cast.                                                                             |
| restrictive | restrictive | overloaded  | Selects restrictive overload.                                                                                    |
| restrictive | uncertain   | restrictive | Finds `impl` in typecheck pass; rejected in flow-check pass.                                                     |
| restrictive | uncertain   | uncertain   | Finds `impl`; inserts implicit cast.                                                                             |
| restrictive | uncertain   | overloaded  | Selects restrictive overload in typecheck pass; rejected in flow-check pass until explicitly cast to uncertain.  |
| uncertain   | restrictive | restrictive | Fails `impl` lookup; rejected until explicitly cast to restrictive.                                              |
| uncertain   | restrictive | uncertain   | Finds `impl`; works.                                                                                             |
| uncertain   | restrictive | overloaded  | Selects uncertain overload silently (works, though reaching the restrictive overload needs an explicit cast).    |
| uncertain   | uncertain   | restrictive | Fails `impl` lookup; rejected.                                                                                   |
| uncertain   | uncertain   | uncertain   | Works.                                                                                                           |
| uncertain   | uncertain   | overloaded  | Selects uncertain overload.                                                                                      |

While not perfect, this is about the best we can do without considering
flow-sensitive state during `impl` lookup.

> **Open question:** When both restrictive and uncertain `impl`s exist for a
> query on the restrictive type, should Carbon prioritize the restrictive `impl`
> automatically, or require explicit prioritization (such as a `match_first`
> block with the restrictive `impl` listed first)?

### Methods with weaker parameter types

Methods on an interface found through the restrictive type can still declare
individual parameters -- including `self` or explicit parameters -- with the
uncertain type:

```carbon
interface Process {
  fn Start(ref self: Core.MaybeUnformed(Self)) init(^self);
  fn Step(ref self);
}

class MyProcess {
  // Implements `Core.UnformedInit`, so `var p: MyProcess;` starts unformed.
  extend impl as Process {
    // ...
  }
}

fn Run() {
  var p: MyProcess;  // Starts unformed.
  // Converts `p` to `Core.MaybeUnformed(MyProcess)` and applies `init(^self)`.
  p.Start();
  p.Step();          // ✅ `p` is now definitely initialized.
}
```

## `auto` deduction

Consider [type inference](/docs/design/type_inference.md) with `auto` on a local
pointer:

```carbon
var i: i32 = 1;
var p: auto = &i;
```

Here `p` could receive either the static type `^i i32*` or the flow-sensitive
type `i32*`. Each choice has a drawback: the static type rejects later
reassignments such as `p = &j;`, while the flow-sensitive type hides place-set
information from `impl` selection.

`auto` deduces the static type (`^i i32*`) whenever it is available during the
typecheck pass, for four reasons:

-   Writing `var p: i32* = &i;` is concise whenever a developer wants a
    flow-sensitive pointer.
-   Using the static type keeps `auto` consistent across `var`, `let`, and
    `alias` (`let` and `alias` bindings are never reassigned, so flow
    sensitivity adds nothing for them).
-   Capturing all statically available type information matches how `auto` works
    elsewhere in Carbon.
-   Diagnosing that a later assignment `p = &j;` needs a wider or flow-sensitive
    type is clearer than diagnosing an unexpected `impl` selection caused by
    omitted state.

When the initializer's static type depends on flow-sensitive state and cannot
be determined during the typecheck pass, `auto` falls back to an omitted
place-set argument tracked in the flow-check pass as follows:

-   **Permitted widenable positions:** Fallback applies only when every unknown
    place-set slot sits in a top-level pointer, a local `ref` binding's own
    outer place set, a built-in value aggregate, or a by-value closure capture.
-   **Preserved static qualifier:** The fallback keeps the expression's
    typecheck-pass static qualifier: mutable, always-const, `shared`, or
    const-preserving (when combining mutable flow-sensitive and const-preserving
    inputs).

For example:

```carbon
fn F[^A](p: ^A i32*) -> ^A i32*;

fn Example(ref x: i32) {
  // `p`'s outermost pointer place set is omitted and flow-sensitive.
  var p: i32* = &x;

  // `F` returns a pointer whose place set derives from `p`'s flow-sensitive
  // state, so `q` gets an omitted flow-sensitive place set checked in the
  // flow-check pass.
  var q: auto = F(p);
}
```

If falling back to flow-sensitive tracking would place an unknown place set in
a non-widenable position -- such as behind an indirection (`var pp: auto = &p;`
or `let ref r: auto = p;` on flow-sensitive `p`) or inside an invariant
parameterized class -- the typecheck pass rejects the `auto` declaration, and
the developer writes an explicit static type instead.

Terse `=>` functions (both named local functions and lambdas) follow the same
two-pass split when inferring their return extended type
([terse `=>` returns](places.md#terse--returns)):

-   **By-value captures:** Capturing a flow-sensitive local pointer by value
    (such as `var p: i32* = &i; fn DerefP[p]() => *p;` or
    `let f: auto = fn [p] => *p;`) allocates an independent flow-sensitive
    slot. The typecheck pass infers the non-safety core of `Core.ExtType`
    (`ref i32`), and the flow-check pass tracks the captured return place set
    (`^i`) flow-sensitively.
-   **By-`ref` captures:** The typecheck pass rejects capturing a local whose
    type carries an omitted place set by `ref` (`[ref p]`, `[const ref p]`).
    Capturing a `let ref` binding whose referent type has no omitted place sets
    is allowed and forwards only its outer `ref` place set.

> **Open question:** If overloading on optional safety components proves rare,
> should `auto` deduce a flow-sensitive type instead? Alternatively, Carbon
> could provide separate static and flow-sensitive spellings of `auto` so its
> behavior does not depend on earlier code and developers can name unwritable
> types without forcing static place sets.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
