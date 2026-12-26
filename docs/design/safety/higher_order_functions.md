# Safety: Higher-order functions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Body checking and mutability conflicts](#body-checking-and-mutability-conflicts)
-   [Effect propagation with `Core.Effect`](#effect-propagation-with-coreeffect)
-   [Excluded effects and repeated-call safety](#excluded-effects-and-repeated-call-safety)
    -   [Repeated-call assumption](#repeated-call-assumption)
    -   [Higher-order function effects conflicting with callbacks](#higher-order-function-effects-conflicting-with-callbacks)
-   [Generic effect parameters](#generic-effect-parameters)
    -   [Calling on local variables with `E(^none)`](#calling-on-local-variables-with-enone)
    -   [Declaration placement and typed place-set parameters](#declaration-placement-and-typed-place-set-parameters)
-   [Effect deduction](#effect-deduction)
-   [Extension: Interface effects and associated effects](#extension-interface-effects-and-associated-effects)
-   [Future work](#future-work)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

A higher-order function takes a callable argument and invokes it -- for example,
a container method such as `Map`, `Transform`, or `Deduplicate` applying a
callback to each element. Because the callback is unknown when the higher-order
function is checked, its behavior raises two problems. The body of the
higher-order function must stay valid whatever the callback does; we call this
_body checking_. And the callback's [safety effects](safety_effects.md) must
reach the caller of the higher-order function, neither dropped nor replaced by a
pessimistic `invalidate(^any)`; we call this _effect propagation_.

Carbon solves both problems with _effect parameters_: the higher-order function
deduces the callback's effects into a compile-time parameter, lists that
parameter among its own effects, and constrains the parameter's type to exclude
effects its body cannot tolerate.

In the examples below, `call(`...`)` builds on the callable extended-type facet
syntax (`Core.CallPrimitive` and `call(`...`)` / `call[val/ref/var](`...`)`),
with place sets on `ref`/`val` parameter `Core.ExtType`s and `Core.ExtReturn`
carrying safety effects (`Core.Effect`) alongside the return `Core.ExtType`.
`Core.ExtReturn`, `Core.Effect`, `effect(`...`)`, `- invalidate(`...`)`, the
lambda capture form `[ref x]`, and by-reference `for` iteration over spans
remain provisional safety spellings.

## Body checking and mutability conflicts

Consider a simplified effect-free `Map` method on
[`Core.Buf(T)`](library_examples.md#corebuf) that invokes a callback on each
element (extended with effect propagation below and in the full `Core.Buf`
reference):

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  fn Map[FT: call(x: T)](self, f: FT) {
    let s: auto = self.ValueSpan();
    for (const ref y: T in s) {
      f(y);
    }
  }
  // ...
}

fn SumReduce(ref a: buf(i32)) -> i32 {
  var sum: i32 = 0;
  // ✅ Allowed: `sum` is disjoint from `a`.
  a.Map(fn [ref sum] { sum += $0; });
  return sum;
}
```

`Map` binds `self` as a value, so `a` is immutably borrowed for the duration of
the call. The compiler therefore rejects any callback that could mutate `a`.
When the callback is a named class `C(^a.Elts)`, the conflicting mutable
place-set parameter is explicit:

```carbon
fn ExplicitCaller() {
  var a: buf(i32) = (1, 20, 300);
  class C(^A mutable of i32) {
    var p: ^A i32*;
    impl as call(x: i32) {
      fn Op(self, arg: i32) { *self.p += arg; }
    }
  }
  let c: C(^a.Elts) = {.p = &a[0]};
  // ❌ Error: `c` carries mutable `^a.Elts` while `a` is immutably borrowed.
  a.Map(c);
}
```

A [lambda](/docs/design/functions.md#lambdas) capturing a mutable pointer into
`a` behaves the same way: `^a.Elts` becomes a place-set parameter of the
lambda's anonymous type, even though that type is never written in source:

```carbon
fn CallWithLambda() {
  var a: buf(i32) = (1, 20, 300);
  let p: i32* = &a[0];
  let f: auto = fn [p] { *p += $0; };
  // ❌ Error: equivalent to `ExplicitCaller` above.
  a.Map(f);
}
```

Wrapping `Map` in a checked generic function preserves this check through `g`'s
[erased external place sets](places.md#erased-external-place-sets-and-xany):

```carbon
fn Generic[FT: call(x: i32)](ref b: buf(i32), g: FT) {
  // ❌ Error: `g`'s erased external place sets are not known to be disjoint
  // from `^b`.
  b.Map(g);
}

// Marking `f` deeply disjoint moves the check to callers of `GenericFixed`:
fn GenericFixed[FT: call(x: i32)](ref b: buf(i32), ^ f: FT) {
  b.Map(f);  // ✅
}

fn CallsFixedGeneric() {
  var a: buf(i32) = (1, 20, 300);
  let p: i32* = &a[0];
  let f: auto = fn [p] { *p += $0; };
  // ❌ Error: `^f.any` (containing `^a.Elts`) overlaps `^a.any`.
  GenericFixed(ref a, f);
}
```

> **Open question:** Because Carbon governs mutation through
> [place capabilities](mechanisms.md#type-capabilities-and-safety-effects) and
> immutable borrows (keeping mutation out of the effect catalog so callers can
> bound what a callback mutates through types), what constraint should let a
> function state that places transitively reachable from a callback `f` overlap
> a borrowed place set `^X` only in `const` places? (Mutations through arguments
> passed to `f` are already controlled by parameter types in `f`'s `call` facet
> type.)

## Effect propagation with `Core.Effect`

With no effects on `FT: call(x: T)`, `Map` rejects any callback that has a
safety effect (such as `fn { $0->Clear(); }` on `buf(^a*)`). Adding a broad
effect `invalidate(^any)` to `FT` allows such callbacks, but forces
`MapWithBroadEffect` to invalidate `^(f, self.Elts).any` (because inside
`f(y)`, `^any` refers to `f` and `y`, and `y` is in `^self.Elts`):

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  fn MapWithBroadEffect
      [FT: call(x: T) invalidate(^any)]
      (self, f: FT)
      invalidate(^(f, self.Elts).any) {
    let s: auto = self.ValueSpan();
    for (const ref y: T in s) {
      f(y);
    }
  }
  // ...
}

fn TooBroad() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  var b: buf(^a*) = (&a,);
  // Callback has no effects, yet `invalidate(^(f, b.Elts).any)` reaches
  // mutable owner `^a` and invalidates `p`.
  b.MapWithBroadEffect(fn { Core.Print($0->Size()); });
  // ❌ Error: overly conservative invalidation.
  Core.Print(*p);
}
```

What we want is an _effect parameter_: a compile-time parameter of type
`Core.Effect` that stands for whatever effects the callback has. A function's
effects are part of its _extended return_ (`Core.ExtReturn`), the associated
return output of `Core.CallPrimitive` (with plain `Core.ExtType` embedding
implicitly as a single-branch, effect-free return so pure `Core.ExtType`
generics remain effect-free by default). Because the extended return is an
associated output of `Core.CallPrimitive`, `E` can be deduced from the callback
like any other
associated constant. The higher-order function then lists `effect(E)` among its
own effects, scaling its effects with the callback's effects for both
expressivity (accepting callbacks with diverse effects) and precision (emitting
no unnecessary invalidations when a callback has empty or narrower effects):

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  // Incomplete: see Excluded effects and repeated-call safety for body checks.
  fn MapWithEffects[E: Core.Effect, FT: call(x: T) effect(E)](self, f: FT)
      effect(E);
  // ...
}

fn BigEffects() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  var b: buf(^a*) = (&a,);
  // Because `T` is `^a*`, matching `fn { $0->Clear(); }` against `call(x: ^a*)`
  // specializes it to `fn(x: ^a*) { x->Clear(); }`, whose effect is
  // `invalidate(^a.Elts.any)`. `E` deduces to `invalidate(^a.Elts.any)`.
  b.MapWithEffects(fn { $0->Clear(); });
  // ❌ Error: `p` was invalidated by `E`.
  Core.Print(*p);
}

fn NoEffects() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  var b: buf(^a*) = (&a,);
  // Callback has no effects, so `E` is empty.
  b.MapWithEffects(fn { Core.Print($0->Size()); });
  Core.Print(*p);  // ✅ `p` remains valid.
}
```

> **Open question:** The examples above assume lambdas infer safety effects from
> their bodies. Should lambdas infer effects automatically or declare them
> explicitly?

## Excluded effects and repeated-call safety

Allowing callbacks to have effects introduces two body-checking hazards. First,
a callback might invalidate its own argument before using it; that fails as soon
as the lambda's parameter type resolves:

```carbon
fn CallbackInvalidatesArgument() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(^a.Elts*) = (&a[0], &a[1]);
  // Specializes to `fn [ref a](x: ^a.Elts*) invalidate(^a.Elts.any)`:
  // `a.Clear()` invalidates `x` before `*x += 1`.
  // ❌ Error inside callback body.
  b.MapWithEffects(fn [ref a] { a.Clear(); *$0 += 1; });
}
```

Second, a callback can be valid for one invocation while invalidating its own
captured state for the next iteration of the loop:

```carbon
fn CallbackInvalidatesFutureCalls() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  var unrelated: buf(i32) = (6, 5, 4);
  // Valid to call once, but `a.Clear()` invalidates `p` before the next
  // iteration calls the lambda again.
  unrelated.MapWithEffects(fn [p, ref a] { *p += 1; a.Clear(); });
}
```

As declared so far, the body of `MapWithEffects` does not check: an earlier call
`f(y)` may have invalidated state that a later call `f(y)` needs. We fix this by
subtracting `invalidate(^F.any)` from the type of `E`, which rejects at the call
site any callback whose effects could invalidate a place `f` can reach. (Here
`^F f: FT` uses placeholder syntax to name the value parameter's place set;
[places and place sets](places.md#prefix-const-and--syntax) currently forbids
named place sets on value bindings.)

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  fn MapWithEffectsFixed
      [^F,
       E: Core.Effect - invalidate(^F.any),
       FT: call(x: T) effect(E)]
      (self, ^F f: FT)
      effect(E) {
    let s: auto = self.ValueSpan();
    for (const ref y: T in s) {
      f(y);  // ✅ `f` cannot invalidate itself for later iterations.
    }
  }
  // ...
}
```

### Repeated-call assumption

Declaring a method or callable with a `var self` parameter consumes the object
on each call, yet that does not limit a generic function to one invocation: the
concrete type can also implement another interface that copies `self`:

```carbon
interface Interface {
  fn Method(var self);
}

interface SecretCopy {
  fn Op(self) -> Self;
}

class C {
  var i: i32;
  impl as SecretCopy {
    fn Op(self) -> C { return {.i = self.i}; }
  }
  impl as Interface {
    fn Method(var self);
  }
}

fn G[I: Interface & SecretCopy](var i: I) {
  var copy: auto = i.(SecretCopy.Op)();
  (~i).Method();
  (~copy).Method();
}
```

Because ruling out hidden copy paths is impractical in general, callers assume
that a passed-in callable or interface method may be called multiple times.

### Higher-order function effects conflicting with callbacks

When a higher-order function has its own effects that could invalidate the
callback, the signature must also require the callback to be disjoint from the
invalidated places. For example, `DeduplicateInvalid` destroys duplicates and
emits `invalidate(^self.Elts.any)` while passing `compare` to both `Sort` and
`Unique`:

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  fn DeduplicateInvalid
      [^S mutable of Self, ^COMPARE,
       E: Core.Effect - invalidate(^COMPARE.any),
       FT: call(x: T, y: T) -> i32 effect(E)]
      (^S ref self, ^COMPARE compare: FT)
      [[may_overlap(^S.Elts.any, ^COMPARE.any)]]
      effect(E) invalidate(^S.Elts.any) {
    // ❌ Error: `invalidate(^S.Elts.any)` may invalidate `compare` because
    // `^COMPARE.any` may overlap `^S.Elts.any`.
    self.Sort(compare);
    self.Unique(compare);
  }
  // ...
}

fn UseAfterInvalidate() {
  var b: buf(i32) = (300, 1, 20, 20);
  var p: i32* = &b[0];
  let c: auto = fn [p] => if *p > 100 then $1 - $0 else $0 - $1;
  b.DeduplicateInvalid(c);
}
```

Omitting `[[may_overlap(`...`)]]` so distinct `^S` and `^COMPARE` remain deeply
disjoint, constraining `U: Core.Destroy` so destroying duplicates cannot
invalidate `^COMPARE.any` through an external-owner destructor, and excluding
`invalidate(^(S, S.Elts.any, COMPARE.any))` (as shown in
[`Core.Buf.Deduplicate`](library_examples.md#corebuf)) fixes `Deduplicate` and
rejects `UseAfterInvalidate` at the call site.

> **Open question:** How should signatures name a value parameter's place set
> for effect exclusion (such as `^F` in `MapWithEffectsFixed` and `^COMPARE` in
> `DeduplicateInvalid`), given that
> [places and place sets](places.md#prefix-const-and--syntax) currently forbids
> named place sets on value bindings? Referring to `^f.any` inside `[`...`]`
> names runtime parameter `f` before it is declared, while moving `E` after
> `(`...`)` creates a cycle between `f`, its type `FT`, and `E`; candidate
> directions are allowing named place sets on value parameters (`^F f: FT`) or
> keeping an unconstrained `E` in `[`...`]` and moving the exclusion to a
> trailing clause after `(`...`)`.

## Generic effect parameters

Callbacks taking `ref` parameters (such as `fn ClearBuf(ref b: buf(i32))
invalidate(^b.Elts.any)`) have effects that depend on the place passed to the
`ref` parameter. Carbon forbids `forall` inside facet types because unseen
specializations could vary associated constants checked by `where` clauses;
because place-set parameters are erased before lowering (see
[erasure](erasure.md)), nothing can specialize on them, so `call` constraints on
`ref` parameters admit free place-set parameters paired with _generic_
(place-parameterized) effect parameters `E(^y)`. This preserves the natural free
place parameters of `ref`-taking callbacks (allowing them to apply to any place
rather than one fixed caller-visible place) and supports invoking callbacks on
unnamable local variables with `E(^none)`:

```carbon
class Core.Buf(T: Core.Move & Core.DestroyPrimitive) {
  fn Transform
      [^S mutable of Self, ^F,
       E(^y): Core.Effect - invalidate(^(S, S.Elts, F.any)),
       FT: call(ref x: T) effect(E(^x))]
      (^S ref self, ^F f: FT)
      effect(E(^self.Elts)) {
    let s: auto = self.RefSpan();
    for (ref y: T in s) {
      f(ref y);
    }
  }
  // ...
}
```

Here `E(^y)` maps the callback's argument place `^y` to the callback's effects.
Inside `FT`, `effect(E(^x))` connects `^y` to the `ref x` parameter; on
`Transform`, `effect(E(^self.Elts))` substitutes `^self.Elts` for `^y` to give
callers the resulting effect. Subtracting `invalidate(^(S, S.Elts, F.any))`
ensures `f(ref y)` invalidates neither `s` (`self` or `self.Elts`) nor `f`
itself during iteration:

```carbon
fn G() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(buf(i32)) = (a, (5, 4));
  var p: i32* = &a[0];
  let inc: auto = fn { $0 += 1; };

  a.Transform(inc);                            // ✅ `E` is empty.
  b.Transform(fn { $0.Transform(inc); });      // ✅ Nested call; `E` is empty.

  // `E(^y)` deduces to `^y -> invalidate(^y.Elts)`.
  // `E(^b.Elts)` is `invalidate(^b.Elts.Elts)`.
  b.Transform(fn { $0.PushBack(42); });        // ✅ Per-element mutation.

  // `E(^y)` deduces to `invalidate(^a.Elts)`; call effect is
  // `invalidate(^a.Elts)`.
  b.Transform(fn [ref a] { a.PushBack($0.Size()); });
  // ❌ Error: `p` was invalidated by `invalidate(^a.Elts)`.
  Core.Print(*p);

  // ❌ Error: `E(^y)` is `invalidate(^a.Elts)`, excluded by
  // `Core.Effect - invalidate(^(a, a.Elts, F.any))`.
  a.Transform(fn [ref a] { a.PopBack(); });
}
```

> **Open question:** By the definition of `^F.any`, `^F.any` for
> `fn [ref a] { a.PushBack($0.Size()); }` includes `^a.Elts` (through `^F`'s
> erased external place sets and `^a.owned`). Under
> `Core.Effect - invalidate(^F.any)`
> that would reject mutating captured `a` even though `a` stays valid across
> iterations. Should the exclusion target only places whose invalidation
> invalidates `f` itself (for example, unowned pointers captured by `f`, not
> owned places of a captured `ref a`)?

### Calling on local variables with `E(^none)`

When a higher-order function passes a local variable whose place cannot appear
in the outer signature, it can apply the generic effect parameter to
[`^none`](places.md#terminology):

```carbon
fn CallsTransformOnALocal
    [^F,
     E(^y): Core.Effect - invalidate(^F.any),
     FT: call(ref x: i32) effect(E(^x))]
    (^F f: FT) effect(E(^none)) {
  var a: buf(i32) = (1, 20, 300);
  a.Transform(f);
}
```

`E(^none)` skips effects on `a` itself (which cannot affect callers of
`CallsTransformOnALocal`) while keeping effects from objects captured by `f` and
effects on caller-reachable places carried in `a`'s type (which appear when
deducing `E` from `effect(E(^x))`). If ownership of caller-reachable memory was
transferred into the local and `^none` is too narrow to prove a `move` safe, the
compiler treats that transfer conservatively as an invalidation.

### Declaration placement and typed place-set parameters

Place-set parameters on a generic effect go in the name declaration before `:`
(`E(^y):` ...). Declaring `E` as a generic with named inputs lets exclusion
constraints refer to those inputs by name and lets the compiler deduce through
`E` like any other generic; the syntax also generalizes to generic associated
types, generic associated constants, and parameterized `alias` declarations, and
matches Carbon's name-path approach to redeclarations. `call` constraints apply
effect parameters with the same keyword as trailing function effects so `call`
constraints mirror function declarations as closely as practical. Excluded
effects go on the effect parameter's type, whereas included effects go on the
function's return.

> **Open questions:** What final spellings should we use for the effect type
> (`Core.Effect` versus `effect`), effect application (`effect(E)` versus
> `with_effect(E)`), and excluded effects (`- invalidate(`...`)` versus `/`
> versus `no invalidate(`...`)`)? Should effect place-set parameters also allow
> optional types? Untyped place parameters gain their types automatically
> through effect deduction (like untyped positional lambda parameters), keeping
> local higher-order signatures concise, while optional typed place-set
> parameters are likely useful for effect literals and associated effects that
> access members of those places.

## Effect deduction

Deducing a generic effect parameter `E(^B, ^C)` matches a callback's concrete
effects against a `call` pattern to find a mapping from `(^B, ^C)` to an effect:

```carbon
fn Called
    [E(^B, ^C): Core.Effect,
     ^A,
     FT: call(ref x: buf(i32), ref y: buf(i32)) effect(E(^x, ^A))]
    (^A ref a: buf(i32), f: FT) [[may_overlap(^A, ^default)]] ...;

var z: buf(i32) = ();
// ✅ Empty effect: `E(^B, ^C)` deduces to empty.
Called(ref z, fn { });
// ✅ Unique match: `E(^B, ^C)` deduces to `invalidate(^B.Elts.any)`.
Called(ref z, fn { $0.Clear(); });
// ❌ Deduction fails: `^y` is not a parameter of `E`.
Called(ref z, fn { $1.Clear(); });
// Ambiguous: `^A` deduces to `^z`, binding `^C` to `^z`, so
// `invalidate(^z.Elts.any)` matches `invalidate(^C.Elts.any)` or
// `invalidate(^z.Elts.any)`.
Called(ref z, fn [ref z] { z.Clear(); });
```

Ambiguity can also arise when `E` appears in multiple `call` patterns without
unique prefixes (for example, `^x` alongside `^x.Elts`, or `^b` repeated):

```carbon
FT: call(ref x: buf(T), ref y: buf(T)) effect(E(^x, ^x.Elts, ^y)) &
    call(ref a: T, ref b: buf(T)) effect(E(^b, ^a, ^b))
```

> **Open question:** Automatic effect deduction is much friendlier to
> developers, so should the compiler resolve ambiguous multi-use effect
> deductions automatically using tie-breakers (such as preferring specific
> parameters over `^any`), or keep deduction simple and add syntax for
> developers to specify `E` explicitly?

## Extension: Interface effects and associated effects

Specifying precise effects on interface methods is hard for five reasons: an
interface cannot name concrete fields of `Self`; implementations vary widely;
blanket `impl`s can introduce effects from interfaces not listed in a function's
constraints; specialization adds further uncertainty; and operations such as
`Swap` change individual place sets while a summarizing union stays unchanged.
(In Rust, `&mut` exclusivity prevents aliasing conflicts across trait calls
without needing field-level effect summaries.)

Interface methods can always declare broad effects such as `unknown` or
`invalidate(^any)` when simplicity outweighs precision. `()`-returning and
multi-method primitive interfaces -- such as `Core.DestroyPrimitive`,
`Core.AssignWithPrimitive` (and compound-assignment primitives),
`Core.IncPrimitive`/`Core.DecPrimitive`, `Core.EqWithPrimitive`,
`Core.OrderedWithPrimitive`, and `Core.IteratePrimitive` -- declare defaulted,
place-parameterized associated constants of type `Core.Effect` (with _effect
literals_ -- compile-time expressions denoting concrete effect lists --
supplying their values in `impl`s), while their type-level named constraints
bound or pin `.Effect` so ordinary checked generics stay concise. Single-method
value- and reference-returning primitive interfaces (such as
`Core.CallPrimitive`, `Core.DerefPrimitive`, `Core.IndexWithPrimitive`,
conversion, arithmetic, and bitwise primitives) instead pair return
`Core.ExtType` and `Core.Effect` in `ResultExtReturn: Core.ExtReturn`.
Destructive `Core.Move` carries fixed `move_from(^self) move(^self, ^return)` so
moving `u` into `v` transfers ownership to `v` rather than leaving pointers
dangling when `v` is destroyed.

Consider moving a generic object `u` after extracting a pointer from it (using
placeholder `^Self.Elts` and `^Self.Elt` syntax -- a full declaration must tie
the returned place set to the receiver instance per
[associated place-set constants](places.md#associated-place-set-constants), such
as exposing an associated place set `^u.(I.P)` so distinct instances do not
share one type `U.I1`, with place-parameterized associated types versus
interface place-set parameters still open):

```carbon
interface J {
  fn Deref(self) -> i32;
}

interface I {
  let I1: J;
  fn F(ref self) -> I1;
}

class C(^P of i32) {
  var p: ^P i32*;
  impl as J {
    fn Deref(self) -> i32 { return *self.p; }
  }
}

impl buf(i32) as I where .I1 = C(^Self.Elts) {
  fn F(ref self) -> C(^Self.Elts) {
    // Returns a pointer into `disjoint owned` storage.
    return {.p = &self.Front()};
  }
}

impl Core.Optional(i32) as I where .I1 = C(^Self.Elt) {
  fn F(ref self) -> C(^Self.Elt) {
    // Returns a pointer into `may_overlap owned` storage.
    return {.p = &self.Ref()};
  }
}

fn G[U: Core.Move & I](var u: U) {
  var p: U.I1 = u.F();
  // Moving `u` leaves `p` valid for `buf(i32)`, but invalidates `p` for
  // `Core.Optional(i32)`.
  var v: U = ~u;
  // ❌ Error: conservative generic checking rejects `p.Deref()`.
  p.Deref();
}
```

> **Open question:** Because destructive `Core.Move` emits
> `move_from(^self) move(^self, ^return)` (narrowing it to `invalidate(^self)`
> would miss `v`'s destructor when `v` leaves scope), how should generic
> functions such as `G` express that `^u.(I.P)` is disjoint from `^u` (and
> track its transfer to `^v.(I.P)`), and should any future non-destructive
> custom move interface expose an associated `Core.Effect` constant?

## Future work

-   _Third-order callables._ Passing one callable parameter to another callable
    parameter when their signatures depend on each other needs further design.
    Self-application of a single callable is already expressible as
    `fn Recursive[FN: call(_: .Self)](f: FN) { f(f); }`.

## Alternatives considered

-   [Safety-effects model with flow-sensitive checking](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

TODO: Add links to additional alternatives considered.

## References

-   (Pending) proposal
    [#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
