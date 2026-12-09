# Safety Unit No. 26: initialized and unformed state

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

Initialized and unformed state is described in accepted
[proposal \#257: "Initialization of memory and variables"](https://github.com/carbon-language/carbon-lang/pull/257)
and pending
[proposal \#7640 Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)
(replacing closed \#5913).

&nbsp;

[Safety unit \#25](safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
introduces the hybrid approach to memory safety adopted in
[proposal \#8118](/proposals/p008118-memory-safety-intro.md).

## **Proposal**

Following the approach from
[safety unit \#25](https://docs.google.com/document/u/0/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit)
we define:

-   one bit of flow-sensitive state describing an object as either "definitely
    initialized" or "maybe unformed"
    -   **Open question:** Whether to track 2 states or 3 states (adding
        "definitely unformed" / "uninitialized", as listed in
        [Safety README](../README.md#initialization-safety)) is being decided in
        [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424).
        A related open question is whether to allow omitting the initializer
        (`var x: T;`) for types with neither an unformed state nor a default
        constructor when the code definitely initializes from a
        never-initialized state. See
        [decisions/initialization.md](../decisions/initialization.md).
-   the `MaybeUnformed(T)` type from
    [proposal \#7640 Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640).
-   two
    [safety effects](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0)
    that can be placed on a function signature:
    -   `[[init(^A)]]`: the function will definitely initialize all of the
        places in `^A`.
        -   Note that initializing a place in `^A` is generally not
            sufficient to say that all the places in `^A` are definitely
            initialized. So this will only generally make sense for place
            sets that correspond to a single place, like you get from a
            `ref` parameter.
        -   An `[[init]]` effect on an interface method _must_ be matched on
            its implementation.
        -   An `[[init]]` effect on an implementation does not need to be
            reflected on the interface's declaration.
        -   The initialization could be gated by a condition such as
            "success return", if so indicated in the function's effect
            specification (see open alternative-return and error-return notes in
            [decisions/safety_effects.md](../decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).
    -   `[[move_from(^A)]]`: the function may move from a place in `^A`.
        -   Note that the possibility of moving from any place in `^A` is
            sufficient to say the place set has places that may be unformed.
        -   A `[[move_from]]` effect on an interface method allows but
            doesn't require the corresponding effect to be matched on its
            implementation.
        -   A `[[move_from]]` effect on an implementation must be matched on
            the interface's declaration.
        -   This effect is required if it moves from a place in `^A`, even
            if that place has type `MaybeUnformed(T)` (see
            [the section on moving from an object with type `MaybeUnformed(T)`](#moving-from-an-object-with-type-maybeunformedt)).

&nbsp;

A local variable declared without an initializer (`var x: T;`) is initialized by
way of `(T as Core.Default).Op()` and starts "definitely initialized" if `T`
implements `Core.Default`; otherwise, if `T` implements `Core.UnformedInit`, it
is initialized by way of `(T as Core.UnformedInit).Op()` and starts "maybe
unformed" (otherwise the declaration is an error; see
[issue #6739](../issues/i006739-default-initialization.md)). Once "maybe
unformed", it becomes "definitely initialized" when initialized with a
non-`MaybeUnformed` value, or when calling a function with an `[[init]]` effect
that contains its place. It becomes "maybe unformed" when moved from (using some
future `~` operator) or after calling a function with a `[[move_from]]` effect
that overlaps its place. _(Per the
[2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
Carbon will need non-destructive move in addition to destructive move for the
long tail of C++ types until migrated to Carbon; move operations putting
non-destructively moved-from objects into unformed state are deferred to
follow-up proposals after
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) — see
[decisions/initialization.md](../decisions/initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop).)_

&nbsp;

There are adapter (same representation, so preserving category) conversions
between `T` and `MaybeUnformed(T)`. The `T` \-\> `MaybeUnformed(T)` conversion
is implicit and always allowed, and is in fact required when performing any
operation on an object with the "maybe unformed" flow-sensitive state. The
`MaybeUnformed(T)` \-\> `T` conversion is implicit for an object with the
"definitely initialized" flow-sensitive state, otherwise it is an explicit
`unsafe as` conversion.

### **Example**

(from
[12-08-2025 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx))

```carbon
fn DoesInit(ref i: MaybeUnformed(i32)) [[init(^i)]];

fn MovesFrom(ref i: i32) [[move_from(^i)]];

fn Run() {
  var i: i32;
  // ❌ Error: not initialized
  i += 1;
  if (RandomBool()) { i = 0; }
  // ❌ Error: maybe not initialized
  i += 1;
  DoesInit(ref i);
  // ✅ Ok, definitely initialized
  i += 1;
  MovesFrom(ref i);
  // ❌ Error: maybe not initialized
  i += 1;
}

fn LoopInvalidates() {
  var i: i32 = 1;
  // Note: on the loop back-edge after `MovesFrom(ref i)`, `while (i < 5)`
  // already reads maybe-unformed `i` before `i += 1;`.
  while (i < 5) {
    // ❌ Error: maybe not initialized
    i += 1;
    MovesFrom(ref i);
  }
}
```

&nbsp;

## **Details**

### **Class fields with type `T`**

A field of type `T` (not `MaybeUnformed(T)`) must be formed when accessed unless
we have local flow-sensitive context that is tracking that it isn't. We can
temporarily make the field unformed as long as no other code sees it with type
`T`. Which means it needs to be formed before a call to another function that
has transitive access to it with type `T` or before the function returns. It can
be moved from as long as it is reinitialized before one of those two things
happens. Note, this was discussed in
[\#typesystem on 12-02-2025](https://discord.com/channels/655572317891461132/708431657849585705/1445483963152990218).

&nbsp;

This is part of the general approach of
[safety unit \#25](https://docs.google.com/document/u/0/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit)
where types carry invariant state and capabilities, and that invariant must be
maintained for the sake of any code that doesn't have visibility that it is
being temporarily violated.

&nbsp;

Example from
[12-08-2025 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx)
_(for brevity, `PairOfPointers` omits the explicit place-set parameter required
for non-owning pointer fields per
[safety unit 28](safety_28_type_equality_and_place_sets.md) and
[safety unit 33](safety_33_place_set_parameter_declarations.md))_:

```carbon
class PairOfPointers {
  // Note: non-owning pointer fields require an explicit place-set parameter
  // (omitted here for brevity; see safety units 28 and 33).
  // Not a `MaybeUnformed` type
  var a: i32*;
  var b: i32*;
}

fn Swap(ref p: PairOfPointers) {
  var q: i32* = ~p.a;
  p.a = ~p.b;

  // ❌ G(...);  Error: G() might see p.b in a moved-from state but its type
  //              is i32* not MaybeUnformed(i32*).
  // (We're not sure if G needs a parameter that can transitively reference `p`
  // to be an error or if global ability to find `p.b` would be possible
  // without `unsafe` in a way that means this should be an error regardless.)

  p.b = ~q;
  // ✅ All Ok. Nothing can observe p.a or p.b in a moved-from state, since
  // `p` is not in a `shared` place (not accessible across threads).
}
```

&nbsp;

### **Class fields with type `MaybeUnformed(T)`**

If objects of a type can be observed as having fields in an unformed state
outside of
[the narrow exception allowed when they have type `T`](#class-fields-with-type-t),
they should instead be declared with type `MaybeUnformed(T)`.

&nbsp;

Example from
[12-08-2025 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx):

&nbsp;

```carbon
class ArrayOfSizeAtMost2 {
  // In the range [0, 2]
  var size: i32;
  // Dynamic (unchecked) invariant:
  // * data elements in [0, size) are formed
  // * data elements in [size, 2) are unformed
  var data: array(MaybeUnformed(i32), 2);

  fn Get(self, i: i32) -> Optional(i32) {
    if (i < self.size and i >= 0) {
      // Unsafe cast required to use as formed.
      return .Some(self.data[i] unsafe as i32);
    }
    return .None;
  }
}
```

&nbsp;

### **Moving from an object with type `MaybeUnformed(T)`**

An object with type `MaybeUnformed(T)` may be passed an object that is
initialized. In fact, it could have declared type `T`, since there is an
implicit conversion from `T` to `MaybeUnformed(T)`. That object will need to be
treated as maybe unformed if it is destructively moved from, so the
`[[move_from]]` effect must be marked even for parameters with declared type
`MaybeUnformed(T)`.

&nbsp;

Example from
[12-08-2025 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx):

&nbsp;

```carbon
fn G(var i: i32) {}

// [[move_from]] is required, even for objects with a `MaybeUnformed` type.
fn F(ref i: MaybeUnformed(i32)) [[move_from(^i)]] {
  G(~(i unsafe as i32));
  // Without unsafe, something like:
  //   - The place set of ^x is the same as ^i, and we moved from ^x so the place
  //     set of ^i is affected, which should lead to requiring an effect.
  // if let ref x: i32 = i { G(~x); }
}

fn Run() {
  var i: i32 = 0;
  // Implicit cast to `ref MaybeUnformed(i32)` exists.
  F(ref i);
  // ❌ Error: maybe not initialized
  i += 1;
}
```

### **Raw-storage initialization and double-initialization**

Per the
[2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv):

-   **Double-initialization:** Initializing memory twice without first
    destroying it is **erroneous behavior** (not undefined behavior).
-   **Raw-storage initialization construct:** Initializing raw storage
    (including inline storage and container backing storage such as `Buf` in
    [safety unit 39](safety_39_ownership.md#buf)) uses a dedicated **statement /
    pattern operator** (placeholder
    `init(ref storage) = <initializing expression>;`, producing a `ref T`
    binding with implicit `ref` bindings like a `var` pattern, where the
    initializing expression can be a function or lambda call) rather than a
    function. Destroying raw storage calls the `Destroy` interface, and
    converting `ref Storage(T)` to `ref T` requires `unsafe as`.
-   **Open sub-questions:** Choosing a name other than `init` (to avoid two
    meanings of "initializing expression"), and whether to support the pattern
    operator in function parameters or return positions.

_(For rejected alternatives and rationale, see
[decisions/initialization.md](../decisions/initialization.md#raw-storage-initialization-and-double-initialization).)_

&nbsp;
