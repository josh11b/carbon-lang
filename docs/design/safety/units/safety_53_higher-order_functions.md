# Safety Unit No. 53: higher-order functions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Higher-Order Functions**

A higher-order function takes a function as an argument and applies it. For
example, a container might have methods like map, reduce, transform, and so on
that apply a function to each of the elements of the container. There are two
concerns, both related to the side effects of calling an unknown function.

&nbsp;

**Body checking**: We need to be able to verify that those unknown effects of
the called function are not in conflict with the operations in the body of the
higher-order function.

&nbsp;

**Effect propagation**: The effects of the called function parameter need to be
visible as effects of the higher-order function.

## **Map**

As an example of a non-mutating higher-order function, consider a `Map` function
that takes a value of a container like type `buf(T)` as `self` and a function
callback parameter, and applies that function to each element of the container.

&nbsp;

```carbon
class buf(T: ...) {
  fn Map[FT: call(x: T)](self, f: FT) {
    let s: auto = self.ValueSpan();
    for (ref y in s) {
      f(y);
    }
  }
}

fn SumReduce(ref a: buf(i32)) -> i32 {
  var sum: i32 = 0;
  // ✅ Allowed
  a.Map(fn [ref sum] { sum += $0; });
  return sum;
}
```

### **Body checking Map**

For body checking, the concern is that an argument function `f` that mutates
`self` in some way can't be called in the body of `Map` where `self` is
immutably borrowed. Any such caller will be rejected. Consider:

&nbsp;

```carbon
fn ExplicitCaller() {
  var a: buf(i32) = (1, 20, 300);
  class C(^A of i32) {
    var p: ^A i32*;
    impl as call(x: i32) {
      fn (self, arg: i32) { *self.p += arg; }
    }
  }
  let c: C(^a.Elts) = {.p = &a[0]};
  // ❌ Rejected
  a.Map(c);
}
```

&nbsp;

The code is rejected since `C` has a non-const place parameter, therefore `c`
can possibly be used to mutate that place. So while `a` is immutably borrowed to
be passed as the `self` parameter to `Map`, `c` is unusable and can't be passed
as an argument. The exact same thing happens when using a lambda function,
except that the place parameter is hidden in its type which is never written in
the source code:

&nbsp;

```carbon
fn CallWithLambda() {
  var a: buf(i32) = (1, 20, 300);
  let p: i32* = &a[0];
  let f: auto = fn [p] { *p += $0; }
  // ❌ Rejected: `f` is equivalent to `c` in `ExplicitCaller` above.
  a.Map(f);
}
```

&nbsp;

This can be further hidden using a generic, but the problematic place set is
still present in `^erased_external` see
[safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.twhilwkuv2j1).
For example:

&nbsp;

```carbon
fn Generic[FT: call(x: i32)](ref b: buf(i32), g: FT) {
  // ❌ Rejected
  b.Map(g);
}

fn CallsGeneric() {
  var a: buf(i32) = (1, 20, 300);
  let p: i32* = &a[0];
  let f: auto = fn [p] { *p += $0; }
  Generic(ref a, f);
}
```

&nbsp;

The `b.Map(g)` call is rejected since it causes an immutable borrow of `b` and
`g` is not known to be disjoint, in particular `^g.erased_external` in this case
is all external place sets of `f`, which includes `^a.Elts`. Fixing `Generic`
moves the error to its caller.

&nbsp;

```carbon
// Okay now that `f` is marked as disjoint.
fn GenericFixed[FT: call(x: i32)](ref b: buf(i32), ^ f: FT) {
  b.Map(f);
}

fn CallsFixedGeneric() {
  var a: buf(i32) = (1, 20, 300);
  let p: i32* = &a[0];
  let f: auto = fn [p] { *p += $0; }
  // ❌ Rejected: `^f` is not disjoint from `^a`
  GenericFixed(ref a, f);
}
```

&nbsp;

### **Effect propagation with effect parameters** {#effect-propagation-with-effect-parameters}

The above declaration of `Map` is safe but overly restrictive, not allowing any
effects on `f`.

```carbon
fn EffectsTooRestricted() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(^a*) = (&a,);
  // f(x) will invalidate `^x->Elts`.
  let f: auto = fn { $0->Clear(); };
  // ❌ Rejected: `f` has more effects than `Map` allows.
  b.Map(f);
}
```

&nbsp;

**Open question**: I'm assuming in these examples that lambdas will determine
their effects automatically from the body instead of declared explicitly, but
that has not been decided. That question is out of scope for this safety unit.

&nbsp;

By adding an effect declaration on function parameter type `FT` and a
corresponding effect on the higher-order function, we allow more effects on `f`
at the cost of overly broad invalidation.

```carbon
class buf(T: ...) {
  fn MapWithBroadEffect
        [FT: call(x: T) invalidate(^any)]
        (self, f: FT)
        invalidate(^(f, self.Elts).any) {
    let s: auto = self.ValueSpan();
    for (ref y in s) {
      // `FT` has `invalidate(^any)` effect. That `^any`
      // references the `self` of the call which is `f`
      // and the `x` parameter of the call which is `y`.
      // `y` is in `^self.Elts`, so this has an
      // `invalidate(^(f, self.Elts).any)` effect matching
      // the declaration of `MapWithBroadEffect`.
      f(y);
    }
  }
}

fn BroadEffects() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  var b: buf(^a*) = (&a,);
  // f(x) will invalidate `^x->Elts`.
  let f: auto = fn { $0->Clear(); };
  // ✅ The invocation of `f` on an element of `b` inside
  // `b.MapWithBroadEffect(f)` has an `invalidate(^a.Elts)` effect
  // which is within `invalidate(^b.Elts.any)` and so is allowed.
  b.MapWithBroadEffect(f);
  // Correctly rejected since `b.MapWithBroadEffect(f)` has invalidated `^a.Elts`
  // ❌ Core.Print(*p);
}

fn TooBroad() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  // Here the function argument has no effects
  a.MapWithBroadEffect(fn { Core.Print($0); });
  // But `p` is still invalidated, which is overly conservative.
  // ❌ Rejected
  Core.Print(*p);
}
```

&nbsp;

What we want is _effect parameters_, where the effects of the function argument
are captured in an effect parameter `E` which can be used to determine the
effects of the higher-order function. This would give us effect propagation:

```carbon
class buf(T: ...) {
  fn MapWithEffectPropagation
        [E: ?EFFECT_DECL?,
         FT: call(x: T) ?WITH_EFFECT?(E)]
        (self, f: FT)
        ?APPLY_EFFECT?(E) {
    // Same implementation as before.
  }
}
```

Observe here that the effects of a function are part of the extended type of its
return. The extended return type is an associated constant of the `Core.Call`
interface, and so is an output that can be captured by deduction into `E`.

&nbsp;

The result is the effects of the `MapWithEffectPropagation` call scale with the
effects of its function argument, giving precise effects:

```carbon
fn BigEffects() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  var b: buf(^a*) = (&a,);
  // f(x) will invalidate `^x->Elts`.
  let f: auto = fn { $0->Clear(); };

  // ✅ Here `f` takes `x: ^a*` and has an `invalidate(^a.Elts)` effect,
  // so `E` is deduced as `invalidate(^a.Elts)`.
  b.MapWithEffectPropagation(f);
  // Correctly rejected since `b.MapWithEffectPropagation(f)` has invalidated `^a.Elts`
  // ❌ Core.Print(*p);
}

fn NoEffects() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts i32* = &a[0];
  // Here the function argument has no effects, so `E` is empty,
  // and this call doesn't invalidate anything.
  a.MapWithEffectPropagation(fn { Core.Print($0); });
  // ✅ Accepted
  Core.Print(*p);
}
```

&nbsp;

Note that something interesting is happening here when `f` in `BigEffects` is
passed to `b.MapWithEffectPropagation`. The type of `b` is `buf(^a*)`
(equivalently `buf(^a buf(i32)*)`), so substituting `^a*` for `T` in the
signature for `MapWithEffectPropagation` means we are looking for a function
type implementing `call(x: ^a*)`. Combining that with the declaration `let f:
auto = fn { $0->Clear(); }`, gives us the specific actually used as the argument
in the call, as if `f` were originally declared:

```carbon
let f: auto = fn(x: ^a*) { x->Clear(); };
```

For this specific, it is clear the effect is `invalidate(^a.Elts)`, even though
there is no mention of `^a` in the original lambda expression for `f`.

### **Body checking when callbacks have effects**

With the callback function allowed to have effects, we introduce a new body
checking concern. The callback `f` can't affect `self` while it is immutable,
but its effects could invalidate places `f` itself could reach.

#### **Callback invalidates its argument**

In this example, the lambda callback argument captures a reference to `a` and
invalidates it before accessing `a` through elements of `b` passed through the
`$0` parameter to the callback:

```carbon
fn CallbackInvalidatesArgument() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(^a.Elts*) = (&a[0], &a[1]);

  // Should be rejected: Call to `a.Clear()` invalidates `^a.Elts`,
  // and makes `*$0` a use after free.
  b.MapWithEffectPropagation(fn [ref a] { a.Clear(); *$0 += 1; });

  // Equivalent to
  let callback: auto = fn [ref a](x: ^a.Elts*) invalidate(^a.Elts) {
    // Has an `invalidate ^a.Elts` effect.
    a.Clear();
    // ❌ Error: use of `*x` after `^a.Elts` invalidated.
    *x += 1;
  }
}
```

&nbsp;

This callback will be rejected as soon as the type of its parameter is resolved
by being passed in. This can be seen by seeing what it is equivalent to:

&nbsp;

```carbon
fn CallbackInvalidatesArgument() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(^a.Elts*) = (&a[0], &a[1]);

  let callback: auto = fn [ref a](x: ^a.Elts*) invalidate(^a.Elts) {
    // Has an `invalidate ^a.Elts` effect.
    a.Clear();
    // ❌ Error: use of `*x` after `^a.Elts` invalidated.
    *x += 1;
  }

  b.MapWithEffectPropagation(callback);
}
```

&nbsp;

#### **Callback invalidates future calls to itself** {#callback-invalidates-future-calls-to-itself}

We can instead make a callback that is legal to call once, but has effects that
prevent it from being called a second time:

```carbon
fn CallbackInvalidatesFutureCalls() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts* = &a[0];
  var unrelated: buf(i32) = (6, 5, 4);

  // Should be rejected: Call to `a.Clear()` invalidates `^a.Elts` and `p`,
  // which is a problem for the *next* call to `f`.
  unrelated.MapWithEffectPropagation(fn [p, ref a] { *p += 1; a.Clear(); });
}
```

&nbsp;

Expanding this to a callback with an explicit signature:

&nbsp;

```carbon
fn CallbackInvalidatesFutureCalls() {
  var a: buf(i32) = (1, 20, 300);
  var p: ^a.Elts* = &a[0];
  var unrelated: buf(i32) = (6, 5, 4);

  let callback: auto = fn [p, ref a](x: i32) invalidate(^a.Elts) {
    // Okay until `p` is invalidated by `a.Clear()` below.
    *p += 1;
    // Invalidates anything overlapping `^a.Elts` including `p`.
    a.Clear();
  }

  // Should be rejected
  unrelated.MapWithEffectPropagation(callback);
}
```

&nbsp;

So, the body of `MapWithEffectPropagation` doesn't check without some change to
constrain the effect `E`:

```carbon
class buf(T: ...) {
  fn MapWithEffectPropagation
        [E: ?EFFECT_DECL?,
         FT: call(x: T) ?WITH_EFFECT?(E)]
        (self, f: FT)
        ?APPLY_EFFECT?(E) {
    let s: auto = self.ValueSpan();
    for (ref y in s) {
      // ❌ Error: call to `f` may be invalidated by `f(y)` from earlier iteration.
      f(y);
    }
  }
}
```

&nbsp;

What we need is a restriction on `E` to exclude effects that can invalidate
`^f.any`, which we will need some syntax for:

```carbon
class buf(T: ...) {
  fn MapWithEffectPropagationFixed
        [^F,
         E: ?EFFECT_DECL_RESTRICTED?(^F.any),
         FT: call(x: T) ?WITH_EFFECT?(E)]
        (self, ^F f: FT)
        ?APPLY_EFFECT?(E) {
    let s: auto = self.ValueSpan();
    for (ref y in s) {
      // ✅ Allowed now that effects restricted
      f(y);
    }
  }
}
```

&nbsp;

## **Transform**

Next, consider a `Transform` function on a container like `buf(T)` that calls a
function on each element of the container, giving it a reference to allow
mutation of the element.

&nbsp;

```carbon
class buf(T: ...) {
  // (1)
  fn Transform[FT: call(ref x: T)](ref self, f: FT) {
    // (2)
    let s: auto = self.RefSpan();
    for (ref y in s) {
      // Important that calling `f` here has no effect that
      // invalidates `s`.
      f(ref y);
    }
  }
}
```

&nbsp;

This works and is safe, but doesn't have any effects in the declaration of `FT`,
and so only functions without effects can be passed in. Consider some example
uses:

&nbsp;

```carbon
fn G() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(buf(i32)) = (a, (5, 4));
  var Inc: auto = fn { $0 += 1; };

  var p: i32* = &a[0];
  Core.Assert(*p == 1);

  // (3)
  a.Transform(Inc);
  Core.Assert(*p == 2);

  // (4)
  b.Transform(fn { $0.Transform(Inc); });
  Core.Assert(*p == 3);

  // (5)
  b.Transform(fn [ref a] { a.PushBack($0.Size()); });
  // ❌ (6) Should be rejected.
  Core.Print(*p);

  // (7)
  b.Transform(fn { $0.PushBack(42); });

  // ❌ (8) Should be rejected.
  a.Transform(fn [ref a] { a.PopBack(); });
}
```

&nbsp;

Calls (3) and (4) would be allowed, but none of the others would be. We would
like some way to change the declaration of `Transform` in (1) to get effect
propagation to allow calls with effects like (5) and (7), while realizing those
effects in the caller so we can forbid (6). We want body checking to prevent (8)
since the callback function has an effect that invalidates (2).

### **Transform effect propagation**

We could declare `FT` in (1) with some effects `E`. This would allow any caller
with a subset of those effects, at the cost of `Transform` being declared with
`E`. Making `E` small reduces unnecessary effects (such as the original example
where `E` is empty), but limits which calls are allowed. Making `E` large means
`Transform` will invalidate a lot, even when it isn't needed.

&nbsp;

As with map, instead we will make `E` an
[effect parameter](#effect-propagation-with-effect-parameters) to propagate
effects from the function `f` to the signature of `Transform`, giving both
expressivity (allowing `FT` to have a range of effects) and precision (no
unnecessary additional effects on `Transform`).

&nbsp;

```carbon
class buf(T: ...) {
  fn Transform[E: ?EFFECT_DECL?,
               FT: call(ref x: T) ?WITH_EFFECT?(E)]
              (ref self, f: FT)
              ?APPLY_EFFECT?(E);
}
```

&nbsp;

For (3) and (4), the callback function has no effects so `E` is empty, and this
works as before. For (5) (as well as (8), but that example has additional
concerns), `E` is set to an `invalidate(^a.Elts)` effect:

&nbsp;

```carbon
fn G() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(buf(i32)) = (a, (5, 4));

  var p: i32* = &a[0];
  // Example (5): `E` is `invalidate(^a.Elts)`.
  // effect of this call is `invalidate(^a.Elts)`
  b.Transform(fn [ref a] { a.PushBack($0.Size()); });
  // As a result, we can correctly reject (6).
  // ❌ Core.Print(*p);
}
```

&nbsp;

#### **Generic effect parameters** {#generic-effect-parameters}

For callback functions with `ref` parameters, like `Transform` has, we likely
need the effect parameter `E` to be _generic_, that is parameterized by places.

&nbsp;

We didn't need effect parameterization for
[the `BigEffects` example](#effect-propagation-with-effect-parameters), and
there is an argument that we don't need it in general. The idea is that since we
don't allow `forall` in facet types, we are going to need every `call`
constraint to include specific places. Hence there is no need to have `forall`
for effect parameters either.

&nbsp;

The counter-argument has two parts. First, the concern with `forall` in
constraints is about not being able to enforce `where` requirements on
associated constants that could change with a specialization that is not visible
at the call site. This concern doesn't apply to place parameters due to how we
plan to erase them. Furthermore, `ref` parameters will naturally have free place
parameters, though this will often be implicit:

```carbon
fn ClearBuf(ref b: buf(i32)) invalidate(^b.Elts) {
  b.Clear();
}
```

In this example, the function could be applied to any `buf(i32)` object since
the implicit `^b` parameter is free to vary. This is implicitly what is
happening in (7) above.

&nbsp;

If we wanted to preserve this freedom when passing `ClearBuf` as an argument to
a higher-order function while keeping effect propagation, we would need the
effect to be parameterized by `^b`. That would allow it to be passed to this
`Transform` implementation, deducing `E` to be `^b -> invalidate(^b.Elts)` and
`^b` to be `^self.Elts` when `f` is called in the body of the definition of
`Transform`:

```carbon
class buf(T: ...) {
  fn Transform[E: ?EFFECT_DECL_1_PARAM?,
               FT: call(ref x: T) ?WITH_EFFECT?(E(^x))]
              (ref self, f: FT)
              ?APPLY_EFFECT?(E(^self.Elts));
}
```

&nbsp;

With this, (3) (4) (5) and (8) would ignore the parameterization, and (7) would
now work:

```carbon
fn G() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(buf(i32)) = (a, (5, 4));

  // Lambda with explicit parameter and effect list
  let push_back: auto =
      fn(ref y: buf(i32)) invalidate(^y.Elts) { y.PushBack(42); };
  // `FT` is deduced to be `typeof(push_back)` which matches with `x == y` and
  // `E` deduced to be the map `^y -> invalidate(^y.Elts)`.
  // `Transform`'s `?APPLY_EFFECT?` sets `^y` to `^self.Elts` to get
  // `invalidate(^self.Elts.Elts)`. With `b` passed as the argument to
  // `self`, the effect of this call is `invalidate(^b.Elts.Elts)`.
  b.Transform(push_back);

  // Example (7): `f` is set to `fn { $0.PushBack(42) }`, but the `impl` of
  // `call(ref x: T)` is the same as `push_back` above, so again `E` deduced
  // to be the map `^y -> invalidate(^y.Elts)` and the final effect of the
  // statement below is `invalidate(^b.Elts.Elts)`.
  b.Transform(fn { $0.PushBack(42); });
}
```

&nbsp;

The alternative would be to require `ref` parameters to have a specific place in
any `call` constraint:

```carbon
class buf(T: ...) {
  fn Transform[^S of buf(T), E: ?EFFECT_DECL?,
               FT: call(^S.Elts ref x: T) ?WITH_EFFECT?(E)]
              (^S ref self, f: FT)
              ?APPLY_EFFECT?(E);
}
```

&nbsp;

This makes the effect values simpler, but would cause problems if you were
trying to invoke this function on a place that can't be named in the function
signature. Example:

```carbon
fn CallsTransformOnALocal
    [E: ?EFFECT_DECL?,
     // no way to name place `^a.Elts` of local `a`
     FT: call(^❓ ref x: i32) ?WITH_EFFECT?(E)]
    (f: FT) ?APPLY_EFFECT?(E) {
  var a: buf(i32) = (1, 20, 300);
  a.Transform(f);
}
```

with generic effects, this would be declared something like:

```carbon
fn CallsTransformOnALocal
    [E: ?EFFECT_DECL_1_PARAM?,
     FT: call(ref x: i32) ?WITH_EFFECT?(E(^x))]
    (f: FT) ?APPLY_EFFECT?(E(^none)) {
  var a: buf(i32) = (1, 20, 300);
  a.Transform(f);
}
```

This would allow any effects from objects referenced by `f`, but skip any from
`a` since those don't affect callers of `CallsTransformOnALocal`. Note that
`E(^none)` can still have effects:

-   It could be from something captured by `f`, not through the argument
    supplied to `f`.
-   In the case that the local has an external reference to something in the
    caller, that would be reflected in a place argument in the type of the local
    passed to `f`. That type will be included in the deduction of `E` when
    writing `?WITH_EFFECT?(E(^x))`.

The only way for memory owned by the local to be referenced by the callback
function is if its ownership was transferred from something reachable by the
caller, such as a parameter. The compiler can always treat that ownership
transfer as an invalidation if it can't prove that treating it as a move is
safe, due to `^none` being too narrow.

### **Body checking Transform** {#body-checking-transform}

We need to limit the effects so that we can check `Transform`. In particular, we
want to exclude the effects from (8) since they invalidate (2). This would be
done by way of the type of the effect parameter (`E` in this example). In
addition, we need to restrict `E` from having any effects that would prevent
successive calls to `f`, as demonstrated in the
[callback invalidates future calls to itself](#callback-invalidates-future-calls-to-itself)
section:

```carbon
class buf(T: ...) {
  // (1)
  // ?EFFECT_DECL_1_PARAM_RESTRICTED? somehow declares E as a mapping from
  // the place `^x` to the effects of FT when called with `x`, with some
  // sort of restriction that the result doesn't conflict with the
  // operations in the definition of `Transform` like (2) or with anything
  // reachable by `f`.
  fn Transform
      [^F,
       E: ?EFFECT_DECL_1_PARAM_RESTRICTED?(^F.any),
       FT: call(ref x: T) ?WITH_EFFECT?(E(^x))]
      (ref self, f: FT) ?APPLY_EFFECT?(E(^self.Elts)) {
    // (2)
    let s: auto = self.RefSpan();
    for (ref y in s) {
      // Important that calling `f` here has no effect that invalidates
      // `s` or `f`.
      f(ref y);
    }
  }
}

```

## **Deduplicate**

Additional constraints are needed in cases where effects generated by the
higher-order function may conflict with the callback. Example:

```carbon
class buf(T: ...) {
  fn DeduplicateInvalid
      [^COMPARE, E: ?EFFECT_DECL_RESTRICTED?(^COMPARE.any),
       FT: call(x: T, y: T) -> i32 ?WITH_EFFECT?(E)]
      (ref self, ^COMPARE compare: FT)
      ?APPLY_EFFECT?(E) invalidate(^self.Elts) {
    // ❌ Error: `invalidate(^self.Elts)` effect invalidates `compare`
    // that isn't known to be disjoint.
    self.Sort(compare);
    self.Unique(compare);
  }
}

fn UseAfterInvalidate() {
  var b: buf(i32) = (300, 1, 20, 20);
  var p: i32* = &b[0];
  // Capture and use of `p`.
  let c: auto = fn [p] => if *p > 100 then $1 - $0 else $0 - $1;
  // Invalidates `p` while continuing to use `c`.
  b.DeduplicateInvalid(c);
}
```

&nbsp;

The fix is to require `^COMPARE.any` and `^self.Elts` to be disjoint.

## **3rd order**

FIXME: Requested by Chandler

FIXME: imagine a function that takes 2 callables, and passes the 1st as an
argument to the 2nd

FIXME: recursive if two arguments are the same, but no way to declare that:

```carbon
fn F[FN1: call(❌), FN2: call(_: FN1)](f1: FN1, f2: FN2) -> FN2.ReturnT {
  return f2(f1);
}
```

&nbsp;

We can express the case where there is a single function that we call with
itself:

```carbon
fn Recursive[FN: call(_: .Self)](f: FN) {
  f(f);
}
```

&nbsp;

## **T is buf(i32)\***

FIXME: Requested by Chandler

## **Any**

FIXME: Requested by Chandler

FIXME: a type like C++ `std::any` where the actual type is erased, along with
any external places.

## **Extension: Associated effects** {#extension:-associated-effects}

Once we have effect parameters, we can use values of `Core.Effect` as associated
constants in interfaces, in order to get similar increased precision when the
effects of an interface method are unknown. This increased precision does come
at the cost of tracking effects more verbosely in signatures. Some interfaces
may not opt for this additional complexity, and use a broad `unknown` or
`invalidate(^any)` effect instead.

&nbsp;

This does make it important to support effect literals, to be able to specify
the value of associated effects when implementing an interface with them.

&nbsp;

An example of a problem this addresses came up in
[a discussion on 2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
where different types would have different invalidation effects when moved:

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
    fn Deref(self) {
      return *self.p;
    }
  }
}

impl buf(i32) as I {
  where I1 = C(^Self.Elts);
  fn F(ref self) -> C(^Self.Elts) {
    // Returns an `owned disjoint` place set pointer.
    return {.p = &self.Front()};
  }
}

impl Core.Optional(i32) as I {
  where I1 = C(^Self.Elt);
  fn F(ref self) -> C(^Self.Elt) {
    // Returns an `owned may_overlap` place set pointer.
    return {.p = &self.Get()};
  }
}

fn G(generic U: Core.Move & I, var u: U) {
  // Holds a pointer from `u`. `U.I1` implements `J`.
  // `p` can reference `^u.any`.
  var p: U.I1 = u.F();
  // Does it invalidate `p` to move-invalidate `u`?
  // It doesn't need to for `U = buf(i32)` but it does for `Optional`.
  var v: U = ~u;
  // ❌ Compiler rejects since this could deref `C.p` after it's freed
  // if it points into `u`.
  p.Deref();
}
```

The conservative answer here is that the move in a generic context invalidates.
It would be desirable to be able to write a constraint that restricts to cases
where this code would be allowed. There are two approaches here:

-   `Core.Move`'s effect could be limited to `^self`, and we give `G` a
    constraint that `^u.(I.F)()` is disjoint from `^u`. This constraint is
    satisfied for `buf(i32)` since its `^Self.Elts` is declared as `disjoint`,
    but not for `Core.Optional(i32)` which `may_overlap`.
-   `Core.Move`'s effect could be an associated effect and we could add a
    constraint on `G` that the effect is disjoint from `^u.(I.F)()`. This would
    give more freedom and precision, but more complicated contracts. This option
    was
    [discussed on 2026-11-05](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?pli=1&tab=t.uvyw2c4zrz9e#heading=h.blybmhq0k9uu).

## **Syntax proposals**

So far we've written these higher-order function signatures with placeholder
syntax:

```carbon
class buf(T: ...) {
 fn MapWithEffectPropagationFixed
        [^F,
         E: ?EFFECT_DECL_RESTRICTED?(^F.any),
         FT: call(x: T) ?WITH_EFFECT?(E)]
        (self, ^F f: FT)
        ?APPLY_EFFECT?(E);

  fn Transform
      [^F,
       E: ?EFFECT_DECL_1_PARAM_RESTRICTED?(^F.any),
       FT: call(ref x: T) ?WITH_EFFECT?(E(^x))]
      (ref self, f: FT) ?APPLY_EFFECT?(E(^self.Elts));
}
```

&nbsp;

**Question**: What do we do instead of these placeholders
`?EFFECT_DECL`...`_RESTRICTED?`, `?WITH_EFFECT?`, and `?APPLY_EFFECT?`?

&nbsp;

As a starting point, for `MapWithEffectPropagation`, we can introduce a type for
effect values, such as `Core.Effect`, to use for `?EFFECT_DECL?`.
`?WITH_EFFECT?` and `?APPLY_EFFECT?` should arguably be the same since we are
aiming for `call` constraints to mirror function declarations as closely as is
practical. They should also be introduced with a keyword like other effects.
This gives us something like:

&nbsp;

```carbon
class buf(T: ...) {
  fn MapWithEffectPropagation
        [E: Core.Effect, FT: call(x: T) effect(E)]
        (self, f: FT) effect(E) {
  }
}
```

&nbsp;

This isn't sufficient, though, since we also need the restriction that `E` not
invalidate `^f.any`, from the
[callback invalidates future calls to itself](#callback-invalidates-future-calls-to-itself)
section. `Transform` though has the additional concerns that
`?EFFECT_DECL_1_PARAM_RESTRICTED?` is declaring a
[mapping](#generic-effect-parameters), and has
[additional invalidation restrictions](#body-checking-transform).

### **Option: parameters in the name declaration**

One possible solution is to:

-   Declare `E` as a generic by giving it place parameters as part of its name,
    establishing the inputs to the mapping.
-   Allow subtraction (or some other operator like `/`) of effects from the
    `Core.Effect` type to represent excluded effects. Note that the usual case
    for describing effects (such as on a function's return) is to say which ones
    are included, whereas in this case we want to describe effects that are
    excluded.

&nbsp;

A sketch of what this might look like:

```carbon
class buf(T: ...) {
  fn Transform[^S, ^F,
               E(^y): Core.Effect - invalidate(^(S, S.Elts, F.any)),
               FT: call(ref x: T) effect(E(^x))]
              (^S ref self, ^F f: FT)
              effect(E(^self.Elts));
}

fn G() {
  var a: buf(i32) = (1, 20, 300);
  var b: buf(buf(i32)) = (a, (5, 4));

  // Example (5): `E(^y)` is `invalidate(^a.Elts)`.
  // Effect of this call is `E(^b.Elts) == invalidate(^a.Elts)`.
  b.Transform(fn [ref a] { a.PushBack($0.Size()); });

  // Example (7): `E(^y)` is `invalidate(^y.Elts)`.
  // Effect of this call is `E(^b.Elts) == invalidate(^b.Elts.Elts)`.
  b.Transform(fn { $0.PushBack(42); });

  // Example (8): `E(^y)` is `invalidate(^a.Elts)` which is in conflict with
  // its type being `Core.Effect - invalidate(^a.Elts)` (note `^S` is deduced
  // to be `^a`). This restriction prevents effects that invalidate (2),
  // allowing the body of `Transform` to check.
  // ❌ Compile error: a.Transform(fn [ref a] { a.PopBack(); });
}
```

&nbsp;

### **Option: positional parameters to effects**

It would be disruptive and inconsistent to support writing expressions like
`E(^y)` before a colon (`:`) in the name part of a pattern declaration. We could
instead make the type include the number of parameters, like `Core.Effect(1)`.

&nbsp;

**Concern:** this means that any exclusions on that effect would have to be
written in terms of `^$0` and so on.

### **Option: dedicated effect type starts with keyword and includes parameter list**

In this option, we would use the `effect` keyword to describe the type of an
effect value instead of marking the use of an effect value on functions (we'd
make that `with_effect` or something). The `effect` keyword would be followed by
a parameter list, as in `E: effect(^y) - invalidate(^S.Elts)`. Those parameter
names would be in scope for the rest of the subexpression, for use in describing
exclusions.

### **Restricting mutations by callback**

**OPEN QUESTION**: How do we declare which mutations that a function argument is
allowed to do versus those that would conflict with an immutable borrow that is
held during the time the function argument is invoked?

&nbsp;

**Rejected alternative**: One approach would be some extension to the
restriction specification of effect types in order to exclude mutations. Perhaps
something like `Core.Effect + const ^A`? The problem with this is that mutations
are not tracked in the effect system.

&nbsp;

Since mutations are restricted only by place capabilities, not effects, what we
need is a way to say "the intersection of the places transitively reachable
by the callback argument `f` only overlap `^X` in `const` places." Restricting
the arguments passed to `f` would instead be done in the types of the parameters
in the signature of `f` declared in its `call` facet type.

### **Alternative: typed place parameters on effects**

In the above, there are no types on the effect place parameters for effect
types. Concrete effect values have concrete places as their arguments, including
all the information we have about those places, including types. In the examples
above, those place types carried external places that the effects operate on.
[Effect deduction](#effect-deduction) can determine those types, in much the
same way that positional parameters in lambdas start out without types and only
gain types when matching against a pattern with a specific `call`
constraint.&nbsp;

&nbsp;

However there is a choice, and writing the place types in effect types may turn
out to be valuable in particular cases the same way that writing parameter types
in function signatures is valuable, even though we often skip them for lambdas
where brevity is important. I don't think they should be required, since the
normal case has enough ceremony without them, and in the examples so far all the
context is local to a single function declaration. Having types for parameters
might make sense for [associated effects](#extension:-associated-effects),
particularly if the effect will be used with multiple function members.

&nbsp;

The capability to write types for the place parameters in literal effect values
is likely to be important, however. For example, this would enable accessing the
members of those places.

## **Effect deduction** {#effect-deduction}

In the above approach, to deduce a generic effect parameter `E(^x, ^y, ^z)`, we
are given a parameter pattern and a scrutinee type. For example, we might have a
function like:

```carbon
fn Called[E(^B, ^C): Core.Effect,
          ^A,
          FT: call(ref x: buf(i32), ref y: buf(i32)) effect(E(^x, ^A))]
         (^A ref a: buf(i32), f: FT) ...
```

and a call to `Called` with some callback argument with specific effects.
Deduction needs to come up with some mapping from parameters `^B`, `^C` to an
effect for `E` such that substituting `^x` in for `^B`, and `^A` in for `^C`
gives the effects on the callback. In some cases this will be easy, in some
cases this will be clearly impossible and so the call will be rejected, and in
some cases things will be less clear.

&nbsp;

In this example, there are no effects on the callback, so `E` is empty:

```carbon
var z: buf(i32) = ();
// Effect of callback is empty.
// E(^B, ^C) is deduced to be empty.
Called(ref z, fn { });
```

&nbsp;

In this example, `^x.Elts` is invalidated by the callback, and the only way to
name `^x` is through `^B`:

```carbon
var z: buf(i32) = ();
// Effect of callback is `invalidate(^x.Elts)`.
// E(^B, ^C) is deduced to be invalidate(^B.Elts).
Called(ref z, fn { $0.Clear(); });
```

&nbsp;

In this example, `^y.Elts` is invalidated by the callback, and there is no way
to name `^y` in `E`, resulting in a failed deduction:

```carbon
var z: buf(i32) = ();
// Effect of callback is `invalidate(^y.Elts)`.
// Error: deduction of E(^B, ^C) fails.
Called(ref z, fn { $1.Clear(); });
```

&nbsp;

In this example, `^z.Elts` is invalidated by the callback, and there are two
possible ways to deduce `E`:

```carbon
var z: buf(i32) = ();
// Effect of callback is `invalidate(^z.Elts)`.
// E(^B, ^C) could be deduced to be invalidate(^C.Elts)
//   OR `invalidate(^z.Elts)`.
Called(ref z, fn [ref z] { z.Clear(); });
```

&nbsp;

Furthermore, it is possible to use `E` in multiple places in the pattern, and
have each use have multiple ways of being deduced. There may be zero, one, or
multiple ways to deduce `E` that are consistent with all uses. Consider this
example:

```carbon
FT: call(ref x: buf(T), ref y: buf(T)) effect(E(^x, ^x.Elts, ^y)) &
    call(ref a: T, ref b: buf(T)) effect(E(^b, ^a, ^b))
```

Since the arguments to `E` don't have a unique prefix, there is a choice of
which to use to represent an effect in the function argument that starts with
`^x` or `^b`. This situation is rare, but with significant compiler effort we
could find the choice that works across all the uses of `E` in `FT`, if any. If
there is still ambiguity, maybe need some tie breakers (prefer not using `^any`,
prefer using a more specific parameter). Ideally you would choose whichever
gives the most-specific effect on the higher-order function, though they might
not be ordered.

**OPEN QUESTION:** It would be better if there was a simpler algorithm for the
compiler that didn't try and handle this case automatically, but perhaps allowed
the user to provide `E` in those cases. Not sure how the user would specify that
though. Automatic deduction is much friendlier to the user.

## **Alternative considered: Apply effect**

In addition to the discussion about whether we would allow effect parameters to
be generic, I also considered another approach to propagating effects. The idea
is that we would say "`Transform` has effects matching whatever the effects of
calling a function with type `FT` would have when called with an object with
place in `^self.Elts`."

&nbsp;

```carbon
class buf(T: ...) {
  fn Transform[FT: call(ref x: T)]
              (ref self, f: FT)
              apply_effect(f(^self.Elts));
}
```

&nbsp;

This has a number of problems:

-   Does not give a way to add constraints on the effects to support
    [body checking](#body-checking-transform).
-   Mixes types with values of those types, and places with objects in those
    places. To make this work, we would need some way to manufacture a notional
    value of a type, like C++'s `std::declval<FT>()` (for example if we only had
    `FT` available in the signature and not `f`), along with something similar
    for places.
-   It also has the problem that
    [generic effect parameters](#generic-effect-parameters) solves: namely that
    the places we want to refer to in this effect may be locals that are
    unnamable in the function signature.

&nbsp;
