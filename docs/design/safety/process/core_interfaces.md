# Safety: `Core` interfaces

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [`Core.DerefPrimitive` and `Core.Deref`](#corederefprimitive-and-corederef)
-   [`Core.IndexWithPrimitive`, `Core.IndexWith`, and `Core.IndirectIndexWith`](#coreindexwithprimitive-coreindexwith-and-coreindirectindexwith)
-   [`Core.DestroyPrimitive`, `Core.Destroy`, `Core.SubobjectDestroy`, `Core.StaticDestroy`, `Core.TrivialDestroy`, and `Core.DynamicDestroyPrimitive`](#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive)
-   [`Core.Default`, `Core.DefaultOrUnformed`, and `Core.UnformedInit`](#coredefault-coredefaultorunformed-and-coreunformedinit)
-   [`Core.Copy` and `Core.Move`](#corecopy-and-coremove)
-   [`Core.Iterate`](#coreiterate)
-   [`Core.ImplicitAs` and `Core.AssignWith`](#coreimplicitas-and-coreassignwith)
-   [`Core.Call`, `Core.ExtReturn`, and `Core.Effect`](#corecall-coreextreturn-and-coreeffect)
-   [Operator interfaces](#operator-interfaces)
    -   [Settled safety classification summary](#settled-safety-classification-summary)
-   [Member binding, common types, custom value representations, and markers](#member-binding-common-types-custom-value-representations-and-markers)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

This working staging document (under `docs/design/safety/process/`, not a
landing-target file under `docs/design/safety/`) collects safety updates to
Carbon's standard `Core` interfaces that will land directly in the existing
non-safety design documents under `/docs/design/` (see
[the proposal roadmap](proposal_roadmap.md#non-safety-docsdesign-updates)). It
tracks how dereferencing, indexing, destruction, initialization, copying,
moving, iteration, conversions, assignment, calls, arithmetic/bitwise/comparison
and compound-assignment operators, member binding, common types, custom value
representations, and standard marker/helper constraints interact with
[place sets](../places.md), [mutability](../mutability.md),
[safety effects](../safety_effects.md), and
[initialization safety](../initialization.md). Full declarations of standard
library classes and example containers implementing these interfaces live in
[standard library API examples](../library_examples.md); see
[provisional spellings and conventions](../library_examples.md#provisional-spellings-and-conventions)
for which interface names and annotations are provisional.

## `Core.DerefPrimitive` and `Core.Deref`

`*` and `->` lower to `Core.DerefPrimitive`, an extended-type interface whose
associated output `ResultExtReturn: Core.ExtReturn` unifies value `self` versus
const-preserving `ref self` receivers, place sets, always-const/const-preserving
and `shared` qualifiers, and safety effects (such as C++ `operator*` carrying
`unknown`). Existing
[dereferencing customization](/docs/design/values.md#dereferencing-customization)
still sketches a stale `interface Pointer` (while
`core/prelude/operators/deref.carbon` defines `Core.CppUnsafeDeref`), and
pending proposal `#5389` did not migrate `Core.Deref` onto `Core.ExtType`. A
dedicated non-safety `Deref` proposal after `#5389` introduces
`Core.DerefPrimitive` (on `ResultExtType: Core.ExtType`) and `Core.Deref`
(`val Self`, pointer-like dereferencing) in `/docs/design/values.md` and
`/docs/design/expressions/pointer_operators.md`, after which `P11c` lands place
sets, const-preservation, and `Core.ConstDeref` directly on `P11b`'s
`ResultExtReturn: Core.ExtReturn` (with `P17` adding `shared`; see
[non_safety_proposals.md](non_safety_proposals.md#prerequisites-to-the-safety-dag)).

`Core.Deref` (mutable target) and `Core.ConstDeref` (always-const target) are
`val Self` named constraints for pointer-like types (built-in `^A T*`,
[`Core.Rc`](../library_examples.md#corerc), and custom smart pointers) that pin
`ResultExtReturn` to effect-free `Core.ExtType`. Because `let ^Target` is
declared outside `require forall [^S const of Self]`, `^Target` is a type-level
(non-`^self`-dependent) associated place set disjoint from `^self` and
single-owned `^self.owned`, bounded by `Self`'s external place sets and
`Core.Rc`-style `unsafe owned` place sets, and deduced to the exact minimal
place set of `ResultExtReturn`. Single owners such as
[`Core.Box`](../library_examples.md#corebox) implement `Core.DerefPrimitive`
directly with one const-preserving `ref` `impl` (`-> ^S.Elt ref T`) and one
`val` `impl` (`-> ^S.Elt val T`), keeping a single `ref` `impl` for `P17`
`shared` while leaving an optional `ref Self` deref named constraint to future
work; [`Core.Arc`](../library_examples.md#corearc) implements
`Core.DerefPrimitive` directly returning `shared ^Q ref T` (failing non-`shared`
`Core.Deref` and `Core.ConstDeref`). Built-in `^A T*` keeps `^A` safe
(non-`maybe_unsafe`) on `Core.DerefPrimitive` so dereferencing `^unsafe T*`
requires `unsafe`.

```carbon
interface Core.DerefPrimitive(implicit_into anchor Self: Core.ExtType) {
  let implicit_from ResultExtReturn: Core.ExtReturn;
  fn Op(fwd self: Self) -> fwd ResultExtReturn;
}

// Type-level `let ^Target` (declared outside `require forall [^S const of
// Self]`) is non-`^self`-dependent and deduced to the exact minimal place set
// of `ResultExtReturn`. `Core.Deref` requires a mutable non-`shared` target;
// `Core.ConstDeref` accepts any non-`shared` target as always-const.
constraint Core.Deref {
  let Result: type;
  let ^Target mutable of Result;
  require forall [^S const of Self]
      exttype(^S val Self) impls Core.DerefPrimitive
      where .ResultExtReturn = exttype(^Target ref Result);
  alias Op = Core.ValSelf(Core.DerefPrimitive).Op;
}

constraint Core.ConstDeref {
  let Result: type;
  let ^Target const of Result;
  require forall [^S const of Self]
      exttype(^S val Self) impls Core.DerefPrimitive
      where .ResultExtReturn = exttype(^Target ref Result);
  alias Op = Core.ValSelf(Core.DerefPrimitive).Op;
}

// Built-in pointer dereference (`^A T*` has a copying `value_rep`, so
// `exttype(^S val ^A T*)` collapses to `exttype(val ^A T*)`; `^A` stays
// non-`maybe_unsafe` so dereferencing `^unsafe T*` requires `unsafe`; `shared`
// pointer generalization is tracked in Gaps #14 and #66):
final impl forall [^A, T: type]
    exttype(val ^A T*) as Core.DerefPrimitive
    where .ResultExtReturn = exttype(^A ref T) {
  fn Op(self) -> ^A ref T;
}
```

## `Core.IndexWithPrimitive`, `Core.IndexWith`, and `Core.IndirectIndexWith`

Subscripting `a[i]` lowers to `Core.IndexWithPrimitive(implicit_into anchor
Self: Core.ExtType, implicit_into Subscript: Core.ExtType)` outputting
`let implicit_from ResultExtReturn: Core.ExtReturn;` (landed directly on
`P11b`'s `ResultExtReturn` in `P11c` so effectful indexing such as C++
`std::map::operator[]` carrying `unknown` is supported while pure `Core.ExtType`
embeds effect-free). Standard library owners (`Core.Buf`, `Core.HeapArray`,
`Core.Array`) implement `Core.IndexWithPrimitive` directly with one
const-preserving `ref` `impl` (`-> ^S.Elts ref T`) and one `val` `impl`
(`-> ^S.Elts val T`) -- preserving exact `^S.Elts` on concrete calls and a
single `ref` `impl` for `P17` `shared` -- while non-owning views (`Core.Str`,
`Core.Slice`, `Core.View`, all copying shallowly) implement
`exttype(val Self) as Core.IndexWithPrimitive` returning `exttype(^Elt ref T)`.

Each named constraint pins `.ResultExtReturn` to effect-free `exttype(`...`)`
with no separate `.Effect = ()` clause and quantifies erased place sets with
`require forall` (so non-copying receivers and subscripts work uniformly under
`exttype(val T) == exttype(^none val T)`):

-   **`Core.IndexValWith(SubscriptType)`:** Read-only generic indexing
    (including non-copying elements with zero copy) returning `^S.any val
    ElementType`. Satisfied by owners (`Core.Buf`, `Core.HeapArray`,
    `Core.Array`), mutable views (`Core.Slice(^m T)`), read-only views
    (`Core.Str`, `Core.View`, `Core.Slice(const ^e T)`), and computed copying
    ranges (`Range` returning `val i32`), while rejecting computed non-copying
    `var Big` returns that would dangle.
-   **`Core.IndexRefWith(SubscriptType)`:** Const-preserving reference indexing
    (`forall [^S of Self]`) returning `^S.any ref ElementType` (undergoing
    erased-external substitution when matching concrete views such as
    `Core.Slice(^m T)`). Because `^S` ranges over mutable receivers,
    always-const views (`Core.Str`, `Core.View`, `Core.Slice(const ^e T)`) fail
    `Core.IndexRefWith` (and therefore `Core.IndexWith`) and use
    `Core.IndexValWith` for read-only generic indexing.
-   **`Core.IndexWith(SubscriptType)`:** Conjunctive `match_first` requiring
    **both** `Core.IndexRefWith` and `Core.IndexValWith` (prioritizing
    `Core.IndexRefWith` inside generic bodies when `self` is a reference, with
    zero typecheck-pass `impl` specialization on `const`).
-   **`Core.IndirectIndexWith(SubscriptType)`:** Mutable view indexing with a
    type-level (non-`^self`-dependent) `let ^Elts mutable of ElementType;`
    declared outside `require forall` (disjoint from `^self` and single-owned
    `^self.owned`).

```carbon
interface Core.IndexWithPrimitive(
    implicit_into anchor Self: Core.ExtType,
    implicit_into Subscript: Core.ExtType) {
  let implicit_from ResultExtReturn: Core.ExtReturn;
  fn Op(fwd self: Self, fwd subscript: Subscript) -> fwd ResultExtReturn;
}

constraint Core.IndexValWith(SubscriptType: type) {
  let ElementType: type;
  require forall [^S const of Self, ^I const of SubscriptType]
      exttype(^S val Self) impls
          Core.IndexWithPrimitive(exttype(^I val SubscriptType))
      where .ResultExtReturn = exttype(^S.any val ElementType);
}

constraint Core.IndexRefWith(SubscriptType: type) {
  let ElementType: type;
  require forall [^S of Self, ^I const of SubscriptType]
      exttype(^S ref Self) impls
          Core.IndexWithPrimitive(exttype(^I val SubscriptType))
      where .ResultExtReturn = exttype(^S.any ref ElementType);
}

// Conjunctive `match_first` in named constraints (pending proposal `#5389`):
// requires both `Core.IndexRefWith` and `Core.IndexValWith`, prioritizing
// `Core.IndexRefWith` on reference expressions inside generic bodies.
constraint Core.IndexWith(SubscriptType: type) {
  let ElementType: type;
  match_first {
    extend require impls Core.IndexRefWith(SubscriptType)
        where .ElementType = ElementType;
    extend require impls Core.IndexValWith(SubscriptType)
        where .ElementType = ElementType;
  }
}

constraint Core.IndirectIndexWith(SubscriptType: type) {
  let ElementType: type;
  let ^Elts mutable of ElementType;
  require forall [^S const of Self, ^I const of SubscriptType]
      exttype(^S val Self) impls
          Core.IndexWithPrimitive(exttype(^I val SubscriptType))
      where .ResultExtReturn = exttype(^Elts ref ElementType);
}
```

## `Core.DestroyPrimitive`, `Core.Destroy`, `Core.SubobjectDestroy`, `Core.StaticDestroy`, `Core.TrivialDestroy`, and `Core.DynamicDestroyPrimitive`

Accepted object destruction on `trunk` (proposal
[#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362),
in `/docs/design/values.md#object-destruction`) splits class-local teardown
(`Core.Destroy`) from compiler-implemented subobject teardown
(`private interface Core.SubobjectDestroy`, no-op gated on
`T: Core.UnformedInit & Core.DestroyPrimitive` for `Core.MaybeUnformed(T)` per
`#7640`), combined by `Core.StaticDestroy`, plus compiler-implemented
`Core.TrivialDestroy` (explicitly implemented for `Core.MaybeUnformed(T)` when
`T: Core.UnformedInit & Core.TrivialDestroy`) and `Core.DynamicDestroy`.

Under the settled two-tier safety design
([decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)),
`Core.DestroyPrimitive` exposes a defaulted, place-parameterized associated
`Effect(^self): Core.Effect <= unknown = ()` (supporting external-owner
destructors such as `ClearOnDrop(^items)`, permissive `destroy`, and imported
C++ `unknown` destructors such as `~ClearGuard()`) and a monotonic,
qualifier-agnostic validity set `default let ^Used validity = ^self.any;`
(defaulting custom `Op` destructors to full validity while compiler-generated
`"no_op"` `impl`s, built-in `^A T*`, and `Core.TrivialDestroy` bind
`^Used = ^none`). `Core.SubobjectDestroy` synthesizes `SubobjectEffect(^self)`
(the union of field and base `TotalEffect`s) and `^SubobjectUsed` (the union of
field and base `TotalUsed` validity sets, checking reverse-order teardown so
destroying a later field or base does not invalidate an earlier one's
`TotalUsed`). `Core.DestroyPrimitive` derives `TotalEffect(^self)` as the
composition of `Effect(^self)` and `SubobjectEffect(^self)` and
`final let ^TotalUsed validity = ^(Used,
self.(Core.SubobjectDestroy.SubobjectUsed));` so types with default `"no_op"`
destructors holding external-owner or custom-destructor fields still propagate
their fields' effects and required-valid places through
`unsafe fn Core.StaticDestroy` and `Core.DynamicDestroyPrimitive` (which
declares an upper-bounded `let ^TotalUsed validity;` with
`Derived.TotalUsed <= Base.TotalUsed`, copying
`Core.DestroyPrimitive.TotalUsed` for `final` types and defaulting to full
validity of `self` on `base` and `abstract` classes).

The user-facing named constraints `Core.Destroy` and `Core.DynamicDestroy` bound
`.TotalEffect(^self) <= invalidate(^self.owned.any)` and leave `.^TotalUsed`
unconstrained: everyday checked generics creating or destroying local or
temporary `T` values (such as `fn SumThree[T: Core.Add & Core.Destroy](a: T,
b: T, c: T) -> T` and `Core.Iterate`) stay boilerplate-free and accept all
standard Carbon value types and parameterless C++ classes (`Cpp.std.string`,
`Cpp.std.vector(i32)`, whose `unknown` reduces to `invalidate(^self.owned.any)`
when no external mutable place sets are in scope; see
[the `unknown` effect](../safety_effects.md#the-unknown-effect) and Gap `#56`),
while `Core.TrivialDestroy` pins `.^TotalUsed = ^none`, and generic containers
(`Core.Box`, `Core.Buf`, `Core.Optional`, `Core.HeapArray`,
`Core.DefaultOrUnformed`) constrain `Core.DestroyPrimitive` /
`Core.DynamicDestroyPrimitive` and propagate `T.TotalEffect` and `T.TotalUsed`
(note: Gap `#79` tracks an open soundness hole where `unsafe owned`
`abstract ^Q` in `Core.Rc`/`Core.Arc` satisfies `<= invalidate(^self.owned.any)`
yet can still invalidate caller-visible places when a checked generic destroys a
local temporary `T`). For `final` types,
`Core.DynamicDestroyPrimitive.TotalEffect(^self)` copies
`Core.DestroyPrimitive.TotalEffect(^self)`; for `base` and `abstract` classes,
it acts as a virtual-effect bound covering every derived class's `TotalEffect`
(that is, `Derived.TotalEffect(^self)` bounded by
`Base.DynamicDestroyPrimitive.TotalEffect(^self)`), defaulting to
`invalidate(^self.owned.any)` with wider bounds (such as `unknown`) declared
explicitly on the base class (concrete base-class opt-in syntax remains open
alongside Gap `#57` and
[virtual method safety effects](../inheritance.md#virtual-method-safety-effects)).
Note that `trunk` `/docs/design/values.md#dynamic-destruction` currently states
that calling `Core.DynamicDestroy.Op` is safe, which remains open in Gap `#57`
alongside `Core.Box` dynamic layout metadata.

```carbon
interface Core.DestroyPrimitive;

// Two-tier `#7362`-aligned destruction with associated `Core.Effect` and
// qualifier-agnostic `^Used` / `^TotalUsed` validity sets (`+` effect
// composition and `let ^... validity;` are provisional; following `#7362`,
// `friend Core.DestroyPrimitive;` grants `require impls Core.SubobjectDestroy`,
// and `Core.StaticDestroy` has toolchain/friend access to both `private` `Op`
// methods):
private interface Core.SubobjectDestroy {
  let implicit_from SubobjectEffect(^self of Self): Core.Effect <= unknown;
  let ^SubobjectUsed validity;
  private final fn Op(ref self: partial Self)
      effect(SubobjectEffect(^self))
      [[uses(self, ^SubobjectUsed)]] = "destroy.subobjects";
  friend Core.DestroyPrimitive;
}

interface Core.DestroyPrimitive {
  require impls Core.SubobjectDestroy;
  default let implicit_from Effect(^self of Self): Core.Effect <= unknown = ();
  // Derived total effect composing `Effect(^self)` and
  // `Self.(Core.SubobjectDestroy.SubobjectEffect)(^self)` (`+` provisional):
  final let implicit_from TotalEffect(^self of Self): Core.Effect <= unknown =
      Effect(^self) + Self.(Core.SubobjectDestroy.SubobjectEffect)(^self);
  // Defaults to full validity (`^self.any`) on custom `Op`s; compiler-generated
  // `"no_op"` `impl`s bind `^Used = ^none`:
  default let ^Used validity = ^self.any;
  final let ^TotalUsed validity =
      ^(Used, self.(Core.SubobjectDestroy.SubobjectUsed));
  private default fn Op(ref self: partial Self)
      effect(Effect(^self))
      [[uses(self, ^Used)]] = "no_op";
}

// Type-level named constraint for everyday checked generics (leaves
// `.^TotalUsed` unconstrained):
constraint Core.Destroy {
  extend require impls Core.DestroyPrimitive
      where .TotalEffect(^self) <= invalidate(^self.owned.any);
}

// Compiler-verified sequencing: `Core.DestroyPrimitive.Op` is checked against
// `^Used`, for every field or base `f` no invalidation newly added to
// `Invalidated(f)` during `Op` may overlap `f`'s `TotalUsed`, and then
// `Core.SubobjectDestroy.Op` runs:
unsafe fn Core.StaticDestroy[T: Core.DestroyPrimitive](ref x: T)
    effect(T.TotalEffect(^x))
    [[uses(x, ^x.(Core.DestroyPrimitive.TotalUsed))]] {
  x.(Core.DestroyPrimitive.Op)();
  x.(Core.SubobjectDestroy.Op)();
}

// Compiler-implemented marker interface for trivially destructible types
// (requiring `Core.Destroy` with `.^TotalUsed = ^none`, matching
// `core/prelude/destroy.carbon`):
interface Core.TrivialDestroy {
  require impls Core.Destroy where .^TotalUsed = ^none;
}

// Note: `trunk` `values.md` currently declares `Op` safe (see Gap #57).
// For `final` types, `TotalEffect` and `^TotalUsed` copy
// `Core.DestroyPrimitive`; for `base`/`abstract` classes, both act as virtual
// upper bounds covering all derived overrides (`TotalEffect` defaults to
// `invalidate(^self.owned.any)`, `^TotalUsed` defaults to full validity of
// `self`; syntax for declaring wider effect or narrower validity bounds is
// open):
interface Core.DynamicDestroyPrimitive {
  let implicit_from TotalEffect(^self of Self): Core.Effect <= unknown;
  let ^TotalUsed validity;
  final fn Op(ref self)
      effect(TotalEffect(^self))
      [[uses(self, ^TotalUsed)]] = "destroy.dynamic";
}

constraint Core.DynamicDestroy {
  extend require impls Core.DynamicDestroyPrimitive
      where .TotalEffect(^self) <= invalidate(^self.owned.any);
}
```

## `Core.Default`, `Core.DefaultOrUnformed`, and `Core.UnformedInit`

Uninitialized **local** declarations `var x: T;` use compiler-sealed
`Core.DefaultOrUnformed` to choose between `Core.Default.Op()` (starting
_definitely initialized_) and `Core.UnformedInit.Op()` (starting _definitely
unformed_ for concrete `T`, or _maybe unformed_ for generic
`T: Core.UnformedInit`; see
[unformed state and runtime enforcement](../initialization.md#unformed-state-and-runtime-enforcement)
and
[flow-sensitive tracking and uninitialized declarations](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)).
All six unformed-state interfaces below are `unsafe interface`s (with `private`
interface members), anchored by the root of `Self` in its declaring file (never
only by a type argument; single `Core` file for built-in root types). Built-in
non-null pointer `^A T*` implements `Core.IsUnformed` with a null sentinel and
binds `^Used = ^A` (because comparing a freed `poison` pointer against null and
branching is undefined behavior); synthesized `Core.IsUnformed` for
`Core.UnformedInvalid` unions `Core.IsUnformed.Used` across both
`Core.UnformedInvalid.StructT` and `Core.UnformedHarden.StructT`, and
`Core.IsUnformed`-guarded destruction (including recursively across member-wise
composites) folds every invoked `Core.IsUnformed.Used` into destruction
validity.

```carbon
interface Core.Default {
  fn Op() -> Self;
}

unsafe interface Core.UnformedInit {
  private let StructT: type;
  fn Op() -> Core.MaybeUnformed(Self);
}

unsafe interface Core.IsUnformed {
  require impls Core.UnformedInit;
  default let ^Used validity = ^self.any;
  fn Op(self: Core.MaybeUnformed(Self)) -> bool [[uses(self, ^Used)]];
}

unsafe interface Core.UnformedInvalid {
  require impls Core.IsUnformed;
  private let StructT: type;
  private let Value: StructT;
}

unsafe interface Core.UnformedNoop {
  require impls Core.UnformedInit;
  private let StructT: type;
  private let Value: StructT;
}

unsafe interface Core.UnformedHardenInit {
  require impls Core.UnformedInit;
  private let StructT: type;
  fn Op() -> Core.MaybeUnformed(Self);
}

unsafe interface Core.UnformedHarden {
  require impls Core.UnformedInit;
  private let StructT: type;
  private let Value: StructT;
}

// Compiler-sealed interface (no `impl`s outside the `final match_first` block
// below; `ResultT: Core.DestroyPrimitive` directly supplies scope-exit
// destruction for uninitialized locals, including external-owner guards,
// without forming `Core.MaybeUnformed(T)`):
interface Core.DefaultOrUnformed {
  require impls Core.DestroyPrimitive;
  let ResultT: Core.DestroyPrimitive;
  fn Op() -> ResultT;
}

final match_first {
  impl forall [T: Core.Default & Core.DestroyPrimitive]
      T as Core.DefaultOrUnformed {
    where ResultT = T;
    fn Op() -> T { return T.impl(Core.Default.Op)(); }
  }

  impl forall [T: Core.UnformedInit & Core.DestroyPrimitive]
      T as Core.DefaultOrUnformed {
    where ResultT = Core.MaybeUnformed(T);
    fn Op() -> Core.MaybeUnformed(T) { return T.impl(Core.UnformedInit.Op)(); }
  }
}
```

## `Core.Copy` and `Core.Move`

`Core.Copy` stays strictly effect-free with plain `type` (`fn Op(self) -> Self`,
deeply for single owners, shallowly for pointers, views, and multiple owners;
built-in `^A T*` implements `Core.Copy` with `^A maybe_unsafe` per Gap `#27`).
Destructive `Core.Move` carries the fixed safety effect
`move_from(^self) move(^self, ^return)` (preventing moved-to destruction UAF,
Gap `#62(2)`); any future non-destructive C++ `T&&` or custom move belongs on a
separate associated-effect interface (Gaps `#38`, `#45`, `#47`).

```carbon
interface Core.Copy {
  fn Op(self) -> Self;
}

// Provisional destructive-move interface (fixed ownership-transfer effect):
interface Core.Move {
  fn Op(ref self) -> Self move_from(^self) move(^self, ^return);
}
```

## `Core.Iterate`

`for` loops lower to `Core.IteratePrimitive`, whose defaulted associated
effects (`NewCursorEffect = ()` and
`NextEffect = invalidate(^cursor.owned.any)`, bounded by `<= unknown`) support
cursors that own heap storage as well as `CppRangeForIterate`'s `unknown` C++
iterator operations. The `Core.Iterate` named constraint pins
`.NewCursorEffect(^self) = ()` and bounds
`.NextEffect(^self, ^cursor) <= invalidate(^cursor.owned.any)` (so pure cursors
such as `i32` as well as heap-owning cursors satisfy `Core.Iterate` without
boilerplate). Supporting by-reference iteration over views and non-copyable
containers remains future work.

```carbon
interface Core.IteratePrimitive {
  let ElementType: Core.Copy & Core.DestroyPrimitive;
  let CursorType: Core.DestroyPrimitive;
  default let implicit_from NewCursorEffect(^self of Self): Core.Effect
      <= unknown = ();
  default let implicit_from NextEffect(^self of Self,
                                       ^cursor of CursorType): Core.Effect
      <= unknown = invalidate(^cursor.owned.any);
  fn NewCursor(self) -> CursorType effect(NewCursorEffect(^self));
  fn Next(self, ref cursor: CursorType) -> Core.Optional(ElementType)
      effect(NextEffect(^self, ^cursor));
}

constraint Core.Iterate {
  extend require impls Core.IteratePrimitive
      where .ElementType impls Core.Copy & Core.Destroy
        and .CursorType impls Core.Destroy
        and .NewCursorEffect(^self) = ()
        and .NextEffect(^self, ^cursor) <= invalidate(^cursor.owned.any);
}
```

## `Core.ImplicitAs` and `Core.AssignWith`

Pending proposal `#5389` defines `Core.ImplicitAsPrimitive` and
`Core.AsPrimitive` (with named constraints `Core.ImplicitAs` and `Core.As`),
while pending proposal `#7640` defines `Core.UnsafeAs` on `type` and leaves
`Core.UnsafeAsPrimitive` as future work (requiring `Core.Copy` on synthesized
`Core.UnsafeAs` implementations for `unsafe adapt` and `Core.MaybeUnformed(T)`
until reconciled). Reconciling them into
`Core.ImplicitAsPrimitive -> Core.AsPrimitive -> Core.UnsafeAsPrimitive` and
upgrading their return output to
`let implicit_from ResultExtReturn: Core.ExtReturn where .type = Dest;`
(constraining `ResultExtReturn` to a single-branch return whose embedded
`Core.ExtType` has `.type = Dest`, avoiding ambiguity once future
multi-alternative `Core.ExtReturn` sums exist) lets all three take `Dest: type`
as input and produce return category, place sets, and safety effects (such as
`move(^self, ^return)` on consuming `var` upcasts -- with `^self`/`^return`
binding inside `ResultExtReturn` coupled to Gap `#55` -- or C++ `unknown`) as an
associated output (see
[`impl` selection and `Core.ImplicitAs`](../alias_tracking.md#impl-selection-and-coreimplicitas)),
while `Core.ImplicitAs(Dest)`, `Core.As(Dest)`, and `Core.UnsafeAs(Dest)` pin
`.ResultExtReturn = exttype(var Dest)` (effect-free).

Likewise, `Core.AssignWithPrimitive(implicit_into U: Core.ExtType)` implements
`=` for both value (`exttype(val U)`) and consuming move-only (`exttype(var U)`,
used by [`Core.Box`](../library_examples.md#corebox) and
[`Core.Optional`](../library_examples.md#coreoptional)) right-hand sides with a
defaulted, place-parameterized `Effect(^self, ^other): Core.Effect <= unknown =
invalidate(^self.owned.any)` (bounded `<= invalidate(^self.owned.any)` on
`Core.AssignWith(U)`), with the same extended-type and associated-effect
generalization (keeping fixed `init(^self)`) on `Core.AssignUnformedWith`,
`Core.AssignToUnformedWith`, and `Core.AssignDefaultOrUnformedWith` (see
[assignment to unformed and maybe-unformed targets](../initialization.md#assignment-to-unformed-and-maybe-unformed-targets)).
Built-in pointer assignment and destruction opt into running on invalidated
targets through orthogonal provisional `[[uses(self, ^none)]]` and
`[[overwrites(self)]]` contracts (with `^A maybe_unsafe` per Gap `#27`), while
owning types pair `[[uses(self, ^self.(Core.DestroyPrimitive.TotalUsed))]]` (or
full validity) with `[[overwrites(self)]]` so assignment destroys the old value
before overwriting `self` and replaces flow-sensitive place sets on singleton
disjoint locals (see
[flow-sensitive local assignment and overwrite contracts](../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)).

```carbon
// Extended-type conversion interface (`ResultExtReturn` is constrained to a
// single-branch return with `.type = Dest`, carrying category, place sets, and
// safety effects -- with `^self`/`^return` binding coupled to Gap #55;
// `Core.ImplicitAs(Dest)` quantifies `require forall [^S const of Self]` over
// `exttype(^S val Self)` and pins `.ResultExtReturn = exttype(var Dest)`
// effect-free):
interface Core.ImplicitAsPrimitive(implicit_into Self: Core.ExtType,
                                   Dest: type) {
  let implicit_from ResultExtReturn: Core.ExtReturn where .type = Dest;
  fn Convert(fwd self: Self) -> fwd ResultExtReturn;
}

// Extended-type simple assignment (`Core.AssignWith(U)` quantifies `^U const
// of U` for non-copying `val` inputs and bounds `.Effect <=
// invalidate(^self.owned.any)`; move-only `var other` uses `exttype(var U)`):
interface Core.AssignWithPrimitive(implicit_into U: Core.ExtType) {
  default let implicit_from Effect(^self of Self, ^other of U.type): Core.Effect
      <= unknown = invalidate(^self.owned.any);
  fn Op(ref self: Self, fwd other: U) effect(Effect(^self, ^other));
}
constraint Core.AssignWith(U: type) {
  extend require forall [^U const of U]
      impls Core.AssignWithPrimitive(exttype(^U val U))
      where .Effect(^self, ^other) <= invalidate(^self.owned.any);
}

// Safe uniform assignment valid on both unformed and formed targets. After
// stripping any leading `partial` qualifier, the evaluated type structure of
// `Self` must have a concrete non-`Core.MaybeUnformed` root type (rejecting a
// type parameter, associated type, or `Core.MaybeUnformed(U)` at its
// declaration); `ref self` must remain unannotated and function-scoped
// non-escaping.
interface Core.AssignUnformedWithPrimitive(implicit_into U: Core.ExtType) {
  require impls Core.UnformedInit;
  default let implicit_from Effect(^self of Core.MaybeUnformed(Self),
                                   ^other of U.type): Core.Effect
      <= unknown = invalidate(^self.Elt.owned.any);
  fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U)
      init(^self) effect(Effect(^self, ^other));
}
constraint Core.AssignUnformedWith(U: type) {
  extend require forall [^U const of U]
      impls Core.AssignUnformedWithPrimitive(exttype(^U val U))
      where .Effect(^self, ^other) <= invalidate(^self.Elt.owned.any);
}
constraint Core.AssignUnformed {
  extend require impls Core.AssignUnformedWith(Self);
}

// Compiler-sealed interface (four `final match_first` arms in `Core`:
// `AssignUnformedWithPrimitive(U)`, `AssignUnformedWithPrimitive(exttype(var Self))`
// + `ImplicitAsPrimitive` composing conversion and assignment effects,
// `IsUnformed` + `Move` + `DestroyPrimitive` + `AssignWithPrimitive(U)` with
// post-conversion `IsUnformed` re-check, and `UnformedNoop` + `Move` +
// `DestroyPrimitive` + `AssignWithPrimitive(U)`; Arms 3 and 4 compose
// `DestroyPrimitive.TotalEffect(^self.Elt)` with `AssignWithPrimitive(U).Effect`
// and any conversion effect):
interface Core.AssignToUnformedWithPrimitive(implicit_into U: Core.ExtType) {
  require impls Core.UnformedInit & Core.AssignWithPrimitive(U);
  default let implicit_from Effect(^self of Core.MaybeUnformed(Self),
                                   ^other of U.type): Core.Effect
      <= unknown = invalidate(^self.Elt.owned.any);
  fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U)
      init(^self) effect(Effect(^self, ^other));
}
constraint Core.AssignToUnformedWith(U: type) {
  extend require forall [^U const of U]
      impls Core.AssignToUnformedWithPrimitive(exttype(^U val U))
      where .Effect(^self, ^other) <= invalidate(^self.Elt.owned.any);
}

// Compiler-sealed interface strictly for static-only uninitialized places
// under `Core.DefaultOrUnformed` (`final match_first` arms require
// `T: Core.Default & Core.DestroyPrimitive & Core.AssignWithPrimitive(U)` and
// `T: Core.AssignToUnformedWithPrimitive(U) & Core.DestroyPrimitive`):
interface Core.AssignDefaultOrUnformedWithPrimitive(
    implicit_into U: Core.ExtType) {
  require impls Core.DefaultOrUnformed & Core.AssignWithPrimitive(U);
  default let implicit_from Effect(
      ^self of Self.(Core.DefaultOrUnformed.ResultT),
      ^other of U.type): Core.Effect <= unknown = invalidate(^self.owned.any);
  fn Op(ref self: Self.(Core.DefaultOrUnformed.ResultT), fwd other: U)
      init(^self) effect(Effect(^self, ^other));
}
constraint Core.AssignDefaultOrUnformedWith(U: type) {
  extend require forall [^U const of U]
      impls Core.AssignDefaultOrUnformedWithPrimitive(exttype(^U val U))
      where .Effect(^self, ^other) <= invalidate(^self.owned.any);
}

// `final match_first` forwarding `Core.MaybeUnformed(T)` assignment on
// `Core.AssignWithPrimitive(U)` (covering both `val U` and move-only `var U`,
// with invalidated-pointer `[[uses]]` + `[[overwrites]]` prioritized first;
// `^A`/`^B` also accept `maybe_unsafe` per Gap #27, and `shared` pointer
// support is tracked for `P17` alongside Cluster 4 Gaps #14 and #66) without
// adding `init(^self)` to `Core.AssignWithPrimitive.Op`:
final match_first {
  impl forall [^A, ^B <= ^A, T: type]
      Core.MaybeUnformed(^A T*) as Core.AssignWithPrimitive(exttype(val ^B T*)) {
    where Effect(^self, ^other) = ();
    fn Op(ref self: Core.MaybeUnformed(^A T*), other: ^B T*)
        [[uses(self, ^none)]] [[overwrites(self)]] {
      self.((^A T*).impl(
          Core.AssignToUnformedWithPrimitive(exttype(val ^B T*)).Op))(other);
    }
  }

  impl forall [U: Core.ExtType, T: Core.AssignToUnformedWithPrimitive(U)]
      Core.MaybeUnformed(T) as Core.AssignWithPrimitive(U) {
    where Effect(^self, ^other) =
        T.(Core.AssignToUnformedWithPrimitive(U).Effect)(^self, ^other);
    fn Op(ref self: Core.MaybeUnformed(T), fwd other: U)
        effect(Effect(^self, ^other)) {
      self.(T.impl(Core.AssignToUnformedWithPrimitive(U).Op))(fwd other);
    }
  }
}

// Built-in pointer `^A T*` assignment and destruction opt into running after
// `^A` is invalidated (provisional contract syntax; `^A` accepts `maybe_unsafe`
// per Gap #27, and `shared` pointer support is tracked for `P17` alongside
// Cluster 4 Gaps #14 and #66; taking `other: ^B T*` with `^B <= ^A` avoids
// reading `other` in an invalidated `^A`, and dedicated
// `[[uses(self, ^none)]] [[overwrites(self)]]` arms cover `AssignWithPrimitive`,
// `AssignUnformedWithPrimitive`, and `AssignToUnformedWithPrimitive`):
final impl forall [^A, ^B <= ^A, T: type]
    ^A T* as Core.AssignUnformedWithPrimitive(exttype(val ^B T*)) {
  where Effect(^self, ^other) = ();
  fn Op(ref self: Core.MaybeUnformed(Self), other: ^B T*)
      init(^self) [[uses(self, ^none)]] [[overwrites(self)]];
}
final impl forall [^A, ^B <= ^A, T: type]
    ^A T* as Core.AssignWithPrimitive(exttype(val ^B T*)) {
  where Effect(^self, ^other) = ();
  fn Op(ref self, other: ^B T*) [[uses(self, ^none)]] [[overwrites(self)]];
}
final impl forall [^A, T: type] ^A T* as Core.DestroyPrimitive {
  where Effect(^self) = ();
  where ^Used = ^none;
  private fn Op(ref self: partial Self) [[uses(self, ^none)]] = "no_op";
}
```

## `Core.Call`, `Core.ExtReturn`, and `Core.Effect`

Indirect calls lower to `Core.CallPrimitive` (with named constraint `Core.Call`
and `call(`...`)` / `call[val/ref/var](`...`)` facet type syntax supporting
`ref` and `var` parameters; `#8363`'s `Core.UnsafeCall`, with its `final`
blanket from `Core.Call`, pairs with this once `#8363` and `P11b` land).
`Core.ExtReturn` (embedding `Core.ExtType` as a single-branch, effect-free
return, pairing return `Core.ExtType` with `Core.Effect`, and generalizing to
sums of `(ExtType_i, Effect_i)` return alternatives in future work) serves as
the associated return output `ResultExtReturn: Core.ExtReturn` across
`Core.CallPrimitive` and all single-method value- or reference-returning
`*Primitive` operator, conversion, indexing, and dereferencing interfaces so
higher-order functions and operators deduce and propagate `Core.Effect` without
adding effects to `Core.ExtType` (see
[effect propagation with `Core.Effect`](../higher_order_functions.md#effect-propagation-with-coreeffect)
and [safety effects](../safety_effects.md#overview)). `()`-returning and
multi-method `*Primitive` interfaces (`Core.Assign*WithPrimitive`,
`Core.DestroyPrimitive`, `Core.IncPrimitive`/`Core.DecPrimitive`,
`Core.EqWithPrimitive`, `Core.OrderedWithPrimitive`, `Core.IteratePrimitive`)
use plain associated `Core.Effect` constants, and destructive `Core.Move` uses
fixed `move_from(^self) move(^self, ^return)`.

```carbon
// Extended-type call interface, with `ResultExtReturn` carrying the return
// `Core.ExtType` and `Core.Effect` (and future alternative return paths;
// simplified signature):
interface Core.CallPrimitive(implicit_into anchor Self: Core.ExtType,
                             ... implicit_into each Arg: Core.ExtType) {
  let implicit_from ResultExtReturn: Core.ExtReturn;
  fn Op(fwd self: Self, ... fwd each arg: each Arg) -> fwd ResultExtReturn;
}

// Provisional compile-time type of function call outcomes (currently a single
// `(Core.ExtType, Core.Effect)` pair into which plain `Core.ExtType` embeds as
// effect-free; future work generalizes this to sums of `(ExtType_i, Effect_i)`
// return alternatives):
class Core.ExtReturn;

// Provisional compile-time type of safety-effect values and effect parameters
// (including place-parameterized `E(^y)` and exclusions such as
// `Core.Effect - invalidate(^F.any)`):
class Core.Effect;
```

## Operator interfaces

Pending proposal `#5389` generalizes arithmetic, bitwise, comparison, and
compound-assignment operators onto two tiers (`*Primitive` interfaces over
`Core.ExtType` paired with type-level named constraints), leaving `Core.Inc` and
`Core.Dec` unchanged. Under the settled standard-`Core`-interface safety design
([decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)),
each group extends that two-tier split to safety effects:

-   **Arithmetic and bitwise value operators (`Core.ExtReturn`)**
    ([arithmetic extensibility](/docs/design/expressions/arithmetic.md#extensibility),
    [bitwise extensibility](/docs/design/expressions/bitwise.md#extensibility)):
    `Core.NegatePrimitive` (`anchor` on `Self`), `Core.AddWithPrimitive`
    through `Core.ModWithPrimitive`, `Core.BitComplementPrimitive` (`anchor`),
    `Core.BitAndWithPrimitive` through `Core.BitXorWithPrimitive`,
    `Core.LeftShiftWithPrimitive` (`anchor`), and
    `Core.RightShiftWithPrimitive` (`anchor`) upgrade `#5389`'s `ResultExtType`
    to `default let implicit_from ResultExtReturn: Core.ExtReturn = exttype(var
    Self.type);` (allowing effectful `ref` operands such as
    `(ref out_stream) << x;` and C++ `unknown` overloads). The type-level named
    constraints `Core.Negate`, `Core.AddWith` through `Core.ModWith`,
    `Core.BitComplement`, and `Core.BitAndWith` through `Core.RightShiftWith`
    (plus `Core.Add` through `Core.Mod` and `Core.BitAnd` through
    `Core.RightShift`) quantify `require forall [^S const of Self, ^U const of
    U]` over `exttype(^S val Self)` and `exttype(^U val U)` (collapsing to
    `exttype(val` ...`)` for copying operands) and pin `.ResultExtReturn =
    exttype(var Result)` (effect-free).
-   **Comparison operators (associated `Core.Effect`)**
    ([comparison extensibility](/docs/design/expressions/comparison_operators.md#extensibility)):
    Multi-method `Core.EqWithPrimitive` (`Equal`, `NotEqual`) and
    `Core.OrderedWithPrimitive` (`Compare`, `Less`, `LessOrEquivalent`,
    `Greater`, `GreaterOrEquivalent`) keep `fwd` `Core.ExtType` operands and
    fixed `bool` / `Ordering` returns, adding one shared
    `default let implicit_from Effect(^self of Self.type, ^other of U.type):
    Core.Effect <= unknown = ();` per interface (supporting C++ `operator==`/`<`
    carrying `unknown`). Named constraints `Core.EqWith`, `Core.Eq`,
    `Core.OrderedWith`, and `Core.Ordered` quantify
    `require forall [^S const of Self, ^U const of U]` over
    `exttype(^S val Self)` and `exttype(^U val U)` and pin
    `.Effect(^self, ^other) = ()`.
-   **Compound-assignment, increment, and decrement operators (associated
    `Core.Effect`)**
    ([assignment extensibility](/docs/design/assignment.md#extensibility)):
    `Core.AddAssignWithPrimitive` through `Core.RightShiftAssignWithPrimitive`
    keep `(ref self, fwd other: U)` (`implicit_into U: Core.ExtType`) and add
    `default let implicit_from Effect(^self of Self, ^other of U.type):
    Core.Effect <= unknown = invalidate(^self.owned.any);`, quantified with
    `require forall [^U const of U]` over `exttype(^U val U)` and bounded
    `<= invalidate(^self.owned.any)` on `Core.AddAssignWith` through
    `Core.RightShiftAssignWith` and their single-type constraints. The
    [default compound-assignment blanket](/docs/design/assignment.md#defaults)
    updates to constrain `OpWithPrimitive` (extracting the return `Core.ExtType`
    from `ResultExtReturn` for `Core.AssignWithPrimitive`, supporting move-only
    `var` results, and composing `OpWithPrimitive`'s effect with
    `AssignWithPrimitive`'s `Effect`; or, if scoped to effect-free `OpWith(U)`,
    propagating `AssignWithPrimitive(exttype(var .Self.Result)).Effect`).
    `Core.Inc` and `Core.Dec` split into `Core.IncPrimitive` /
    `Core.DecPrimitive` carrying
    `default let implicit_from Effect(^self of Self): Core.Effect <= unknown =
    ();` (supporting `i32`, reallocating `BigInt`/owned-stack iterators, and C++
    `operator++`/`--` carrying `unknown`), with `Core.Inc` / `Core.Dec`
    bounding `.Effect(^self) <= invalidate(^self.owned.any)`.

### Settled safety classification summary

| Interface group | `*Primitive` tier | Named constraint tier |
| :--- | :--- | :--- |
| `Core.Call`, `Core.Deref` / `Core.ConstDeref`, `Core.IndexWith` / `Core.IndirectIndexWith`, conversions (`ImplicitAs`/`As`/`UnsafeAs`), arithmetic (6), bitwise/shift (6) | `Core.ExtType` inputs + `ResultExtReturn: Core.ExtReturn` | Quantify erased place sets with `require forall` and pin `.ResultExtReturn = exttype(`...`)` (effect-free) |
| `Core.EqWith`, `Core.OrderedWith` | `Core.ExtType` inputs + `default Effect <= unknown = ()` | Quantify erased `val` place sets with `require forall` and pin `.Effect = ()` |
| `Core.AssignWith`, unformed assignment (3), compound assignment (10) | `Core.ExtType` `U` + `default Effect <= unknown = invalidate(^self.owned.any)` (or `invalidate(^self.Elt.owned.any)` on `AssignUnformedWithPrimitive` / `AssignToUnformedWithPrimitive`; fixed `init(^self)` on unformed) | Quantify `^U const of U` with `require forall` and bound `.Effect <= invalidate(^self.owned.any)` (or `invalidate(^self.Elt.owned.any)`) |
| `Core.Inc`, `Core.Dec` | `default Effect <= unknown = ()` | Bound `.Effect <= invalidate(^self.owned.any)` |
| `Core.Destroy`, `Core.SubobjectDestroy`, `Core.StaticDestroy`, `Core.DynamicDestroy` | `DestroyPrimitive`: `default Effect <= unknown = ()` + `SubobjectEffect` -> `TotalEffect`, and `default ^Used = ^self.any` + `^SubobjectUsed` -> `^TotalUsed`; `StaticDestroy` (`unsafe fn`) and `DynamicDestroyPrimitive` emit `TotalEffect` and require `[[uses(..., ^TotalUsed)]]` | Bound `.TotalEffect <= invalidate(^self.owned.any)`, leave `.^TotalUsed` unconstrained (Gap `#79` open for `unsafe owned` `abstract ^Q`) |
| `Core.Iterate` | `default NewCursorEffect = ()`, `default NextEffect = invalidate(^cursor.owned.any)` (`<= unknown`) | Pin `.NewCursorEffect = ()`, bound `.NextEffect <= invalidate(^cursor.owned.any)` |
| `Core.Move` | Fixed `move_from(^self) move(^self, ^return)` | N/A (single tier) |
| `Core.MemberBind`, `Core.ReferenceImplicitAs` | Effect-free `Core.ExtType` (`ResultExtType`) | Effect-free `BindToVal` / `BindToRef` |
| `Core.Default`, `Core.DefaultOrUnformed`, 6 unformed `unsafe interface`s (`Core.IsUnformed` has `default ^Used = ^self.any`), `Core.Copy`, `Core.CommonType*`, `Core.TrivialDestroy` (`.^TotalUsed = ^none`), pure markers | Effect-free plain `type` | N/A |

## Member binding, common types, custom value representations, and markers

Four additional standard `Core` interface groups live in `/docs/design/` and
`core/prelude/`:

-   **`Core.MemberBind`, `Core.BindToVal`, and `Core.BindToRef`**
    ([member binding interfaces](/docs/design/expressions/member_access.md#member-binding-interfaces)):
    Pending proposal `#5389` replaces `Bind`, `BindToValue`, and `BindToRef`
    with `Core.MemberBind(implicit_into LHS: Core.ExtType)` outputting
    `let implicit_from ResultExtType: Core.ExtType;` plus the `Core.BindToVal`
    and `Core.BindToRef` named constraints. Bound-method safety effects live on
    `Core.CallPrimitive`, while `Core.MemberBind` stays effect-free on
    `ResultExtType` and preserves `^lhs` place sets and `const` qualifiers
    (`shared` deferred to `P17` / Gap `#66`). Compiler-synthesized
    `Core.MemberBind` for `ref self` methods is const-preserving
    (`forall [^L of C] exttype(^L ref C) -> exttype(^L ref __Binding_C_M)`),
    deferring `[^L mutable]` enforcement to `(__Binding_C_M as
    Core.CallPrimitive)` so mutating methods still satisfy `Core.BindToRef(C)`.

    ```carbon
    interface Core.MemberBind(implicit_into LHS: Core.ExtType) {
      let implicit_from ResultExtType: Core.ExtType;
      fn Op(self, fwd lhs: LHS) -> fwd ResultExtType;
    }

    constraint Core.BindToVal(T: type) {
      let Result: type;
      extend require forall [^L const of T]
          impls Core.MemberBind(exttype(^L val T))
          where .ResultExtType = exttype(^L.any val Result);
    }

    constraint Core.BindToRef(T: type) {
      let Result: type;
      extend require forall [^L of T]
          impls Core.MemberBind(exttype(^L ref T))
          where .ResultExtType = exttype(^L.any ref Result);
    }
    ```

-   **`Core.CommonType`, `Core.CommonTypeWith`, and
    `Core.SymmetricCommonTypeWith`**
    ([finding a common type](/docs/design/expressions/if.md#finding-a-common-type)):
    Compile-time-only type unification (`Core.CommonType` is a named
    `constraint`, `Core.CommonTypeWith` is the customizable `interface`, and
    `Core.SymmetricCommonTypeWith` is a non-exported implementation-detail
    `interface`, all with no runtime methods and unchanged in `#5389`). Safety
    requires built-in pointer-union `Core.CommonTypeWith` implementations for
    `^A T*` / `^B T*` (including `const` promotion) so conditional expressions
    such as `if cond then &a else &b` compute `^(a, b) T*` when neither pointer
    converts implicitly to the other.

-   **`Core.ReferenceImplicitAs`**
    ([value representation and customization](/docs/design/values.md#value-representation-and-customization)):
    Customizes `value_rep = T;` by converting a reference to a custom value
    representation (`fn Convert(ref self: const Self) -> T;`). Under memory
    safety, the returned view type must tie its place set and `const`/`shared`
    qualifiers to `^self` (for example, `String` -> `Core.Str(^self.Elts)`),
    requiring `Core.ExtType` or place-set parameterization on the conversion
    output.

-   **Pure type markers and `#5389` `Core.ExtType` helper constraints:**
    Compile-time marker interfaces with no methods (`Core.IntFitsIn`,
    `Core.FloatFitsIn`, `Core.Data`, and `Core.CompatibleWith` -- the last
    already excluding `unsafe adapt` chains in `#7640`) require no safety-effect
    changes. `#5389`'s `Core.ExtType` helper constraints (`Core.ConvertsInto`,
    `Core.ConvertsFrom`, `Core.NoValExtType`, `Core.NoRefExtType`,
    `Core.NoVarExtType`, `Core.NoCompileTimeExtType`, `Core.NoRunTimeExtType`,
    `Core.ValSelf`, `Core.RefSelf`, and `Core.VarSelf`) extend to account for
    erased place-set, `const`, and `shared` qualifiers carried by
    `Core.ExtType`: `Core.ConvertsInto` and `Core.ConvertsFrom` enforce
    place-set containment (`<=`), mutability monotonicity, `^unsafe` exclusion
    unless `maybe_unsafe`, no `shared ^A ref T -> non-shared ^B val T`
    conversion, and no `exttype(var T) -> exttype(^B val T)` conversion unless
    `T` is statically known to have a copying value representation (where
    `exttype(^B val T)` collapses to `exttype(val T)`); `Core.ValSelf(I)`
    requires `forall [^S const of Self] exttype(^S val Self) impls I`,
    `Core.RefSelf(I)` requires `forall [^S of Self] exttype(^S ref Self) impls
    I` (checked at both mutable and always-const concrete polarities of `^S`),
    and `Core.VarSelf(I)` requires `exttype(var Self) impls I` (under uniform
    `exttype(val T) == exttype(^none val T)` and non-defaulting
    `exttype(`...`)`; see
    [places.md](../places.md#place-set-argument-syntax)).

## Future work

-   _By-reference and non-copyable iteration._ Extending `Core.Iterate` (or
    adding companion interfaces) to yield `ref` elements with place-set tracking
    over views and non-copyable containers.
-   _User-defined sum types (`Core.Match`)._ Extending the unimplemented
    [user-defined sum types](/docs/design/sum_types.md#user-defined-sum-types)
    sketch (`Core.Match`, `BaseContinuation`, `Continuation`) to support
    `Self: Core.ExtType` and effect-parameterized continuations returning
    `Core.ExtReturn` (`choice` itself remains a built-in language construct).
-   _Alternative return paths in `Core.ExtReturn`._ Generalizing
    `Core.ExtReturn` from a single `(Core.ExtType, Core.Effect)` pair to sums of
    `(ExtType_i, Effect_i)` return alternatives (see
    [safety effects future work](../safety_effects.md#future-work)).

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
-   Proposal
    [#702: Comparison operators](https://github.com/carbon-language/carbon-lang/pull/702)
-   Proposal
    [#911: Conditional expressions](https://github.com/carbon-language/carbon-lang/pull/911)
-   Proposal
    [#1083: Arithmetic](https://github.com/carbon-language/carbon-lang/pull/1083)
-   Proposal
    [#1178: Rework operator interfaces](https://github.com/carbon-language/carbon-lang/pull/1178)
-   Proposal
    [#1191: Bitwise and shift operators](https://github.com/carbon-language/carbon-lang/pull/1191)
-   Proposal
    [#2274: Subscript syntax and semantics](https://github.com/carbon-language/carbon-lang/pull/2274)
-   Proposal
    [#2511: Assignment statements](https://github.com/carbon-language/carbon-lang/pull/2511)
-   Proposal
    [#3720: Member binding operators](https://github.com/carbon-language/carbon-lang/pull/3720)
-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#5434: `ref` parameters, arguments, returns and `val` returns](https://github.com/carbon-language/carbon-lang/pull/5434)
-   Proposal
    [#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362)
-   Proposal
    [#7381: Adopt `ref` in `Core.Iterate.Next`](https://github.com/carbon-language/carbon-lang/pull/7381)
-   (Pending) proposal
    [#7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)
-   Proposal
    [#7697: Updates to member access](https://github.com/carbon-language/carbon-lang/pull/7697)
-   Proposal
    [#8110: Remove `bound`](https://github.com/carbon-language/carbon-lang/pull/8110)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
