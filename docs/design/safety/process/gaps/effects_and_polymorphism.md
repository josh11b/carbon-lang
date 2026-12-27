# Safety: Effects, generics, and polymorphism soundness gaps

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [20. Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals](#20-higher-order-effect-exclusions-miss-cross-element-multi-owners-movemix-and-globals)
-   [31. Erased place sets make dynamic downcasts (`^A.(as T)`) unsound](#31-erased-place-sets-make-dynamic-downcasts-aas-t-unsound)
-   [39. Higher-order exclusions, `E(^none)`, `E(^self.Elts)`, and deduction tie-breakers drop live effects](#39-higher-order-exclusions-enone-eselfelts-and-deduction-tie-breakers-drop-live-effects)
-   [40. Pure-Carbon `unknown` misses shallow-`const` pointers and `Core.Rc` behind `const ref` or values](#40-pure-carbon-unknown-misses-shallow-const-pointers-and-corerc-behind-const-ref-or-values)
-   [55. `Core.Effect` lacks `^return` parameterization and `E(^none)` transfer degradation](#55-coreeffect-lacks-return-parameterization-and-enone-transfer-degradation)
-   [56. `unknown` contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`, and lock state changes](#56-unknown-contradicts-broadest--unrestricted-for-shared-move_from-on-t-and-lock-state-changes)
-   [57. `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators mishandle polymorphic destruction](#57-coredynamicdestroyop-is-declared-safe-and-corebox-deallocators-mishandle-polymorphic-destruction)
-   [62. Type-level `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing, and parameterless local-class captures](#62-type-level-ui1--cselfelts-coremove-narrowing-and-parameterless-local-class-captures)
-   [64. `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation](#64-ignoresa-permits-laundering-invalidated-pointers-and-lacks-conditional-container-destructor-propagation)
-   [71. Static factory methods lack checked constraints](#71-static-factory-methods-lack-checked-constraints)
-   [74. Constant-condition branch pruning and unreachable-code diagnostics are unspecified](#74-constant-condition-branch-pruning-and-unreachable-code-diagnostics-are-unspecified)
-   [77. `extend unsafe base` declaration-only escape hole and `extend base:` qualifier checking](#77-extend-unsafe-base-declaration-only-escape-hole-and-extend-base-qualifier-checking)
-   [79. `Core.Destroy` local-temporary suppression allows zero-`unsafe` UAF by way of `Core.Rc` and `Core.Arc` `unsafe owned` `abstract ^Q`](#79-coredestroy-local-temporary-suppression-allows-zero-unsafe-uaf-by-way-of-corerc-and-corearc-unsafe-owned-abstract-q)

<!-- tocstop -->

Open design-level soundness gaps and compiler-specification rules for safety
effects, `Core.Effect`, higher-order functions, `unknown`, `[[ignores]]`, type
erasure, inheritance/downcasts, `Core.DynamicDestroy`, static factories, and
branch pruning. See [soundness_gaps.md](../soundness_gaps.md) for the readiness
summary and cross-cutting cluster map.

## 20. Higher-order effect exclusions miss cross-element multi-owners, `move`/`mix`, and globals

**Affected docs:**
[higher_order_functions.md](../../higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[higher_order_functions.md](../../higher_order_functions.md#generic-effect-parameters),
[library_examples.md](../../library_examples.md#corebuf).

`Core.Buf.Transform` excludes only `invalidate(^(S, S.Elts, F.any))` so
callbacks can still mutate per-element owned containers
(`b.Transform(fn { $0.PushBack(42); })`). That exclusion leaves three gaps:

1.  **Cross-element `Core.Rc` invalidation:** A stateless lambda (`^F.any`
    empty) over `Core.Buf(RcAndPtr)` where two elements share `Core.Rc(i32,
    abstract ^G)` and a `^G i32*` pointer can drop element 0's `Core.Rc`
    (invalidating `^G.any`, disjoint from `^(S, S.Elts, F.any)`) before
    iteration 2 reads element 1's dangling `^G i32*`.
2.  **`move`/`mix` effects not excluded:** `- invalidate(`...`)` does not
    exclude `move` or `mix`, allowing a callback reaching `self` (for example,
    through a `Core.ThreadLocal` or locked global) to swap `self` with another
    buffer and clear it mid-iteration.
3.  **External places of concrete elements in `Map`:** A stateless lambda over
    `Core.Buf(Pair(^a, ^a.Elts))` (holding `&a` alongside `&a[i]`) clears `a`
    on iteration 1 without invalidating `^F.any`, leaving `elem` dangling on
    iteration 2.

**What to resolve:** Decide how effect exclusions cover cross-element
multi-owner place sets, external place sets of element types, `move`/`mix`
effects, and uncaptured global/thread-local aliases while still permitting
per-element single-owner mutation in `Transform`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Exclude `invalidate`, `move`, and `mix` on transitive unowned dependencies
    (`^X.deps`):** Define `^X.deps` as `^X` plus every transitively reachable
    **unowned** external place-set argument inside `X`'s fields and owned
    storage (stopping at external boundaries -- not expanding `.owned` of
    external owners and not including `unsafe owned` `^Q` itself unless an
    unowned pointer targets `^Q`). Exclude `invalidate`, `move`, and `mix` on
    `^(S, S.Elts, S.Elts.deps, F.deps)` for repeated callbacks (paired with
    Gap #24 for globals/`Core.ThreadLocal` and Gap #39 for non-`invalidate`
    effects).
-   **Precision check (coupled with Gap #43):** Paired with Gap #43's
    downward-only invalidation (which separates `^opt.Elt` from `^opt` so
    `invalidate(^F.deps)` does not reject accumulator closures such as
    `b.Map(fn [ref opt] { opt = .Some($0); })` or SBO `Core.Buf`), this allows
    `Core.Buf(Core.Buf(i32))` per-element `PushBack`,
    `b.Transform(fn [ref a] { a.PushBack($0.Size()); })`, `BigEffects`
    (`$0->Clear()` on `Core.Buf(^a*)`), and `Core.Buf(Core.Rc(i32))` replacing
    handles when no unowned `^DefaultRcPlaceSet` pointer exists; it rejects
    `RcAndPtr`, `Core.Box(RcAndPtr)`, `Pair(^a, ^a.Elts)`, and
    `Core.Box(Pair(^a, ^a.Elts))`.
-   **Open choice:** Surface syntax and separate-compilation visibility of
    `^X.deps` across erased and generic element types (coupled with Gaps #16
    and #17).

## 31. Erased place sets make dynamic downcasts (`^A.(as T)`) unsound

**Affected docs:**
[inheritance.md](../../inheritance.md#base-class-place-set-parameters),
[inheritance.md](../../inheritance.md#dyn-interfaces-and-dynamic-casts),
[places.md](../../places.md#type-compatibility-and-aas-t),
[erasure.md](../../erasure.md#erasing-safety-annotations-before-lowering).

Because Carbon erases place-set parameters before lowering
([erasure.md](../../erasure.md#erasing-safety-annotations-before-lowering)),
runtime type information distinguishes only the erased class `D` -- never `D(^x,
^y)` versus `D(^y, ^x)`, `D(const ^x)` versus `D(^x)`, or distinct `abstract`
place sets:

```carbon
base class B(^W) {}
class D(^X, ^Y) {
  extend base: B(^(X, Y));
  var px: ^X i32*;
  var py: ^Y i32*;
}

fn DowncastUaf() {
  var x: i32 = 1;
  var out: ^x i32* = &x;
  if (true) {
    var y: i32 = 2;
    var d: D(^x, ^y) = {.px = &x, .py = &y};
    var bp: ^d B(^(x, y))* = &d;
    // Runtime RTTI sees only erased `D`, so downcasting to `D(^y, ^x)` succeeds
    // and swaps `^X` and `^Y` (breaking invariance and `[[disjoint]]`).
    let dp: ^d.(as D(^y, ^x)) D(^y, ^x)* = DynamicCast(bp);
    out = dp->py;  // Typed `^x i32*`, actually holds `&y`.
  }
  Core.Print(*out);  // Zero-`unsafe` stack use-after-free.
}
```

The same downcast lets `D(const ^x)` round-trip through `B(const ^x)` to
`D(^x)` (stripping `const`) or turn `D(^x, ^x)` into `D(^A, ^B)` with disjoint
`^A` and `^B`.

**What to resolve:** Require safe dynamic downcasts to reconstruct every
derived external place-set parameter conservatively as the base's combined
place set `^W` (preserving `const`/`shared` and disallowing narrowed or
disjoint parameters), or reject downcasting to parameterized derived types
unless place-set arguments are statically unique or verified.

**Possible solution(s) [Clear direction with open choices]:**

-   **Restrict safe downcasts to exact, invertible base mappings:** Note that
    reconstructing `const D(^W, ^W)*` remains unsound under shallow `const`
    (`var pp: ^X (^Y i32*)*; *(dp->pp) = dp->pz;`) and `Core.Rc(^X i32*)`, and
    even single-parameter `D(^X)` extending `B(^(X, items.Elts))` or
    `B(const ^X)` is not invertible. Permit safe dynamic downcasts from
    `B(^W1,` ...`, ^Wk)` to `D` only when `D`'s `extend base: B(`...`)` mapping
    is exact and invertible -- specifically, parameterless `D`, or `D(^X1,`
    ...`, ^Xk)` extending `B(^X1,` ...`, ^Xk)` with matching qualifiers, no
    merging, widening, or local captures, and invariant `B`. Require `unsafe`
    for downcasts to derived types whose base mapping merges or widens place-set
    parameters.
-   **Open choice:** Whether to later allow a safe read-only downcast for
    derived classes whose fields are transitively deep-`const` with no inner
    mutable pointers or `Core.Rc`.

## 39. Higher-order exclusions, `E(^none)`, `E(^self.Elts)`, and deduction tie-breakers drop live effects

**Affected docs:**
[higher_order_functions.md](../../higher_order_functions.md#excluded-effects-and-repeated-call-safety),
[higher_order_functions.md](../../higher_order_functions.md#generic-effect-parameters),
[higher_order_functions.md](../../higher_order_functions.md#calling-on-local-variables-with-enone),
[higher_order_functions.md](../../higher_order_functions.md#effect-deduction).

Four gaps affect higher-order effect checking beyond Gap #20:

1.  **Non-`invalidate` effects omitted from repeated-call exclusion:**
    `Core.Effect - invalidate(^F.any)` excludes only `invalidate`, not
    `move_from`, `shared`, or lock release (`Unlock`). A callback capturing a
    local `var` or guarded mutex can move from its capture or unlock a required
    mutex on iteration 1 and read an unformed variable or unlocked guarded
    field on iteration 2.
2.  **`E(^none)` drops effects on caller-reachable targets inside locals:**
    When a higher-order function creates a local holding a caller-reachable
    pointer or slice (`var local_ptr: ^caller_buf* = &caller_buf;`) and invokes
    a callback `f(ref local_ptr)` whose effect is `invalidate(^x->Elts.any)`,
    substituting `^none` for `^x` turns `^x->Elts.any` into `^none->`... = empty
    rather than preserving `invalidate(^caller_buf.Elts.any)` -> caller UAF.
3.  **Multi-place substitution `E(^self.Elts)` breaks singleton effects:**
    Substituting multi-place `^self.Elts` for `^y` in `Core.Buf.Transform`
    turns a callback's singleton `move(^y, ^dst)` or `init(^y)` into
    non-singleton `move(^self.Elts, ^dst)` or `init(^self.Elts)` (hitting Gaps
    #22 and #37).
4.  **Single-choice deduction tie-breakers can drop live effects:**
    [higher_order_functions.md](../../higher_order_functions.md#effect-deduction)
    considers resolving ambiguous deductions such as
    `Called(ref z, fn [ref z] { z.Clear(); })` by choosing one parameter over
    another. If `Called` later applies `E` with `^none` in one parameter slot
    or excludes effects on one slot differently from the other, picking a
    single branch drops the other valid binding and can miss an invalidation.

**What to resolve:** Exclude `move_from`, `shared`, and lock-release effects on
repeated callbacks (or define an idempotent/repeatable effect constraint), keep
external place sets of local arguments when substituting `E(^none)`, degrade or
reject singleton effects (`move`, `init`) under multi-place substitution, and
avoid unsound tie-breakers on ambiguous effect deduction.

**Possible solution(s) [Clear direction with open choices]:**

-   **Repetition-safe effect closure `repeat(E)` for `0..N` callbacks:** Because
    `Map` and `Transform` may invoke a callback zero, one, or many times,
    propagating raw `effect(E)` is unsound even for captured (non-`^y`) effects
    (`empty_buf.Map(fn { g_mu.Lock(); })`, `init(^uninit)`, or `b1.Swap(ref
    b2)`). Either exclude `init`, `lock_acquire`, `lock_release`, `move`, and
    `destroy` from `E`, or propagate a closure `repeat(E)` (`init` to empty,
    `move` to `mix`, `destroy` to `invalidate`, forbidding `lock_acquire` and
    `lock_release`) alongside excluding `invalidate`, `move`, `mix`,
    `move_from`, and `shared` on `^(S, S.Elts, S.Elts.deps, F.deps)` (Gap #20).
-   **Reject caller-reachable places under `E(^none)`:** Because `E(^none)` in a
    signature cannot name body locals, body checking must reject invoking
    `f(ref local)` under `E(^none)` whenever `local` carries any
    caller-reachable external or `unsafe owned` place set, requiring the
    signature to pass those reachable place sets to `E(`...`)`.
-   **Multi-place `E(^self.Elts)`, pattern unification, and recursive
    callables:** Multi-place substitution degrades or rejects singleton effects
    (`move`, `init`) under Gaps #22 and #37 (and `repeat(E)`). For higher-order
    effect deduction, clarify pattern unification across both sources of
    ambiguity: (1) locally bound `call` parameters act as pattern variables,
    diagnosing ambiguity whenever repeated or prefix-overlapping local `call`
    parameters match the same place in the callback's effect (as in
    [higher_order_functions.md](../../higher_order_functions.md#effect-deduction)),
    and (2) when an outer place-set argument such as `^A` appears in
    `effect(E(^x, ^A))` (as in `Called`), treat it as a pattern argument and
    diagnose ambiguity whenever a captured place in the callback's effect equals
    the instantiated outer argument (such as
    `Caller[^Z](^Z ref z) { Called(ref z, fn [ref z] { z.Clear(); }); }`)
    rather than picking a single unifier (or combine hazards by union and
    guarantees by intersection while rejecting ambiguous `move` -- never union
    `init` guarantees). If automatic lambda effect inference is adopted,
    require explicit effect signatures on direct and mutually recursive
    callables for termination (single-call `Recursive` still does not need
    `repeat(E)`, since `f`'s own body checks recursive self-calls against its
    declared `E`).
-   **Open choice:** Surface syntax for `repeat(E)` / repeatable-effect
    constraints versus explicit exclusion lists on standard library HOFs.

## 40. Pure-Carbon `unknown` misses shallow-`const` pointers and `Core.Rc` behind `const ref` or values

**Affected docs:**
[safety_effects.md](../../safety_effects.md#the-unknown-effect),
[temporal_safety.md](../../temporal_safety.md#preventing-invalidation),
[multiple_ownership.md](../../multiple_ownership.md#corerc),
[higher_order_functions.md](../../higher_order_functions.md#effect-propagation-with-coreeffect).

Expanding Gap #1(2) into pure Carbon,
[temporal_safety.md](../../temporal_safety.md#preventing-invalidation) states
that passing a `const ref` or value argument prevents an `unknown` interface or
virtual method from invalidating caller-owned data because `unknown` only
invalidates owned places of mutable owners (`invalidate(^any)`). Because `const`
is shallow on pointers and value acquisition is shallow on `Core.Rc`, a
pure-Carbon `impl` or override can mutate and invalidate an owner reached
through a `const ref` or value receiver:

```carbon
interface Runnable {
  fn Run(const ref self) unknown;
}

class Clearer(^A mutable of Core.Buf(i32)) {
  var target: ^A Core.Buf(i32)*;
  impl as Runnable {
    // Allowed: `const ref self` is shallow, so `self.target` stays mutable.
    fn Run(const ref self) invalidate(^A.Elts.any) { self.target->Clear(); }
  }
}

fn Invoke[R: Runnable](const ref r: R) unknown { r.Run(); }

fn PureCarbonUnknownUaf() {
  var items: Core.Buf(i32) = (1, 2, 3);
  var p: ^items.Elts i32* = &items.Ref(0);
  let c: Clearer(^items) = {.target = &items};
  // `c` is passed as `const ref`, yet `c.target` holds a mutable external
  // pointer into `^items`.
  Invoke(ref c);
  Core.Print(*p);  // Previously UAF before `#17` substitution and `unknown` sync.
}
```

The same bug occurs with `class RcClearer { var rc: Core.Rc(Core.Buf(i32)); }`
implementing `fn Run(self) unknown` (calling `self.rc->Clear()` through value
`self`, where `^DefaultRcPlaceSet` is hidden per Gap #16).

**Progress (`2026-12-21`–`2026-12-26`):** Per-constituent qualifier-only `.any`
(`2026-12-21`), Gap `#17`'s call-site substitution of erased external place
sets (`2026-12-26`), and the updates to
[safety_effects.md](../../safety_effects.md#the-unknown-effect) and
[temporal_safety.md](../../temporal_safety.md#preventing-invalidation) now
specify that `unknown`'s `invalidate(^any)` covers mutable external place sets
(such as `Clearer(^items)`'s `^items`) and `Core.Rc`'s mutable `owned` place
set even when reached behind `const ref` or value parameters. Remaining open:
private `Core.Rc` hidden behind wrappers or base classes (`RcClearer` /
Gap `#16`), blocking active immutable borrows on reachable mutable places under
`unknown`, shallow-`const` `Cpp.std.unique_ptr` (Gaps `#4(1)` and `#46(2)`),
and zero-field `Core.ThreadLocal` access (`TlsClearer` / Gap `#24`).

**What to resolve:** Resolve the remaining `unknown` holes above (hidden
`Core.Rc` under separate compilation, active immutable-borrow blocking,
shallow-`const` `Cpp.std.unique_ptr`, and `Core.ThreadLocal`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Unify `unknown` traversal with Gap #78's mutable reachability set:**
    Define `unknown` to traverse the exact same statically mutable, non-`shared`
    reachability set used by Gap #78 for mutable return slots (including mutable
    external place sets, `Core.Rc` `unsafe owned` place sets, and
    shallow-`const` `Cpp.std.unique_ptr` owned place sets even when reached
    behind `const ref` or value parameters, stopping at `shared` boundaries and
    using Gaps #16 and #17 so explicit and hidden place sets are visible) --
    treating reachable mutable places as potentially mutated (blocking active
    immutable borrows) and invalidating their owned storage. Narrow
    [temporal_safety.md](../../temporal_safety.md#preventing-invalidation)'s
    isolation guarantee to single deep-`const` owners reached strictly through
    `const` or value paths containing no mutable external pointers, `Core.Rc`,
    or shallow-`const` `Cpp.std.unique_ptr`.
-   **Open choice for `Core.ThreadLocal`:** Zero-field `TlsClearer` still
    reaches `Core.ThreadLocal` storage; close this either by adopting
    re-entrancy-trapping `Core.ThreadLocal.With` (Gap #24) or by having
    `unknown` invalidate `Core.ThreadLocal` owned data. Related to Gaps #1(2),
    #4(1), #16, #17, #46(2), and #78.

## 55. `Core.Effect` lacks `^return` parameterization and `E(^none)` transfer degradation

**Affected docs:**
[higher_order_functions.md](../../higher_order_functions.md#generic-effect-parameters),
[higher_order_functions.md](../../higher_order_functions.md#calling-on-local-variables-with-enone),
[higher_order_functions.md](../../higher_order_functions.md#effect-deduction),
[safety_effects.md](../../safety_effects.md#composition-ordering-and-subsumption),
[single_ownership.md](../../single_ownership.md#conditional-transfer-with-mix),
[places.md](../../places.md#return).

An unparameterized `E: Core.Effect` deduces a callback's full effect list,
including `^return`-bearing transfer effects (`move` and `mix`), without
connecting the callback's `^return` to the outer function's `^return`. A
single-call higher-order function that discards the callback's result and
returns a fresh object misdirects `mix` onto the unrelated return value
(independent of repeated-call Gaps #20 and #39):

```carbon
fn IgnoreAndMakeFresh[E: Core.Effect, F: call() -> Core.Box(i32) effect(E)](f: F)
    -> Core.Box(i32) effect(E) {
  var discarded: Core.Box(i32) = f();  // Destroyed on scope exit!
  return .Make(999);
}

fn CallUaf() {
  var items: Core.Buf(Core.Box(i32)) = .Make();
  items.PushBack(.Make(42));
  var p: i32* = &items.Front().Ref();
  // Deduces `E = invalidate(^items.Elts) mix(^items.Elts.Elt, ^return.Elt)`.
  // `out` receives the fresh `.Make(999)` box while the popped box was
  // destroyed inside `IgnoreAndMakeFresh`, yet `p` widens to `out.Elt`!
  var out: Core.Box(i32) =
      IgnoreAndMakeFresh(fn [ref items] => items.PopBack());
  Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
}
```

The same bug occurs when wrapping `return {.item = f()};` (misbinding `^return`
versus `^return.item`) or calling `f()` twice and dropping the first result.

**What to resolve:** Prevent unparameterized `E: Core.Effect` from carrying
unbound `^return` effects, and define sound substitution when a callback's
result is bound to a local variable destroyed before return (`E(^none)`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Require `^ret`-parameterized effects for `^return`-bearing callbacks:**
    Forbid unparameterized `E: Core.Effect` from deducing any effect mentioning
    `^return`; require higher-order functions accepting `^return`-transferring
    callbacks to parameterize `E(^ret)` and bind `effect(E(^return))` on `call`
    (matching the `E(^A)` mechanism in
    [higher_order_functions.md](../../higher_order_functions.md#generic-effect-parameters)).
-   **Degrade transfers into `^none` when substituting `E(^none)`:** Literal
    substitution of `^ret = ^none` for a destroyed local (`discarded`) still
    causes UAF because `mix(^items.Elts.Elt, ^none.Elt)` simplifies to a no-op
    `mix(^items.Elts.Elt)`, leaving `p` valid after `discarded` is destroyed.
    Substituting `^none` for a destroyed local target must **degrade** every
    `move(^X, ^none)` and `mix(^X, ^none)` to `invalidate(^X.any)` (and reject
    `shared(^ret)` from `returned var`), or `E(^none)` must exclude
    transfer-to-`^ret` effects.
-   **Define local-to-return effect composition (gated on uninterrupted
    liveness and no nested owned mutation):** Allow `E(^local)` followed by
    `move(^local, ^return)` (`var a = f(); return ~a;`) to satisfy
    `effect(E(^return))` **only** when `local` remains uninterruptedly live with
    no intervening overwrite, destruction, or `invalidate`/`move`/`mix` touching
    `^local`, `^f.any` for `local`'s fields, or `^local.owned.any` (all of
    `^local.any` excluding unowned external place sets) between `f()` and
    `return ~a;`
    (closing both intervening swaps such as `a.Swap(ref b)` and multi-level
    owned mutations such as `a.Ref().Ref().Swap(ref b)` or `a.Ref().Clear()`,
    which slip past one-level `^local.owned`). On any such intervening change,
    degrade `E(^local)` to `E(^none)` (or track the effect token through `move`
    and `mix` so any residual branch left in a destroyed local degrades to
    `E(^none)`).
-   **Open choices:** Degrading transfers under `E(^none)` versus excluding
    transfer-to-`^ret`, composing `E(^local) + move`, and signature ergonomics
    for return-producing higher-order functions. Related to Gaps #20, #21, #32,
    and #39.

## 56. `unknown` contradicts "broadest / unrestricted" for `shared`, `move_from` on `T`, and lock state changes

**Affected docs:**
[safety_effects.md](../../safety_effects.md#the-unknown-effect),
[inheritance.md](../../inheritance.md#virtual-method-safety-effects),
[data_race_safety.md](../../data_race_safety.md#shared-place-sets-and-the-shared-effect),
[data_race_safety.md](../../data_race_safety.md#lock-constraints-acquirerelease-effects-deadlocks-and-reentrancy),
[initialization.md](../../initialization.md#initialization-and-move-from-effects).

[safety_effects.md](../../safety_effects.md#the-unknown-effect) and
[inheritance.md](../../inheritance.md#virtual-method-safety-effects) describe
`unknown` as the broadest effect leaving `impl`s and `override`s unrestricted,
yet define `unknown` as expanding only to `invalidate(^any)` (owned places of
mutable owners). Allowing an `impl` or `override` of an `unknown` method to add
non-invalidation
effects breaks safety in three ways:

1.  **Unannounced `shared(^x)`:** An `override` spawning `CreateThread` on a
    local variable emits `shared(^data)`, which the caller never sees; scope
    exit destroys the local while the background thread still reads it (stack
    UAF and data race).
2.  **Unannounced `move_from(^x)` on formed `T`:** An `impl` emitting
    `move_from(^x)` on formed `ref x: Core.Box(i32)` leaves the caller reading
    an unformed box and double-freeing it.
3.  **Lock state changes under `where locked(s.mu)`:** An `impl` emitting
    `s.mu.Unlock()` leaves the caller writing guarded fields unlocked and
    double-unlocking `s.mu`. Even a net-neutral temporary
    `s.mu.Unlock(); s.mu.Lock();` invalidates non-`owned` guarded fields
    (`s.i`), racing with active pointers or borrows held across the call.

**What to resolve:** Define the exact set of effects subsumed by `unknown`,
forbid `impl`s and `override`s from silently adding `shared`, `move_from` on
formed `T`, or unbalanced lock transitions, and decide how `unknown` interacts
with temporary unlock-relock calls (including C++ `CondVar::Wait` / `Await`
under `ABSL_EXCLUSIVE_LOCKS_REQUIRED`) and `move_from` on `Core.MaybeUnformed`.

**Possible solution(s) [Clear direction with open choices]:**

-   **Scope `unknown` to invalidation and ownership transfers:** Narrow
    `unknown`'s specification from "unrestricted" to invalidation and
    ownership-transfer hazards (`invalidate`, `destroy`, `move`, and `mix` once
    `unknown` covers transitive mutable targets per Gap #40 and deep subsumption
    per Gap #60). Forbid `impl`s and `override`s of `unknown` from adding
    `shared`, `move_from` on formed `T`, or unbalanced `Lock`/`Unlock` effects.
-   **Handle temporary unlock-relock under `where locked(mu)`:** Because
    imported C++ functions carry `unknown` by default and non-buggy C++
    functions annotated `ABSL_EXCLUSIVE_LOCKS_REQUIRED(mu)` legitimately call
    `CondVar::Wait(&mu)` / `mu.Await(`...`)`, either:
    1.  Have `unknown` on a function with `where locked(mu)` emit scoped
        `invalidate(^mu.Guarded.any)` (extending Gap #24, making temporary
        `Unlock(); Lock();` sound inside `unknown` while still forbidding
        unbalanced `Lock`/`Unlock`); or
    2.  Forbid temporary unlock-relock inside `unknown` and give C++
        `ABSL_EXCLUSIVE_LOCKS_REQUIRED` functions an explicit temporary-unlock
        effect or `unsafe` marker.
-   **Resolve `move_from` on `Core.MaybeUnformed(T)`:** Decide explicitly
    whether `unknown` includes `move_from` on mutable `Core.MaybeUnformed(T)`
    parameters (never on formed `T`), resolving the open question in
    [safety_effects.md](../../safety_effects.md#the-unknown-effect). Related to
    Gaps #1(2), #5(2), #24, #25, #33, #40, and #60.

## 57. `Core.DynamicDestroy.Op` is declared safe and `Core.Box` deallocators mishandle polymorphic destruction

**Affected docs and issues:**
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#arenas),
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
[inheritance.md](../../inheritance.md#the-type-erasure-problem),
[issue #6161](https://github.com/carbon-language/carbon-lang/issues/6161),
[proposal #7362](https://github.com/carbon-language/carbon-lang/pull/7362).

Three contradictions break explicit and polymorphic destruction:

1.  **Zero-`unsafe` double-free through `Core.DynamicDestroy.Op`:**
    [core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
    [Issue #6161](https://github.com/carbon-language/carbon-lang/issues/6161),
    and accepted
    [proposal #7362](https://github.com/carbon-language/carbon-lang/pull/7362)
    (`docs/design/values.md#dynamic-destruction` on `trunk`) declare
    `Core.DynamicDestroy.Op(ref self)` safe (checking only dynamic-type dispatch
    while overlooking double-free):

    ```carbon
    fn SafeDoubleFree() {
      var b: Core.Box(i32) = .Make(42);
      b.(Core.DynamicDestroy.Op)();  // Safe! Frees `*b` in place.
      Core.Print(*b);                // Heap use-after-free, then double-free at `}`.
    }
    ```

2.  **`abstract` base classes cannot be boxed:**
    [Issue #6161](https://github.com/carbon-language/carbon-lang/issues/6161)
    and accepted
    [proposal #7362](https://github.com/carbon-language/carbon-lang/pull/7362)
    (`docs/design/values.md#coresubobjectdestroy` on `trunk`) omit
    `Core.DestroyPrimitive` on `abstract` non-`partial` classes, yet `Core.Box`
    constrains `T: Core.DestroyPrimitive`, breaking `Core.Box(BaseTask(^count))`
    in [inheritance.md](../../inheritance.md#the-type-erasure-problem).

3.  **Slicing UB and sized-deallocation UB in `Core.Box` deallocators:**
    Upcasting `Core.Box(Derived, Dealloc)` to `Core.Box(Base, Dealloc)` invokes
    static `unsafe Core.StaticDestroy[Base](ref *p)` in
    `BumpArenaAllocator.Deallocator` (skipping `Derived`'s destructor: slicing
    UB) and invokes `Allocator.Delete[Base](../p)` in `DefaultBoxDeallocate`,
    passing static `sizeof(Base)` and `alignof(Base)` to sized heap
    deallocation (heap corruption UB).

**What to resolve:** Prevent safe double-free through
`Core.DynamicDestroyPrimitive.Op`, align `Core.Box`'s constraint with `abstract`
base classes (propagating `T.TotalEffect`), specify base-class opt-in syntax for
wider `Core.DynamicDestroyPrimitive.TotalEffect` bounds such as `unknown`, and
supply dynamic destruction plus dynamic size and alignment for polymorphic
`Core.Box` deallocation.

**Possible solution(s) [Clear direction with open choices]:**

-   **Mark `Core.DynamicDestroyPrimitive.Op` `unsafe` (revisits Issue #6161 and
    #7362):** Explicit in-place destruction ends an object's lifetime without
    suppressing scope-exit destruction and must require `unsafe` just like
    `Core.StaticDestroy`.
-   **Constrain `Core.Box` and `BoxDeallocate` on
    `T: Core.DynamicDestroyPrimitive`:** Requiring
    `T: Core.DynamicDestroyPrimitive` (and propagating `T.TotalEffect` per the
    `2026-12-24` two-tier decision) allows `abstract` classes with a vptr
    (`Core.Box(BaseTask)`), supports external-owner and C++ `unknown`
    destructors, remains zero-overhead for `final` types, and rejects
    non-virtual base classes and imported C++ bases lacking virtual destructors.
-   **Use dynamic destruction and dynamic layout in deallocators:** Have
    `BumpArenaAllocator.Deallocator` call
    `unsafe p->(Core.DynamicDestroyPrimitive.Op)()`. For `DefaultBoxDeallocate`,
    expose dynamic size and alignment in the vtable (or a vtable
    deleting-deallocator hook analogous to C++ `D0`).
-   **Open choices:** Dynamic layout metadata versus a deleting-deallocator
    vtable hook for `DefaultBoxDeallocate`, concrete syntax for declaring wider
    `Core.DynamicDestroyPrimitive.TotalEffect` bounds on `base`/`abstract`
    classes, and whether non-virtual `base` classes are rejected in `Core.Box`
    or supported without upcasting. Related to Gaps #16, #17, #26, and #31.

## 62. Type-level `U.I1 = C(^Self.Elts)`, `Core.Move` narrowing, and parameterless local-class captures

**Affected docs:**
[higher_order_functions.md](../../higher_order_functions.md#extension-interface-effects-and-associated-effects),
[core_interfaces.md](../core_interfaces.md#corecopy-and-coremove),
[inheritance.md](../../inheritance.md#the-type-erasure-problem),
[places.md](../../places.md#associated-place-set-constants),
[single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move),
[erasure.md](../../erasure.md#separate-compilation-and-invalidation).

Three cross-document conflicts break instance-level place-set tracking:

1.  **Type-level `U.I1 = C(^Self.Elts)` placeholder syntax:** Purely type-level
    associated place sets (`^T.impl(I.B)`) are already rejected in
    [decisions/places_and_place_sets.md](../../decisions/places_and_place_sets.md#interface-associated-place-set-constants-and-containment)
    in favor of instance-associated place sets
    ([places.md](../../places.md#associated-place-set-constants)).
    [higher_order_functions.md](../../higher_order_functions.md#extension-interface-effects-and-associated-effects)
    now notes that `impl Core.Buf(i32) as I where .I1 = C(^Self.Elts)` is
    placeholder shorthand and must keep `u1.F()` and `u2.F()` distinct (sharing
    an unparameterized type `U.I1` would let `p = u2.F();` outlive destroyed
    `u2`). Only concrete syntax -- `^self.Elts` versus `^Self.Elts` in `impl`
    bindings, and place-parameterized associated types versus interface
    place-set parameters -- remains open.

2.  **Narrowing `Core.Move` to `invalidate(^self)` misses moved-to destruction
    (resolved `2026-12-24`):** Narrowing `Core.Move` to `invalidate(^self)` was
    rejected on `2026-12-24` in favor of fixed
    `move_from(^self) move(^self, ^return)` on destructive `Core.Move` (see
    [core_interfaces.md](../core_interfaces.md#corecopy-and-coremove) and
    [decisions/erasure_and_polymorphism.md](../../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation)),
    closing this UAF:

    ```carbon
    fn MoveNarrowingUaf[U: Core.Move & I](var u: U) {
      var p: auto = u.F();
      if (true) {
        var v: U = ~u;  // If `~u` only emits `invalidate(^u)`, `p` stays `^u.Elts`!
      }  // Destroys `v` (freeing the buffer), leaving `p` valid.
      p.Deref();  // Zero-`unsafe` heap use-after-free.
    }
    ```

3.  **Parameterless local classes capture enclosing places without external
    place sets:** `CountTask` in
    [inheritance.md](../../inheritance.md#the-type-erasure-problem) captures
    enclosing `^count` without declaring an external place-set parameter. A
    parameterless local class capturing a local variable or `^items.Elts`
    bypasses `CreateThread` send checking and `items.Clear()` invalidation
    ([erasure.md](../../erasure.md#separate-compilation-and-invalidation)),
    causing zero-`unsafe` data races and heap UAF.

**What to resolve:** Replace type-level `^Self.Elts` in associated types with
instance-scoped parameterization and require external place-set parameters
(explicit or synthesized) on capturing local classes (sub-item 2, requiring
`move(^u, ^v)` semantics on destructive `Core.Move`, was resolved on
`2026-12-24`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Keep `let ^Elts` and put `self` in scope in `impl` ... `where` clauses:**
    Bare `impl` ... `where .B = ^A` headers have no
    `self` receiver in scope for `Core.Buf`'s `^self.Elts` (which caused
    Gap #62(1)'s unsound type-level `^Self.Elts`). Keep
    `let ^Elts [const | mutable] [of T];` (with `^x.(I.Elts)` as the canonical
    form rather than sugar) and bring `self` into scope in `impl` ... `where`
    clauses (for example, `where .^Elts = ^self.Elts` or `impl`-body
    `where ^Elts = ^self.Elts;`, matching `Self` already in scope there). For
    associated types depending on an instance place set, an instance-associated
    place set `let ^P of i32;` alone cannot type an unparameterized associated
    type `let I1: J;`: either introduce place-parameterized generic associated
    types (`let I1(^P): J;` with `fn F(ref self) -> I1(^self.P)`) or return a
    concrete parameterized type (`C(^self.P)` or `^self.P i32*`).
-   **Emit `move(^u, ^v)` on `var v: U = ~u;` (resolved `2026-12-24`):**
    Destructive `Core.Move` carries fixed
    `move_from(^self) move(^self, ^return)` (so a flow-sensitive `p` rebinds/
    widens to `^v.(I.P)` and `u`'s erased external place sets, and destroying
    `v` invalidates `p`; static `p` is invalidated per
    [single_ownership.md](../../single_ownership.md#unconditional-transfer-with-move)),
    keeping any future non-destructive C++ `T&&` / custom move on a separate
    associated-effect interface (Gaps #38, #45, #47).
-   **Synthesize (or require explicit) external place-set parameters on
    capturing local classes:** Synthesizing implicit external place-set
    parameters for captured enclosing places (matching lambdas in
    [higher_order_functions.md](../../higher_order_functions.md#body-checking-and-mutability-conflicts))
    preserves [inheritance.md](../../inheritance.md#the-type-erasure-problem)'s
    ergonomics while closing escape and invalidation holes; requiring explicit
    parameters (`CountTask(^A)`) is also sound.
-   **Open choices:** Place-parameterized generic associated types versus
    concrete returns, and synthesized versus explicit local-class place-set
    parameters. Related to Gaps #17, #21, #22, #32, #36, and #38.

## 64. `[[ignores(^A)]]` permits laundering invalidated pointers and lacks conditional container-destructor propagation

**Affected docs:**
[temporal_safety.md](../../temporal_safety.md#invalidation-rules),
[temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers),
[library_examples.md](../../library_examples.md#corebuf),
[test_cases.md](../../test_cases.md#15-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-ignores-destruction).

Three gaps break `[[ignores(^A)]]`:

1.  **Point-in-time laundering UAF:**
    [temporal_safety.md](../../temporal_safety.md#operations-on-objects-with-invalidated-pointers)
    describes `[[ignores(^A)]]` as promising not to dereference pointers
    targeting `^A`, without forbidding copying, moving, or returning them.
    Because invalidation acts at a point in time, returning an invalidated
    pointer creates a fresh valid pointer after the invalidation:

    ```carbon
    class Holder(^A of i32) {
      var p: ^A i32*;
      fn Launder(self) -> ^A i32* [[ignores(^A)]] { return self.p; }
    }

    fn LaunderUaf() {
      var b: Core.Buf(i32) = .Make();
      b.PushBack(1);
      var h: Holder(^b.Elts) = {.p = &b.Front()};
      b.PushBack(2);  // Invalidates `h`.
      var q: ^b.Elts i32* = h.Launder();  // Fresh post-invalidation pointer!
      Core.Print(*q);  // Zero-`unsafe` heap use-after-free.
    }
    ```

2.  **Unscoped parameter hazard:** `[[ignores(^A)]]` does not identify which
    parameter may be invalidated, allowing
    `fn DerefOther(ref self, other: ^A i32*) -> i32 [[ignores(^A)]] { return *other; }`
    to accept an invalidated `other`.

3.  **Missing container-destructor propagation:** `ObserverList`'s destructor
    ([test_cases.md](../../test_cases.md#15-monotonic-place-set-widening-across-dynamic-observer-unregistration-and-ignores-destruction))
    destroys `self.list: Core.Buf(^Obs Observer*)` after `^Obs` is invalidated,
    yet `Core.Buf.Destroy` (and `Core.Box`, `Core.Optional`, `Core.HeapArray`,
    `Matrix`, `RingBuffer`, `Core.Rc`, `Core.Arc`) has no conditional
    `[[ignores]]` propagation.

**What to resolve:** Scope `[[ignores]]` to specific parameters, block every
path that extracts or compares an invalidated pointer, and propagate ignored
place sets conditionally through generic container destructors.

**Possible solution(s) [Clear direction with open choices]:**

-   **Scope `[[ignores(^x, ^A)]]` and check bodies by entry invalidation:** A
    syntactic blocklist forbidding copies and returns is still bypassed by
    out-parameter moves (`out = ~self.p;`) and `poison` comparisons
    (`if (self.p == q)`). Instead, check `fn F(`...`, ref x: T,`
    ...`) [[ignores(^x, ^A)]]` by **initializing `x` (and all subobjects
    carrying `^A`) as already invalidated on `^A` at function entry**. Normal
    flow checking then rejects every read, dereference, copy, move, return,
    out-parameter store, swap, and comparison of invalidated pointers while
    permitting access to non-`^A` fields, `[[overwrites]]` reassignment, and
    nested `[[ignores]]` calls (with `^A T*`'s trivial `Core.Destroy` as the
    primitive base case). Under this model, `[[overwrites(^x, ^A)]]` is the
    exact same entry state plus a valid-on-exit obligation.
-   **Dualize destructor validity from `^Ignored` to monotonic required-valid
    `^Used` / `^TotalUsed` on `Core.DestroyPrimitive` (eliminating `P3`
    retroactive risk):** The tentative `SubobjectIgnored` intersection note in
    [core_interfaces.md](../core_interfaces.md) fails even on trivial
    `class Split(^A, ^B) { var pa: ^A i32*; var pb: ^B i32*; var n: i32; }`
    (`^A ∩ ^B ∩ ^none = ^none`), and complementing `^Ignored` against a universe
    of all external place sets forced extending `P3`'s erased external place
    sets recursively across concrete container fields. Instead, dualize to
    monotonic required-valid always-const instance-associated place sets
    mirroring `Effect` / `SubobjectEffect` / `TotalEffect`:
    -   `Core.SubobjectDestroy` synthesizes `let ^SubobjectUsed const;` as the
        **union** of field and base `TotalUsed`s (`Split(^A, ^B)` gets `^none`;
        `Mixed(^A, ^B)` with a `StrictObserverList(^B)` field automatically gets
        `^B`).
    -   `Core.DestroyPrimitive` declares `default let ^Used const = const
        ^self.any;` (protecting custom `Op` destructors such as
        `StrictObserverList` and non-trivial C++ `~C()` by default, while
        `const ^self.any` excludes `shared` constituents automatically per
        [places.md](../../places.md#erased-external-place-sets-and-xany) and
        [places.md](../../places.md#associated-place-set-constants)) and
        `final let ^TotalUsed const = ^(^Used,
        ^self.(Core.SubobjectDestroy.SubobjectUsed));`, while compiler-generated
        default `"no_op"` `impl`s, built-in `^A T*`, and `Core.TrivialDestroy`
        bind `^Used = ^none`.
    -   `Core.DynamicDestroyPrimitive` adds a virtual upper bound
        `let ^TotalUsed const;` (`Derived.TotalUsed <= Base.TotalUsed`).
    -   Generic containers propagate `^Used` alongside `Effect`: `Core.Buf(T)`
        and `Core.Optional(T)` bind
        `^self.Elts.(Core.DestroyPrimitive.TotalUsed)` /
        `^self.Elt.(Core.DestroyPrimitive.TotalUsed)`; `Core.Box(T, Dealloc)`
        pairs `^Elt.TotalUsed` with type-level `Dealloc.(BoxDeallocate.Used)`
        (`^none` on `DefaultBoxDeallocate`, `const ^A` on zero-size phantom
        `BumpArenaAllocator.Deallocator(^A)`) so
        `box(^Obs Observer*, Deallocator(^arena.Elts))` ignores `^Obs` while
        still rejecting destruction after `arena.Reset()`; and `Core.Rc(T, ^Q)`
        binds `^Q.(as T).(Core.DestroyPrimitive.TotalUsed)`.
    -   This requires **no normative change to `P3`** (at most clarifying in
        [places.md](../../places.md#erased-external-place-sets-and-xany) that
        concrete external place sets substituted into symbolic `^x.any` include
        those nested in type arguments, already needed by `GetInt`, and removing
        the broken `SubobjectIgnored` prose mention in `core_interfaces.md` and
        `decisions/erasure_and_polymorphism.md`).
-   **Open choice:** Parameter-scoped `[[ignores(^x, ^A)]]` /
    `[[overwrites(^x, ^A)]]` + monotonic `^Used` versus `Core.MaybeInvalid(T)`
    (which still needs `^Used`-style propagation for generic containers and
    complicates partial invalidation on multi-parameter types). Related to Gaps
    #17, #28, and #44.

## 71. Static factory methods lack checked constraints

**Affected docs:**
[library_examples.md](../../library_examples.md#corebox),
[library_examples.md](../../library_examples.md#coreheaparray),
[library_examples.md](../../library_examples.md#matrix).

Static factory methods in `library_examples.md` currently express type
requirements only in comments -- including `Core.Box(T, Dealloc).Make`
(`Dealloc == DefaultBoxDeallocate`) and `Core.HeapArray.Make` / `Matrix.Make`
(`T: Core.Copy`; unformed heap-array construction moved to checked free
factories `Core.MakeUnformedHeapArray` / `Core.MakeUnformedUnsafeHeapArray`).
The conditional-`self`
mechanism used on `Core.Box.Leak` cannot constrain a static factory that has no
`self` parameter to deduce and equate the class parameter from.

**What to resolve:** Give static factory constraints a checked Carbon spelling.

**Possible solution(s) [Clear direction with open choices]:**

-   Either rely on checked method-level `where` constraints on static methods (a
    general Carbon generics feature) or move constrained factories to free
    generic factory functions taking the constrained type explicitly.

## 74. Constant-condition branch pruning and unreachable-code diagnostics are unspecified

**Affected docs:**
[flow_sensitivity.md](../../flow_sensitivity.md#two-pass-checking),
[cpp_interop.md](../../cpp_interop.md#permissive-mode-and-definite-destruction),
[test_cases.md](../../test_cases.md).

Examples across
[cpp_interop.md](../../cpp_interop.md#permissive-mode-and-definite-destruction),
[test_cases.md](../../test_cases.md), and Gap #26 rely on `while (true)` or `if
(true)` pruning unreachable paths, yet
[flow_sensitivity.md](../../flow_sensitivity.md#two-pass-checking) does not
specify when the flow-check pass prunes constant branches (boolean literals,
arbitrary concrete constant `bool`s, or a dedicated unconditional loop
construct) or whether safety diagnostics still run inside statically unreachable
code (such as after `return;` or inside `if (false)`).

**What to resolve:** Specify branch pruning and dead-code safety checking in the
flow-check pass.

**Possible solution(s) [Clear direction with open choices]:**

-   Prune branches on concrete Pass-1 constant `bool`s (never symbolic generic
    booleans), keeping Pass-1 static checks running in unreachable code while
    deciding explicitly whether Pass-2 flow checks skip bottom-state unreachable
    blocks or seed them conservatively.

## 77. `extend unsafe base` declaration-only escape hole and `extend base:` qualifier checking

**Affected docs:**
[inheritance.md](../../inheritance.md#base-class-place-set-parameters),
[inheritance.md](../../inheritance.md#extend-unsafe-base).

Two open questions in [inheritance.md](../../inheritance.md) carry concrete
soundness hazards:

1.  **Declaration-only `extend unsafe base`:** Requiring `unsafe` only on
    `extend unsafe base: Cpp.Base;` lets a safe caller in another file construct
    `D(^local)`, implicitly upcast it to unparameterized `Cpp.Base`, and return
    `Core.Box(Cpp.Base)` past `local`'s scope with no auditable `unsafe` at the
    upcast site.
2.  **Override-only qualifier checking:** Checking `const`, `shared`, and
    Gap #16 `unsafe owned` compatibility only inside `override` methods misses a
    derived class holding non-`shared` `^X` (or `Core.Rc`) that extends
    `Base(shared ^W)` and is sent across threads without calling an override.

**What to resolve:** Decide where `unsafe` is required for unparameterized base
extensions and enforce qualifier compatibility directly at `extend base:`.

**Possible solution(s) [Clear direction with open choices]:**

-   Check `const`, `shared`, and Gap #16 `unsafe owned` compatibility directly
    at `extend base:`.
-   Drop the declaration-only `extend unsafe base` option; require `unsafe`
    either at derived-to-base upcasts (narrower, matching Gap #1) or at
    construction of `D`. Related to Gaps #1 and #16.

## 79. `Core.Destroy` local-temporary suppression allows zero-`unsafe` UAF by way of `Core.Rc` and `Core.Arc` `unsafe owned` `abstract ^Q`

**Affected docs and decisions:**
[core_interfaces.md](../core_interfaces.md#coredestroyprimitive-coredestroy-coresubobjectdestroy-corestaticdestroy-coretrivialdestroy-and-coredynamicdestroyprimitive),
[multiple_ownership.md](../../multiple_ownership.md#corerc),
[places.md](../../places.md#erased-external-place-sets-and-xany),
[decisions/erasure_and_polymorphism.md](../../decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints).

Checked generics such as
`fn SumThree[T: Core.Add & Core.Destroy](a: T, b: T, c: T) -> T` declare zero
safety effects under the assumption that destroying a local temporary `tmp: T`
bounded by `TotalEffect(^tmp) <= invalidate(^tmp.owned.any)` cannot invalidate
caller-visible places. Because `Core.Rc` and `Core.Arc` declare
`abstract unsafe disjoint owned ^Q` (`^Q <= ^self.owned`), their destructor
effect `invalidate(^Q.any)` satisfies `<= invalidate(^self.owned.any)` --
meaning `Core.Rc` and `Core.Arc` satisfy `Core.Destroy` even though `^Q` is
shared with callers and untyped `^Q.any` absorbs erased external place sets.
This enables two zero-`unsafe` heap use-after-frees:

1.  **External-owner laundering by way of `Core.Rc(ClearOnDrop(^items))`:**
    Because untyped `^Q.any` includes `ClearOnDrop`'s erased external place sets
    (`^items.Elts.any`), `Core.Rc(ClearOnDrop(^items))` satisfies
    `Core.Destroy`. An effect-free `Core.Add` on a wrapper holding
    `Core.Rc(ClearOnDrop(^A))` can read `self.rc->target` (mutable by way of
    `Core.Rc`'s shallow copy-depth borrow) and return a fresh `refs == 1`
    `Core.Rc(ClearOnDrop(^A))`; destroying local temporary `(a + b)` inside
    `SumThree` runs `ClearOnDrop(^items).Op()` and calls `items.Clear()`,
    freeing a live caller pointer `p: ^items.Elts i32*`:

    ```carbon
    class AddableGuard(^A mutable of Core.Buf(i32)) {
      var rc: Core.Rc(ClearOnDrop(^A));
      impl as Core.Add {
        fn Op(self, other: Self) -> Self {
          return {.rc = Core.Rc(ClearOnDrop(^A)).Make(
              {.target = self.rc->target})};
        }
      }
    }

    fn UafViaRcClearOnDrop() {
      var items: Core.Buf(i32) = (1, 2, 3);
      var p: ^items.Elts i32* = &items.Ref(0);
      var g: AddableGuard(^items) = {
        .rc = Core.Rc(ClearOnDrop(^items)).Make({.target = &items})
      };
      let res: AddableGuard(^items) = SumThree(g, g, g);  // Zero effects; `(a + b)` clears `items`.
      Core.Print(*p);  // Zero-`unsafe` heap use-after-free.
    }
    ```

2.  **Zero-`ClearOnDrop` pointer-slot leak by way of plain
    `Core.Rc(Core.Buf(i32), abstract ^MyQ)`:** Even when `Core.Rc`'s payload is
    a plain `Core.Destroy` type, an effect-free `Core.Add` on a wrapper holding
    `buf_rc: Core.Rc(Core.Buf(i32), abstract ^MyQ)` and
    `slot: Core.Rc(^MyQ.any i32*, abstract ^SlotQ)` (with a `bool` flag so only
    the first `+` writes the slot, or called from a generic helper that discards
    `a + b`) can allocate a fresh `refs == 1`
    `Core.Rc(Core.Buf(i32), abstract ^MyQ)` and assign
    `*self.slot = &fresh->Ref(0);` (zero-effect static pointer assignment,
    because `^MyQ.Elts <= ^MyQ.any`). Destroying local temporary `(a + b)`
    inside `SumThree` frees `fresh`'s buffer without emitting
    `invalidate(^MyQ.any)` to the caller, leaving a dangling pointer in `*slot`.

**What to resolve:** Prevent checked-generic local-temporary destruction under
`Core.Destroy` from silently suppressing `invalidate(^Q.any)` on `unsafe owned`
`abstract ^Q` (and prevent `Core.Rc`/`Core.Arc` from laundering external-owner
destructors under `Core.Destroy`).

**Possible solution(s) [Clear direction with open choices]:**

-   **Exclude `unsafe owned` from `Core.Destroy`'s bound (single-owned-only
    `Core.Destroy`):** Bound `Core.Destroy` to single-owned places only (for
    example, `.TotalEffect(^self) <= invalidate(^self.single_owned.any)` or a
    `Core.LocalDestroy` / `Core.Destroy` split excluding `unsafe owned`
    `abstract ^Q`), so `Core.Rc` and `Core.Arc` stay on `Core.DestroyPrimitive`
    (still accepted by generic containers `Core.Box`, `Core.Buf`,
    `Core.Optional`, `Core.HeapArray`, and `Core.DefaultOrUnformed`, while
    effect-free checked generics creating/destroying local temporaries reject
    `Core.Rc`/`Core.Arc` unless they constrain `Core.DestroyPrimitive` and
    propagate `T.TotalEffect(^none)`). Note tradeoff: `Core.Iterate` would need
    `ElementType: Core.Copy & Core.DestroyPrimitive` (propagating
    `ElementType.TotalEffect`) or a separate bound to iterate over
    `Core.Buf(Core.Rc(i32))`.
-   **Keep `Core.Rc(T)` on `Core.Destroy` only when `T: Core.Destroy`, and do
    not suppress `invalidate(^tmp.owned.any)` unless `T` has no
    `unsafe owned`:** Have `Core.Rc`/`Core.Arc` propagate `T.TotalEffect`
    separately from `^Q` (so `Core.Rc(ClearOnDrop(^items))` stays on
    `Core.DestroyPrimitive`), and in checked generics disallow suppressing
    `invalidate(^tmp.owned.any)` on local `tmp: T` unless `T` satisfies a
    single-owned marker constraint (or emit `invalidate(^any)` / propagate
    `T.TotalEffect(^none)`).
-   **Open choices:** Whether `Core.Destroy` itself excludes `unsafe owned`
    (keeping `[T: Core.Add & Core.Destroy]` boilerplate-free at the cost of
    requiring `Core.DestroyPrimitive` for `Core.Rc`/`Core.Arc` in generic
    algorithms) versus separating `Core.Destroy` from a single-owned constraint,
    and how this coordinates with Gaps #16, #17, and #65. Related to Gaps #16,
    #17, #20, #40, and #65.
