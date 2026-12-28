# Safety: Places and place sets

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Terminology](#terminology)
    -   [Kinds of place sets](#kinds-of-place-sets)
-   [Place sets in types](#place-sets-in-types)
    -   [Type equality](#type-equality)
-   [Place-set argument syntax](#place-set-argument-syntax)
    -   [Prefix `const` and `^` syntax](#prefix-const-and--syntax)
    -   [Place-set expressions](#place-set-expressions)
    -   [Type compatibility and `^A.(as T)`](#type-compatibility-and-aas-t)
    -   [Single namespace and unions](#single-namespace-and-unions)
-   [Place-set parameter declarations](#place-set-parameter-declarations)
    -   [Introduced place-set parameters](#introduced-place-set-parameters)
    -   [Explicit place-set parameters and arguments](#explicit-place-set-parameters-and-arguments)
    -   [Parameter binding categories](#parameter-binding-categories)
        -   [`ref` parameters](#ref-parameters)
        -   [Value parameters](#value-parameters)
        -   [`var` and pointer parameters](#var-and-pointer-parameters)
-   [Place sets in returns](#place-sets-in-returns)
    -   [Erased external place sets and `^x.any`](#erased-external-place-sets-and-xany)
    -   [`^default.any` and return exclusions](#defaultany-and-return-exclusions)
    -   [Always-const and preserving const](#always-const-and-preserving-const)
    -   [Value returns](#value-returns)
    -   [Terse `=>` returns](#terse--returns)
    -   [Special return place sets](#special-return-place-sets)
        -   [`^any`](#any)
        -   [`^return`](#return)
        -   [Existential return place sets](#existential-return-place-sets)
-   [Place-set shortcuts](#place-set-shortcuts)
    -   [Implicit introduction on first use](#implicit-introduction-on-first-use)
        -   [Implicit introduction in `fn` parameter lists](#implicit-introduction-in-fn-parameter-lists)
        -   [Promotion for explicitly declared `[^A]`, `impl` headers, and `^default`](#promotion-for-explicitly-declared-a-impl-headers-and-default)
    -   [Disjoint `^` and overlapping `^any` in parameters](#disjoint--and-overlapping-any-in-parameters)
    -   [Class-scope member shorthand](#class-scope-member-shorthand)
    -   [Comparison with Rust lifetime elision](#comparison-with-rust-lifetime-elision)
-   [Associated place-set constants](#associated-place-set-constants)
-   [Forward-declared member and local place sets](#forward-declared-member-and-local-place-sets)
    -   [Class members and declaration ordering](#class-members-and-declaration-ordering)
    -   [Destruction order, globals, and acyclicity](#destruction-order-globals-and-acyclicity)
    -   [Local forward declarations](#local-forward-declarations)
    -   [Forward-declaring owning place sets](#forward-declaring-owning-place-sets)
-   [Infinite regular place sets](#infinite-regular-place-sets)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Carbon uses _places_ and _place sets_ to give compile-time names to runtime
object locations and track what the compiler knows about them -- including
mutability, initialization, ownership, and validity. Place-set parameters are
part of a type, so distinct place sets produce distinct types. Contextual
defaults let unannotated function signatures read like ordinary Carbon or C++,
local variables omit place sets for
[flow-sensitive tracking](flow_sensitivity.md), and the compiler erases all
place-set parameters before lowering (as described in [erasure](erasure.md)).

In syntax templates throughout this document, code-font tokens are literal,
`[foo]` marks an optional grammar element (distinct from Carbon's `[`...`]`
deduced parameter list), `foo | bar` marks alternatives, and `<desc>` names a
syntax production.

## Terminology

Consider this pointer variable declaration:

```carbon
var p: ^A i32*;
```

-   `^p` is a _place_: a single runtime memory address together with
    compile-time state such as its type, initialization status, and mutability.
    Every `var` binding, `ref` binding, and value binding for a type with a
    non-copying
    [value representation](/docs/design/values.md#value-representation-and-customization)
    has a place, and every field of a place is a place. Two places overlap when
    their memory overlaps, as with an object and its subobjects.
-   `^A` is a _place set_: the set of places `p` may point to. A place set has a
    type when all of its places share that type, and is writable when all of its
    places are writable. Developers can use a single place wherever a place set
    is expected, forming a singleton set.
-   `^` is the _places of_ operator: it takes an expression and produces the
    place or place set that expression may reference, including special forms
    such as `^default` and `^x.any`. Using prefix `^` here conflicts with the
    current [bitwise complement operator](/docs/design/expressions/bitwise.md);
    see [Future work](#future-work).
-   `^none` is the empty place set, containing no places (for example,
    `Core.Optional(^none i32*) = .None`, or an empty flow-sensitive local array
    `var arr: array(i32*, 0) = ();` whose element place set starts at `^none`).
-   `^default` is a compiler-declared, implicit const-preserving deduced
    place-set parameter (`default` is a reserved keyword) that collects
    unannotated parameter place sets in a function signature.
-   A place set has one of three model-level mutability states (only `const` and
    `mutable` appear as surface keywords):
    -   _mutable_: writable in the function body.
    -   _always-const_: read-only in the function body, and remains always-const
        if returned.
    -   _const-preserving_: the default for an introduced place-set parameter
        that specifies neither `const` nor `mutable`. The function body cannot
        mutate through it, while returning it without `const` preserves whether
        the caller supplied an always-const or mutable place set.
-   An _abstract place set_ is a symbolic place-set name introduced as a
    parameter (such as `^A`); unlike a concrete place `^x`, it stands for
    arbitrary elements and cannot be evaluated directly. This term is a
    placeholder because it invites confusion both with `abstract` classes and
    with the `abstract` keyword for empty place sets used in
    [multiple ownership](multiple_ownership.md#abstract-place-sets).

> **Open questions:** Should we shorten "place-set parameter" to "place
> parameter"? What terminology should replace "abstract place set", distinguish
> untyped versus typed (specified versus deduced) place sets, and separate the
> location component of a place set from its mutability component?

### Kinds of place sets

An object can expose three kinds of related place sets:

-   An _external_ place set is a place-set parameter of the object's type. It
    lets the object hold unowned pointers (pointers that do not own their
    pointees) to outside objects with independent lifetimes.
-   A _field_ place set is the place of a subobject storing a field. Fields
    share fate with their containing object, become invalid when it does, and
    overlap `^x` (there is no separate `.fields` projection syntax).
-   An _owned_ place set holds places whose lifetimes can end when the object is
    mutated (detailed in [ownership](ownership.md)). Mutating an object leaves
    its fields valid, whereas mutating a container or sum type can deallocate
    heap elements or replace an active alternative. `^x.owned` denotes all place
    sets owned by `x` or transitively by `x`'s fields, including private owned
    place sets; it may overlap `^x` and `x`'s fields for `may_overlap owned`
    members.

```carbon
// `^A` is an external place set.
class Ptr(^A of T: type) {
  var p: ^A T*;
}

class IntPair {
  var a: i32;
  var b: i32;
}
var pair: IntPair = {.a = 1, .b = 2};
// `^pair.a` and `^pair.b` are field places; `^pair.(a, b)` names both fields.

var o: Core.Optional(i32) = 3;
var p: ^o.owned i32* = &o.Ref();
```

## Place sets in types

Place-set parameters are part of a type, so distinct place sets produce distinct
types: when `^A` and `^B` differ, `C(^A)` and `C(^B)` are different types.
Integrating place sets directly into types lets checked generics preserve
place-set relationships automatically -- for example, when an interface method
returns `Self`, type equality preserves input place sets in the return without
extra constraints.

Any class that holds unowned pointers declares at least one explicit place-set
parameter in `(`...`)`, such as `class C(^A)` or `class C(T: type, ^A)`. A
function can declare deduced place-set parameters in `[`...`]`. Symbolic generic
types (such as `U` in `fn F[U: Z](x: U)`) do not carry explicit
place-set parameters; any erased external place sets are still covered by
[`^x.any`](#erased-external-place-sets-and-xany).

Wherever a concrete type appears, its place-set arguments come from one of three
sources: explicit arguments (required on class fields), contextual defaults in
function signatures (`^default` in parameters and `^default.any` in returns), or
flow-sensitive tracking on local variables inside function bodies.

```carbon
class C(T: type, ^P) {
  //             ^ declares `^P`
  var t: ^P T*;
  //     ^ binds the field to `^P`
}

fn F[^A](var a: C(i32, ^A)) -> C(i32, ^A) {
  // |                 |              ^ explicit place-set argument
  // |                 ^ optional in parameters (defaults to `^default`)
  // ^ declares deduced `^A`

  var p: C(i32, ^A)* = &a;
  //     |      ^ explicit (required behind `*`)
  //     ^ pointer place set omitted and flow-sensitive (initially `^a`)
  return ~a;
}
```

### Type equality

Making place sets part of types could easily make types unwieldy. Two mechanisms
from [alias tracking](alias_tracking.md) keep that friction low:

-   In variant positions (initially pointer types), deduction takes the union of
    incoming place sets and implicitly widens each argument to that union. For
    ordinary types, calling `fn DeduceSame[T: type](_: T, _: T)` with an `i64`
    and an `i32` fails because `T` cannot convert differently in two positions.
    For pointers `a: ^A i32*` and `b: ^B i32*`, however, `DeduceSame(a, b)`
    deduces `T` as `^(A, B) i32*`.
-   Flow-sensitive local place sets widen or update across calls, assignments,
    and control-flow joins without requiring casts.

Two types that differ only in their place-set arguments, such as `C(^X)` and
`C(^Y)`, are the same type if and only if those arguments simplify to the same
place-set expression under:

-   syntactic equivalences (such as `^p->f` and `^(*p).f`, class-member
    shorthand `^Elts` and `^self.Elts`, and projection-list expansion
    `^pair.(a, b)` and `^(pair.a, pair.b)`),
-   set-union and qualifier identities: order (`^(A, B)` and `^(B, A)`),
    grouping (`^((A, B), C)` and `^(A, B, C)`), duplicates (`^(A, A)` and `^A`),
    empty elements in non-empty unions (`^(A, none)` simplifies to `^A` and
    `^(A, const none)` simplifies to `const ^A`), and union qualifier
    normalization under the single combined mutability rule (`const ^(A, B)`
    and `^(const A, B)`),
-   projection distribution over unions (`^(A, B).f` and `^(A.f, B.f)`) and
    `.any` idempotence (`^A.any.any` and `^A.any`),
-   `alias` and associated place-set expansion (for example,
    `alias ^Elts = ^alloc.Elts;`), and
-   any future `[[^A == ^B]]` equality rewrite constraints (see
    [Future work](#future-work)).

Distinct place-set parameters `^X` and `^Y` therefore produce distinct types
`C(^X)` and `C(^Y)` even when constraints or flow analysis relate them.
Aliasing constraints (`[[may_overlap(^X, ^Y)]]`), mutual subset constraints
(`[[^X <= ^Y, ^Y <= ^X]]`), and flow-sensitive facts never equate `C(^X)` and
`C(^Y)`.

Constraints and flow-sensitive facts instead govern aliasing, implicit widening,
and safety checking. Declarations state static relationships (such as
`[[disjoint]]`, `[[may_overlap]]`, and `[[<=]]`), so checking
`fn F[^X, ^Y](x: C(^X), y: C(^Y)) { G(x, y); }` depends only on the
declarations of `F` and `G`. Flow analysis tracks per-point state (such as local
pointer targets and invalidation) and widens it at control-flow joins without
affecting type equality or `impl` selection. In future work with user-defined
variance, subtyping `C(^X) <: C(^Y)` can build on those same relationships.

## Place-set argument syntax

### Prefix `const` and `^` syntax

Carbon writes `shared`, `const`, and `^` expressions to the left of pointer
pointee types, `ref`, and `val` (matching the C++ "`const` West" convention,
where `const` precedes the type it qualifies rather than following it):

-   Pointer type (general): `[shared | const] [<place-expr>] [<pointee type>] *`
    (in parameter positions, `<place-expr>` may also be bare disjoint `^`
    separated by whitespace from `<pointee type>`, as in `^ (i32, i32)*` and
    `const ^ i32*`)
-   [`ref`](/docs/design/values.md#reference-types) binding or return:
    `[shared | const] [<place-expr>] ref <id>: <type>` or
    `-> [shared | const] [<place-expr>] ref <type>` (in parameter positions,
    `<place-expr>` may also be bare disjoint `^`, as in `^ ref x: i32`)
-   [`val`](/docs/design/values.md#function-calls-and-returns) return:
    `-> [<place-expr>] val <type>` (implicitly always-const; see
    [Value returns](#value-returns))
-   Value parameter: `[^] <id>: <type>` (bare disjoint `^` only, separated by
    whitespace from `<id>`; ordinary value bindings cannot carry a named place
    set, while `fwd` parameters of extended type `exttype(^A val T)` bind
    `^<id> = ^A`)
-   `var` parameter: `[^] var (<id> | _ | self)[: <type>]`
    -   Bare disjoint `^` is allowed only in function parameter lists and
        `call(`...`)` facet types, separated by whitespace from `var`, with
        canonical `unused ^ var x: T` ordering.
    -   Bare `^` is forbidden on destructuring `var` patterns, as `var ^ x: T`,
        and on all non-parameter `var` declarations and patterns (local `var`,
        class fields, `let var`, `match` `case var`, and `for` loops). Parameter
        lists also forbid named `^A var x: T`, `const`, and `^any` on `var`
        parameters.
    -   By contrast, named `^A var x: T` remains valid on local `var`
        declarations and class fields (see
        [forward-declared member and local place sets](#forward-declared-member-and-local-place-sets)).
-   Non-pointer place-set argument (such as `Core.Rc(T, abstract ^MyGroup)` or
    `Core.Arc(T, abstract shared ^MyGroup)`):
    `[abstract] [const | shared] <place-expr>`
    -   In parameter types, `<place-expr>` may also be bare disjoint `^`, as in
        `C(^)`, `Core.Str(^)`, and `Pair(^, ^B)`.
    -   Semantic checking rejects `abstract const` and forbids `abstract` on
        pointer, `ref`, and `val` types.

Because `shared` and `const` are mutually exclusive
([data-race safety](data_race_safety.md#shared-place-sets-and-the-shared-effect)),
at most one may appear in a prefix. Carbon's prefix type modifiers (`const`,
`partial`) are non-associative (to reject `const const T`) and bind tighter than
postfix pointer `*`. Rather than making prefix type modifiers
right-associative, `[shared | const] [<place-expr>]` (or `[shared | const] ^` in
parameter positions, which requires an explicit pointee type before `*`) parses
as an ordered prefix sequence binding tighter than postfix `*`. Likewise,
`[shared | const] [<place-expr>] (ref | val)` parses as a dedicated ordered
prefix sequence in return forms, `exttype(`...`)`, and binding patterns rather
than through ordinary expression precedence between `const` and `ref`.

```carbon
x: const ^A i32*
x: ^B (const ^A i32*)*
x: ^A (i32, i32)*
x: const ^A*
shared ^A ref x: i32
const ^A ref x: i32
ref x: const ^A i32*
^B ref x: const ^A i32*
-> const ^B ref const ^A i32*
-> ^B val C
```

This layout separates safety annotations from the underlying type with minimal
punctuation, reads naturally as "`const ref`", and reduces to familiar C++-like
syntax (`const i32*`, `const ref x: i32`) whenever place-set arguments are
omitted. Value bindings and `var` parameters cannot carry a named place set,
though bare `^` may appear on a value or `var` parameter for deep non-overlap.

> **Open question:** Should a space be required between `const` and `^`
> (`const ^A i32*` versus `const^A i32*`)?

For `ref` and `val` bindings and returns, the place set, its mutability
(always-const, const-preserving, or mutable), and `shared` belong to the
binding's or return's [extended type](/docs/design/values.md#extended-types)
(`Core.ExtType`) rather than its object `type`. `<exttype>.type` strips category
and place-set qualifiers, while C++ `Core.CppCompat.Const(T)` remains inside
`.type` as an ordinary type (see
[erasure and `impl` selection](erasure.md#overloading-and-impl-selection)).
`Core.ExtType` models only expressions, bindings, parameters, and tuple/struct
products; function safety effects (and future alternative return paths) live in
the separate call-outcome `Core.ExtReturn` layer (see
[safety effects](safety_effects.md#overview)).

Extended-type literals `exttype(`...`)` follow strict, context-independent
rules so identical tokens always denote the same `Core.ExtType` value:

-   **Non-defaulting context:** Like class field declarations, `exttype(`...`)`
    never supplies default place sets. Every `ref` requires an explicit place
    set (rejecting bare `exttype(ref T)` and `exttype(const ref T)`), and nested
    pointer or view types must spell their place-set arguments explicitly
    (rejecting `exttype(val i32*)`, `exttype(val Core.Str())`, and
    `exttype(^A ref Core.Slice(i32))`).
-   **`ref` qualifiers:** `exttype(^A ref T)` inherits `^A`'s declared
    mutability (mutable, const-preserving, or always-const),
    `exttype(const ^A ref T)` is always-const, and `exttype(shared ^A ref T)` is
    `shared`.
-   **`val` place sets:**
    -   `exttype(^A val T)` is implicitly always-const; `const ^A val T` and
        `shared ^A val T` are rejected.
    -   Bare `exttype(val T)` uniformly means `exttype(^none val T)` (borrowing
        nothing) in both parameter and return positions.
    -   When `T` is statically known to have a copying value representation
        (such as `i32`, `char`, `^A T*`, `Core.Slice`, `Core.Str`, or
        `Core.View`), `exttype(^A val T)` collapses to `exttype(val T)`.
    -   For non-copying or symbolic types, `exttype(^A val T)` does not convert
        to `exttype(val T)`. This prevents symmetric forwarding functions such
        as `fn Id(generic E: Core.NoVarExtType, fwd x: E) -> fwd E` from
        dropping immutable borrows.
-   **Conversions (`Core.ConvertsInto` / `Core.ConvertsFrom`):**
    -   Enforce place-set containment (`<=`) and mutability monotonicity (never
        stripping `const` or `shared`).
    -   Reject `^unsafe` unless the target is `maybe_unsafe`, and reject
        converting `shared ^A ref T` to non-`shared` `^B val T`.
    -   Reject converting `exttype(var T)` to `exttype(^B val T)` unless `T` is
        statically known to have a copying value representation (where
        `exttype(^B val T)` collapses to `exttype(val T)`).
    -   Evaluating an initializing `var T` argument for a `val` parameter
        materializes a caller-scoped temporary `exttype(^tmp val T)` rather than
        `exttype(^none val T)` or a callee-bounded `^S.any val T`.
-   **Quantifying erased place sets in constraints:**
    -   Named constraints may write `require forall [^S` ...`]` over erased
        place-set parameters (such as
        `require forall [^S of Self] exttype(^S ref Self) impls` ... or
        `require forall [^S const of Self] exttype(^S val Self) impls` ...).
        Because place sets and `const` are erased before lowering, `impl`
        selection and lowering see a single unquantified witness with zero
        runtime overhead.
    -   Checking a const-preserving `require forall [^S of T]` against a
        concrete type `T` verifies both concrete non-`shared` polarities of
        `^S`:
        -   _Mutable `^S`:_ `^S.any` uses target qualifier mutable and drops
            always-const external sets (such as `Core.Str`'s `const ^e`), so
            always-const views cannot satisfy mutable-capable `ref` constraints.
        -   _Always-const `^S`:_ Rejects `impl`s that require mutable `^S`.

### Place-set expressions

The expression to the left of `*` in a pointer type is a _place-set expression_
with optional prefix components in order: `shared` or `const`, a `<place-expr>`
(or bare disjoint `^` in parameter positions), and a type expression. At least
one component must appear, subject to three context rules:

-   In contexts with no default place set (such as class fields), the `^`
    component is required.
-   In a typed place-set expression that omits the `^` component, the type
    expression is required.
-   With bare disjoint `^` before postfix `*`, the type expression is required
    (`^ i32*` or `^ Core.CppCompat.VoidBase*`), because `^*` starts prefix
    dereference inside a `<place-expr>` and `^ *` violates Carbon's rule
    forbidding whitespace before postfix `*`.

An untyped place set such as `^A` behaves like a typed place set of type
`Core.CppCompat.VoidBase` (the base class of all object types), except that
`VoidBase` cannot deduce a type parameter. Both `^A*` and `const ^A*` are
therefore valid pointers to `Core.CppCompat.VoidBase` (analogous to `void*` in
C++). Allowing `^A*` supports type-erased pointers and maintains orthogonality
(following Carbon's
[goal](/docs/project/goals.md#code-that-is-easy-to-read-understand-and-write) of
encouraging appropriate usage rather than adding arbitrary restrictions), while
accidental omission of a pointee type is still diagnosed on dereference or type
mismatch.

Combining these rules:

-   `i32` and `const i32` are valid typed place-set expressions where a default
    place set exists.
-   `^A` and `const ^A` are valid typed place-set expressions, using `^A`'s
    associated type or `Core.CppCompat.VoidBase` if `^A` is untyped.
-   `^A i32` and `const ^A i32` are valid typed place-set expressions in any
    context.
-   `const` alone is a valid untyped place-set expression where a default
    exists.

Before `ref`, only the leading components (`shared` or `const`, and
`<place-expr>` or bare disjoint `^` in parameters) may appear, and all are
optional.

### Type compatibility and `^A.(as T)`

Combining a typed place set with an explicit type expression (such as `^A i32*`
or `^A ref x: i32`) yields a place set with the explicit type when the two types
are identical or connected by one of three conversion sequences (including safe
`adapt` and `unsafe adapt` chains such as
[`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions),
`Core.Storage(T)`, and
[`Core.CppCompat.Const(T)`](mutability.md#corecppcompatconstt), as well as
`Core.CppCompat.VoidBase`):

-   adapter conversions,
-   derived-to-base and adapter conversions, or
-   base-to-derived and adapter conversions.

Unrelated types and distinct derived types of a common base are rejected.

The subset operator `^A.(as T)` selects the places in `^A` that have type `T`
or can convert to `T` under these rules, yielding a place set of type `T`. It
works for adapter narrowing (such as `^alloc.Elts.(as T)` for
`Core.Storage(T)` or
[`Core.MaybeUnformed(T)`](initialization.md#coremaybeunformedt-and-adapter-conversions)),
widening to `Core.CppCompat.VoidBase` to drop a specific element type (as in
arenas), and dynamic downcasts from a base class or `dyn` interface (see
[inheritance and dynamic polymorphism](inheritance.md#dyn-interfaces-and-dynamic-casts)).

Place-set type compatibility governs only which types can inhabit a place set
(for type deduction, omitted pointee types, direct compatibility checks, and
member projections). It does not implicitly filter incompatible-type places out
of `.any` or prove non-overlap (explicit `^A.(as T)` remains opt-in), nor does
it by itself authorize a safe value, reference, or pointer conversion.
Converting a value, reference, or pointer between `^A U*` / `^A ref U` and
`^A T*` / `^A ref T` must also satisfy the underlying conversion rules (`as`,
`Core.ImplicitAs`, or `unsafe as`):

-   Ordinary `adapt` types remain symmetric under explicit `as` (with no
    implicit conversion), while preserving any `unsafe adapt` or
    `Core.CppCompat.Const` restriction along the adapter chain.

-   `Core.CppCompat.Const(T)` has `unsafe adapt` semantics: converting a
    `Core.CppCompat.Const(T)` place `^X` to a reference or pointer to `T` (or
    accessing its members) always forces the resulting place set to always-const
    (`const ^X`). Obtaining a mutable or const-preserving reference or pointer
    to `T` requires `unsafe as` (see
    [`Core.CppCompat.Const(T)`](mutability.md#corecppcompatconstt)).

-   `Core.MaybeUnformed(T)` has `unsafe adapt` semantics: `^A.(as T)` remains
    safe strictly as a place-set subset (for example, in `alias` declarations),
    while safe conversions between `T` and `Core.MaybeUnformed(T)` follow
    [initialization safety](initialization.md#coremaybeunformedt-and-adapter-conversions).
    Mutable conversions from `T*` to `Core.MaybeUnformed(T)*`, untracked or
    escaping mutable references, and all pointer conversions from
    `Core.MaybeUnformed(T)*` to `T*` require `unsafe as`.

-   `Core.Storage(T)` has `unsafe adapt` semantics: `^A.(as T)` remains safe
    strictly as a place-set subset, while all conversions between
    `Core.Storage(T)` and `T` require `unsafe as` (see
    [raw-storage initialization](initialization.md#double-initialization-and-raw-storage-initialization)).

-   Widening `^A T*` to `^B Core.CppCompat.VoidBase*` (`^A <= ^B`) is a
    built-in, qualifier-preserving pointer conversion paralleling `Derived*` to
    `Base*`. The compiler synthesizes `Core.ImplicitAs` witnesses for
    `Core.Optional` and generic `ImplicitAs` queries, and lowers the conversion
    uniformly to a pointer bitcast with zero erasure collision. `shared` must
    match, `const` is never stripped, and every target other than non-`shared`
    always-const requires `T: Core.CppCompat.NonConst`:

    | Target `VoidBase*` qualifier | Accepted `^A` | Required `T` constraint |
    | :--------------------------- | :------------ | :---------------------- |
    | `const ^B` (non-`shared`)    | Any non-`shared` (always-const, const-preserving, mutable) | Any `T: type` (including `Core.CppCompat.Const`, adapters, `Core.MaybeUnformed`, `Core.Storage`, arrays, and unconstrained generic `T`) |
    | `^B` (const-preserving, non-`shared`) | Non-`shared` const-preserving or mutable | `T: Core.CppCompat.NonConst` |
    | `^B` (mutable, non-`shared`) | Non-`shared` mutable | `T: Core.CppCompat.NonConst` |
    | `shared ^B`                  | `shared`      | `T: Core.CppCompat.NonConst` |

### Single namespace and unions

Place-set names live in the same lexical namespace as other names in scope.
Introducing `^A` reserves `A` in that lexical scope (preventing a parameter or
local with the same name) and introduces a notional `A` representing an
arbitrary object in `^A`; referencing notional `A` outside `^` expressions
(including in `typeof(A)`) is an error.

Syntactically, `^` takes a dedicated `place-unary-expr` operand sharing Carbon's
unary and postfix precedence (the `unary` circle in Carbon's
[expression precedence diagram](/docs/design/expressions/README.md#precedence)
and above, excluding postfix pointer `*`), with **no top-level whitespace**
anywhere in `place-expr`. Syntactic unary expressions outside `place-unary-expr`
(such as `^&x`, `^-x`, `^a[i]`, or non-place-set calls such as `^A(i32, i32)`)
are rejected during parsing or semantic checking. The valid place-expression
forms are:

```ebnf
place-expr           ::= '^' place-unary-expr            // no top-level whitespace anywhere in place-expr
place-unary-expr     ::= '*'* place-primary place-postfix*
place-primary        ::= path-root | dollar-int-literal
                       | 'each' identifier               // requires outer '(...)' due to whitespace after 'each'
                       | '(' place-expr-list ')'         // ordinary whitespace rules inside '(...)'
place-postfix        ::= ('.' | '->') path-segment
                       | ('.' | '->') '(' projection-list ')'
                       | ('.' | '->') '(' interface-expr '.' identifier ')'
                       | ('.' | '->') '(' 'as' type ')'
                       | '(' expr-list? ')'              // parameterized place-set call
path-root            ::= identifier | 'self' | 'Self' | 'base'
                       | 'Core' | 'Cpp' | 'package'
                       | 'default' | 'any' | 'none' | 'return'
                       | 'unsafe'
word-segment         ::= identifier | 'base' | 'any' | 'owned'
path-segment         ::= word-segment | integer-literal
place-expr-list      ::= place-item (',' place-item)* ','?
place-item           ::= ['abstract'] ['const' | 'shared'] place-unary-expr
projection-list      ::= projection-path ',' projection-path
                         (',' projection-path)* ','?
projection-path      ::= word-segment (('.' | '->') path-segment)*
                       | integer-literal
```

-   **No top-level whitespace:**
    -   Matches Carbon's
        [symbolic unary-operator whitespace rule](/docs/design/lexical_conventions/symbolic_tokens.md#overview):
        prefix `^` takes no whitespace before its operand. This disambiguates
        `^(A, B)` and `^C*` from bare disjoint `^` in parameters, which is
        followed by whitespace (`^ (i32, i32)*`, `const ^ i32*`, `^ ref x: i32`)
        or immediately by a closing bracket or separator `,`, `;`, `:`, `)`,
        `]`, `}` (`C(^)`, `Core.Str(^)`, `Pair(^, ^B)`).
    -   Top-level whitespace means whitespace outside grouping delimiters
        `(`...`)` and `[`...`]`; a nested `^`... inside grouping delimiters
        starts its own top-level scope. Top-level whitespace terminates
        `place-unary-expr`, so adjacent parenthesized or tuple types
        (`^B (const ^A i32*)*`, `^A (i32, i32)*`) do not parse as calls, and
        whitespace-preceded leading `.` designators (`^A .T*`, `^(A, B) .T*`,
        naming `.Self.T` in a `where` requirement, including across line breaks)
        do not parse as member access.
    -   Whitespace after `.` (`^A. B*`), inside an each-name
        (`^each x each T*`), or after symbolic prefix `*` (`^* p`, rejected by
        Carbon's operator-fixity rule) is an error; each-names must be
        parenthesized (`^(each x) each T*`).
    -   Inside `(`...`)` and `[`...`]`, Carbon's ordinary whitespace and
        operator-fixity rules apply: `^(each x)`, `^(A . B)`, and
        `^(const A, B)` allow whitespace, while `^(* p)` remains a parse error
        under Carbon's symbolic prefix-operator fixity rule.

-   **Separating whitespace before a type or category:** Required between
    `<place-expr>` and a following `<pointee type>`, `ref`, or `val`, and
    omitted before outer postfix pointer `*` (which is excluded from
    `place-unary-expr` so `^A*`, `^(A, B)*`, `^(b1, b2).Elt*`, and
    `^packet.(header.Elts, body.Elts)*` keep `*` as the pointer type). Writing
    `^A(i32, i32)*` without separating whitespace parses `A(i32, i32)` as a
    suffix call inside `^` (rejected semantically) rather than splitting before
    `(`.

-   **Parentheses only where needed:** Whitespace-free unary forms need no outer
    parentheses, including:
    -   dotted and arrow paths (`^A.any`, `^p->any`, `^p->Elts`),
    -   numeric tuple projections (`^return.0`, `^return.0.Elts`) and positional
        parameters (`^$0`, `^$0.Elts`),
    -   prefix dereference (`^*p`, `^*a.b`),
    -   type subsets (`^A.(as T)`, `^alloc.Elts.(as T)`) and interface
        projections (`^x.(I.Elts)`, `^x.(Container(i32).Elts)`), and
    -   multi-member projection lists (`^pair.(a, b)`,
        `^packet.(header.Elts, body.Elts)`) and projections on parenthesized
        unions (`^(A, B).f`, `^(b1, b2).Elt`).

    Unions (`^(A, B)`) and forms containing top-level whitespace (`^(each x)`)
    require outer parentheses.

-   **`place-item` modifiers:** Accepts optional `abstract` followed by at most
    one of `const` or `shared` (supporting
    `^(abstract shared A, abstract shared B)`). Semantic checking rejects
    `abstract const` and rejects `abstract` outside `abstract`-parameter
    positions.

-   **Segments and projection lists:** `path-segment` includes the `base`
    keyword and `integer-literal` for tuple element projections (kept as integer
    literals immediately after `.` or `->`). `projection-list` requires at least
    two comma-separated paths so a single interface projection `^x.(I.Elts)` or
    `^x.(Container(i32).Elts)` parses unambiguously as
    `('.' | '->') '(' interface-expr '.' identifier ')'`. To avoid ambiguity
    with real literals (suppressed only immediately after `.` or `->`), a
    `projection-path` starting with an `integer-literal` cannot chain `.` inside
    a `projection-list` (write `^(tuple.0.Elts, tuple.1.Elts)` rather than
    `^tuple.(0.Elts, 1.Elts)`).

-   **Precedence:** Postfix `.` and `->` bind tighter than prefix `*`, matching
    Carbon's ordinary expression precedence: `^*a.b` dereferences field `a.b`,
    while accessing a member or projection on a pointee writes `^p->any` or
    `^p->Elts` (equivalent to `^(*p).any` or `^(*p).Elts`).

-   **Global keywords (no contextual keywords):** Special roots (`any`, `none`,
    alongside existing `default`, `return`, `unsafe`), special projections
    (`any`, `owned`), and safety keywords (`mutable`, `of`, `shared`, `each`)
    are global keywords, preserving
    [raw identifiers](/docs/design/lexical_conventions/words.md#raw-identifiers)
    uniformly. Special projections resolve only inside `^` expressions,
    preventing local variables or struct fields from silently shadowing `^any`
    or `.any`; fields and variables sharing those names use `r#` raw identifiers
    everywhere (`x.r#any`, `^x.r#any`, `^r#none`).

> **Open question:** Reserving common words such as `any`, `none`, or `owned`
> as global keywords causes identifier collisions (for example, C++ `std::any`).
> Should we choose less collision-prone keyword spellings, or move special
> projections and roots to distinct syntax such as `^x.^any` (tracked in
> [#8347](https://github.com/carbon-language/carbon-lang/issues/8347))?

Tuple syntax forms place-set unions: `^(A, B)` is the union of `^A` and `^B`,
where `(A, B)` is an ordinary tuple of the notional objects `A` and `B`.

-   If `^A` and `^B` have the same type, `^(A, B)` has that type.
-   If either constituent is always-const, the union is always-const; mutable
    union const-preserving is const-preserving.
-   `^unsafe` (defined in [ownership](ownership.md#unsafe-and-coreboxleak)) can
    be unioned only with `^unsafe`.

## Place-set parameter declarations

### Introduced place-set parameters

Explicit place-set parameters appear in `(`...`)` and deduced place-set
parameters appear in `[`...`]`. Declarations place mutability after the name
(`^A const`), whereas arguments place `const` before `^` (`const ^A`). Each
declaration takes one of three forms:

-   `^<id> [const | mutable]` declares an untyped place-set parameter.
-   `^<id> [const | mutable] of <type expr>` declares a place-set parameter with
    the given type.
-   `^<id1> [const | mutable] of <id2>: <type constraint>` declares a place-set
    parameter with a deduced symbolic type `<id2>` satisfying
    `<type constraint>`.

An introduced place-set parameter without `const` or `mutable` defaults to
const-preserving:

| Declaration  | Mutability of `^A` | Mutation allowed in body |
| :----------- | :----------------- | :----------------------- |
| `^A const`   | always-const       | No                       |
| `^A`         | const-preserving   | No                       |
| `^A mutable` | mutable            | Yes                      |

> **Open questions:** Where should mutability modifiers sit in declarations
> (`[const | mutable] ^<id>`, `^<id> [const | mutable] [of <type>]`, or
> `^<id> [of <type>] [const | mutable]`)? Should we drop the third declaration
> form in favor of a separate deduced type parameter
> `[<id2>: <constraint>] (^<id1> of <id2>)`, which also supports compound types
> such as `of buf(T)`?

### Explicit place-set parameters and arguments

Packaging a type together with its place set -- much as C++'s `std::span` pairs
a pointer with a size -- keeps related parameters adjacent, avoids positional
ambiguity when a caller omits a place set, and makes multi-pointer types easier
to read (see
[view declarations](library_examples.md#views-and-non-owning-adapters)):

```carbon
// Const-preserving parameter with deduced type:
class Core.Slice(^Elt of T: type) {
  // Could also write `private var ptr: ^Elt*;` because `^Elt` has type `T`.
  private var ptr: ^Elt T*;
  // ...
}

// Mutable parameter with deduced type:
class RingQueue(^Elt mutable of T: type) {
  private var storage: Core.Slice(^Elt);
  // ...
}

// Always-const parameter with concrete type (backing `str`):
class Core.Str(^Elt const of char) {
  private var ptr: ^Elt char*;
  // ...
}

// Always-const parameter with deduced type:
class Core.View(^Elt const of T: type);
```

`Core.Str` is always-const because strings are immutable in the vast majority
of code (matching C++ experience with `std::string_view`), whereas `Core.Slice`
is const-preserving and defaults to mutable so mutable views work smoothly when
migrating from C++ (matching C++ `std::span`, while Carbon already uses values
for immutable cases). Read-only static storage such as string literals is never
invalidated and satisfies a deduced or omitted always-const `Core.Str` place-set
argument (for example, `let s: auto = "hi";` or passing `"hi"` to
`fn Print(s: Core.Str())`); explicit surface naming for never-invalidated static
storage is left to [Future work](#future-work).

In contexts with a default place set, an explicit place-set argument is optional
when every later parameter is optional and the argument need not supply a type:

-   `^<id> [const | mutable]` is optional.
-   `^<id> [const | mutable] of <type expr>` is optional if `<type expr>` is
    concrete or all of its symbolic components are deduced from earlier
    arguments. In that case, a caller may also supply an untyped `^A` (such as
    `Core.Str(^A)`). Otherwise, the argument must include a typed `^A`, an
    explicit type, or both.
-   `^<id1> [const | mutable] of <id2>: <constraint>` is required because it
    deduces `<id2>`.

In non-return contexts with a default place set (function parameters, plus
permitted local-variable omissions on outermost pointers, local `ref` bindings'
own outer place sets, built-in value aggregates, and by-value closure
captures), an omitted explicit argument or type-only argument without `const`
defaults to mutable unless the parameter is marked `const`. Non-pointer
parameterized classes and inner positions behind `*` or `ref` cannot omit place
sets on local variables. In return positions, an omitted argument instead
defaults to `^default.any` (or `const ^default.any` when written with `const`
or when the parameter is marked `const`), narrowed by qualifier as described in
[erased external place sets and `^x.any`](#erased-external-place-sets-and-xany).

| Declaration  | Mutability of default argument (non-return) |
| :----------- | :------------------------------------------ |
| `^A const`   | always-const                                |
| `^A`         | mutable                                     |
| `^A mutable` | mutable                                     |

For **explicitly declared** place-set parameters (`fn F[^A](`...`)`,
`impl forall [^A]` ..., or `class C(^Elt of T)` and its methods and members),
one uniform rule applies to every named place-set argument in any type
expression: bare `^A` carries `^A`'s own mutability, and `const ^A` is
always-const. This holds across top-level pointer parameters (`p: ^A T*`),
nested pointers (`ref a: ^A T*`), `Core.Optional(^A T*)`, `Core.Slice(^A T)`,
`Core.Buf(^A T*)`, `call(^A T*)`, class fields, locals, and returns.

For **omitted** place sets, **implicitly introduced** place-set parameters
([implicit introduction on first use](#implicit-introduction-on-first-use)), and
parameter [`^any`](#disjoint--and-overlapping-any-in-parameters) in function
parameter lists, `const` in a _non-writable parameter position_ produces a
const-preserving place set, whereas `const` in a _writable parameter position_
produces an always-const place set.

_Non-writable_ and _writable_ parameter positions are defined recursively from
the parameter binding's signature alone (without inspecting private fields). In
these rules, a place-set argument is _statically always-const_ only when it is
an explicit `[^B const]`, `const ^B` for an explicitly declared `[^B]`, or (for
class parameters) a `const`-declared class parameter -- never omitted `const`,
implicit `const ^B`, or `const ^any`, which may be const-preserving:

-   **Starting polarity (outer parameter binding):**
    -   _Starts non-writable:_ Value parameters (`x: T`) and always-const `ref`
        parameters (such as `^B ref x: T` or `const ^B ref x: T` where `^B` is
        explicitly declared `const` in `[^B const]` or an enclosing `^B const`
        parameter).
    -   _Starts writable:_ Mutable `ref x: T` and `^B ref x: T` (where `^B` is
        not declared `const`); const-preserving `const ref x: T` and
        `const ^B ref x: T` (whose outer binding is const-preserving per
        [`ref` parameters](#ref-parameters) and may be returned as a writable
        reference); `shared ref x: T` (which may be returned as `shared ref` or
        allow interior mutation); and `var x: T` / `^ var x: T`.
-   **Inside a non-writable context:**
    -   Tuples, structs, and `array(T, N)` keep their member types non-writable.
    -   A pointer's own place-set position is non-writable; its pointee `T`
        stays non-writable only when the pointer's place set is statically
        always-const.
    -   A parameterized class `C(`...`)`'s own external place-set arguments are
        non-writable (unless declared `const` or `mutable`). Its type arguments
        stay non-writable only when `C` declares no `unsafe owned` parameter
        (`Core.Rc`, `Core.Arc`) and every external place-set argument of `C` is
        statically always-const. That condition holds vacuously for
        `Core.Optional` and `Core.Box`, holds for `Core.View` and
        `Core.Slice(const ^B T)` with explicit `[^B]`, and fails for mutable or
        const-preserving `^Elt` such as `Core.Slice(T)`, `Core.Slice(const T)`,
        `Core.Slice(^B T)`, implicit `Core.Slice(const ^B T)`,
        `Core.Slice(const ^any T)`, or `RingQueue`.
    -   `call(`...`)` facet types start a writable context for any outer
        implicit `^A`, while omitted place sets and parameter `^any` inside them
        scope freshly to the inner callable's own parameter list and return.
-   **Inside a writable context:** Every nested position stays writable.

Applying this polarity to omitted place sets written with `const` in function
parameters:

-   **Non-writable parameter position:** Introduces a fresh const-preserving
    `^_1 <= ^default`, so callees accept both mutable and always-const arguments
    and preserve mutability on returns (for example, `p: const i32*`,
    `s: Core.Slice(const i32)`, `opt: Core.Optional(const i32*)`).
-   **Writable parameter position:** Introduces a fresh always-const
    `^_1 const <= ^default` (for `ref a: const i32*`, `const ref a: const i32*`,
    and `var a: const i32*`, `^*a` is always-const `<= ^default`), matching C++
    qualification conversions and implicit `const ^A` in writable parameter
    positions. Examples include `ref a: const i32*`,
    `ref s: Core.Slice(const i32)`, `ref o: Core.Optional(const i32*)`,
    `var a: const i32*`, `const ref p: const i32*`,
    `shared ref s: Core.Slice(const i32)`, `pp: (const i32*)*`,
    `pp: const (const i32*)*`, `s: Core.Slice(const i32*)`, and
    `r: Core.Rc(const i32*)`. Functions that mutate a const-polymorphic handle
    declare explicit `[^A]` (such as
    `fn Advance[^A](ref s: Core.Slice(^A i32))`).

```carbon
// `T` deduced as `i32`; for explicit `[^A]`, `^Elt` is always-const `const ^A.(as i32)`.
Core.Slice(const ^A i32)

// In a parameter, uses contextual default; `T` is `i32`; `^Elt` is mutable.
Core.Slice(i32)

// In a non-writable parameter, introduces fresh const-preserving `^_1 <= ^default`;
// in a writable parameter (`ref s: Core.Slice(const i32)`), introduces fresh
// always-const `^_1 const <= ^default`; in a return, `^Elt` is always-const.
Core.Slice(const i32)

// ❌ Error: cannot deduce `T`.
Core.Slice()

// Uses contextual default place set; in an invariant parameter position this
// introduces a fresh `^_1 const <= ^default` (in a return, `const ^default.any`).
Core.Str()
```

### Parameter binding categories

Every `ref` parameter `ref x: C`, `var` parameter `var x: C`, and value
parameter `x: C` whose type does not use a copying value representation
introduces a singleton place `^x` naming the single object bound at the call.
Because `^x` refers to a single object, it can be passed to single-object
effects such as `init(^x)`.

#### `ref` parameters

For `ref x: C`, `^x` is a singleton place (`|^x| == 1` even when bound to `*p`
for a multi-place pointer `p: ^A C*`). Prefixing `ref` with `const` makes `^x`
const-preserving. Prefixing with `^A` constrains `^x <= ^A` (otherwise
`^x <= ^default`). If `^A` is declared `const`, `^x` is always-const (overriding
const-preserving); otherwise, omitting `const` makes `^x` mutable. Using a
single `^default` with per-binding subset constraints (`^x <= ^default` or
`^x <= ^A`) keeps mixed `const` and mutable parameters uniform, preserves
meaning when naming `^A` across parameters and returns, lets invalidating `^x`
propagate to containing place sets without invalidating unrelated members of
`^default`, and gives diagnostics concrete place names (`^x`, `^*p`, `^A.B`).

```carbon
fn F1(ref x: C);                      // `^x <= ^default`, `^x` mutable
fn F2(const ref x: C);                // `^x <= ^default`, `^x` const-preserving
fn F3[^A](^A ref x: C);               // `^x <= ^A`, `^x` mutable
fn F4[^A](const ^A ref x: C);         // `^x <= ^A`, `^x` const-preserving
fn F5[^A const](^A ref x: C);         // `^x <= ^A`, `^x` always-const
// `^x <= ^A`, `^x` const-preserving; `^A` mutable:
fn F6[^A mutable](const ^A ref x: C);
```

In `F4` (when `^A` is const-preserving, including an enclosing const-preserving
class parameter such as `Core.Slice`'s `^Elt`), `&x` has const-preserving place
set `^x <= ^A` and widens to `^A C*` inside the body (while call sites enforce
mutability containment `^x <= ^A`, rejecting an always-const argument when `^A`
is instantiated mutable). In `F6` (where `^A` is mutable), mutation through `x`
is forbidden, and `let p: ^A* = &x;` is rejected because `&x` has
const-preserving place set `^x` while `^A*` requires a mutable place set. To
keep the model simple so `^x` always names only the argument of `x`, `^x`
cannot appear in a deducible position in another parameter.

#### Value parameters

Value parameters cannot carry a named place set, though bare `^` may be written
for deep non-overlap. For a non-copying type, `^x` is immutably borrowed for the
call, so the compiler rejects any call whose other arguments carry a mutable
place set overlapping `^x`. By default, `^x` belongs to `^default`, may overlap
non-mutable place sets in `^default`, and is disjoint from mutable place-set
parameters (though external place sets of `x` need not be). Because
[strict Carbon](README.md#safety-modes) forbids taking the address of a value
parameter, `^x` is excluded from `ref` and pointer returns.

```carbon
// `^x` may overlap `^z` and `^y` may overlap `^z`, while `^x` is disjoint
// from `^y`. `^x` belongs to `^default`.
fn F(x: C, ref y: C, const ref z: C);
```

#### `var` and pointer parameters

`var` parameters take no named place set, though bare `^` may be written
(`^ var x: T`, `^ var self`) for deep non-overlap. `^x` is a singleton place
naming a fresh local allocation destroyed before return (after any explicit
`move(^x,` ...`)` effects).

By default, an unannotated `var x: T` parameter is _shallowly_ disjoint from
every other parameter place set:

-   **Inline subobjects (disjoint):** `^x` and all of `x`'s inline subobjects
    cannot overlap any other parameter place set (including `^default`, named
    `^A`, bare `^`, and `^any`). Inline subobjects consist of direct fields
    (including private fields), tuple elements, `Core.Array(T, N).Elts`,
    `extend base:` subobjects, and `x`'s own inline `may_overlap owned` places
    (such as `Core.Optional.Elt`, `Core.MaybeUnformed.Elt`, `choice` payloads,
    and small-buffer storage), stopping before any `disjoint owned` hop.
-   **`disjoint owned` and erased external place sets (in `^default`):**
    Transitively reachable `disjoint owned` storage in `^x.owned.any` and `x`'s
    erased external place sets belong to `^default`. They may overlap other
    parameters in `^default` (other `var`, `ref`, `const ref`, and unannotated
    pointer or view parameters) as well as `^any`, while staying disjoint from
    distinct named place-set parameters (`^A`) and bare `^` on other parameters.
    Reachable `disjoint owned` storage includes `disjoint owned` nested inside
    inline subobjects, concrete or defaulted `abstract` `unsafe owned` place
    sets such as `^DefaultRcPlaceSet`, and symbolic `T`'s `^x.owned.any`.
-   **Explicit and `shared` exceptions:** Explicitly named `[abstract ^Q]`
    parameters stay distinct and disjoint from `^default`, `shared` `Core.Arc`
    `^Q` belongs to `shared` overlap rather than non-`shared` `^default`, and
    concrete external place sets follow ordinary external place-set rules
    (`^default` when omitted, or their explicit `^A`).
-   **Value-parameter borrow exclusion:** Mutable places reachable through
    `^x.any` cannot overlap an immutably borrowed non-copying or symbolic value
    parameter's copy-depth places (`^v` and single-owned `^v.owned.any`).
-   **`^default` promotion:** `^x` itself, its single-owned storage, and
    symbolic erased external place sets count as neither mutable nor
    const-preserving (while explicit external place sets and `Core.Rc`'s `^Q`
    contribute according to their own mutability).
-   **Return exclusions:** Returns exclude `^x`, its inline subobjects, and any
    non-transferred single-owned places in `^x.owned`. They retain `x`'s
    external place sets, erased external place sets, multiple-ownership
    (`Core.Rc`) owned place sets, and any owned places transferred out by
    `move(^x, ^return)`.

Writing bare `^` (`^ var x: T`) opts into deep non-overlap (`^x.any` disjoint
from all other parameters except `^any`), enforced at call sites against
transferred and retained owned and erased external place sets (see
[call-site initialization and ownership transfer for `var` parameters](alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters)).

> **Open question:** Should `var` parameters default to shallow non-overlap
> with opt-in `^ var` (favoring local body diagnostics and lightweight opt-in
> over opting out of a deep default with `[[may_overlap]]` on generic container
> insertions and `Core.Rc` functions), or default to deep non-overlap?

For a pointer parameter (`p: T*`, `ref p: T*`, `const ref p: T*`, or
`var p: T*`), `^*p` names the place set `p` points to on entry, with
`^*p <= ^default` when unannotated. That lets signatures write effects such as
`init(^*p)` and precise returns such as `-> ^*p T*`.

## Place sets in returns

### Erased external place sets and `^x.any`

A return place-set expression connects returned references to inputs:

```carbon
interface I {
  let ^B of i32;
  fn Get(const ref self) -> ^self.B i32*;
}

fn F[^A, T: I](ref s: Core.Slice(^A i32), t: T, b: box(T))
    -> ^t.any i32*;
```

Here `^s` is the object itself (overlapping its fields), `^b.owned` (`^b.Elt`)
is what `b` owns, and `^A` names `s`'s external place set. For the symbolic type
`T`, however, [generic type erasure](type_erasure.md#checked-generics) hides any
external place-set parameters of the concrete argument, and an untyped place set
(such as [`Core.Rc`](multiple_ownership.md#corerc)'s `^Q`) likewise does not
name the external place sets of objects placed in it. We refer to the union of
these hidden external place sets -- on places whose root type is symbolic (such
as `^t`, `^b.Elt`, or `^b.owned`) and all external place sets of places in an
untyped place set `^A` -- as the _erased external place sets_ of that place set
(there is no separate `.erased_external` projection syntax; they are included in
`^x.any` and covered by deep non-overlap).

`^x.any` is the recursive union of:

-   `^x`,
-   `^f.any` for every field `f` of `x` (transitively),
-   `^x.owned.any`, and
-   `^e.any` for every erased external place set `^e` of `x`.

Unlike explicit user-written unions `^(A, B)` -- which carry one combined
qualifier -- wildcard reachability sets (`^default`, `.any`, and return `^any`)
track per-constituent mutability and `shared` qualifiers:

-   Single-owned places and ordinary fields inherit mutability from their
    enclosing owner.
-   [`Core.CppCompat.Const(T)`](mutability.md#corecppcompatconstt) subobjects
    stay always-const.
-   External place sets and [`Core.Rc`](multiple_ownership.md#corerc) owned
    place sets keep their own mutability (`Core.Rc.owned` stays mutable).
-   [`Core.Arc`](data_race_safety.md#corearc) owned place sets stay `shared`.

When a wildcard place set (`^P.any`, `^default.any`, or return `^any`) appears
in a target slot expecting a given qualifier, Carbon narrows it solely by static
convertibility (mutable <= const-preserving <= always-const, with `shared`
separate) and never filters constituents by type:

| Target qualifier | When selected | Retained constituents |
| :--------------- | :------------ | :-------------------- |
| _mutable_ | Mutable-constrained slots (such as `RingQueue` or `Core.BufWriter`), non-`const` C++ returns, unannotated `^P.any` where `^P` is statically mutable, or unannotated non-`const`, non-`val` uses of `^default.any` / `^any` when contributing parameters include at least one mutable contributor and no const-preserving contributor. | Statically mutable, non-`shared` constituents only. For symbolic `T`, instantiation retains only mutable, non-`shared` erased external place sets and `Core.Rc` owned place sets. |
| _const-preserving_ | Unannotated `^P.any` where `^P` is const-preserving, or unannotated non-`const`, non-`val` uses of `^default.any` / `^any` that did not select _mutable_. | Statically mutable and const-preserving, non-`shared` constituents, excluding constituents statically known always-const or `shared` in the signature. For symbolic `T`, instantiation retains all non-`shared` erased external place sets and `Core.Rc` owned place sets (including always-const ones) so const-preserving generics cannot strip `const`. |
| _always-const_ | Explicit `const` returns, `const`-declared place sets, `const`-parameterized class slots (such as `Core.Str()`), and `val` returns. | All non-`shared` constituents as always-const. |

Non-access wildcard positions do not select a single target qualifier:

-   **Invalidation effects (`invalidate(^P.any)`):** Cover all reachable mutable
    and `shared` owners without qualifier conflict.
-   **Validity sets (`[[uses]]` and destruction `^Used` / `^TotalUsed`):** Cover
    all reachable non-`shared` and `shared` constituents without qualifier
    conflict, and are usable only in validity positions (never in pointer,
    reference, or return types).

If qualifier narrowing leaves a return place set empty (for example,
`fn Bad(s: Core.Str()) -> RingQueue(char)` or `fn Bad(s: Core.Str()) -> ref
char`), the signature is ill-formed. Avoiding type-based filtering prevents
adapters, sum types, C++ unions, C++ casts, and `unsafe` code from silently
escalating broken type assumptions into undefined behavior.

> **Open question:** How `shared` target slots narrow `.any` remains open
> alongside `shared ref` accessors on owning containers.

Explicitly named external place sets of concrete typed places stay out of
`^x.any` in signatures where they already have names. By contrast, when a
generic signature erases a concrete type behind a symbolic type parameter `T`,
`^x.any` includes `x`'s erased external place sets. Instantiating `T` with a
concrete type substitutes every unowned external place-set argument occurring
anywhere in that concrete type's structure -- top-level place-set parameters,
nested type arguments such as `Wrap(^A i32*)` or `Core.Buf(^A i32*)`, tuples,
structs, and arrays, preserving each constituent's mutability and `shared`
qualifiers -- into `^x.any`. This substitution happens before evaluating return
qualifier narrowing, deep non-overlap, value-borrow exclusion, or
`invalidate(^x.any)`.

This rule lets checked generic code return pointers obtained from interface
methods soundly while keeping concrete `^s.any` separate from explicitly named
external parameters. It also lets operations such as `Core.Rc`'s
`invalidate(^Q.any)` cover external owners mutated by a payload's destructor
(for inheritance in `^x.any`, see
[base-class place-set parameters](inheritance.md#base-class-place-set-parameters)):

```carbon
// Analogous to Rust's `fn f<'a, T>(x: T) -> &'a i32 where T: 'a`.
fn GetInt[T: I](const ref x: T) -> ^x.any i32* {
  // `x.Get()` returns `^x.(I.B) i32*`, which converts to `^x.any i32*`
  // (target qualifier const-preserving, retaining `x`'s non-`shared` erased
  // external sets).
  return x.Get();
}

// Placeholder `impl`-binding syntax; see Associated place-set constants
// (Open question 2).
impl Core.Slice(^A i32) as I {
  where ^B = ^A;
  fn Get(const ref self) -> ^self.B i32* { return &self.Ref(0); }
}

fn CallGetInt[^A](const ref s: Core.Slice(^A i32)) -> ^(s.any, A.any) i32* {
  // `T` erases `^A` at this call, so `GetInt`'s return `^x.any` substitutes
  // `^A.any` alongside `^s.any` (preserving `^A`'s qualifier).
  return GetInt(ref s);
}
```

### `^default.any` and return exclusions

In strict Carbon, permissive Carbon, and
[C++ interoperability](cpp_interop.md#returns), unannotated return place sets
default to `^default.any`, narrowed by qualifier as above (non-`const` C++
returns always select target qualifier _mutable_). `^default` collects unnamed
parameter place sets; giving a parameter an explicit name removes it from
`^default` so syntactic additions narrow overlap step by step and every use of a
named place set stays explicit. Naming `^default` explicitly (or relying on an
unannotated return) is an error when no eligible parameter place contributes to
the narrowed return (for example, `fn ReturnDangling() -> i32*;`).

Using `^default.any` uniformly as the return default has several benefits:

-   Mode consistency across strict Carbon, permissive Carbon, and C++ keeps
    context sensitivity low and matches C++ intuition that returns may reference
    parameters.
-   The broad default is often usable without overrides, cutting annotation
    verbosity on common signatures (see
    [Comparison with Rust lifetime elision](#comparison-with-rust-lifetime-elision)).
-   Returning a broader place set than strictly necessary gives callees room to
    evolve implementations without breaking callers.
-   During migration from permissive to strict Carbon, it supports migrating
    callees from the leaves of the call graph outward without rewriting
    contracts, keeps permissive APIs honest about their returns, and lets
    permissive functions forward results from strict annotated callees.

For `ref` returns and place-set arguments in returned types, `^default.any`
excludes the places, fields, and non-transferred single-owned places of value
parameters (which lack addresses) and `var` parameters (whose storage ends
before return), while retaining their external place sets, erased external place
sets, and multiple-ownership (`Core.Rc`) owned place sets:

```carbon
// Naming `^A` removes `x` from `^default`: `^A ref C` references `^x`, while
// `ref i32` defaults to `^y.any`.
fn Separate[^A](^A ref x: C, ref y: C) -> (^A ref C, ref i32);

// On `ref` returns, `^default.any` excludes `v`'s own place while retaining
// `v`'s non-`shared` erased external and `Core.Rc.owned` sets (const-preserving):
fn FromRefAndVal[T: type](const ref w: C, v: T) -> ref i32;

// Writing `const` narrows the same `^default.any` constituents to always-const:
fn ReadFromRefAndVal[T: type](const ref w: C, v: T) -> const ref i32;

// `^default` selects target qualifier mutable (no const-preserving contributor), so
// `Core.Str`'s always-const external set and `Core.Arc`'s `shared` owned storage
// drop out cleanly without poisoning `-> ref T`:
fn Identity[T: type](ref x: T) -> ref T { return x; }
```

> **Open question:** Do pointer returns, parameterized return types, or variant
> versus invariant positions in returns need any rules beyond these?

### Always-const and preserving const

A return written with `const`, or using a place set declared `const`, is
always-const. Without either, a return preserves the caller's mutability: a
const-preserving place set returns mutable when the caller passes mutable
arguments and always-const when the caller passes an always-const argument.
Mixed `const` and mutable parameters behave uniformly in both `^default` and
explicit place-set parameters. To return a mutable reference from a specific
mutable parameter regardless of other `const` parameters, name that parameter
directly in the return:

```carbon
var i: i32 = 0;
let const ref c: i32 = i;

// Always-const:
fn F1[^A const](^A ref x: i32) -> ^A ref i32;
fn F2(const ref x: i32) -> const ref i32;
let const ref r1: i32 = F1(ref i);  // ✅
// ❌ Error: `F1` always returns always-const.
let ref bad1: i32 = F1(ref i);

// Const-preserving: `F3` cannot mutate `x`, yet returns mutable if `x` is.
fn F3(const ref x: i32) -> ref i32;
let ref r3a: i32 = F3(ref i);        // ✅ mutable -> mutable
let const ref r3b: i32 = F3(ref c);  // ✅ always-const -> always-const
// ❌ Error: `c` is always-const.
let ref bad3: i32 = F3(ref c);

// Mixed parameters: return is always-const if `x` is always-const, mutable if both are.
fn F4(const ref x: i32, ref y: i32) -> ref i32;
let ref r4a: i32 = F4(ref i, ref i);        // ✅
let const ref r4b: i32 = F4(ref c, ref i);  // ✅
// ❌ Error: `x` is always-const, so `^default` is always-const.
let ref bad4: i32 = F4(ref c, ref i);

// Always mutable return from `y` even when `x` is always-const:
fn F5(const ref x: i32, ref y: i32) -> ^y ref i32;
let ref r5: i32 = F5(ref c, ref i);  // ✅
```

Writing `const` on one slot of a compound return makes only that slot
always-const without affecting sibling slots or the input's place set:

```carbon
// `const` on return element `.1` makes only that element always-const, leaving
// element `.0`, `^point`, and `^point.any` const-preserving:
fn SplitPoint(const ref point: {.x: i32, .y: i32})
    -> (ref i32, const ref i32) {
  return (point.x, point.y);
}
```

### Value returns

Unlike `ref` returns, `val` returns retain value parameters in `^default.any`
(while still excluding `var` parameters). Every place set in a `val` return is
immutably borrowed for the lifetime of the returned value (detailed in
[mutability, const, and value acquisition](mutability.md)). A `val` return of a
type with a copying value representation (such as `i32` or a pointer type
`^x i32*`) carries no immutable-borrow place set, so it neither defaults to
`^default.any` nor fails when `^default` is empty:

```carbon
// `^default = ^(x, y, z)`; return immutably borrows `^(x, y, z).any`.
fn ValReturn(ref x: C, const ref y: C, z: C) -> val C;
```

> **Open question:** Writing `const` on a `val` return is meaningless; should
> `-> const val C` be rejected as invalid?

### Terse `=>` returns

In terse `=>` function definitions -- both named functions `fn F(`...`) =>
expr;` and lambdas `fn [`...`] (`...`) => expr` -- `=>` infers the return's
[extended type](/docs/design/values.md#extended-types) (`Core.ExtType`) directly
from the extended type of `expr`. That includes both `expr`'s expression
category (`val`, `ref`, `var`/initializing, and compound tuple/struct forms) and
its place set (together with mutability and `shared` qualifiers), rather than
forcing an initializing (`var`) return or widening the return place set to
`^default.any`.

Category, phase, validity, and visibility rules apply uniformly to the inferred
extended return type (recursively across tuple/struct extended types, pointer
and class place-set arguments, and returned capturing functions):

-   **Category and phase normalization:** Matching
    [extended return types](/docs/design/values.md#function-calls-and-returns),
    durable entire references normalize to non-entire `ref`, and the inferred
    return keeps runtime phase. Ephemeral references (such as `MakePair().0`,
    which have no ephemeral return category) decay to initializing `var T`
    through move- or copy-initialization, independent of place sets so
    [erasure](erasure.md) holds. Expressions whose return category or type still
    carries a temporary place set (such as returning a borrowed `val` or view
    into a temporary) are rejected.
-   **Outliving the call:** Every place set in the inferred return must outlive
    the function call, rejecting `var` parameters and dangling references,
    borrows, or views into temporaries.
-   **Public-only place sets:** Per
    [class members and declaration ordering](#class-members-and-declaration-ordering),
    a public `=>` function or method cannot infer a return place set naming a
    `private` field or `private` place set. Public accessors over private fields
    write an explicit `->` return signature naming a public place set, while
    private `=>` methods, public fields, and copying value fields (such as
    `fn Age(self) => self.age_;`) remain valid.
-   **Flow-sensitive captures:** When a local `=>` function (named or lambda)
    captures a flow-sensitive local pointer, the typecheck pass infers the
    non-safety core of `Core.ExtType` (category and object type) and the
    flow-check pass tracks the return place set flow-sensitively (see
    [`auto` deduction](flow_sensitivity.md#auto-deduction)).

```carbon
fn Add(a: i64, b: i64) => a + b;                       // `-> i64` (`var i64`)
fn IdVal(x: i32) => x;                                 // `-> val i32` (copying, no borrow)
fn IdRef(ref x: i32) => x;                             // `-> ^x ref i32` (`^x` mutable)
fn First(const ref a: i32, const ref b: i32) => a;     // `-> ^a ref i32` (const-preserving)
fn AddrOf(ref x: i32) => &x;                           // `-> val ^x i32*` (no borrow of `x`)
fn GetD(h: Holder) => h.d;                             // `-> ^h.d val D` (non-copying `Holder`)
fn PickRef(c: bool, const ref a: i32, const ref b: i32)
    => *(if c then &a else &b);                        // `-> ^(a, b) ref i32`
fn FirstOfTemp() => MakePair().0;                      // `-> i32` (ephemeral decays to `var`)
// ❌ Error: `^x` is a `var` parameter destroyed on return.
fn BadVar(var x: i32) => x;
```

> **Open questions:** How safety effects (`Core.ExtReturn`, not `Core.ExtType`)
> interact with terse `=>` functions remains open in
> [safety effects](safety_effects.md#syntax-and-placement). Whether `-> auto`,
> `-> ref auto`, `-> val auto`, and `-> fwd auto` infer precise return place
> sets from the `return` expression or default to `^default.any` also remains
> open.

### Special return place sets

Three additional forms handle return relationships beyond `^default.any`:

#### `^any`

In a return, `^any` is the per-constituent union `^(p1, p2,` ...`).any` over all
parameter place sets, including parameters given explicit names to control
aliasing, narrowed by qualifier under the same rules as `^default.any`. That
lets a signature name parameters separately for overlap control while still
allowing the return to reference any of them.

`-> ^any ref` follows the same exclusion rule as `^default.any`: it excludes the
places, fields, and non-transferred single-owned places of value and `var`
parameters while keeping their external, erased external, and `Core.Rc` owned
place sets. Callers passing a value disjoint from `ref` parameters can therefore
rely on a `ref` return not referencing that value without annotating value
parameters. Unsafe code that returns a reference to a value parameter must name
it explicitly (for example, `^(any, x)`).

#### `^return`

`^return` names the place of the returned initializing expression so trailing
[safety effects](safety_effects.md) such as `move` and `mix` can transfer
ownership into the return value.

#### Existential return place sets

Operations such as splitting a buffer need to return multiple views whose place
sets are mutually disjoint subsets of an input place set (placeholder sketch:
`fn Split(ref items: buf(T)) -> (Core.Slice(^items.Elts?1 T),
Core.Slice(^items.Elts?2 T))`). Callers can then treat the two halves as
non-overlapping, while invalidating `^items.Elts` invalidates both halves. By
contrast, implicitly inventing an unconstrained place set only in a return (`fn
F() -> ^A i32*`) is illegal.

> **Open questions:** How should `^return` name components of multi-part returns
> (for example, `^return.0` or `^return.x`)? What concrete syntax should
> existential return place sets use, and are they also needed for pointers to
> private globals beyond public place-set aliases (or a future static/eternal
> place set; see [Future work](#future-work))?

## Place-set shortcuts

We evaluate place-set syntax against five ergonomic goals: making defaults
sufficient whenever possible, minimizing parentheses, reusing parameter-named
places (`^x`), relying on implicit introduction for deduced place sets, and
avoiding ever having to write `^default`.

### Implicit introduction on first use

Using an undeclared `^` name in a `fn` parameter list or an `impl` header
implicitly introduces it as a deduced place-set parameter scoped to the `fn`
parameter list, return type, constraints (`[[`...`]]`), and effects (or the
`impl` header and body) -- never inside `[`...`]` deduced parameter lists.
Explicit declarations remain required for explicit type parameters
(`class C(^A of i32)`), member declarations, `[`...`]` deduced parameter lists
(including `call(`...`)` constraints; any `^A` named inside `[`...`]` must be
explicitly declared there), and `shared` or `abstract` place-set parameters
(`[shared ^A]`, `[abstract ^Q]`). An implicitly introduced `^A` must have at
least one deducible parameter use (never appearing only in constraints, returns,
or effects).

#### Implicit introduction in `fn` parameter lists

In a `fn` parameter list, an implicitly introduced `^A` mirrors omitted
place-set defaults so adding `^A` to an unannotated signature preserves its
meaning, whereas writing an explicit `[^A]` opts into uniform type-expression
rules (where bare `^A` is const-preserving and `const ^A` is always-const):

```carbon
// Implicit `^A` with bare parameter uses -> mutable (`[^A mutable]`):
fn PickMut(b: bool, x: ^A i32*, y: ^A i32*) -> ^A i32*;
fn MedianMut(s: Core.Slice(^A i32), ref cmp_count: i32) -> ^A ref i32;

// Implicit `^A` with `const ^A` in non-writable parameter positions ->
// const-preserving (`[^A]` with `const ^A` in those params carrying `^A`'s
// const-preserving mutability; `-> ^A` preserves it, `-> const ^A` is always-const):
fn Pick(b: bool, x: const ^A i32*, y: const ^A i32*) -> ^A i32*;
fn PickConst(b: bool, x: const ^A i32*, y: const ^A i32*) -> const ^A i32*;
fn Median(s: Core.Slice(const ^A i32), ref cmp_count: i32) -> ^A ref i32;
fn MedianConst(s: Core.Slice(const ^A i32), ref cmp_count: i32) -> const ^A ref i32;
// Writable parameter keeps `const ^X` always-const while non-writable `p` is
// const-preserving (widening `p: ^X i32*` into always-const `Core.Optional`):
fn SetConst(ref o: Core.Optional(const ^X i32*), p: const ^X i32*) {
  o = .Some(p);
}

// Explicit `[^A]` uses uniform type-expression rules (`^A` const-preserving,
// `const ^A` always-const) across pointers, wrappers, and `call(...)`:
fn Push[^X](ref buf: Core.Buf(^X i32*), p: ^X i32*) { buf.PushBack(p); }
```

The compiler classifies all parameter uses of an implicitly introduced `^A` in a
`fn` signature. Classification ignores pure overlap/subset constraints (such as
`[[disjoint(^A, ^B)]]`, `[[may_overlap(^A, ^B)]]`, and `[[^A <= ^B]]`) as well
as return and effect positions other than direct mutable-constrained positions:

-   **Mutable type-expression or mutable-constrained use:** Bare `^A` (or a
    projection or subset such as `^A.y` or `^A.(as T)`) in a non-always-const
    parameter type expression (including inside `call(`...`)` facet types), or
    `^A` directly in a mutable-constrained position anywhere in the signature.
    Direct mutable-constrained positions include `RingQueue(^A u8)`,
    `Core.BufWriter(^A)`, and compound wrappers or tuples such as
    `-> Core.Optional(RingQueue(^A u8))`, excluding unions `^(A, B)` and
    projections `^A.f`. Passing `const ^A` directly to a `mutable`-declared
    class parameter (`RingQueue(const ^A u8)`) is ill-formed.
-   **Mutable `ref` binding use:** `^A ref x: T` (or a projection such as
    `^A.y ref x: T`).
-   **Read-only `const` parameter use:** `const ^A` (or `const ^A.y` /
    `const ^A.(as T)`) in a
    [non-writable parameter position](#explicit-place-set-parameters-and-arguments)
    (excluding `const`-declared class parameters such as `Core.Str(const ^A)`
    and `call(`...`)` facet types), or `const ^A ref x: T` (or a projection
    such as `const ^A.y ref x: T`).
-   **Always-const parameter use:** `const ^A` in a writable parameter position,
    or `^A` / `const ^A` passed to a `const`-declared class parameter
    (`Core.Str(^A)`). Writable parameter positions include
    `ref o: Core.Optional(const ^A i32*)`, `ref a: const ^A i32*`,
    `const ref p: const ^A i32*`, `shared ref s: Core.Slice(const ^A i32)`,
    `pp: (const ^A i32*)*`, `s: Core.Slice(const ^A i32*)`,
    `r: Core.Rc(const ^A i32*)`, `call(const ^A i32*)`, and
    `call() -> const ^A i32*`.

From those uses, the compiler resolves implicit `^A` once (without running a
second promotion pass afterward):

1.  If `^A` has any **mutable type-expression or mutable-constrained use**, `^A`
    resolves to mutable (`[^A mutable]`), and any `const ^A` in the signature
    remains always-const `const ^A`.
2.  Else if `^A` has at least one **read-only `const` parameter use** (even
    alongside `^A ref x: T` or always-const parameter uses), `^A` resolves to
    const-preserving (`[^A]`). Every read-only `const ^A` parameter use carries
    `^A`'s const-preserving mutability (for example, `x: const ^A i32*` has type
    `^A i32*`, `s: Core.Slice(const ^A i32)` has type `Core.Slice(^A i32)`, and
    `const ^A ref x` has const-preserving `^x <= ^A`). Meanwhile, `const ^A` in
    writable parameter positions, `call(`...`)` facet types, returns
    (`-> const ^A`), and locals or fields stays always-const `const ^A`.
3.  Else if `^A` has at least one **mutable `ref` binding use**, `^A` resolves
    to mutable (`[^A mutable]`).
4.  Else (every parameter use is **always-const**), `^A` resolves to
    always-const (`[^A const]`).

#### Promotion for explicitly declared `[^A]`, `impl` headers, and `^default`

In `impl` headers without `forall`, `Self` is a type rather than a function
parameter binding, so implicit `^A` follows the explicit `[^A]` type-expression
rules (const-preserving by default, avoiding `forall` when only place sets
vary). For example, `impl Ptr(^A i32) as View` stays const-preserving,
`impl RingQueue(^A u8) as Queue` promotes to mutable by Clause 1 below, and
`Core.Str(^A)` normalizes its `^Elt` argument to always-const `const ^A`. Write
`impl forall [^A const] Core.Str(^A) as I` when the `impl` body needs `^A`
itself to be always-const.

-   **Promoting explicitly declared deduced `[^A]` (and `impl`-header `^A`) to
    mutable:** An unannotated deduced `[^A]` (never an explicit `[^A const]` and
    never an enclosing `class` or `impl` parameter referenced inside a method)
    promotes to mutable across the entire signature and body when either:
    1.  `^A` appears directly in a mutable-constrained position of the signature
        or `impl` header -- such as `RingQueue(^A u8)`, `Core.BufWriter(^A)`,
        inside compound types such as `Core.Optional(RingQueue(^A u8))` or tuple
        returns, or inside deduced constraints such as
        `[FT: call(q: RingQueue(^A u8))]` (excluding unions `^(A, B)` and
        projections `^A.f`); or
    2.  its contributing parameters include at least one mutable contributor
        (`^A ref x: T`) and zero const-preserving contributors
        (`const ^A ref x: T`, `p: ^A T*`, `Core.Slice(^A T)`,
        `Core.Optional(^A T*)`, `ref buf: Core.Buf(^A T*)`). Always-const uses
        (`Core.Str(^A)`, `const ^A` type arguments) do not block promotion.

-   **Per-constituent `^default`:** For omitted place sets, `^default` tracks
    each parameter's contribution individually:

    | Contribution to `^default` | Parameter forms |
    | :------------------------- | :-------------- |
    | Mutable | `ref x: T`, `p: T*`, `Core.Slice(T)`, `Core.Optional(T*)`, and `Core.Rc`'s `^Q` |
    | Const-preserving | `const ref x: T` and omitted `const` in non-writable parameter positions (`p: const T*`, `Core.Slice(const T)`, `Core.Optional(const T*)`) |
    | Always-const (does not block promotion) | `Core.Str()`, other `const`-declared class parameters, and omitted `const` in writable parameter positions |
    | Neither mutable nor const-preserving | A value or `var` parameter's own place `^x`, a `var` parameter's single-owned storage, and a symbolic value or `var` parameter's erased external place sets (explicit external place sets in `x`'s type still contribute according to their own mutability) |

    Parameter `^any` is excluded from `^default` (see
    [disjoint `^` and overlapping `^any` in parameters](#disjoint--and-overlapping-any-in-parameters)).
    Having at least one mutable contributor and zero const-preserving
    contributors selects target qualifier _mutable_ for unannotated non-`const`,
    non-`val` uses of `^default.any`, while explicit `const` uses, `const` class
    parameters (`Core.Str()`), and `val` returns still select _always-const_ and
    retain always-const and value constituents.

-   **Type and member access:** An implicitly introduced `^A` is typed if every
    use gives the same type, and untyped if uses give different types (such as
    `^X ref a: C, ^X ref b: D`). Simple member access (`^X.y`) requires `^X` to
    appear earlier and have one consistent type across the signature:
    -   ✅ `^X ref a: C, ^X.y ref e: E` (when `C` has field `y: E`).
    -   ❌ `^X ref a: C, ^X.y ref e: E, ^X ref b: D` (`^X` cannot be both
        untyped and used for member access).

> **Open question:** Should implicitly introduced place-set names be restricted
> to start with an uppercase letter or `_` to catch misspellings?

### Disjoint `^` and overlapping `^any` in parameters

Two anonymous forms adjust parameter aliasing without introducing a name:

-   Bare `^` acts like a fresh place-set parameter that is deeply disjoint from
    all other parameters except `^any` (`^y.any` disjoint from others), while
    staying in `^default` for return aliasing. It avoids inventing a throwaway
    name or creating two names for one object, and makes non-overlap immediately
    visible without checking whether a name repeats.
    -   **Lexing:** Because prefix `^<place-unary-expr>` takes no whitespace
        after `^` (per
        [single namespace and unions](#single-namespace-and-unions) and Carbon's
        [symbolic operator whitespace rules](/docs/design/lexical_conventions/symbolic_tokens.md#overview)),
        `^` parses as bare disjoint `^` when followed by whitespace
        (`p: ^ C*` versus `p: ^C*`, `^ (i32, i32)*` versus `^(A, B)`) or
        immediately by a closing bracket or separator `,`, `;`, `:`, `)`, `]`,
        `}` (`C(^)`, `Core.Str(^)`, `C(const ^)`, `Pair(^, ^B)`).
    -   **Value and `var` parameters:** Bare `^` also applies to value
        parameters (`^ v: C`) and single `var` parameter bindings (`^ var x: C`,
        `^ var self`, `unused ^ var x: C`), requiring deep non-overlap (`^x.any`
        disjoint from all other parameters except `^any`) while keeping the
        parameter in `^default` for return aliasing (subject to `var` return
        exclusions).
    -   **Callables, `impl`s, and `override`s:** On `call(`...`)` facet types,
        interface `impl`s, and virtual `override`s, bare `^` is a contravariant
        input precondition. A function requiring `^ var` cannot be passed where
        `call(var` ...`)` is expected, and an `impl` or `override` cannot add
        `^` where its interface or base omits it (`call[^ var](`...`)` and
        `^ fwd` remain future work).

    ```carbon
    // `^y` is deeply disjoint from `^x` and `^z`, yet included in `^default`.
    fn F(ref x: C, ^ ref y: C, ref z: C);
    // Bare `^` on a value or `var` parameter requires deep non-overlap with `^x`.
    fn G(ref x: C, ^ v: C);
    fn H(p: i32*, ^ var b: Core.Box(i32));
    ```

-   `^any` accepts any place set with compatible mutability, overlapping even
    parameters marked `^` both at the call site and inside the callee. Excluding
    `^` would compromise the accuracy of the name "any" and yield confusing
    returns. It is useful when a parameter holds an unowned pointer that the
    function does not use or restrict.

    Parameter `^any` is valid only as a standalone `[const | shared] ^any`
    place-set argument or `ref`-binding place set in a function parameter list
    (including inside `call(`...`)` facet types, where it scopes to that inner
    callable's parameters). It is forbidden in class field declarations, local
    variable declarations, `impl` headers, `[`...`]` deduced parameter lists
    (outside `call(`...`)` constraints), `abstract ^any`
    (`abstract` requires an explicit `[abstract ^Q]`), unions (`^(any, A)`),
    projections (`^any.f`), subsets (`^any.(as T)`), and `[[`...`]]`
    constraints.

    Each syntactic occurrence of `[const | shared] ^any` in a function parameter
    list desugars to a distinct fresh anonymous deduced place-set parameter
    `^_i`:
    -   **Mutability and `shared`:** Parameter `^any` mirrors omitted place-set
        and implicit `^A` parameter rules. `shared ^any` cannot combine with
        `const`, non-`shared` `^any` and `const ^any` reject `shared`, and every
        `^any` form rejects `^unsafe`:

        | Form and parameter context | Desugaring |
        | :------------------------- | :--------- |
        | `shared ^any` | `[shared ^_i]` |
        | Bare `^any` in a `const`-declared class parameter (`Core.Str(^any)`) | `[^_i const]` (always-const) |
        | Bare `^any` elsewhere (`p: ^any T*`, `^any ref x: T`, `Core.Slice(^any T)`, `RingQueue(^any u8)`) | `[^_i mutable]` (mutable) |
        | `const ^any` in a [non-writable parameter position](#explicit-place-set-parameters-and-arguments) (`p: const ^any T*`, `Core.Slice(const ^any T)`, `Core.Optional(const ^any T*)`) or on a `ref` binding (`const ^any ref x: T`) | `[^_i]` (const-preserving) |
        | `const ^any` in a writable parameter position or `const`-declared class parameter | `[^_i const]` (always-const) |
        | `const ^any` on a `mutable`-declared class parameter (`RingQueue(const ^any u8)`) | Ill-formed |

    -   **Overlap constraints:** Generates symmetric deep `[[may_overlap(^_i,
        ^P)]]` (`^_i.any` may overlap `^P.any`) against every other parameter
        place set `^P` in the signature (including bare `^`, named `^A`,
        `^default`, and other `^any` occurrences), respecting four boundaries:
        1.  _Enclosing class preconditions:_ Suppresses `[[may_overlap(^_i,
            ^P)]]` whenever `^P` is an aliasing-excluded partner `^E` of `^_i`
            under an enclosing parameterized type's declared preconditions, a
            constituent of such a union `^E`, or a subset `^P <= ^E` (or equal
            to `^E`). For example, `Pair(^C, ^any)` and `Pair(^any, ^any)` stay
            valid while honoring `Pair`'s non-overlap invariant.
        2.  _Value-parameter immutable borrows:_ Both at call sites and inside
            the callee, no mutable place set reachable through `^_i` (mutable
            `^_i` itself, mutable external or erased external place sets, or
            `Core.Rc`'s mutable `^Q`) may overlap an immutably borrowed
            non-copying or unconstrained-generic value parameter's copy-depth
            places (`^v` and single-owned `^v.owned.any`). Read-only parts of
            `^_i` may still overlap `^v`, and mutable `^_i` may still overlap
            `v`'s external or `Core.Rc` place sets. On a `ref` binding, `^any`
            excludes value places just as other `ref` bindings do.
        3.  _`var` parameters:_ `^_i` does not overlap a `var` parameter's fresh
            local storage `^v`, direct fields, or `^v`'s own inline
            `may_overlap owned` places (before any `disjoint owned` hop). By
            contrast, `^_i` _may_ overlap `disjoint owned` storage (and its
            subobjects or `.any`) transitively in `^v.owned.any` (transferred in
            by `Core.Move`, such as `Core.Box.Elt`, `Core.Buf.Elts`, or symbolic
            `var v: T`'s `^v.owned.any`), as well as `v`'s external, erased
            external, and `Core.Rc` place sets.
        4.  _`shared` exclusivity:_ `shared ^_i` overlaps a non-`shared`
            parameter `^P.any` only at `shared` constituents (`Core.Arc` owned
            sets, `shared` external sets, or symbolic `T`'s `.any`), and a
            non-`shared` `^_i` overlaps `shared ^P.any` only at non-`shared`
            locked `guarded` places.

    -   **`^default` versus return `^any`:** `^_i` (and `^x` on
        `[const | shared] ^any ref x: T`) is excluded from `^default` so an
        unused `^any` parameter neither leaks into unannotated `^default.any`
        returns nor blocks `^default` promotion to mutable, while `^_i` remains
        included in explicit return `-> ^any` under standard qualifier
        narrowing.

For example, `FromWork` drops `work.scope` after reading `scope->id`, so `^any`
(`^_1 const`, matching `^S const`) places no aliasing constraint on callers:

```carbon
class Work(^C of Context, ^S const of Scope) [[may_overlap(^C, ^S)]] {
  var context: ^C Context*;
  var scope: ^S Scope*;
}

class PendingWork(^C of Context) {
  var context: ^C Context*;
  var scope_id: i32;
}

fn FromWork[^C](work: Work(^C, ^any)) -> PendingWork(^C) {
  return {.context = work.context, .scope_id = work.scope->id};
}
```

`^any` mirrors parameter-default mutability (bare `^any` mutable, `const ^any`
const-preserving in non-writable positions) and stays excluded from `^default`:

```carbon
fn ZeroSlice(s: Core.Slice(^any i32)) { s.Ref(0) = 0; }

fn LogAndKeep(ref ctx: Context, s: Core.Slice(const ^any i32)) -> ref Context {
  Core.Print(s.Ref(0));
  return ctx;  // ✅ `^default` contains only `^ctx` (mutable).
}
```

Inside a class whose parameters must be deeply disjoint, `Pair(^C, ^any)`
preserves non-overlap between `^_1` and `^C` while still allowing `^_1` to
overlap other parameters (`^z` and `^w`):

```carbon
class Pair(^A of i32, ^B of i32) { var a: ^A i32*; var b: ^B i32*; }

fn FirstOfPair[^C](p: Pair(^C, ^any), ref z: i32, ^ ref w: i32) -> ^C i32* {
  return p.a;
}
```

### Class-scope member shorthand

Inside a `class` scope where a current instance is unambiguous (such as a method
signature or field declaration), `^X` is shorthand for `^self.X` when `X` names
a field or member place set of the class. Because member names are already in
scope inside a class and have no standalone meaning without an instance, this
shorthand removes repetitive `self.` prefixes from signatures and field
declarations:

```carbon
class C {
  private var v: buf(i32);
  alias ^Elts = ^v.Elts;

  // `^Elts` is shorthand for `^self.Elts`.
  fn PushBack(ref self, x: i32) invalidate(^Elts);
  fn First(ref self) -> ^Elts ref i32;
}
```

### Comparison with Rust lifetime elision

Rust's lifetime elision rules assign a distinct lifetime to each elided input
and reject ambiguous multi-input returns. Carbon instead groups unannotated
inputs into `^default` and defaults returns to `^default.any`:

```carbon
fn Print(s: Core.Str());
// Means: fn Print[^_1 const](s: Core.Str(^_1)) [[^_1 <= ^default]];

fn SubStr(s: Core.Str(), until: u64) -> Core.Str();
// Means: fn SubStr[^_1 const](s: Core.Str(^_1), until: u64) [[^_1 <= ^default]]
//     -> Core.Str(const ^default.any);
// Because `Core.Str` is invariant, the body widens `s` explicitly (for example,
// `s.SubStr(0, until).Widen(const ^default.any)`) or declares an explicit
// `[^A const]` return `-> Core.Str(^A)`.

// ❌ Error (as in Rust): no parameter contributes to `^default`.
fn GetStr() -> Core.Str();

// ✅ Allowed in Carbon (rejected as ambiguous in Rust): return may alias `s`
// or `t` (body widens each branch with `.Widen(const ^default.any)`).
fn Frob(s: Core.Str(), t: Core.Str()) -> Core.Str();

fn GetMut(ref self) -> ref T;
// Means: fn GetMut(^default ref self) -> ^default.any ref T;

// `Core.Slice(const T)` introduces fresh const-preserving `^_1 <= ^default`.
// Unlike Rust, `-> ref Command` may reference `args` as well as `self` (and
// stays const-preserving). Write `-> ^self.any ref Command` to match Rust's
// elision rule.
fn Args[T: ToCStr](ref self, args: Core.Slice(const T)) -> ref Command;
```

## Associated place-set constants

Interfaces can declare associated place-set constants with
`let ^<id> [const | mutable] [of <type expr>];`:

```carbon
interface Container {
  let T: type;
  let ^Elts of T;
  fn Front(ref self) -> ^self.Elts ref T;
}
```

An associated place set on an interface is tied to the receiver _instance_, not
only to the implementing type: `^self.Elts` (or shorthand `^Elts`) inside the
interface, and `^x.(I.Elts)` on an instance `x` of a generic type `T: I`.
Instance association is required whenever an `impl` binds the constant to
`^self`, `self`'s fields, or `^self.owned` and two instances `x: T` and `y: T`
are in scope, so `y`'s return place set cannot convert to `^x.any`.

By contrast, a named constraint that declares `let ^Target [const | mutable]
[of <type expr>];` outside a `require forall [^S` ...`]` clause introduces a
**type-level** (non-`^self`-dependent) associated place set (`^P.(C.Target)`).
Because `^Target` is quantified outside `^S`, it cannot depend on `^self` or
single-owned `^self.owned`, stays disjoint from a value parameter's own
copy-depth borrow (`^p` / `^p.owned`), and is bounded by `Self`'s external place
sets and `Core.Rc`-style `unsafe owned` place sets. When deduced through a
covariant (`implicit_from`) associated extended type such as `ResultExtReturn`,
`^Target` binds to the exact minimal place set of the selected `impl`'s output
rather than an arbitrary superset.

For checked generics to remain sound, every `impl` must bind an associated place
set within `^self.any` or within the arguments to the interface itself,
preserving qualifier containment:

-   An `impl` may bind a const-preserving associated place set `let ^B` only to
    a place set whose mutability is at least as permissive as `^self.any`'s
    public mutability, and must not bind a non-`shared` associated place set
    (mutable, const-preserving, or always-const) to a `shared` place set (such
    as `Core.Arc`'s `shared ^Q`).
-   Binding a const-preserving `let ^B` to an always-const place set not visible
    as `const` in `Self`'s public signature (such as `const ^self.Sum` or a
    `Core.CppCompat.Const(T)` field) is rejected and requires `let ^B const`.
    Binding to a const-preserving or `const`-parameterized external parameter of
    `Self` (such as `Core.Slice(^A i32)`'s `^A` or `Core.Str(^E)`'s `^E`) stays
    valid because that parameter is visible in `Self`'s public signature and
    retained in `^self.any` at instantiation.
-   **Direct substitution for const-preserving associated place sets:** At a
    concrete call site, instantiating `^c.(I.Elts)` substitutes `^self = ^c`
    directly into the `impl`'s binding, matching
    [copy-depth immutability](mutability.md#copy-depth-immutability):
    -   _Owners_ (binding `^Elts = ^self.Elts`) inherit `^c`'s mutability: an
        always-const `^B ref cb: Core.Buf(i32)` with `[^B const]` yields
        always-const `const ^cb.Elts`.
    -   _Views_ (binding `^Elts = ^A`) keep `^A`'s own mutability: an
        always-const `^B ref cms: Core.Slice(^x i32)` still yields mutable `^x`,
        while `Core.Slice(const ^e i32)` and `Core.Str()` yield always-const
        `const ^e`.
-   **Inside checked generic bodies:** A const-preserving `^c.(I.Elts)` stays
    const-preserving in both directions. It is not promoted to mutable when `^c`
    is mutable (because `C` may be an always-const view such as `Core.Str`), and
    it is not degraded to always-const when `^c` is statically always-const
    (`[^A const]`, because `C` may be a mutable view such as
    `Core.Slice(^m Big)`). Thus calling `f(&c.Front())` while an immutable
    borrow `let v: C.T = c.Front();` is active is rejected even when `c` has
    `[^A const]`.

A class can expose private fields or owned place sets to satisfy an associated
place set using a public `alias` or a forward-declared member place set.

Interfaces that parameterize entry-validity preconditions (such as destruction
and deallocation) can also declare qualifier-agnostic _validity-set_ associated
constants using provisional `let ^<id> validity;` syntax (supporting `default`
and `final` bindings). Unlike access-qualified associated place sets, validity
sets cover both non-`shared` and `shared` constituents without qualifier
conflict, permit unioning non-`shared` and `shared` place sets, and cannot
appear in pointer, reference, or return types. Defaulting a validity set to
`^self.any` on an interface's symbolic `Self` denotes _full validity_ of
`self`, substituting every explicit and nested unowned external place-set
argument of the concrete implementing type alongside `^self.any`.

> **Open questions:**
>
> 1.  Because an `impl` can bind an associated place set to an external place
>     set (such as `Core.Slice(^A)`'s `^A`) or to `may_overlap owned`, generic
>     code without extra constraints must assume `^x.(I.Elts)` may overlap
>     `^x`, `x`'s fields, `^x.owned`, and `^y.(I.Elts)` for another `y: T`.
>     Should interfaces be able to declare an associated place set `disjoint` or
>     `owned`, or should callers write explicit constraints such as
>     `[[disjoint(^x, ^x.(I.Elts))]]`?
> 2.  What concrete syntax should we use for receiver projection
>     (`^x.(I.Elts)` versus `^x.Elts`), `impl` binding (`^self.Elts` versus
>     `^Self.Elts`), generic `where` constraints
>     (`T: Container where .^Elts <= ^A`), and `dyn` compatibility?

## Forward-declared member and local place sets

### Class members and declaration ordering

A class can forward-declare a public member place set with `let ^A [of T];` and
attach fields to it later:

```carbon
class C {
  // Public place sets:
  let ^A of i32;
  let ^B;

  // Public methods reference only public place sets:
  fn F(ref self) -> ^A*;
  fn G(ref self) -> ^B i32*;

  // Private fields define membership later:
  private ^A var x: i32;
  private ^A var y: i32;
  // `^A` is `^(x, y)`.

  private ^B var z: i32;
  private ^B var w: bool;
  // `^B` is `^(z, w)`.
}
```

Public methods may mention only public place sets, because callers must be able
to repeat those place-set names in their own return types and effects, and
opaque public names let private field names and implementation details change
without breaking callers. Forward declarations let a class present its public
API before private implementation details (enabling a style rule of public place
sets and fields, public methods, private place sets and fields, then private
methods). They also let an earlier field point to a later field without
constraining field layout:

```carbon
class D {
  let ^A of i32;
  var p: ^A*;
  ^A var x: i32;
  ^A var y: i32;
}
```

### Destruction order, globals, and acyclicity

Forward-declared place sets stay sound under reverse-order destruction. If an
earlier field of type `C(^B)` has a destructor that accesses `^B` and a later
field belongs to `^B`, destroying the later field invalidates `^B`, so safety
checking rejects the enclosing class's destructor unless `C(^B)`'s destructor
does not access `^B`:

```carbon
class Pair {
  var a: C;
  let ^B of C;
  var p: ^(a, B) C*;

  // Destroying `b` invalidates `^B`, so a custom destructor on `Pair` cannot
  // use `self.p` after `b` is destroyed.
  ^B var b: C;
}
```

At file scope, globals become `shared` after initialization and global pointers
use `^unsafe` (see [globals](data_race_safety.md#globals)). If file-scope
globals are destroyed in reverse order, the same invalidation rule rejects using
any reference into a later-declared global during destruction of an earlier one.

> **Open question:** Should globals be destroyed at all? If so, how does global
> destruction interact with globals being `shared` (since ordinary destruction
> takes a non-`shared` `ref self`, and ending the lifetime of a `shared` place
> is an error)?

To preserve the non-self-referential invariant required by containers and smart
pointers such as `Core.Optional(Core.Rc(C(^P)))` and `buf(C(^B))` (see
[multiple ownership](multiple_ownership.md#smart-pointer-destruction-cycles)),
forward-declared and flow-sensitive place sets obey a unified _acyclicity
restriction_ enforced on every declaration, assignment, control-flow join,
flow-check expansion, and `move`/`mix` flow-sensitive update:

1.  **No self-containment for unowned external arguments:** No place `x`
    (including a container's owned place set such as `^b.Elts`) may carry an
    unowned external place-set argument targeting `x`, an ancestor of `x`, or a
    descendant of `x`. This rejects direct self-cycles, descendant external
    arguments (`Outer(^o.x.Elts)` and `buf(Node(^b.Elts.x.Elts))`), and
    `move`/`mix` rewrites that would turn an external argument into a descendant
    of its own owner, while permitting class-internal sibling-field references
    such as `s.p: ^s.b.Elt i32*` (disjoint sibling subtrees).

2.  **No dependency cycles outside `unsafe owned` `abstract` edges:** Form the
    dependency graph over top-level variables, forward-declared place sets,
    `abstract` place sets, and (within a class) sibling fields with edges for:
    -   _unowned references:_ `u -> v` whenever `u` (or any field or owned
        descendant of `u`) carries an unowned external place-set argument
        targeting `v` (or any descendant of `v`), including unowned pointers
        targeting an `abstract` place set;
    -   _forward-declared membership:_ `^P -> m` whenever `m` joins
        forward-declared `^P`; and
    -   _`unsafe owned` `abstract` ownership:_ `u -> ^Q` whenever `u` (or any
        descendant of `u`) holds a `Core.Rc` or `Core.Arc` in `abstract ^Q`.

    Reject any cycle containing an unowned reference edge or a forward-declared
    membership edge (cycles are permitted _only_ when every edge in the cycle is
    an `unsafe owned` `abstract` edge).

This avoids mid-reallocation and mid-destruction reentrancy hazards (such as a
container element's `Move` or `Destroy` dereferencing back into the container,
reverse-field destruction reading an already-freed sibling through an external
parameter, or an unowned pointer targeting an `abstract` place set) while
preserving public-before-private API ordering, field layout, earlier locals
pointing to later locals, local pointers before loops, sibling-field
self-references, small-buffer optimization, forward-declared globals, and heap
`Core.Rc` cycles built solely through `unsafe owned` `abstract` edges. Starting
from the most restrictive safe rule leaves room to relax it later if experience
shows a need.

### Local forward declarations

The same syntax works inside a function body when a local pointer needs an
explicit static place set before all of its targets exist, without relying on
flow-sensitive place sets:

```carbon
fn F() {
  let ^A of i32;
  ^A var x: i32 = 0;
  var p: ^A* = &x;
  if (G()) {
    ^A var y: i32 = 1;
    if (H()) {
      p = &y;
    }
    Core.Print(*p);  // ✅ `y` is still alive in this block.
  }  // Destroying `y` invalidates `^y <= ^A`, invalidating `p`.
}
```

The acyclicity restriction applies to local variables as well.

### Forward-declaring owning place sets

A class can forward-declare a public owning place set that aliases or combines
fields' owning place sets without `unsafe`, using `disjoint owned ^Elts of T;`
or `may_overlap owned ^Elts of T;` (see
[ownership](ownership.md#declaring-owning-place-sets)). Writing `disjoint` or
`may_overlap` on the forward declaration makes non-overlap part of the class's
public contract rather than a private implementation detail.

> **Open question:** What syntax should declare place sets in `{`...`}` scopes
> and attach underlying fields' owning place sets to a forward-declared owning
> place set (tracked in
> [#8344](https://github.com/carbon-language/carbon-lang/issues/8344))?

## Infinite regular place sets

A loop over a recursive data structure can visit an unbounded chain of places
(`^*n`, `^n->A`, `^n->A.A`, and so on). While we may not recommend
implementing linked lists this way, developers can write such code and the
compiler must handle it. Carbon computes a finite fixed point automatically
using the prefix/suffix form `^A.B.any.(as C).M`, preserving both the
entry-path prefix and the trailing typed member for precision while staying
simple and predictable for developers to understand:

-   The prefix (`^A.B`, possibly multi-component) comes from the path on loop
    entry (or the first occurrence of the repeated enclosing concrete type
    `C_rep`, detected after expanding concrete `alias` declarations).
-   The suffix `.(as C).M` captures the trailing projection step's concrete
    receiver type and member or `alias` suffix shared across all elements in
    the set (allowing mutual cycles `A -> B -> A` to retain the trailing
    receiver type `B`, and collapsing intermediate segments on already-widened
    paths by way of `^A.B.any.`...`.(as C2).M2 == ^A.B.any.(as C2).M2`).
-   `.any.` matches any intermediate path segments between the prefix and the
    suffix.

The compiler uses this same repeated-type widening (alongside unioning `^p.any`
with `.any` of each direct place-set argument and each type-level external and
`unsafe owned` place set of every type argument of an unexpanded parameterized
interface -- covering concrete external arguments, concrete `unsafe owned` sets
including `Core.Rc` / `Core.Arc` defaults, explicit `[abstract ^Q]`, and
wrapper types carrying `unsafe owned` fields, plus the type-level erased
external and `unsafe owned` sets of symbolic type parameters and unexpanded
associated types) to guarantee termination during cyclic `[[^A <= ^B]]` closure
and pre-call re-deduction (see
[two-pass place-set deduction](alias_tracking.md#two-pass-place-set-deduction)).

```carbon
class ListNode {
  var x: i32;
  var next: Core.Optional(box(ListNode));
  alias ^A = ^next.Elt.Elt;

  // Inserts `n` (and its tail) after `self`. Effect syntax for recursive
  // ownership transfer is open; `while let` is placeholder syntax.
  fn InsertAfter(ref self, ^ var n: box(ListNode)) {
    var e: ListNode* = &*n;
    // `^*e` is `^n.Elt`.

    while let .Some(ref f: box(ListNode)) = e->next {
      // `^*f` is `^e->A`, which widens to `^n.Elt.any.(as ListNode).A`.
      e = &*f;
    }
    // After the loop, `^*e = ^(n.Elt, n.Elt.any.(as ListNode).A)`.
    // Adding `.A` reduces to a fixed point:
    //   `^(n.Elt, n.Elt.any.(as ListNode).A).A`
    //     == `^(n.Elt.A, n.Elt.any.(as ListNode).A.A)`
    //     == `^n.Elt.any.(as ListNode).A`.

    e->next = ~self.next;
    self.next = .Some(~n);
  }
}
```

Because `^A.B.any.(as C).M` is not a singleton place, assigning through it
appends to the place set rather than replacing it (see
[alias tracking](alias_tracking.md#non-singleton-place-set-updates)).

> **Open questions:** How should function signatures express ownership-transfer
> and invalidation effects on recursive structures such as `InsertAfter` or
> removing the _i_-th node? Should owned place sets distinguish single-object
> owners (such as `Core.Box` or an optional pointer) from multi-element
> containers?

## Future work

-   Using `^` for place-set expressions conflicts with the existing
    [bitwise complement and xor operators](/docs/design/expressions/bitwise.md);
    we expect to move those bitwise operators to another spelling.

-   We may add shorthand so `str` means `Core.Str()` without empty parentheses.

-   Classes with many place-set parameters may gain struct-pattern arguments
    (such as `ManyPointers({.^B = ^x})`) so callers can override a subset of
    place-set arguments while leaving covariant parameters flow-sensitive (once
    class parameters support opt-in covariance).

-   We may add place-set equality constraints `[[^A == ^B]]` so signatures can
    name compound expressions such as `^(B.C, E, F.G)` concisely.

-   An eternal place set (provisional `^eternal`, analogous to Rust's `'static`,
    adopting whatever special-root syntax
    [#8347](https://github.com/carbon-language/carbon-lang/issues/8347) settles)
    could explicitly name objects that are never invalidated or destroyed --
    such as global `let` backing storage, string literals returned from
    functions, `shared` globals, leaked objects, and Rust `&'static` references.
    Two models remain open alongside `shared` globals and Rust interoperability:
    1.  Distinct `const ^eternal` (pure immutable) and `shared ^eternal`
        (synchronized interior-mutable) forms.
    2.  Unifying `^eternal` under `shared` (`shared ^eternal`) together with a
        deep-immutability rule that permits a one-way conversion from a `shared`
        place set to always-const while preserving `shared` exclusivity and
        invalidation. Deeply immutable types would contain no `guarded` fields,
        no interior mutability, and no non-`shared` pointers, external place
        sets, or multiple-ownership handles such as `Core.Rc`.

    Whether an `impl` may bind an associated place set to `^eternal` (or whether
    `const ^any` / `const ^self.any` may widen to include immutable eternal
    storage) also remains open.

-   Public terse `=>` methods returning private fields could widen private place
    sets to an enclosing public place set (such as a declared public member
    place set or `^self.any`) if a clear rule is found for disambiguating
    multiple enclosing public place sets without discarding declared precision.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   Leads question
    [#8344: Place set declaration and definition syntax in scopes](https://github.com/carbon-language/carbon-lang/issues/8344)
-   Leads question
    [#8347: Keywords for place-set expressions](https://github.com/carbon-language/carbon-lang/issues/8347)
-   [Lifetime Elision -- The Rustonomicon](https://doc.rust-lang.org/nomicon/lifetime-elision.html)
