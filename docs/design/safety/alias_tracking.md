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
    -   [Overlap constraints](#overlap-constraints)
-   [Variance and implicit conversions](#variance-and-implicit-conversions)
-   [Two-pass place-set deduction](#two-pass-place-set-deduction)
    -   [Typecheck pass](#typecheck-pass)
    -   [Flow-check pass](#flow-check-pass)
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

> **Open question:** Should safe Carbon's aliasing rules aim to stay a superset
> of Rust's Tree Borrows model (allowing patterns Tree Borrows rejects while
> accepting any aliasing Tree Borrows permits) to simplify
> [Rust interoperability](rust_interop.md#future-work)?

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
to a common place set `^C` (including `^default`). The main exception is value
parameters: a value parameter's place `^x` is disjoint from mutable place-set
parameters while still allowed to overlap non-mutable place sets in `^default`
(its external place sets remain unrestricted; see
[parameter binding categories](places.md#parameter-binding-categories)).
Distinct place-set parameters default to being disjoint; explicit
`[[may_overlap]]` and `[[^A <= ^B]]` constraints override this default.

### Deep versus shallow non-overlap

Distinct place-set parameters (`^A` and `^B`) and
[bare `^`](places.md#disjoint--and-overlapping-any-in-parameters) require _deep_
non-overlap: `^A.any` is disjoint from `^B.any`, covering fields, `owned` place
sets, and [erased external](places.md#erased-external-place-sets-and-xany) place
sets while excluding external place sets separately named in that signature (at
generic instantiation, erased external place sets in `^A.any` or `^B.any`
substitute the concrete arguments' external place sets before checking
non-overlap). Defaulting parameter markings to deep non-overlap matches
developers' usual intent and keeps common deep-exclusion signatures (including
`^ f: FT` on value parameters) concise.

In contrast, an explicit `[[disjoint(^A, ^B)]]` constraint asserts _shallow_
non-overlap between `^A` and `^B` themselves. Write
`[[disjoint(^A.any, ^B.any)]]` when a signature needs deep non-overlap between
two place sets that would otherwise overlap. Keeping explicit `[[disjoint]]`
shallow ensures the fallback annotation used when shorthand parameter markings
are not expressive enough can still express every relationship, including
shallow non-overlap.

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
    constraint participates in deduction when `^B` is a deduced parameter.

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
    pointer `const ^M (`...`*)*` for an explicitly declared `[^M]`, or an
    always-const local or return pointer `const ^x (`...`)*`).
-   Whenever any enclosing layer is mutable, **const-preserving** (`const ref`,
    `const ^M ref` for non-`const` `^M`, omitted `const (`...`*)*`, implicit
    `const ^M (`...`*)*`, `const ^any (`...`*)*`, or explicit const-preserving
    `^M (`...`*)*`), `shared`, a function type (`fn(`...`)`), or a non-pointer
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

In a variant parameter position, an explicit `^A` or omitted `^default` requires
the argument's place set `^B` to satisfy `^B <= ^A` (or `^B <= ^default`;
omitting the place set on a top-level pointer parameter such as `p: i32*`,
`p: const i32*`, `var p: i32*`, or `var p: const i32*` introduces
`^*p <= ^default` -- always-const for writable `var p: const i32*`,
const-preserving for non-writable `p: const i32*`, and mutable for bare
`i32*` -- and requires `^B <= ^*p`). In an invariant position, an explicit `^A`
requires `^B == ^A`; omitting the place set introduces a fresh parameter bounded
by `^default` (`^*p <= ^default` for `ref p: i32*` or `const ref p: i32*`, or
`^_1 <= ^default` for `ref s: Core.Slice(i32)` or `var s: Core.Slice(const
i32)`, always-const when omitted `const` appears in a writable parameter
position) and equates it to `^B`.

An always-const place-set parameter cannot satisfy a mutable type-parameter
constraint. For example, given
[`RingQueue(^Elt mutable of T: type)`](places.md#explicit-place-set-parameters-and-arguments),
`fn G[^A const](x: RingQueue(^A u8))` is rejected. A mutable place-set
parameter satisfies always-const, const-preserving, or mutable constraints
(passing `^A` to a class parameter declared `const` such as `Core.Str(^A)`
normalizes the argument to `const ^A`).

An explicitly declared unannotated deduced `[^A]` (or implicit `^A` in an
`impl` header -- never an explicit `[^A const]` and never an enclosing `class`
or `impl` parameter referenced inside a method) promotes to mutable across the
entire signature and body when it appears directly in a mutable-constrained
signature position (for example, `fn G[^A](ref x: RingQueue(^A u8))`, making
`RingQueue(^A u8)` usable in locals and method calls inside `G`'s body) or when
its contributing parameters include at least one mutable `^A ref` contributor
and zero const-preserving contributors. Implicitly introduced `^A` in `fn`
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
    in such positions (for example,
    `fn Bad[^A](s: Core.Str(^A)) -> RingQueue(^A char)`) is ill-formed.
-   In a covariant `const ^A T*` parameter position: when `^A` is _fixed_ to
    `^F` (or when `^A`'s deduced non-`const` place set `^B` already covers
    `arg_ps`), the compiler checks `arg_ps <= const ^F` regardless of parameter
    order (so `const ^v1 <= const ^v1` succeeds without downgrading mutable
    `^v1`); when widening an unfixed `^A` beyond `^B`, `const ^A T*` contributes
    `arg_ps` with `arg_ps`'s own mutability (never stripping `const` -- a
    mutable `&v2` contributes mutable `^v2`, while an always-const `const ^E`
    contributes always-const `const ^E`, making a deduced const-preserving `^A`
    always-const and rejecting the call when `^A` (or an expanded invariant
    flow-sensitive local) is mutable).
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
reconciles differing argument place sets in two ways: implicit widening
conversions in variant positions, and expanding flow-sensitive local place sets
in the caller during the flow-check pass.

Consistent with [flow sensitivity](flow_sensitivity.md), deduction runs in two
passes: the typecheck pass over static place sets, and the flow-check pass over
flow-sensitive locals.

### Typecheck pass

During the typecheck pass, each argument place set is either static (known) or
flow-sensitive (unknown). For each deduced place-set parameter, the compiler
keeps the place set computed so far and one of three states:

-   _at least_: the result includes this place set and may still grow.
-   _fixed_: the result is exactly this place set.
-   _unknown_: the result includes this place set, plus whatever a
    flow-sensitive argument adds in the flow-check pass.

Every parameter starts with an empty _at least_ set, an empty _const-bound_ set
(recording static arguments from covariant `const ^A` positions), an empty
_const-eq_ set (recording static arguments from invariant `const`-wrapped
positions such as `Core.Str(^A)`, `Core.View(^A T)`, or
`Core.Slice(const ^A T)`), and state _at least_, so parameter order never
affects checking against a _fixed_ `^A`. The compiler visits the explicit
parameters in order and applies the first case that matches (so the flow case
takes precedence over the invariant case):

-   _Flow case:_ If the argument's place set is flow-sensitive, the compiler
    marks the parameter _unknown_ unless it is already _fixed_.
-   _Invariant case:_ Otherwise, if the parameter position is invariant
    `const`-wrapped (`Core.Str(^A)`, `Core.View(^A T)`, or
    `Core.Slice(const ^A T)`), the compiler checks `arg_ps == const ^F` if `^A`
    is already _fixed_ to `^F`, and otherwise adds `arg_ps` to `^A`'s
    _const-eq_ set. For a non-`const` invariant position, the compiler sets the
    parameter equal to the argument's static place set `^F` and marks it
    _fixed_. Deduction fails if an existing _fixed_ value differs, if the
    _at least_ set is not contained in `^F`, if any recorded _const-eq_ argument
    `arg_ps` fails `arg_ps == const ^F`, or if any recorded _const-bound_
    argument `arg_ps` fails `arg_ps <= const ^F`.
-   _Variant case:_ Otherwise, for a covariant `const ^A` position, the compiler
    checks `arg_ps <= const ^F` if `^A` is already _fixed_ to `^F`, and
    otherwise adds `arg_ps` to `^A`'s _const-bound_ set. For a non-`const`
    variant position, the compiler unions `arg_ps` into `^A`'s _at least_ set,
    failing if `^A` is _fixed_ and does not already contain it.

After the compiler visits all parameters, for any parameter `^A` still in state
_at least_: if `^A`'s _const-eq_ set is non-empty, all _const-eq_ entries must
equal a single always-const place set `^C` (failing if `^A` is mutable, if
`^A`'s _at least_ set is not `<= ^C`, or if any _const-bound_ `arg_ps` fails
`arg_ps <= ^C`), fixing `^A = ^C`. Otherwise, let `^B` be the fixed snapshot of
`^A`'s non-`const` _at least_ set computed during the parameter scan; starting
from `^B`, each recorded _const-bound_ `arg_ps` not already satisfying `arg_ps
<= const ^B` is unioned into the resulting `^A` with `arg_ps`'s own mutability
(never stripping `const`, and failing if `^A` is mutable and `arg_ps` is
always-const), and `^A` becomes _fixed_. Holding `^B` fixed across the
_const-bound_ scan keeps deduction independent of parameter order when multiple
covariant `const ^A` arguments appear. The compiler then validates every
statically checkable constraint (such as overlap on known portions of
`[[disjoint(^X, ^Y)]]`). Multiple arguments can contribute to one deduced
place-set parameter in a single pass without iterating to a fixed point,
preserving the structure and compile-time efficiency of Carbon's type deduction.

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
```

### Flow-check pass

Once typechecking completes, the flow-check pass computes flow-sensitive local
place sets across the function body:

-   At control-flow joins where a local place set is valid on every incoming
    path, its value is the union of the incoming place sets.
-   `impl` selections made in the typecheck pass stay fixed; the flow-check pass
    validates those selected `impl`s against the computed flow-sensitive place
    sets.
-   Deduction reruns on each call treating flow-sensitive arguments like the
    variant case (using their current flow-sensitive values): for each _unknown_
    parameter `^A`, non-`const` arguments establish the fixed base place set
    `^B`, and each covariant `const ^A` argument `arg_ps` (static or
    flow-sensitive) either satisfies `arg_ps <= const ^B` without widening or
    unions `arg_ps` with its own mutability into `^A` (failing if `^A` is
    mutable and `arg_ps` is always-const, or if expanding an invariant
    flow-sensitive local would violate that local's mutability), and any
    invariant `const`-wrapped argument must satisfy `arg_ps == const ^A` (or,
    when no non-`const` argument constrains `^A`, fix non-mutable `^A` to the
    common always-const `arg_ps`). Parameters already _fixed_ in the typecheck
    pass are still checked against flow-sensitive arguments (using
    `arg_ps == const ^F` for invariant `const`-wrapped positions and
    `arg_ps <= const ^F` for covariant `const ^A` positions) so mismatches are
    diagnosed:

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

-   When a flow-sensitive place set appears in an invariant position (including
    `ref p2`, const-preserving `const ref p2`, and const-preserving
    `const (`...`*)*`), the local's flow-sensitive place set expands to match
    the deduced parameter value (and rejects always-const expansion when the
    local pointer is statically mutable), whereas always-const covariant
    positions (`F2c`, `F3c`) widen the argument without expanding the local:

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

If expanding an invariant flow-sensitive argument changes any local place set,
that update takes effect _before_ the call and deduction for the call reruns
(just as loop back edges rerun affected blocks). Updating only after the call
would be unsound when the same variable appears in multiple arguments -- for
example, given `p: ^i T*` and flow-sensitive `q: T* = &j`, calling `F(p, ref q,
p, ref q)` where `F` has parameters `(a: const ^A T*, ref b: ^B T*, c: ^C T*,
ref d: ^C T*)` with `[[may_overlap(^A, ^C)]]` and `[[may_overlap(^C, ^B)]]` (`^B`
and `^A` default to disjoint). Without rerunning deduction after `ref d` expands
`q` to `^(i, j)`, `^B` would stay `^j` and miss that `d = c` inside `F`
overwrites `b` with an alias of `*a`.

-   Every flow-sensitive place-set update (direct assignment, control-flow join,
    invariant flow-check expansion, or `move`/`mix` ownership transfer) must
    satisfy the
    [acyclicity restriction](places.md#destruction-order-globals-and-acyclicity),
    rejecting any update that creates ancestor/descendant self-containment for
    an unowned external argument or closes a dependency cycle containing any
    unowned or forward-declared edge (such as expanding
    `var opt: Core.Optional(Core.Rc(C()))` to include `^opt`, expanding
    `var o: Outer()` to `^o.x.Elts`, or rewriting `o2: Outer(^o1.x.Elts)` into
    `Outer(^o2.x.Elts)` through `Swap`).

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

When a generic call requires an interface implemented only when two pointer
place sets match, deduction performs the minimal covariant widening on the
pointer arguments to satisfy the selected `impl`:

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
fn FKeep[U: type, T: KeepWith(U)](p: T, q: U) -> (T, U) { return p.DoIt(q); }

fn G() {
  var a: i32 = 1;
  var b: i32 = 2;
  var pa: ^a i32* = &a;
  var pb: ^b i32* = &b;

  // Widens `pa` and `pb` to `^(a, b) i32*` to satisfy `SwapWith`.
  var r1: auto = FSwap(pa, pb);
  // No widening needed: `r2` keeps `(^a i32*, ^b i32*)`.
  var r2: auto = FKeep(pa, pb);
}
```

For implicit conversions whose result carries a place set (such as
`let ref s: i32 = {} as C;`, where `C` converts to a reference), the place of a
reference is part of its [extended type](/docs/design/values.md#extended-types)
(`Core.ExtType`) rather than its type. `Core.ImplicitAsPrimitive` and
`Core.AsPrimitive` therefore take `Dest: type` as input and produce
`let implicit_from ResultExtReturn: Core.ExtReturn where .type = Dest;`
(constraining `ResultExtReturn` to a single-branch return whose embedded
`Core.ExtType` has `.type = Dest`, carrying the result's category, place set,
and any safety effect, with plain `Core.ExtType` embedding effect-free) as an
associated output, handling both explicit target place sets (`let ^(n, m) ref r:
i32 = {} as C;`) and flow-sensitive place-set inference (`let ref s: i32 = {} as
C;`) uniformly without putting place sets into the `impl` lookup key.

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

Inside a function body, a local `C()` tracks its place-set argument
flow-sensitively, widening across calls to `G` and becoming invalidated if any
target leaves scope:

```carbon
fn H() {
  var v1: i32 = 0;
  // `c` has a flow-sensitive place-set argument, initially `^v1`.
  var c: C() = {.p = &v1};
  var v2: i32 = 1;

  G(ref c, &v1);  // ✅ `^v1` is in `C(^v1)`.
  G(ref c, &v2);  // ✅ Flow-sensitive place set widens to `^(v1, v2)`.

  if (true) {
    var v3: i32 = 1;
    G(ref c, &v3);  // Widens `c` to `^(v1, v2, v3)`.
  }  // Exiting scope invalidates `^v3`, invalidating `c` and `c.p`.

  // ❌ Error: `c.p` was invalidated when `v3` went out of scope.
  c.p;
}
```

If `C` defines a custom destructor that does not opt into running with an
invalidated `^A`, destroying `v2` before `c` also causes an error when `c`'s
destructor runs.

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
assignment, we expect `Core.AssignWith` implementations to use two provisional
overwrite contracts (detailed in
[operations on objects with invalidated pointers](temporal_safety.md#operations-on-objects-with-invalidated-pointers)):

-   An overwrite-after-destroy contract guaranteeing that every control path
    overwrites `lhs` with `rhs` after reading or destroying the old value, for
    valid owning types that must free previous storage before replacing it.
-   A stronger overwrite-without-reading contract (placeholder
    `[[overwrites(^self, ^A)]]`) guaranteeing that `lhs` is never read before
    being overwritten, for trivially destructible built-in pointers so code can
    reassign an invalidated pointer without error.

### Non-singleton place-set updates

Assigning through a non-singleton place set -- such as a container element or an
[infinite regular place set](places.md#infinite-regular-place-sets)
`^A.B.any.(as C).M` -- appends the new places rather than replacing the
existing set. Because the assignment modifies one unknown element while other
elements in the set may still hold pointers to earlier places, the compiler
cannot remove any place from the set.

## Future work

-   We may add opt-in, compiler-checked user-defined variance on class place-set
    parameters (candidate syntax: `implicit_from` for by-value covariance on
    external place-set parameters such as
    `class Core.Slice(implicit_from ^Elt of T: type)`, with `implicit_into` as
    the mirror for future contravariance). By-value covariance on an erased
    place-set parameter is a zero-cost representation-preserving no-op verified
    against all fields (keeping `ref`, mutable `*`, and element type parameters
    `T` invariant), allowing safe bodies to return views through omitted
    `^default.any` returns (such as `SubStr`, `Frob`, `MakeSlice`, and
    `MakeQueue`) and widen mutable or const-preserving slices to always-const
    without explicit `.Widen()` or `.AsConst()` calls, while supporting
    `if`/`else` (`CommonTypeWith`) and union deduction just as raw pointers do.
    Non-pointer parameterized classes remain invariant by default, and safe
    bodies returning views from narrower sources name the return place set
    explicitly (for example, `-> Core.Slice(^b.Elts i32)`) or call explicit
    widening helpers such as `Core.Slice.AsConst`.
-   Once contravariant place-set parameters exist, deduction will extend to
    positions with opposite variance.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
