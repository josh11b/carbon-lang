# Safety: Alias tracking

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Goals](#goals)
-   [Overlap and default aliasing](#overlap-and-default-aliasing)
    -   [Deep versus shallow non-overlap](#deep-versus-shallow-non-overlap)
    -   [Call-site initialization and ownership transfer for `var` parameters](#call-site-initialization-and-ownership-transfer-for-var-parameters)
    -   [Overlap constraints](#overlap-constraints)
-   [Variance and implicit conversions](#variance-and-implicit-conversions)
-   [Two-pass place-set deduction](#two-pass-place-set-deduction)
    -   [Permitted flow-sensitive place-set positions](#permitted-flow-sensitive-place-set-positions)
    -   [Typecheck pass](#typecheck-pass)
    -   [Flow-check pass](#flow-check-pass)
    -   [Freezing flow-sensitive locals while aliased](#freezing-flow-sensitive-locals-while-aliased)
    -   [Forbidden unions in parameters](#forbidden-unions-in-parameters)
-   [`impl` selection and `Core.ImplicitAs`](#impl-selection-and-coreimplicitas)
-   [Assignment rules](#assignment-rules)
    -   [Static pointer assignment](#static-pointer-assignment)
    -   [Flow-sensitive local assignment and overwrite contracts](#flow-sensitive-local-assignment-and-overwrite-contracts)
    -   [Non-singleton place-set updates](#non-singleton-place-set-updates)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Alias tracking is how the compiler determines which pointers and references may
refer to which [places](places.md). Each pointer and reference has a single
optional [place-set parameter](places.md#place-sets-in-types). In a function
signature, omitted place sets default to `^default`, and everything in
`^default` may alias, as in C++. Signatures narrow that default with named
place-set parameters and overlap constraints. At each call, the compiler deduces
the smallest place sets that satisfy the signature: first from static place sets
during the typecheck pass, then from flow-sensitive place sets in the flow-check
pass.

## Goals

Alias tracking supports two core requirements:

-   Multiple pointers or `ref` bindings may alias and mutate the same object,
    preserving common C++ patterns without requiring exclusive mutable
    references everywhere.
-   Whenever an object is immutably borrowed by a
    [value acquisition](/docs/design/values.md#value-acquisition) (see
    [mutability, const, and value acquisition](mutability.md)) or invalidated by
    an effect (see [temporal safety](temporal_safety.md)), the compiler
    identifies every pointer or reference whose place set may overlap it.

> **Open question:** How should Carbon's runtime semantics relate to Rust's
> operational model (such as Tree Borrows) for
> [Rust interoperability](rust_interop.md#future-work)? Safe Carbon and safe
> Rust are statically incomparable (each accepts safe patterns the other
> rejects), and Carbon's compile-time place-set rules are erased before
> lowering. At the boundary, safe cross-boundary executions observed by Rust
> must remain defined under Rust's aliasing model, while whether Carbon avoids
> Carbon-side aliasing or pointer-validity undefined behavior across all
> boundary-valid executions defined under Rust's operational model -- or
> instead restricts which APIs may safely cross the boundary -- remains open.

## Overlap and default aliasing

Two place sets `^X` and `^Y` _overlap_ when a place in `^X` is a prefix of a
place in `^Y` (or the other way around), separated only by field members or
`may_overlap owned` place sets (defined in [ownership](ownership.md)). This
holds even when `^X` and `^Y` have different types: Carbon does not use
place-set types to infer non-overlap or filter `.any` reachability sets,
because adapters, sum types, C++ unions, C++ casts, and `unsafe` code make
type-based non-overlap unreliable and avoiding it limits how violated
assumptions about unsafe code escalate into undefined behavior. For example,
`^a.b` and `^a.b.c` overlap when `c` is a field or a `may_overlap owned` place
set, whereas `^a.b` and `^a.b.Elt` do not overlap when `Elt` is a `disjoint
owned` heap allocation.

Unannotated parameters use `^default`, so omitted place sets in a signature may
alias:

```cpp
// C++
void F(int*, int*);
F(p, p);  // ✅
```

```carbon
// Carbon
fn F(_: i32*, _: i32*);
F(p, p);  // ✅ Both parameters use `^default`.
```

Two use cases motivate a default that allows maximum aliasing. For C++
interoperability, Carbon accepts any call to a C++ function that a C++ caller
could make in [permissive mode](cpp_interop.md#permissive-mode) (strict Carbon
applies a reference-aliasing heuristic when
[calling C++](cpp_interop.md#parameter-aliasing)), and allowing aliasing by
default lets correct C++ code run without undefined behavior from assumed
non-aliasing (whereas Rust assumes non-aliasing by default and requires
`UnsafeCell` to opt out). For migration from unsafe
code, the compiler reports in the function's definition exactly which aliasing
that definition cannot safely permit; adding only those constraints gives the
function the widest contract its definition can accept.

By default, `^A` and `^B` may overlap if one contains the other or both belong
to a common place set `^C` (including `^default`). Two parameter categories
narrow this default:

-   A value parameter's place `^x` (and its single-owned copy-depth storage) is
    disjoint from mutable place-set parameters while still allowed to overlap
    non-mutable place sets in `^default` (its external place sets remain
    unrestricted; see
    [parameter binding categories](places.md#parameter-binding-categories)).
-   An unannotated `var x: T` parameter is _shallowly_ disjoint:
    -   **Inline storage is disjoint:** `^x` itself and its inline subobjects
        (direct fields, tuple elements, `Core.Array(T, N).Elts`,
        `extend base:` subobjects, and inline `may_overlap owned` places,
        stopping before any `disjoint owned` hop) are disjoint from all other
        parameter place sets.
    -   **Indirect and external storage joins `^default`:** Transitively
        reachable `disjoint owned` storage in `^x.owned.any` (excluding
        explicitly named `[abstract ^Q]` parameters, with `shared` `Core.Arc`
        `^Q` following `shared` overlap) and `x`'s erased external place sets
        belong to `^default` and may overlap other parameters in `^default`.
        Mutable places in `^x.any` remain disjoint from immutably borrowed
        value parameters.

Distinct place-set parameters default to being disjoint; explicit
`[[may_overlap]]` and `[[^A <= ^B]]` constraints override this default.

### Deep versus shallow non-overlap

Distinct place-set parameters (`^A` and `^B`) and
[bare `^`](places.md#disjoint--and-overlapping-any-in-parameters) require _deep_
non-overlap: `^A.any` is disjoint from `^B.any`, covering fields, `owned` place
sets, and [erased external](places.md#erased-external-place-sets-and-xany) place
sets while excluding external place sets separately named or defaulted in that
signature (at generic instantiation, erased external place sets in `^A.any` or
`^B.any` substitute the concrete arguments' external place sets before checking
non-overlap). Defaulting parameter markings to deep non-overlap matches
developers' usual intent and keeps common deep-exclusion signatures (including
`^ f: FT` on value parameters and `^ var x: T` on `var` parameters) concise.

In contrast, an explicit `[[disjoint(^A, ^B)]]` constraint asserts _shallow_
non-overlap between `^A` and `^B` themselves. Write
`[[disjoint(^A.any, ^B.any)]]` when a signature needs deep non-overlap between
two place sets that would otherwise overlap. Keeping explicit `[[disjoint]]`
shallow ensures the fallback annotation used when shorthand parameter markings
are not expressive enough can still express every relationship, including
shallow non-overlap.

### Call-site initialization and ownership transfer for `var` parameters

At a call site, evaluating an argument expression `expr` for a `var x: T`
parameter initializes a fresh call-local temporary place `^x_tmp` (disjoint from
all caller locals and other parameter slots, along with `^x_tmp`'s inline
subobjects before any `disjoint owned` hop) before the compiler checks callee
preconditions, aliasing and borrow constraints, and call effects:

-   **Moves (`~src`, `Core.Move.Op`, or a call declaring
    `move(^src, ^return`...`)`):** Relocating `src` invalidates `^src`, its
    inline subobjects (direct fields, tuple elements, `Core.Array(T, N).Elts`,
    `extend base:` subobjects, and inline `may_overlap owned` storage), and
    every pointer into `^src` itself or those inline subobjects. At the same
    time, it transfers every transitively reachable `disjoint owned` subtree
    crossing those inline subobjects into `^x_tmp` or its matching target
    subobject -- for example, `^opt.Elt.Elt.any` for
    `Core.Optional(Core.Box(i32))`, `^m.Elt.Elt.any` for
    `Core.MaybeUnformed(Core.Box(i32))`, and conservatively `^src.owned.any`
    for symbolic types. This transfer updates **all live bindings and all
    already-evaluated earlier argument temporaries of the enclosing call**:
    -   **Unfrozen flow-sensitive slots:** Examine every constituent `^p`
        overlapping a transferred `disjoint owned` subtree `^src_sub` of `^src`
        in any _unfrozen_
        [permitted flow-sensitive slot](#permitted-flow-sensitive-place-set-positions)
        (including local `ref`s, value aggregates, by-value closure captures,
        and flow-sensitive earlier argument temporaries). Replace `^p` with
        `^x_tmp`'s matching target subtree **if and only if** `^src` is a
        statically known singleton and `^p <= ^src_sub` is statically proven;
        otherwise widen the slot with `^x_tmp`'s matching target subtree.
        (Pointers into `^src` itself or its inline subobjects are invalidated;
        other unrelated slots remain unchanged.)
    -   **Fixed and _frozen_ unowned handles:** Invalidate every live fixed or
        _frozen_ unowned handle (fixed pointers,
        [frozen flow-sensitive slots](#freezing-flow-sensitive-locals-while-aliased),
        static `ref`s, non-copying values, wrappers, views, or closures
        carrying overlapping unowned external place-set arguments, and
        non-flow-sensitive earlier argument temporaries) whose place set
        overlaps the transferred storage without covering `^x_tmp`.
-   **Conditional transfers (`mix(^S, ^return`...`)`):** Widen every overlapping
    unfrozen permitted flow-sensitive slot (across live bindings and
    already-evaluated earlier argument temporaries) to include `^x_tmp`'s
    corresponding owned place set, and invalidate non-covering fixed and frozen
    handles.
-   **Symbolic-`T` erased external and `unsafe owned` retention:**
    -   Whenever an initializing expression, call return (including
        `Core.Copy.Op`, container accessors, and constructors such as
        `Core.Box(T).Make`), or local `var` produces a value whose type
        contains a symbolic type parameter or associated type `T`, concrete
        single-owning layers allocate fresh storage while erased external and
        erased `unsafe owned` (`Core.Rc` / `Core.Arc`) place sets come from the
        producing call's return place-set specification. That specification
        retains inputs' external, erased external, and `Core.Rc` / `Core.Arc`
        sets per
        [`^default.any` return rules](places.md#defaultany-and-return-exclusions),
        plus `T`'s type-level erased sets for zero-argument operations such as
        `Core.Default.Op()`. Local variables retain those sets across their
        lifetime.
    -   Concrete `Core.Copy` deep-copies single-owning layers into fresh
        disjoint storage while preserving any concrete `unsafe owned ^Q` and
        external place sets from the type.
-   **Aggregates, sum constructors, branches, and conversions:** Struct, tuple,
    and array literals, sum constructors (`.Some(e)`), and built-in conversions
    from `T` to `Core.MaybeUnformed(T)` transfer subexpressions into `^x_tmp`'s
    corresponding inline subobjects; `if`/`else` expressions union both
    branches; explicit or implicit conversions propagate their declared `move`,
    `mix`, or return place sets.
-   **Call-entry checks:** Deep non-overlap (`^ var x`, bare `^` or distinct
    `^A` on another parameter, `[[disjoint]]`), immutable-borrow checks, and
    `[[uses]]` validity checks evaluate against `^x_tmp.any`, substituting
    flow-sensitive pointer place sets in the flow-check pass.
-   **Scoped implied return destruction:** Explicitly declared effects (such as
    `move(^x, ^return)`) apply before `var x`'s implied return destruction.
    That implied destruction emits `invalidate` on `^x_tmp` (its local slot and
    inline subobjects) and on unmoved single-owned `disjoint owned` storage,
    excluding erased external place sets. Callees that destroy external-owner
    `Core.DestroyPrimitive` types or `Core.Rc` / `Core.Arc` `^Q` on return
    declare those effects explicitly, so non-destroying constructors and
    containers (such as `Core.Box.Make` and `Core.Buf.PushBack`) do not
    spuriously invalidate caller-owned or `Core.Rc` storage.

### Overlap constraints

Three trailing input constraints (using placeholder `[[`...`]]` delimiters,
separate from trailing [safety effects](safety_effects.md)) override the
aliasing defaults:

-   `[[may_overlap(^A, ^B)]]` allows `^A` and `^B` to overlap while keeping
    their place sets separate in the signature, so one generic type or function
    handles both overlapping and disjoint callers (preserving distinct return
    place sets without duplicating APIs or forcing widening casts). Whenever
    `^A` may overlap `^B`, overlap closes under member and prefix projection
    (for example, single-owner `^A.Elt` and `^B.Elt` -- and subobject owned
    members when one place is a field-prefix of the other -- may overlap as
    well), and `[[may_overlap]]` never permits a mutable place set to overlap
    an immutably borrowed non-copying value parameter.
-   `[[disjoint(^A, ^B)]]` requires `^A` and `^B` to be shallowly disjoint, so
    the callee can mutate one without affecting the other.
-   `[[^A <= ^B]]` requires `^A` to be a subset of `^B`, so `^A` may overlap
    `^B` and anything disjoint from `^B` is also disjoint from `^A`. This
    constraint participates in deduction when the right-hand side is a bare
    deduced place-set parameter (`[[^LHS <= ^B]]` or `[[^LHS <= const ^B]]`);
    non-deduced or compound right-hand sides (`^E`, `^B.Elts`, `^B.any`,
    `^(B, C)`) are checked against the deduced values rather than driving
    deduction.

> **Open questions:**
>
> 1.  What final syntax should replace the placeholder `[[`...`]]` delimiters
>     for input overlap constraints (for example, a function-level `where`
>     clause)?
> 2.  Should `[[may_overlap(^A, ^B)]]` be _deep_ (`^A.any` may overlap `^B.any`,
>     with explicit `[[disjoint]]` subtracting -- directly canceling the deep
>     distinct-parameter default for asymmetric overlaps such as container plus
>     element or `Work(^C, ^S)`) or _shallow_ (symmetric with explicit
>     `[[disjoint(^A, ^B)]]`, relying on projection closure for owned members
>     and requiring `[[may_overlap(^A.any, ^B.any)]]` for deep overlap)?

## Variance and implicit conversions

[Implicit conversions](/docs/design/expressions/implicit_conversions.md) may
widen a place set only when widening cannot let code assign an address outside a
pointer's static place set:

```carbon
var a: T;
var b: T;
var p1: ^a T* = &a;
var p2: ^p1 (^a T*)* = &p1;

// ✅ Allowed: `^a` is a subset of `^(a, b)`.
p1 as ^(a, b) T*;

// ❌ Error: widening the inner place set would let code write `&b` into `p1`,
// violating `p1`'s static type `^a T*`.
p2 as ^p1 (^(a, b) T*)*;

// ✅ Allowed: target outer pointer `const ^p1` is always-const.
p2 as const ^p1 (^(a, b) T*)*;
```

For now, only pointer types are _variant_ (covariant) in their place-set
parameter, and only in a _covariant pointer position_ checked recursively on the
target type or parameter binding at every nesting depth:

-   A pointer's place set `^A` is covariant if and only if every enclosing layer
    is either a by-value context (a value expression, value parameter, `var`
    parameter, or member of a tuple, struct, or `array(T, N)` where
    component-wise implicit conversion is legal) or an **always-const** pointer
    or `ref` indirection (`[^M const]`, an enclosing `^M const` parameter,
    pointer `const ^M (`...`*)*` for an explicitly declared `[^M]`, an
    always-const local or return pointer `const ^x (`...`)*`, or a local
    `let const ref` binding).
-   Whenever any enclosing layer is mutable, **const-preserving** (`const ref`,
    `const ^M ref` for non-`const` `^M`, omitted `const (`...`*)*`, implicit
    `const ^M (`...`*)*`, `const ^any (`...`*)*`, or explicit const-preserving
    `^M (`...`*)*`), `shared`, a `call(`...`)` facet type, or a non-pointer
    parameterized class (`C(^A)`, `Core.Optional(^A T*)`, `Core.Slice(^A T*)`,
    `Core.Rc(^A T*)`), inner pointer place sets are **invariant**.

Forbidding covariance behind const-preserving outer indirections prevents a
const-preserving return from handing back a mutable reference or pointer to a
widened inner pointer type (which would let callers store an out-of-scope or
always-const pointer into a narrower mutable variable). Starting with
invariance on non-pointer parameterized types likewise guarantees soundness from
the outset while leaving opt-in variance open to add later where expressivity
warrants it.

```carbon
fn F1(p: ^A i32*);                              // variant (`p` by value)
fn F1v(var p: ^A i32*);                         // variant (`var p` copies pointer by value)
fn F2(const ref p: ^A i32*);                    // invariant (`const ref` is const-preserving)
fn F2c[^M const, ^A](^M ref p: ^A i32*);        // variant (`^M` is always-const)
fn F3(p: const (^A i32*)*);                     // invariant (omitted `const*` is const-preserving)
fn F3c[^M, ^A](p: const ^M (^A i32*)*);         // variant (explicit `const ^M` is always-const)
fn F3d[^M const, ^A](p: ^M (^A i32*)*);         // variant (`^M` is always-const)
fn F4(ref p: ^A i32*);                          // invariant (mutable `ref`)
fn F5(p: (^A i32*)*);                           // invariant (mutable outer `*`)
fn F6(x: C(^A));                                // invariant (non-pointer parameterized class)
```

Argument place-set matching depends on whether the parameter position is
variant or invariant:

-   **Variant position:** An explicit `^A` requires the argument's place set
    `^B` to satisfy `^B <= ^A`, and an omitted `^default` requires
    `^B <= ^default`. Omitting the place set on a top-level pointer parameter
    (`p: i32*`, `p: const i32*`, `var p: i32*`, or `var p: const i32*`)
    introduces `^*p <= ^default` and requires `^B <= ^*p`; `^*p` is
    always-const for writable `var p: const i32*`, const-preserving for
    non-writable `p: const i32*`, and mutable for bare `i32*`.
-   **Invariant position:** An explicit `^A` requires `^B == ^A`. Omitting the
    place set introduces a fresh parameter bounded by `^default` and equates it
    to `^B`: `^*p <= ^default` for `ref p: i32*` or `const ref p: i32*`, or
    `^_1 <= ^default` for `ref s: Core.Slice(i32)` or
    `var s: Core.Slice(const i32)`. When omitted `const` appears in a writable
    parameter position, that fresh parameter is always-const.

An always-const place-set parameter cannot satisfy a mutable type-parameter
constraint. For example, given
[`RingQueue(^Elt mutable of T: type)`](places.md#explicit-place-set-parameters-and-arguments),
`fn G[^A const](x: RingQueue(^A u8))` is rejected. A mutable place-set
parameter satisfies always-const, const-preserving, or mutable constraints
(passing `^A` to a class parameter declared `const` such as `Core.Str(^A)`
normalizes the argument to `const ^A`).

An explicitly declared unannotated deduced `[^A]` -- or an implicit `^A` in an
`impl` header -- promotes to mutable across the entire signature and body when
either of the following holds:

-   `^A` appears directly in a mutable-constrained signature position (for
    example, `fn G[^A](ref x: RingQueue(^A u8))`, so `RingQueue(^A u8)` is
    usable in locals and method calls inside `G`'s body).
-   `^A`'s contributing parameters include at least one mutable `^A ref`
    contributor and zero const-preserving contributors.

Explicit `[^A const]` parameters and enclosing `class` or `impl` parameters
referenced inside a method never promote. Implicitly introduced `^A` in `fn`
parameter lists instead resolves its mutability once from its parameter uses
(see
[implicit introduction on first use](places.md#implicit-introduction-on-first-use)).
Otherwise, a const-preserving parameter satisfies only always-const or
const-preserving constraints, and inside a function or `impl` body an
always-const or const-preserving place set never converts to mutable (see
[two-type checking and `impl` lookup](mutability.md#two-type-checking-and-impl-lookup)).

Deduction never strips constness from an always-const argument to satisfy a
mutable or const-preserving parameter:

-   An invariant `const`-wrapped position (`Core.Str(^A)`, `Core.View(^A T)`,
    or `Core.Slice(const ^A T)`) only ever sees always-const arguments and
    cannot deduce a mutable `^A`; a signature where mutable `^A` appears only
    in such positions (with no mutable deduction-driving `<=` source -- for
    example, `fn Bad[^A](s: Core.Str(^A)) -> RingQueue(^A char)`) is
    ill-formed.
-   In a covariant `const ^A T*` parameter position:
    -   When `^A` is _fixed_ to `^F` (or `^A`'s deduced non-`const` place set
        `^B` already covers `arg_ps`), the compiler checks `arg_ps <= const ^F`
        (or `const ^B`) regardless of parameter order. Thus
        `const ^v1 <= const ^v1` succeeds without downgrading mutable `^v1`.
    -   When widening an unfixed `^A` beyond `^B`, `const ^A T*` contributes
        `arg_ps` with `arg_ps`'s own mutability and never strips `const`. A
        mutable `&v2` contributes mutable `^v2`; an always-const `const ^E`
        contributes always-const `const ^E`, which makes a deduced
        const-preserving `^A` always-const and rejects the call when `^A` (or
        an expanded invariant flow-sensitive local) is mutable.
-   When `^A` is mutable, `const ^A ref x` likewise requires a mutable argument
    at the call site (`^x <= ^A` rejects always-const arguments because
    always-const is not `<=` mutable), while keeping `^x` read-only
    (const-preserving) inside the body.

Because non-pointer parameterized classes remain invariant, safe bodies
returning views from narrower sources name explicit return place sets or call
explicit widening helpers such as `Core.Slice.AsConst` and `Core.Slice.Widen`.

## Two-pass place-set deduction

At each call or `impl` lookup, deduction finds the minimal place-set arguments
so unnecessary expansion never triggers spurious `disjoint` errors. Deduction
resolves both deduced place-set parameters and pointer place-set slots inside
deduced generic `type` parameters strictly from the called function's own
parameter list and `[[^LHS <= ^RHS]]` constraints, finalizing generic type
parameters before checking interface constraints. It reconciles differing
argument place sets in two ways: implicit widening conversions in variant
positions, and expanding flow-sensitive local place sets in the caller during
the flow-check pass.

Consistent with [flow sensitivity](flow_sensitivity.md), deduction runs in two
passes: the typecheck pass over static place sets, and the flow-check pass over
flow-sensitive locals.

### Permitted flow-sensitive place-set positions

Omitted (flow-sensitive) place sets are permitted only inside function bodies
on local declarations (`var`, `let`, `let ref`), `auto`-deduced local bindings,
and compiler-synthesized by-value closure captures (`[p]`, `[var q: auto = p]`,
and default `[let]`/`[var]` captures), and only in _widenable_ (covariant,
uniquely owned) positions of the binding's type:

-   An outermost pointer place set (`var p: i32* = &a;`, `var q: const i32* =
    &a;`, `let p: i32* = &a;`) or a local `ref` binding's own outermost
    reference place set (`let ref r: i32 = *p;`, `let ref r: ^a i32* = p;`)
    whose referent type carries no omitted place sets.
-   Recursively inside built-in value aggregates -- tuples `(T, U)`, structural
    structs `{.f: T}`, and `array(T, N)` (equivalently `Core.Array(T, N)`):
    tuple and struct elements track independent omitted slots, while
    `array(i32*, N)` tracks one shared element slot (initialized to `^none`
    when empty or uninitialized, widened on element writes `arr[i] = &c;` per
    [non-singleton place-set updates](#non-singleton-place-set-updates), and
    replaced only by whole-array assignment `arr = (&a, &a);`).
-   By-value closure captures, which allocate a fresh independent slot
    initialized from the captured variable's current flow-sensitive place set
    (unaffected by later reassignments to the outer local).

Every omitted slot fixes its static qualifier during the typecheck pass:
mutable for bare `T*` or `let ref`, always-const for `const T*` or
`let const ref`, `shared` for `shared T*` or `let shared ref`, and
const-preserving when deduced by `auto` from mixed mutable and const-preserving
arguments. Unformed flow-sensitive pointer slots start at `^none` (or
`const ^none` / `shared ^none`, matching empty `array(T, 0)`). Flow-check
widening never changes a slot's static qualifier, and omitted slots reject
`^unsafe` (requiring explicit `^unsafe T*` or static `auto`).

The typecheck pass rejects omitted flow-sensitive place sets in every other
position inside a function body (as well as on file-scope globals and `static`
class variables):

-   **Behind any indirection (`*` or `ref`):**
    -   Multi-level pointers: `var p: C()* = &x;`, `var pp: (i32*)* = &p1;`,
        `var pp: const (i32*)* = &p1;`, and `var pp: ^M (i32*)* = x;`.
    -   `ref` bindings whose referent type omits a place set:
        `let ref r: C() = x;` and `let ref r: i32* = p;`.
    -   All by-`ref` closure captures (`[ref p]`, `[const ref p]`, default
        `[ref]`) of a local whose type carries an omitted place set (such as
        `var p: i32*` or `var s: {.p: i32*}`). Capturing a `let ref` binding
        whose referent type carries no omitted place sets (such as
        `let ref r: i32 = b.Ref();`) forwards only its outer `ref` place set
        and remains allowed.
-   **Inside non-pointer parameterized classes and containers:** `var c: C()`,
    `var s: Core.Str()`, `var s: Core.Slice(i32)`, `var s: Core.Slice(i32*)`,
    `var v: Core.View(i32*)`, `var opt: Core.Optional(i32*)`,
    `var b: Core.Box(i32*)`, and `var r: Core.Rc(C())`. (Class parameters with
    a static default argument -- such as `Core.Rc(i32)` defaulting to
    `^DefaultRcPlaceSet` -- supply a static place set rather than an omitted
    flow-sensitive slot and remain valid.)
-   **Through `auto` deduction when any unknown slot lands in a non-widenable
    position:** `var pp: auto = &p;`, `let ref r: auto = p;`, and
    `let ref r: auto = s.p;` (for flow-sensitive `p` or `s: {.p: i32*}`),
    requiring an explicit static type instead.
-   **In expression-position types:** casts (`as` / `unsafe as`, such as
    `&x as C()*`), explicit generic type arguments (`F[C()](&x)`), qualified
    constructor types (`Core.Optional(i32*).Some(&a)`), `exttype(`...`)`, and
    `typeof(p)` / `exttypeof(p)` used in a non-widenable position.

### Typecheck pass

During the typecheck pass, each argument place set is either static (known) or
flow-sensitive (unknown). For each deduced place-set parameter -- and each
anonymous pointer place-set slot inside a deduced generic `type` parameter --
the compiler tracks a lower-bound place set and one of three states:

-   _at least_: the result includes this place set and may still grow.
-   _fixed_: the result is exactly this place set.
-   _unknown_: the result includes this place set, plus whatever a
    flow-sensitive argument adds in the flow-check pass.

Every deduced place-set parameter starts in state _at least_ with an empty
lower bound, an empty _const-bound_ set (recording static arguments from
covariant `const ^A` parameters and `[[^LHS <= const ^A]]` constraints), an
empty _const-eq_ set (recording static arguments from invariant `const`-wrapped
positions such as `Core.Str(^A)`, `Core.View(^A T)`, or
`Core.Slice(const ^A T)`), and a typecheck-pass static qualifier (clamped to
always-const for `[^A const]`). Tracking these sets keeps deduction independent
of parameter order.

**Deduced generic `type` parameters:** For each deduced (not explicitly
supplied) `type` parameter `T`, all arguments matching `T` must agree on `T`'s
non-place-set structure (ordinary non-place-set conversions such as `i32` to
`i64` or `Derived*` to `Base*` do not happen during `T` deduction) and on every
invariant non-pointer class place-set argument. Each pointer place-set position
inside `T` allocates an anonymous deduced slot resolved **outer-to-inner** by
pointer nesting depth:

-   At any invariant parameter occurrence of `T` (per
    [variance and implicit conversions](#variance-and-implicit-conversions)),
    every slot of `T` at every depth is invariant.
-   At any covariant parameter occurrence of `T`, outermost pointer slots (and
    pointer slots inside tuples, structs, and `array(U, N)`) are covariant;
    slots behind non-pointer parameterized classes, `call(`...`)` facet types,
    or `shared` pointers are invariant; and inner pointer slots behind
    enclosing pointer slots of `T` are covariant if and only if every enclosing
    pointer slot of `T` has finalized or static qualifier always-const.
    Deduction never invents a `const` downgrade when outer pointers are mutable
    or const-preserving.

**Parameter scan:** The compiler visits the explicit parameters (resolving
outer depths of each deduced `T` before inner depths). Compound parameter
place-set expressions built from deduced parameters (such as
`ref q: ^(A, A.Next) ListNode*` or `ref q: ^A.Next ListNode*`) do not drive
static deduction; they are checked after bare parameters and `<=` closure
finalize `^A`. For every bare parameter or generic `T` slot, the compiler
applies the first matching case (so the flow case takes precedence over the
invariant case):

-   _Flow case:_ If the argument's place set is flow-sensitive (or carries an
    _unknown_ place set from an earlier expression), mark the parameter or slot
    _unknown_ unless it is already _fixed_. In a covariant `const ^A` position,
    record the unknown argument's static qualifier as an unknown _const-bound_
    source (checking `shared` compatibility immediately); otherwise propagate
    its static qualifier directly:
    -   Mutable and const-preserving inputs combine to const-preserving; any
        non-mutable (always-const or const-preserving) non-`const` input
        rejects `[^A mutable]`, and any always-const non-`const` input makes an
        unconstrained parameter always-const.
    -   Mixing `shared` with non-`shared`, or passing `^unsafe` to a
        non-`maybe_unsafe` parameter, fails immediately.
    -   In a non-`const` invariant position, also record the argument's fixed
        static qualifier `Q_local`. Because flow-check expansion cannot change
        a local's static qualifier and invariant matching requires exact
        qualifier equality, reject immediately if:
        -   any variant sibling contributor or `<=` contributor forces a
            qualifier greater than `Q_local` (under mutable `<=`
            const-preserving `<=` always-const) or mismatched `shared`; or
        -   any other non-`const` invariant argument (a static argument fixing
            `^F`, or another flow-sensitive _unknown_ sibling recording
            `Q_local_2`) has a different static qualifier (`qual != Q_local` or
            mismatched `shared`).
-   _Invariant case:_ Otherwise, handle the argument by whether its position is
    `const`-wrapped:
    -   For an invariant `const`-wrapped position (`Core.Str(^A)`,
        `Core.View(^A T)`, or `Core.Slice(const ^A T)`), check
        `arg_ps == const ^F` if `^A` is _fixed_ to `^F`, and otherwise add
        `arg_ps` to `^A`'s _const-eq_ set.
    -   For a non-`const` invariant position, set the parameter or slot to
        `^F = arg_ps` and mark it _fixed_. Fail if an existing _fixed_ value
        differs, the lower bound is not `<= ^F`, any _const-eq_ entry fails
        `entry == const ^F`, any _const-bound_ entry fails
        `entry <= const ^F`, or `^F`'s qualifier does not exactly match any
        recorded `Q_local` (including `shared`).
-   _Variant case:_ Otherwise, for a covariant `const ^A` position, check
    `arg_ps <= const ^F` if `^A` is _fixed_ to `^F`, and otherwise add `arg_ps`
    to `^A`'s _const-bound_ set. For a non-`const` variant position, check
    `arg_ps <= ^F` when _fixed_, and otherwise union `arg_ps` into the lower
    bound.

**Subset (`<=`) closure and finalization:** After the parameter scan, finalize
all deduced generic `type` parameters' pointer slots outer-to-inner (anonymous
slots of `T` never appear on the right-hand side of `<=`). Next, close
iteratively over all deduction-driving subset constraints (`[[^LHS <= ^B]]` and
`[[^LHS <= const ^B]]` where `^B` is a bare deduced place-set parameter).
Explicitly declared `[^B]` may be deduced solely from `<=` constraints;
desugared `<= ^default` constraints instead populate `^default`'s
per-constituent set (see
[erased external place sets and `^x.any`](places.md#erased-external-place-sets-and-xany)).

-   **Evaluating `^LHS`:** Substitute each deduced `T`'s widened pointer slots
    into `^x.any` and `^default.any`, apply member-qualifier rules
    (`Core.CppCompat.Const` is always-const, `Core.Rc.owned` is mutable, and
    `Core.Arc.owned` is `shared`), and narrow `.any` on `^LHS` using target
    qualifier always-const for `[[^LHS <= const ^B]]` and `^B`'s resolved
    (declared or promoted) mutability for `[[^LHS <= ^B]]`.
-   **Propagating `[[^LHS <= ^B]]`:** Always enforce `[^B mutable]`, `Q_local`,
    `shared`, and `^unsafe` compatibility:
    -   For `^LHS`'s statically known part `^K`, check `^K <= ^F` immediately
        when `^B` is _fixed_ to `^F`; otherwise union `^K` into `^B`'s lower
        bound (normalizing to `const` for `[^B const]`).
    -   If `^LHS` depends on an _unknown_ parameter, check `^LHS`'s static
        qualifier against `^F`'s qualifier immediately when `^B` is _fixed_ to
        `^F`; otherwise mark `^B` _unknown_ and propagate `^LHS`'s static
        qualifier into `^B` (clamping `[^B const]` to always-const).
-   **Propagating `[[^LHS <= const ^B]]`:** Check `^K <= const ^F` when `^B` is
    _fixed_ to `^F`; otherwise add `^K` to `^B`'s _const-bound_ set, and if
    `^LHS` depends on an _unknown_ parameter, mark unfixed `^B` _unknown_ and
    record `^LHS`'s static qualifier as an unknown _const-bound_ source
    (checking `shared` compatibility immediately).
-   **Resolving _const-bound_ and _const-eq_:**
    1.  Alternate `<=` closure with a lockstep _const-bound_ sweep across all
        _at least_ parameters until neither changes: every _at least_ parameter
        `^X` snapshots its current lower bound `^B_snap` simultaneously, then
        unions each _const-bound_ entry `e` not satisfying
        `e <= const ^B_snap` with `e`'s own mutability (rejecting any
        non-mutable `e` on `[^X mutable]`). Holding `^B_snap` fixed across the
        sweep keeps deduction independent of parameter order when multiple
        covariant `const ^X` arguments appear.
    2.  Once that inner fixed point stabilizes, resolve _const-eq_ on each
        _at least_ parameter `^X` with lower bound `^L`: all _const-eq_ entries
        must equal a single always-const `^C`. Keep `^L` when
        `const ^L == ^C`, set `^X` to `^C` when `^L <= ^C` and `^X` is
        non-mutable, and fail otherwise.
    3.  If step 2 grows any parameter, repeat from step 1.
-   **Qualifiers on _unknown_ parameters:**
    -   Eagerly reject conflicting _const-eq_ entries (`^C1 != ^C2`) or a
        statically known lower bound `^L` that is not `<= ^C`.
    -   If `^X` is `[^X mutable]` or has an invariant mutable flow-sensitive
        contributor, keep `^X` mutable and check coverage in the flow-check
        pass.
    -   Otherwise, if any of the following is present -- an uncovered
        always-const _const-bound_ entry, an unknown always-const _const-bound_
        source (from covariant `const ^X` parameters or
        `[[^LHS <= const ^X]]`), or a _const-eq_ entry `^C` not equal to
        `const ^L` -- set `^X`'s typecheck-pass static qualifier to
        always-const (except when `Q_local` is const-preserving, which stays
        const-preserving and verifies coverage in the flow-check pass).
    -   Otherwise, any uncovered or unknown const-preserving _const-bound_
        source upgrades a mutable `^X` to const-preserving.
    -   Propagate all resulting static qualifiers along `<=`.
-   **Cyclic projection widening:** Expand concrete `alias` declarations first
    to detect repeated enclosing concrete types, then apply the matching
    widening rule while preserving the repeating path's qualifier:
    -   **Concrete type cycles:** Whenever `<=` closure expands a path that
        repeats an enclosing concrete type `C_rep`, widen it to the
        [infinite regular place set](places.md#infinite-regular-place-sets)
        `^p.any.(as C_tail).M`. Here `^p` is the entry prefix at the first
        occurrence of `C_rep`, and `(as C_tail).M` preserves the trailing
        projection step's concrete receiver type `C_tail` and member or `alias`
        suffix `M` (so mutual cycles from `A` to `B` to `A` yield well-typed
        `^x.any.(as B).Back`, and multi-branch aliases such as `TreeNode.Left`
        and `TreeNode.Right` keep distinct suffixes). Collapse
        `^p.any.`...`.(as C2).M2` to `^p.any.(as C2).M2`.
    -   **Parameterized associated place-set cycles:** For unexpanded cycles
        `^p.`...`.(I(`...`).M)`..., widen to `^p.any` unioned with `.any` of:
        -   every direct place-set argument of `I` (such as `Linked(^E)`);
        -   every concrete type-level external and `unsafe owned` place set
            occurring in `I`'s type arguments (including partially symbolic
            type arguments) -- covering concrete external arguments (such as
            `LinkedWith(^E T*)`) and concrete `unsafe owned` place sets
            (including `Core.Rc` / `Core.Arc` defaults, explicit
            `[abstract ^Q]`, and concrete wrapper types carrying `unsafe owned`
            fields); and
        -   the type-level erased external and `unsafe owned` place sets of
            every symbolic type parameter or unexpanded associated type in
            `I`'s type arguments (such as `U` in `LinkedWith(U)` --
            conservatively overlapping `^any` inside checked generic bodies and
            substituting the concrete type's external and `unsafe owned` `.any`
            sets at instantiation).
    -   **Fallback:** When no member suffix, interface place-set argument, or
        type argument applies, widen to `^p.any`.
    -   **Termination:** Because each call introduces finitely many roots,
        concrete types, symbolic type parameters, and projection suffixes,
        widening operates on a finite-height lattice and always terminates.

Finally, lock all remaining _at least_ parameters to _fixed_, validate
interface constraints on the finalized generic `type` parameters, and check
every statically checkable constraint: compound parameter place-set
expressions, overlap on known portions of `[[disjoint(^X, ^Y)]]`, and
check-only `<=` constraints (checking `^K <= ^RHS` when the right-hand side is
fixed, and static-qualifier compatibility whenever its qualifier is known).

```carbon
var a: i32 = 1;
var b: i32 = 2;
var p1: ^a i32* = &a;
var p2: ^b i32* = &b;
var p3: i32* = &a;  // flow-sensitive

fn F1[^X](q1: ^X i32*, q2: ^X i32*);
F1(p1, p2);  // ✅ `^X = ^(a, b)` (_fixed_).

fn F2[^X](ref q1: ^X i32*, q2: ^X i32*);
// ❌ Error: cannot expand _fixed_ `^X = ^a` by `^b`.
F2(ref p1, p2);
// ✅ Typecheck passes (`^X = ^a` _fixed_); flow-check validates `p3: ^a i32*`.
F2(ref p1, p3);

fn F3[^X, ^Y](q1: ^X i32*, q2: ^X i32*, q3: ^Y i32*) [[disjoint(^X, ^Y)]];
// ❌ Error: overlap on `^b` caught immediately in typecheck pass.
F3(p2, p3, p2);
// Typecheck passes (`^X` includes `^b`, _unknown_); flow-check rejects
// because `^X` widens to `^(a, b)` and overlaps `^Y = ^a`.
F3(p2, p3, p1);

fn Widen[^A, ^B](p: ^A i32*) [[^A <= ^B]] -> ^B i32* { return p; }
// Typecheck propagates _unknown_ from `^A` to `^B` along `^A <= ^B`;
// flow-check deduces `^B = ^a`.
var p4: auto = Widen(p3);  // ✅
```

### Flow-check pass

Once typechecking completes, the flow-check pass computes flow-sensitive local
place sets across the function body:

-   At control-flow joins where a local place set is valid on every incoming
    path, two unfrozen states union their incoming place sets (applying cyclic
    projection widening on loop back edges); joins involving a
    [frozen slot](#freezing-flow-sensitive-locals-while-aliased) follow the
    freeze-join rules below.

-   `impl` selections made in the typecheck pass stay fixed; the flow-check pass
    validates those selected `impl`s against the computed flow-sensitive place
    sets.

-   Deduction reruns on each call using concrete flow-sensitive values (with no
    _unknown_ state; parameters already _fixed_ in the typecheck pass stay
    _fixed_ and are checked against flow-sensitive arguments):
    -   In a covariant position, every flow-sensitive argument (including
        flow-sensitive pointer slots inside deduced generic `type` parameters
        `T`, resolved outer-to-inner before `<=` closure) uses the variant
        case.
    -   In an invariant position, **only** an _unfrozen_ expandable
        flow-sensitive local slot passed as a direct `ref` or `const ref`
        argument uses the variant case -- namely a local pointer or a direct
        field or element of a local built-in aggregate (`pair.0`, `s.p`, or
        `arr[i]` on local `array(T, N)`). Every other expression carrying a
        typecheck-pass _unknown_ place set in an invariant position --
        including a
        [frozen slot](#freezing-flow-sensitive-locals-while-aliased), an
        address-of expression `&p`, an arbitrary `ref`-returning call, or a
        temporary wrapper -- becomes _fixed_ to its concrete flow-check place
        set so aliased or non-expandable handles cannot widen silently.
    -   On a replacing `[[overwrites(self)]]` call targeting an _unfrozen_
        expandable slot (such as direct pointer assignment), deduction does not
        seed the target parameter from the local's stale pre-call places; when
        `Q_local` is always-const, it seeds `const ^none` so the deduced
        parameter stays always-const across other parameter and return uses
        (by way of `^(A, const none) == const ^A`). On a _frozen_ slot,
        `[[overwrites(self)]]` still seeds and fixes the parameter to the
        frozen place set `^S`.
    -   Close over `<=`, resolve lockstep _const-bound_ and _const-eq_ to a
        fixed point, and apply the same cyclic projection widening as in the
        typecheck pass. Any contributing always-const flow-sensitive slot
        (covariant or invariant, such as `array(const i32*, 0)` holding
        `const ^none`) retains its always-const qualifier, which normalizes the
        deduced parameter or slot to always-const under
        `^(A, const none) == const ^A` (matching the typecheck pass).

    ```carbon
    fn TwoRef[^X](ref y: ^X i32*, ref z: ^X i32*);

    var a: i32 = 1;
    var b: i32 = 2;
    var p1: ^a i32* = &a;
    var p2: i32* = &b;  // flow-sensitive, initially `^b`

    // Typecheck pass: `^X = ^a` (_fixed_).
    // Flow-check pass: ❌ Error: cannot expand _fixed_ `^X` by `p2`'s `^b`.
    TwoRef(ref p1, ref p2);
    ```

-   **Pre-call invariant expansion:** Apply the following steps to every
    _unfrozen_ expandable flow-sensitive local slot passed as a direct `ref` or
    const-preserving `const ref` argument in an invariant position -- whether
    bound to a bare deduced parameter `^X`, an invariant occurrence of a
    generic `type` parameter `T`, or a compound parameter expression built from
    deduced parameters (such as `^(A, A.Next)`):
    -   **Qualifier check:** Verify `qual(eval(param_ps)) <= Q_local`, with
        `shared` matching exactly and `^unsafe` forbidden. This rejects
        widening a statically mutable local to const-preserving or
        always-const, or a const-preserving local to always-const.
    -   **Replacement (`[[overwrites(self)]]`):** On a replacing
        `[[overwrites(self)]]` call targeting an unfrozen slot, skip the
        inclusion check and replace `local_ps` with `eval(param_ps)`, clamping
        to `const eval(param_ps)` when `Q_local` is always-const (and
        preserving mutable `eval(param_ps)` when `Q_local` is mutable or
        const-preserving).
    -   **Expansion (all other invariant calls):** Verify
        `local_ps <= eval(param_ps)` and expand `local_ps` to `eval(param_ps)`.
        Take the union if the same local appears in multiple invariant
        arguments of the same call, and apply cyclic projection widening if a
        projected path grows across iterations.

    By contrast, taking `&p` for an invariant pointer parameter freezes `p`
    instead of expanding it (see
    [freezing flow-sensitive locals while aliased](#freezing-flow-sensitive-locals-while-aliased)),
    and always-const covariant positions (`F2c`, `F3c`) widen the argument
    without expanding the local:

    ```carbon
    fn Assign[^X](y: ^X i32*, ref z: ^X i32*) {
      z = y;
    }

    var a: i32 = 1;
    var b: i32 = 2;
    var p1: ^a i32* = &a;
    var p2: i32* = &b;  // flow-sensitive, initially `^b`

    // Flow-check: `^X` widens to `^(a, b)`, so `p2`'s flow-sensitive place set
    // expands to `^(a, b)` before the call, matching `z`, while `p1` widens to
    // `^(a, b) i32*`. Assigning `p2 = p1` inside `Assign` is then sound.
    Assign(p1, ref p2);  // ✅
    ```

-   **Pre-call re-deduction fixed point:** Whenever invariant expansion changes
    any local place set, the update takes effect _before_ the call and call
    deduction (including `<=` closure) reruns until no local changes. Once that
    fixed point stabilizes, the compiler validates all constraints
    (`[[disjoint]]`, check-only `<=`, compound parameters) and selected
    `impl`s. Cyclic projected expansions -- such as `Loop2(ref p, ref p)` with
    `[[^A.Next <= ^B, may_overlap(^A, ^B)]]` or `Loop(ref p, ref p)` with
    `ref q: ^(A, A.Next) ListNode*` -- widen using the same finite-height
    infinite regular place-set rule as loop back edges
    (`^(n, n.any.(as ListNode).Next)`), guaranteeing termination.

    Updating only after the call would be unsound when the same variable
    appears in multiple arguments. For example, given `p: ^i T*`,
    flow-sensitive `q: T* = &j`, and:

    ```carbon
    fn F[T: type, ^A, ^B, ^C](
        a: const ^A T*, ref b: ^B T*, c: ^C T*, ref d: ^C T*)
        [[may_overlap(^A, ^C)]] [[may_overlap(^C, ^B)]];
    ```

    where `^B` and `^A` default to disjoint, calling `F(p, ref q, p, ref q)`
    must rerun deduction after `ref d` expands `q` to `^(i, j)`; otherwise `^B`
    would stay `^j` and miss that `d = c` inside `F` overwrites `b` with an
    alias of `*a`.

-   Every flow-sensitive place-set update (direct assignment, control-flow join,
    invariant flow-check expansion, or `move`/`mix` ownership transfer) must
    satisfy the
    [acyclicity restriction](places.md#destruction-order-globals-and-acyclicity),
    rejecting any update that creates ancestor/descendant self-containment for
    an unowned external argument or closes a dependency cycle containing any
    unowned or forward-declared edge (such as expanding a local aggregate
    `var o: {.p: const i32*, .x: buf(i32)}` to `^o.x.Elts`, or rewriting
    `o2: Outer(^o1.x.Elts)` into `Outer(^o2.x.Elts)` through `Swap`).

### Freezing flow-sensitive locals while aliased

Even though omitted inner place sets behind `*` and `ref` are forbidden, code
can still form an alias with an explicit static inner place set targeting a
flow-sensitive local (for example, `var pp: ^p (^a i32*)* = &p;`,
`let ref r: ^a i32* = p;`, `&s` on `var s: {.p: i32*}`, or an alias-returning
call). Allowing strong updates or flow-check widening on `p` while `pp` is live
would let `p` point outside `pp`'s static inner type, causing a use-after-free.

To keep aliases sound without whole-function inference, each omitted
flow-sensitive slot `^slot` (an outermost local pointer, a recursive field or
element slot inside a local tuple, struct, or `array(T, N)` /
`Core.Array(T, N)`, or a by-value closure capture slot) tracks whether it is
_unfrozen_ or _frozen_ at a static place set `^S`:

-   **Forward-flow freeze (`^S = ^P_in`):** A slot freezes at the flow-sensitive
    place set `^P_in` it already holds whenever any live handle other than the
    owning local binding itself carries a place set overlapping `^slot` --
    directly as a pointer or `ref` place set, as a non-copying value borrow of
    an enclosing aggregate, or nested anywhere in its type, closure captures,
    container elements, local-class captured fields (`^handle.any`), erased
    external place sets, or `.any` of a carried place set.
    -   **Freezing operations:**
        -   Address-of (`&p`, `&s`, `&s.p`, `&pair.0`, `&arr`, `&arr[i]`) and
            local `let ref` / `let const ref` bindings.
        -   Alias-returning calls (such as `ref`-returning forwarding helpers
            or slice views over local arrays): if the slot enters a direct
            `ref` call unfrozen with no overlapping live handle or sibling
            alias temporary, pre-call expansion runs first, and the slot
            freezes at the post-expansion set if the returned alias stays live.
        -   Calls storing an alias into an existing or widened handle (such as
            a `[[^x <= ^P]]` call widening a flow-sensitive out-parameter `out`
            to `^(p, q)`), or declaring/initializing overlap with a live handle
            whose place set already overlaps `^slot`.
        -   Transitive aliases carrying `^slot` inside their types or captures
            (`var ppp: ^pp (^p (^a i32*)*)* = &pp;`, `fn [pp] => **pp`, or
            `Core.Box(^p (^a i32*)*)`).
        -   Sibling argument temporaries evaluated before an enclosing call
            (such as passing `&p` or a `ref`-returning call result alongside
            `ref p` in any argument order).
    -   **Non-aliasing operations:** Copying a pointer by value
        (`var q: ^(a, b) i32* = p;`), capturing a pointer by value in a closure
        (`fn [p] => *p`), aliasing a disjoint sibling field (`&s.other`,
        `&pair.1`, or `&arr[0].p` leaving `arr[0].q` unfrozen), and direct
        expandable `ref` call arguments (`Assign(&b, ref p)`,
        `TwoRef(ref p, ref p)`) with no overlapping live handle or sibling
        alias temporary do not freeze the slot.
-   **Entry checking and explicit pre-widening:**
    -   **Invariant target position** (behind mutable `*`, const-preserving `*`,
        `shared *`, mutable `let ref`, or an invariant class such as
        `Core.Slice`): the typecheck pass checks exact static qualifier
        equality (`qual(slot) == qual(^T)` and exact `shared`), and the
        flow-check pass checks `^S == ^T`. Passing `&p` to an invariant pointer
        parameter fixes that parameter to `^S` rather than widening `p`. When
        code needs a wider frozen set, pre-widen explicitly
        (`p = p as ^S i32*;`, `s.p = s.p as ^S i32*;`, or
        `arr[0] = arr[0] as ^S i32*;`) or declare the local with a static place
        set (`var p: ^S i32* = &a;`).
    -   **Covariant target position** (where every enclosing layer is by-value
        or always-const): the typecheck pass checks `qual(slot) <= qual(^T)`
        (with exact `shared`), and the flow-check pass checks `^S <= ^T`,
        keeping the slot frozen at `^S = ^P_in` without widening it to `^T`.
        This covers targets such as `var cp: const ^p (^(a, b) i32*)* = &p;`,
        `let const ref cr: ^(a, b) i32* = p;`,
        `var cs: const ^s {.p: ^(a, b) i32*}* = &s;`, and
        `fn Read[^P const, ^A](pp: ^P (^A i32*)*, q: ^A i32*)`.
    -   Widening `&p` to `^p Core.CppCompat.VoidBase*` erases the inner pointer
        slot while still freezing `p` at `^P_in` for the handle's lifetime.
-   **Behavior while frozen at `^S`:** The slot behaves identically to a static
    _fixed_ place set `^S` in the flow-check pass:
    -   Direct assignment (`p = rhs;`, whole-aggregate assignment,
        `arr[i] = rhs;`) and unformed re-initialization (direct initialization,
        `Core.AssignToUnformedWith`, and `init(^p)`) require `rhs_ps <= ^S` and
        keep the slot frozen at `^S` -- disabling `[[overwrites(self)]]`
        non-seeding and place-set replacement (so neither narrowing nor widening
        occurs, while singleton `[[overwrites(self)]]` still clears
        `Invalidated(p)`).
    -   Invariant `ref` calls treat the slot as _fixed_ at `^S`, rejecting any
        call that would widen past `^S`.
    -   A second invariant alias while frozen must match `^S` exactly
        (`^S == ^T`); an always-const covariant outer alias requires `^S <= ^T`
        and keeps the slot frozen at `^S`.
    -   Ownership transfers (`move`, `mix`, and `var` call-site transfers)
        treat a frozen slot as a fixed handle at `^S`, invalidating it when the
        transfer leaves `^S` uncovered instead of rewriting or widening it.
-   **Unfreezing by last-use liveness:** Matching
    [immutable borrows](mutability.md#immutable-borrows-and-value-acquisition),
    an alias handle remains live until its last use along control flow. Once no
    live handle overlaps `^slot`, the slot unfreezes while **retaining `^S`**
    -- never reverting to an earlier place set, because writes through a
    mutable alias may have stored any place in `^S` -- and regains strong
    updates, flow-check expansion, and `move`/`mix` updates. Specifically:
    -   Liveness includes loop back edges and destruction validity
        (`Core.DestroyPrimitive.TotalUsed`,
        `Core.DynamicDestroyPrimitive.TotalUsed`, and any `Core.IsUnformed.Used`
        invoked when destroying a _maybe unformed_ or `Core.MaybeUnformed`
        binding).
    -   Moving from `p` (`~p` or `move_from(^p)`) leaves `p` frozen while a
        live `Core.MaybeUnformed(T)*` or `const ref Core.MaybeUnformed(T)`
        handle overlaps `^p`.
    -   Strong-updating an _unfrozen_ flow-sensitive outer pointer to a
        disjoint place (`pp = &q;`) ends its overlap with `^slot`.
-   **Control-flow joins and loops:** If all overlapping aliases die before a
    join, a frozen branch unfreezes to _unfrozen(`^S`)_ before joining. At a
    join where an overlapping alias remains live, joining _frozen(`^S`)_ with
    _unfrozen(`^P`)_ requires `^P <= ^S` and yields _frozen(`^S`)_, and joining
    _frozen(`^S1`)_ with _frozen(`^S2`)_ requires `^S1 == ^S2` and yields
    _frozen(`^S1`)_. Because a frozen state never widens, loop fixed-point
    iteration terminates in finite height.

```carbon
fn OutPtr[^P mutable, ^A](pp: ^P (^A i32*)*, q: ^A i32*) { *pp = q; }

fn FreezeForwardFlow(ref a: i32, ref b: i32) {
  var p: i32* = &a;  // Flow-sensitive, initially `^a`.

  // ❌ Error (flow-check pass): `&p` freezes `p` at `^a`, not `^(a, b)`.
  var bad_pp: ^p (^(a, b) i32*)* = &p;
  OutPtr(&p, &b);

  // ✅ Always-const outer alias widens covariantly while keeping `p` frozen at `^a`.
  var cp: const ^p (^(a, b) i32*)* = &p;
  // ❌ Error: `p` is frozen at `^a` while `cp` is live.
  p = &b;
  Core.Print(**cp);  // Last use of `cp`; `p` unfreezes, retaining `^a`.

  // ✅ Explicit pre-widening before freezing at `^(a, b)`.
  p = p as ^(a, b) i32*;
  var pp: ^p (^(a, b) i32*)* = &p;  // `p` frozen at `^(a, b)`.
  p = &a;                           // ✅ Within `^(a, b)`; does not narrow `p`.
  OutPtr(pp, &b);                   // Last use of `pp`; `p` unfreezes, retaining `^(a, b)`.

  // ❌ Error: `p` retained `^(a, b)` after unfreezing (may hold `&b`).
  var only_a: ^a i32* = p;
  p = &a;                           // ✅ Strong update now allowed after unfreezing.
  var ok_a: ^a i32* = p;            // ✅
}
```

### Forbidden unions in parameters

Unions containing more than one deduced place-set parameter are forbidden in
function parameters (though allowed in returns) because deduction would be
ambiguous:

```carbon
// ❌ Error: for `F(&x)`, should `^x` belong to `^A`, `^B`, or both?
fn F[^A, ^B](p: ^(A, B) i32*) -> (^A i32*, ^B i32*);
```

> **Open question:** Should we allow unioning one deduced place-set parameter
> with an explicit place-set parameter, such as
> `fn F6[^A](^B, p: ^(A, B) i32*);`? Calling `F6(^x, p)` with `p: ^(x, y) i32*`
> would deduce `^A` as the set difference `^y`. We will likely forbid this
> unless a use case justifies the complexity.

## `impl` selection and `Core.ImplicitAs`

`impl` selection happens during the typecheck pass and ignores flow-sensitive
place sets until the flow-check pass validates the selected `impl`s (see
[flow sensitivity](flow_sensitivity.md)). Carbon initially does not specialize
`impl`s on place-set parameters (see [erasure](erasure.md)).

Generic `type` parameters are deduced strictly from the called function's own
parameter list and `[[^LHS <= ^RHS]]` constraints and finalized before checking
interface constraints. Deduction does **not** back-propagate covariant widening
from a selected `impl` header into distinct generic type parameters `T` and
`U` (direct calls and `implicit_into` interface parameters such as direct
pointer assignment still widen arguments to satisfy their own `impl` head
without rewriting caller generic parameters):

```carbon
interface SwapWith(Other: type) {
  fn DoIt(self, other: Other) -> (Self, Other);
}
interface KeepWith(Other: type) {
  fn DoIt(self, other: Other) -> (Self, Other);
}

impl forall [^A] ^A i32* as SwapWith(^A i32*) {
  fn DoIt(self, other: Self) -> (Self, Self);
}
impl forall [^X, ^Y] ^X i32* as KeepWith(^Y i32*) [[may_overlap(^X, ^Y)]] {
  fn DoIt(self, other: ^Y i32*) -> (Self, ^Y i32*);
}

fn FSwap[U: type, T: SwapWith(U)](p: T, q: U) -> (T, U) { return p.DoIt(q); }
fn FSwapSame[T: SwapWith(T)](p: T, q: T) -> (T, T) { return p.DoIt(q); }
fn FKeep[U: type, T: KeepWith(U)](p: T, q: U) -> (T, U) { return p.DoIt(q); }

fn G() {
  var a: i32 = 1;
  var b: i32 = 2;
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;

  // ❌ Error: `T = ^a i32*` and `U = ^b i32*` finalize before checking
  // `T: SwapWith(U)`, and `SwapWith` does not back-propagate widening.
  var bad: auto = FSwap(pa, pb);

  // ✅ Explicit widening casts satisfy `SwapWith`.
  var r1: auto = FSwap(pa as ^(a, b) i32*, pb as ^(a, b) i32*);
  // ✅ Single-parameter `FSwapSame` widens `T = ^(a, b) i32*` directly from
  // its own parameter list before checking `T: SwapWith(T)`.
  var r2: auto = FSwapSame(pa, pb);
  // ✅ Two-parameter `KeepWith` needs no widening: `r3` keeps `(^a i32*, ^b i32*)`.
  var r3: auto = FKeep(pa, pb);
}
```

For implicit conversions whose result carries a place set (such as
`let ref s: i32 = {} as C;`, where `C` converts to a reference), the place of a
reference is part of its [extended type](/docs/design/values.md#extended-types)
(`Core.ExtType`) rather than its type. `Core.ImplicitAsPrimitive` and
`Core.AsPrimitive` therefore take `Dest: type` as input and produce an
associated output `let implicit_from ResultExtReturn: Core.ExtReturn where
.type = Dest;`. That constraint restricts `ResultExtReturn` to a single-branch
return whose embedded `Core.ExtType` has `.type = Dest` and carries the
result's category, place set, and any safety effect (a plain `Core.ExtType`
embeds with no effect). Keeping place sets in the associated output rather than
the `impl` lookup key handles both explicit target place sets
(`let ^(n, m) ref r: i32 = {} as C;`) and flow-sensitive place-set inference
(`let ref s: i32 = {} as C;`) uniformly.

## Assignment rules

### Static pointer assignment

An assignment `dst = src` between pointers is valid when the static place set of
`dst` contains the static place set of `src`. Rust uses the same rule in terms
of lifetimes: `dst = src` requires `src` to live at least as long as `dst`. This
rule needs no safety effect on assignment, keeping the effect catalog smaller
and signatures simpler. Its cost is that the enclosing
signature must already allow `dst` and `src` to overlap, so a signature cannot
state that `dst` and `src` are disjoint before a call and may alias afterward.

```carbon
class C(^A) {
  var p: const ^A i32*;
}

// Bare `^` (disjoint place set) makes `c`'s place set disjoint from `a`.
fn F(ref c: C(^), a: const ^ i32*) {
  // ❌ Error: `a`'s place set is not contained in `c`'s place set.
  c.p = a;
}

fn G[^A](ref c: C(^A), a: const ^A i32*) {
  c.p = a;  // ✅
}
```

Inside a function body, a local built-in aggregate such as `{.p: const i32*}`
tracks its pointer field's place set flow-sensitively, widening across calls
and becoming invalidated if any target leaves scope:

```carbon
fn GStruct[^A](ref c: {.p: const ^A i32*}, a: const ^A i32*) {
  c.p = a;  // ✅
}

fn H() {
  var v1: i32 = 0;
  // `c.p` has a flow-sensitive place set, initially `^v1`.
  var c: {.p: const i32*} = {.p = &v1};
  var v2: i32 = 1;

  GStruct(ref c, &v1);  // ✅ `^v1` is in `^v1`.
  GStruct(ref c, &v2);  // ✅ Flow-sensitive place set widens to `^(v1, v2)`.

  if (true) {
    var v3: i32 = 1;
    GStruct(ref c, &v3);  // Widens `c.p` to `^(v1, v2, v3)`.
  }  // Exiting scope invalidates `^v3`, invalidating `c.p`.

  // ❌ Error: `c.p` was invalidated when `v3` went out of scope.
  c.p;
}
```

For a class `C(^A)` with a custom destructor that does not opt into running
with an invalidated `^A`, destroying a target in `^A` (such as `v2` for
`var c: C(^(v1, v2))`) before `c` also causes an error when `c`'s destructor
runs.

### Flow-sensitive local assignment and overwrite contracts

Under the general `ref` invariance rule above, passing a local pointer `p` to an
arbitrary function `fn Assign(ref lhs, rhs)` can only widen `p`'s flow-sensitive
place set, because `Assign` might leave `lhs` unchanged. Direct assignment to a
local pointer instead _replaces_ its flow-sensitive place set:

```carbon
var a: i32 = 1;
var b: i32 = 2;
var p_static_a: ^a i32* = &a;
var p_static_ab: ^(a, b) i32* = &b;

p_static_ab = p_static_a;  // ✅ `^a <= ^(a, b)` (typecheck pass).
// ❌ Error (typecheck pass): `^b` is not in `^a`.
p_static_a = p_static_ab;

var p_flow: i32* = &b;     // flow-sensitive: `^b`
p_flow = p_static_a;       // ✅ Replaced with `^a` (not `^(a, b)`).

p_static_ab = p_flow;      // ✅ Checked in flow-check pass (`^a <= ^(a, b)`).
p_flow = &b;               // Replaced with `^b`.
// ❌ Error (flow-check pass): `p_flow` now holds `^b`, which is not in `^a`.
p_static_a = p_flow;
```

To let the compiler replace rather than widen a flow-sensitive place set on
assignment, `Core.AssignWithPrimitive` implementations compose two orthogonal
provisional contracts (detailed in
[operations on objects with invalidated pointers](temporal_safety.md#operations-on-objects-with-invalidated-pointers)):

-   `[[overwrites(self)]]` guarantees that every normal return path overwrites
    `self` with valid values. When `^self` is a statically known singleton
    place, it clears `Invalidated(self)`; when `^self` is additionally an
    _unfrozen_ flow-sensitive slot disjoint from every other writable parameter
    in the call (as in `Core.AssignWithPrimitive`), it also replaces rather
    than widens the local's place set. On a
    [frozen slot](#freezing-flow-sensitive-locals-while-aliased), it clears
    `Invalidated(self)` without replacing or narrowing the frozen place set.
-   `[[uses(self, ^U)]]` narrows what must be valid in `self` on entry:
    trivially destructible built-in pointers write `[[uses(self, ^none)]]
    [[overwrites(self)]]` so code can reassign an invalidated pointer without
    reading it, whereas owning types pair `[[overwrites(self)]]` with
    `[[uses(self, ^self.(Core.DestroyPrimitive.TotalUsed))]]` (or full
    validity) so assignment destroys the old value before replacing `self`.

### Non-singleton place-set updates

Assigning through a non-singleton place set -- such as a container element or an
[infinite regular place set](places.md#infinite-regular-place-sets)
`^A.B.any.(as C).M` -- appends the new places rather than replacing the
existing set. Because the assignment modifies one unknown element while other
elements in the set may still hold pointers to earlier places, the compiler
cannot remove any place from the set.

## Future work

-   **Opt-in, compiler-checked place-set variance on class parameters:** We may
    extend variance beyond pointers while keeping classes invariant by default:
    -   **External place-set parameters:** Opt-in by-value covariance
        (candidate syntax: `implicit_from`) on `Core.Slice(^Elt of T)`,
        `Core.Str`, `Core.View`, and developer-defined classes, with
        `implicit_into` reserved for future contravariance.
    -   **Uniquely owning containers:** Erased-only place-set covariance on
        type parameters of uniquely owning containers (such as
        `Core.Optional(T)`, `Core.Box(T)`, and `Core.Buf(T)`), distinct from
        layout-changing `Core.ImplicitAs` conversions such as `i32` to `i64`.
    -   **Verification rules:** The compiler would verify every opt-in
        parameter against `.carbon` API fields and non-`unsafe` `owned`
        declarations. `disjoint owned` and `may_overlap owned` allow erased
        covariance in their element type, whereas `unsafe owned` (such as
        `Core.Rc` and `Core.Arc`), `^unsafe`, mutable or const-preserving
        external pointers, `guarded` fields, `Core.Atomic`, `call(`...`)`
        parameters, opaque or incomplete types, and unused or phantom
        parameters remain invariant.
    -   **Soundness requirements:**
        1.  Widening across a move of any `disjoint owned` subobject must emit
            `invalidate(^src.owned.any)` rather than preserving live heap
            pointers into it.
        2.  `base`/`abstract` classes and `dyn` interfaces must either disallow
            opt-in covariance or require every derived class and `dyn`
            implementation to verify covariance on its own fields and forbid
            `extend unsafe base`.
    -   **Uniform ergonomics:** Enabling opt-in variance extends both by-value
        implicit widening (replacing explicit `.Widen()` and `.AsConst()`
        helpers and supporting `if`/`else` and union deduction) and
        flow-sensitive local place-set omission uniformly to covariant classes
        and uniquely owning containers (such as `Core.Optional(i32*)`,
        `Core.Box(i32*)`, `Core.Buf(i32*)`, `Core.Str()`, and
        `Core.Slice(i32)`).
-   Inferring a frozen local's place set from an immediate invariant consumer
    at alias creation -- such as typed initializers
    (`var pp: ^p (^(a, b) i32*)* = &p;`) and `&p` call-site deduction
    (`OutPtr(&p, &b)`), checking `^P_in <= ^S` and exact static qualifier match
    with forward-flow fallback -- can be added later without breaking existing
    code, provided widening applies strictly in invariant positions (never
    widening on covariant always-const outer targets such as
    `var cp: const ^p (^(a, b) i32*)* = &p;`).
-   Allowing omitted inner pointer place sets behind always-const built-in
    pointers (`var pp: const (i32*)* = &p1;`) is a compatible future extension
    matching the inner-pointer covariance rules above.
-   Pushing covariant pointer-slot widening from selected `impl` headers back
    into distinct generic type parameters (such as `FSwap(pa, pb)` above) could
    be added later if generic code warrants the extra deduction complexity.
-   Once contravariant place-set parameters exist, deduction will extend to
    positions with opposite variance.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
