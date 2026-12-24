# Safety: `Core` interfaces

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [`Core.Deref`](#corederef)
-   [`Core.IndexWith` and `Core.IndirectIndexWith`](#coreindexwith-and-coreindirectindexwith)
-   [`Core.Destroy`, `Core.SubobjectDestroy`, `Core.StaticDestroy`, `Core.TrivialDestroy`, and `Core.DynamicDestroy`](#coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroy)
-   [`Core.Default`, `Core.DefaultOrUnformed`, and `Core.UnformedInit`](#coredefault-coredefaultorunformed-and-coreunformedinit)
-   [`Core.Copy` and `Core.Move`](#corecopy-and-coremove)
-   [`Core.Iterate`](#coreiterate)
-   [`Core.ImplicitAs` and `Core.AssignWith`](#coreimplicitas-and-coreassignwith)
-   [`Core.Call`, `Core.ExtReturn`, and `Core.Effect`](#corecall-coreextreturn-and-coreeffect)
-   [Operator interfaces](#operator-interfaces)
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
moving, iteration, conversions, assignment, calls, and arithmetic, bitwise,
comparison, and compound-assignment operators interact with
[place sets](../places.md), [mutability](../mutability.md),
[safety effects](../safety_effects.md), and
[initialization safety](../initialization.md). Full declarations of standard
library classes and example containers implementing these interfaces live in
[standard library API examples](../library_examples.md); see
[provisional spellings and conventions](../library_examples.md#provisional-spellings-and-conventions)
for which interface names and annotations are provisional.

## `Core.Deref`

`Core.Deref` implements `*` and `->`. The `const ref self` receiver below is a
provisional const-preserving safety update to `Core.Deref`: built-in pointers
preserve their place set and mutability, single owners such as
[`Core.Box`](../library_examples.md#corebox) implement
`Op(const ref self) -> ^Elt ref T`, and multiple owners implement
`Op(self) -> ^Q ref T` ([`Core.Rc`](../library_examples.md#corerc)) or
`Op(self) -> shared ^Q ref T` ([`Core.Arc`](../library_examples.md#corearc)).
Generalizing `Core.Deref` onto `Core.ExtType` (parameterizing
`Self: Core.ExtType` and outputting `ResultExtType: Core.ExtType` carrying place
sets, always-const/const-preserving, and `shared` qualifiers) unifies value
`self` versus `const ref self` receivers and `shared` returns.

```carbon
interface Core.Deref {
  let Result: type;
  fn Op(const ref self) -> ref Result;
}

final impl forall [^A, T: type] ^A T* as Core.Deref where .Result = T {
  fn Op(self) -> ^A ref T;
}
```

## `Core.IndexWith` and `Core.IndirectIndexWith`

Subscripting `a[i]` lowers to the extended-type interface
`Core.IndexWithPrimitive(implicit_into anchor Self: Core.ExtType, implicit_into
Subscript: Core.ExtType)` outputting
`let implicit_from ResultExtType: Core.ExtType;` (carrying place sets and
mutability/`shared` qualifiers on `Self` and `ResultExtType`). Owners such as
`Core.Buf`, `Core.HeapArray`, and `Core.Array` implement `Core.IndexWith`
(`At(self, i) -> ^Elts val T` and provisional const-preserving
`Ref(const ref self, i) -> ^Elts ref T`, matching the `IndexValWith` +
`IndexRefWith` named constraints), while non-owning views such as `Core.Str`,
`Core.Slice`, and `Core.View` implement `Core.IndirectIndexWith`
(`Ref(self, i) -> ^Elt ref T`, supplying `IndexWith` through interface
variance).

```carbon
interface Core.IndexWith(SubscriptType: type) {
  let ElementType: type;
  fn At(self, subscript: SubscriptType) -> val ElementType;
  fn Ref(const ref self, subscript: SubscriptType) -> ref ElementType;
}

interface Core.IndirectIndexWith(SubscriptType: type) {
  let ElementType: type;
  fn Ref(self, subscript: SubscriptType) -> ref ElementType;
}
```

## `Core.Destroy`, `Core.SubobjectDestroy`, `Core.StaticDestroy`, `Core.TrivialDestroy`, and `Core.DynamicDestroy`

Accepted object destruction on `trunk` (proposal
[#7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362),
in `/docs/design/values.md#object-destruction`) defines five entities:
`Core.Destroy` (class-local teardown, default `"no_op"`),
`private interface Core.SubobjectDestroy` (compiler-implemented subobject
teardown in reverse construction order, no-op for `Core.MaybeUnformed(T)` per
`#7640`), `Core.StaticDestroy` (calling `Destroy.Op` then `SubobjectDestroy.Op`;
manual calls are documented as unsafe), compiler-implemented marker
`Core.TrivialDestroy`, and `Core.DynamicDestroy` (dispatching directly to
`Core.StaticDestroy` for `final` types or through the `<static_destroy>` vtable
entry for types with a vptr).

The safety declarations below attach a provisional trailing
`invalidate(^self.owned.any)` bound so owning implementations satisfy
[interface and implementation matching](../safety_effects.md#interface-and-implementation-matching)
(though that placeholder bound does not cover destructors that invalidate
external owners) and mark `Core.StaticDestroy` `unsafe fn`. Note that `trunk`
`/docs/design/values.md#dynamic-destruction` currently states that calling
`Core.DynamicDestroy.Op` is safe, which conflicts with preventing safe
double-free (Gap `#57`).

```carbon
// Accepted `#7362` destructor family with provisional safety effects:
private interface Core.SubobjectDestroy {
  private final fn Op(ref self: partial Self) = "destroy.subobjects";
  friend Destroy;
}

interface Core.Destroy {
  require impls Core.SubobjectDestroy;
  private fn Op(ref self: partial Self) invalidate(^self.owned.any) = "no_op";
}

unsafe fn Core.StaticDestroy[T: Core.Destroy](ref x: T)
    invalidate(^x.owned.any) {
  x.(Core.Destroy.Op)();
  x.(Core.SubobjectDestroy.Op)();
}

// Compiler-implemented marker interface for trivially destructible types:
interface Core.TrivialDestroy {}

// Note: `trunk` `values.md` currently declares `Op` safe (see Gap #57):
interface Core.DynamicDestroy {
  final fn Op(ref self) invalidate(^self.owned.any) = "destroy.dynamic";
}
```

> **Open question:** Destructors may also mutate and invalidate external owners
> (see
> [`unsafe owned` place-set parameters](../multiple_ownership.md#unsafe-owned-place-set-parameters)),
> which falls outside `invalidate(^self.owned.any)`. Because `Core.Destroy.Op`
> only tears down `Self`'s own resources (default `"no_op"`) while
> `Core.SubobjectDestroy.Op` tears down fields and bases, any associated
> `Core.Effect` (or `[[ignores]]` propagation) must compose `Core.Destroy` and
> `Core.SubobjectDestroy` into `Core.StaticDestroy` and `Core.DynamicDestroy` so
> types with default destructors holding external-owner fields do not drop their
> fields' effects. How `Core.Destroy`, `Core.SubobjectDestroy`,
> `Core.StaticDestroy`, and `Core.DynamicDestroy` should represent those effects
> (for example, broadening the bound to `invalidate(^self.any)` versus adding an
> associated `Core.Effect`, and whether to split a primitive interface from the
> default `Core.Destroy` constraint) remains open.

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
interface members), sealed to the defining library of `Self`'s root or `Core`.
Built-in non-null pointer `^A T*` implements `Core.IsUnformed` with a null
sentinel.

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
  fn Op(self: Core.MaybeUnformed(Self)) -> bool;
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
// below; `ResultT: Core.Destroy` directly supplies scope-exit destruction for
// `_uninitialized_` locals without forming `Core.MaybeUnformed(T)`):
interface Core.DefaultOrUnformed {
  require impls Core.Destroy;
  let ResultT: Core.Destroy;
  fn Op() -> ResultT;
}

final match_first {
  impl forall [T: Core.Default & Core.Destroy] T as Core.DefaultOrUnformed {
    where ResultT = T;
    fn Op() -> T { return T.impl(Core.Default.Op)(); }
  }

  impl forall [T: Core.UnformedInit & Core.Destroy] T as Core.DefaultOrUnformed {
    where ResultT = Core.MaybeUnformed(T);
    fn Op() -> Core.MaybeUnformed(T) { return T.impl(Core.UnformedInit.Op)(); }
  }
}
```

## `Core.Copy` and `Core.Move`

`Core.Copy` copies a value (deeply for single owners, shallowly for pointers,
views, and multiple owners). `Core.Move` is provisional; whether its
invalidation effect is limited to `^self` or exposed as an associated
`Core.Effect` constant remains open (see
[extension: interface effects and associated effects](../higher_order_functions.md#extension-interface-effects-and-associated-effects)).

```carbon
interface Core.Copy {
  fn Op(self) -> Self;
}

interface Core.Move;  // Provisional move constraint.
```

## `Core.Iterate`

`for` loops advance a mutable `ref cursor` and return
`Core.Optional(ElementType)`. Supporting by-reference iteration over views and
non-copyable containers remains future work.

```carbon
interface Core.Iterate {
  let ElementType: Core.Copy & Core.Destroy;
  let CursorType: Core.Destroy;
  fn NewCursor(self) -> CursorType;
  fn Next(self, ref cursor: CursorType) -> Core.Optional(ElementType);
}
```

## `Core.ImplicitAs` and `Core.AssignWith`

`Core.ImplicitAsPrimitive`, `Core.AsPrimitive`, and `Core.UnsafeAsPrimitive`
take `Dest: type` as input and produce `ResultExtType: Core.ExtType` (carrying
place sets) as an associated output for both explicit and flow-sensitive
conversions (see
[`impl` selection and `Core.ImplicitAs`](../alias_tracking.md#impl-selection-and-coreimplicitas)),
while `Core.ImplicitAs(Dest)` is the `exttype(val Self) -> exttype(var Dest)`
named constraint. Likewise, `Core.AssignWithPrimitive(implicit_into U:
Core.ExtType)` implements `=` for both value (`exttype(val U)`, the
`Core.AssignWith(U)` named constraint) and consuming move-only (`exttype(var
U)`, used by [`Core.Box`](../library_examples.md#corebox) and
[`Core.Optional`](../library_examples.md#coreoptional)) right-hand sides, with
the same extended-type generalization on `Core.AssignUnformedWith`,
`Core.AssignToUnformedWith`, and `Core.AssignDefaultOrUnformedWith` (see
[assignment to unformed and maybe-unformed targets](../initialization.md#assignment-to-unformed-and-maybe-unformed-targets)).
Built-in pointer assignment and destruction opt into running on invalidated
targets through provisional `[[overwrites(^self, ^A)]]` and `[[ignores(^A)]]`
contracts, while valid owning types use a weaker overwrite-after-destroy
contract so assignment replaces flow-sensitive place sets (see
[flow-sensitive local assignment and overwrite contracts](../alias_tracking.md#flow-sensitive-local-assignment-and-overwrite-contracts)).

```carbon
// Extended-type conversion interface (`ResultExtType` carries category and
// place sets; `Core.ImplicitAs(Dest)` constrains
// `exttype(val Self) -> exttype(var Dest)`):
interface Core.ImplicitAsPrimitive(implicit_into Self: Core.ExtType,
                                   Dest: type) {
  let implicit_from ResultExtType: Core.ExtType where .type = Dest;
  fn Convert(fwd self: Self) -> fwd ResultExtType;
}

// Extended-type simple assignment (`Core.AssignWith(U)` constrains
// `exttype(val U)`; move-only `var other` uses `exttype(var U)`):
interface Core.AssignWithPrimitive(implicit_into U: Core.ExtType) {
  fn Op(ref self: Self, fwd other: U) invalidate(^self.owned.any);
}
constraint Core.AssignWith(U: type) {
  extend require impls Core.AssignWithPrimitive(exttype(val U));
}

// Safe uniform assignment valid on both unformed and formed targets. After
// stripping any leading `partial` qualifier, the evaluated type structure of
// `Self` must have a concrete non-`Core.MaybeUnformed` root type (rejecting a
// type parameter, associated type, or `Core.MaybeUnformed(U)` at its
// declaration); `ref self` must remain unannotated and function-scoped
// non-escaping.
interface Core.AssignUnformedWithPrimitive(implicit_into U: Core.ExtType) {
  require impls Core.UnformedInit;
  fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U)
      init(^self) invalidate(^self.Elt.owned.any);
}
constraint Core.AssignUnformedWith(U: type) {
  extend require impls Core.AssignUnformedWithPrimitive(exttype(val U));
}
constraint Core.AssignUnformed {
  extend require impls Core.AssignUnformedWith(Self);
}

// Compiler-sealed interface (four `final match_first` arms in `Core`:
// `AssignUnformedWith`, `AssignUnformed` + `ImplicitAs`, `IsUnformed` + `Move`
// + `Destroy` + `AssignWith` with post-conversion `IsUnformed` re-check, and
// `UnformedNoop` + `Move` + `Destroy` + `AssignWith`):
interface Core.AssignToUnformedWithPrimitive(implicit_into U: Core.ExtType) {
  require impls Core.UnformedInit & Core.AssignWithPrimitive(U);
  fn Op(ref self: Core.MaybeUnformed(Self), fwd other: U)
      init(^self) invalidate(^self.Elt.owned.any);
}
constraint Core.AssignToUnformedWith(U: type) {
  extend require impls Core.AssignToUnformedWithPrimitive(exttype(val U));
}

// Compiler-sealed interface strictly for static-only `_uninitialized_` places
// under `Core.DefaultOrUnformed` (`final match_first` arms require
// `T: Core.Default & Core.Destroy & Core.AssignWith(U)` and
// `T: Core.AssignToUnformedWith(U) & Core.Destroy`):
interface Core.AssignDefaultOrUnformedWithPrimitive(
    implicit_into U: Core.ExtType) {
  require impls Core.DefaultOrUnformed & Core.AssignWithPrimitive(U);
  fn Op(ref self: Self.(Core.DefaultOrUnformed.ResultT), fwd other: U)
      init(^self) invalidate(^self.owned.any);
}
constraint Core.AssignDefaultOrUnformedWith(U: type) {
  extend require impls
      Core.AssignDefaultOrUnformedWithPrimitive(exttype(val U));
}

// `final match_first` forwarding `Core.MaybeUnformed(T)` assignment on
// `Core.AssignWithPrimitive(U)` (covering both `val U` and move-only `var U`,
// with invalidated-pointer `[[overwrites]]` prioritized first) without adding
// `init(^self)` to `Core.AssignWithPrimitive.Op`:
final match_first {
  impl forall [^A, ^B <= ^A, T: type]
      Core.MaybeUnformed(^A T*) as Core.AssignWithPrimitive(exttype(val ^B T*)) {
    fn Op(ref self: Core.MaybeUnformed(^A T*), other: ^B T*)
        [[overwrites(^self, ^A)]] {
      self.((^A T*).impl(
          Core.AssignToUnformedWithPrimitive(exttype(val ^B T*)).Op))(other);
    }
  }

  impl forall [U: Core.ExtType, T: Core.AssignToUnformedWithPrimitive(U)]
      Core.MaybeUnformed(T) as Core.AssignWithPrimitive(U) {
    fn Op(ref self: Core.MaybeUnformed(T), fwd other: U)
        invalidate(^self.owned.any) {
      self.(T.impl(Core.AssignToUnformedWithPrimitive(U).Op))(fwd other);
    }
  }
}

// Built-in pointer `^A T*` assignment and destruction opt into running after
// `^A` is invalidated (provisional contract syntax; taking `other: ^B T*` with
// `^B <= ^A` avoids reading `other` in an invalidated `^A`, and dedicated
// `[[overwrites(^self, ^A)]]` arms cover `AssignWith`, `AssignUnformedWith`,
// and `AssignToUnformedWith`):
impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignUnformedWith(^B T*) {
  fn Op(ref self: Core.MaybeUnformed(Self), other: ^B T*)
      init(^self) [[overwrites(^self, ^A)]];
}
impl forall [^A, ^B <= ^A, T: type] ^A T* as Core.AssignWith(^B T*) {
  fn Op(ref self, other: ^B T*) [[overwrites(^self, ^A)]];
}
impl forall [^A, T: type] ^A T* as Core.Destroy {
  fn Op(ref self) [[ignores(^A)]];
}
```

## `Core.Call`, `Core.ExtReturn`, and `Core.Effect`

Indirect calls lower to `Core.CallPrimitive` (with named constraint `Core.Call`
and `call(`...`)` / `call[val/ref/var](`...`)` facet type syntax supporting
`ref` and `var` parameters). `Core.ExtReturn` (embedding `Core.ExtType` as a
single-branch, effect-free return, pairing return `Core.ExtType` with
`Core.Effect`, and generalizing to sums of `(ExtType_i, Effect_i)` return
alternatives in future work) serves as `Core.CallPrimitive`'s associated return
output `ResultExtReturn: Core.ExtReturn` so higher-order functions deduce
`Core.Effect` parameters without adding effects to `Core.ExtType` (see
[effect propagation with `Core.Effect`](../higher_order_functions.md#effect-propagation-with-coreeffect)
and [safety effects](../safety_effects.md#overview)). `()`-returning operator
interfaces (`Core.AssignWithPrimitive`, `Core.Destroy`, `Core.Move`) stay on
fixed effects or plain associated `Core.Effect` constants when variable effects
are needed.

```carbon
// Extended-type call interface, with `ResultExtReturn` carrying the return
// `Core.ExtType` and `Core.Effect` (and future alternative return paths;
// simplified signature):
interface Core.CallPrimitive(implicit_into Self: Core.ExtType,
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

Carbon's standard operator interfaces fall into three groups whose safety
signatures must align with `Core.ExtType`, `Core.Effect`, and `Core.ExtReturn`:

-   **Arithmetic and bitwise value operators**
    ([arithmetic extensibility](/docs/design/expressions/arithmetic.md#extensibility),
    [bitwise extensibility](/docs/design/expressions/bitwise.md#extensibility)):
    `Core.Negate`, `Core.AddWith`, `Core.SubWith`, `Core.MulWith`,
    `Core.DivWith`, `Core.ModWith`, `Core.BitComplement`, `Core.BitAndWith`,
    `Core.BitOrWith`, `Core.BitXorWith`, `Core.LeftShiftWith`, and
    `Core.RightShiftWith` (plus their single-type constraints `Core.Add`,
    `Core.Sub`, `Core.Mul`, `Core.Div`, `Core.Mod`, `Core.BitAnd`,
    `Core.BitOr`, `Core.BitXor`, `Core.LeftShift`, and `Core.RightShift`). Each
    currently takes `self` (and `other: Other`) by value and returns an
    associated `Result: type`.
-   **Comparison operators**
    ([comparison extensibility](/docs/design/expressions/comparison_operators.md#extensibility)):
    `Core.EqWith` (`Equal`, `NotEqual`) and `Core.OrderedWith` (`Less`,
    `LessOrEquivalent`, `Greater`, `GreaterOrEquivalent`, and `Compare`), plus
    `Core.Eq` and `Core.Ordered`. Each currently takes `self` and `other: Other`
    by value and returns `bool`.
-   **Compound-assignment, increment, and decrement operators**
    ([assignment extensibility](/docs/design/assignment.md#extensibility)):
    `Core.AddAssignWith`, `Core.SubAssignWith`, `Core.MulAssignWith`,
    `Core.DivAssignWith`, `Core.ModAssignWith`, `Core.BitAndAssignWith`,
    `Core.BitOrAssignWith`, `Core.BitXorAssignWith`, `Core.LeftShiftAssignWith`,
    `Core.RightShiftAssignWith`, `Core.Inc`, and `Core.Dec` (plus their
    single-type constraints). Each takes `ref self` (and `other: Other` by value
    for compound assignment). Because Carbon's
    [default compound-assignment blanket](/docs/design/assignment.md#defaults)
    lowers `a $= b;` to `*self = *self $ other;` through `Core.AssignWith`, and
    in-place mutating implementations such as string append (`+=`) can
    reallocate owned storage, compound-assignment interfaces cannot remain
    effect-free once `Core.AssignWith` carries `invalidate(^self.owned.any)` or
    an associated `Core.Effect`.

> **Open question:** Across both the operator interfaces above and the
> conversion, assignment, destruction, copying, moving, dereferencing,
> subscripting, default-initialization, and iteration interfaces in this
> document, which interfaces should:
>
> 1.  Stay effect-free with plain `type` parameters and results,
> 2.  Carry a fixed safety effect (such as `invalidate(^self.owned.any)` on
>     compound-assignment operators to match `Core.AssignWith`),
> 3.  Expose a defaulted associated `Core.Effect` constant (for example,
>     defaulting to empty on pure operators while permitting external-owner
>     invalidation, `move`, pointer `[[overwrites]]`, or imported C++ `unknown`
>     effects on `Core.Destroy`, `Core.AssignWithPrimitive`, `Core.Move`,
>     compound assignment, or C++ overloaded operators), or
> 4.  Generalize onto `Core.ExtType` / `Core.ExtReturn` (for example, to return
>     views or expression templates carrying place sets, accept consuming
>     `var other` operands, or pair return `Core.ExtType` with `Core.Effect`)?
>
> See
> [extension: interface effects and associated effects](../higher_order_functions.md#extension-interface-effects-and-associated-effects).

## Future work

-   _By-reference and non-copyable iteration._ Extending `Core.Iterate` (or
    adding companion interfaces) to yield `ref` elements with place-set tracking
    over views and non-copyable containers.
-   _Alternative return paths in `Core.ExtReturn`._ Generalizing
    `Core.ExtReturn` from a single `(Core.ExtType, Core.Effect)` pair to sums of
    `(ExtType_i, Effect_i)` return alternatives (see
    [safety effects future work](../safety_effects.md#future-work)).
-   _`Core.MaybeInvalid(T)`._ See
    [operations on objects with invalidated pointers](../temporal_safety.md#operations-on-objects-with-invalidated-pointers)
    for a validity wrapper analogous to `Core.MaybeUnformed(T)` as an
    alternative to `[[overwrites]]` and `[[ignores]]` on pointer
    `Core.AssignWith` and `Core.Destroy`.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
-   Proposal
    [#702: Comparison operators](https://github.com/carbon-language/carbon-lang/pull/702)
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
    [#8110: Remove `bound`](https://github.com/carbon-language/carbon-lang/pull/8110)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
