# Erasure and polymorphism decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Tracking captures across type erasure (`BaseTask(^A)` versus `.derived` effects)

-   **Status:** proposed (#8118)
-   **Units:** [safety_11](../units/safety_11_type_erasure.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

When a derived class containing a non-owning pointer (such as `BadTask`
holding `count_ptr: const i32*`) is cast to an abstract base class (`BaseTask`)
or `dyn Task`, the place set of the captured pointer is erased, risking
use-after-free when the task outlives the pointed-to object.

### Options considered

1.  **Place-set parameter / "phantom data" on the base class (`BaseTask(^A)`)**
    (`safety_11`, "Option: phantom data")
    -   **Pluses:** Delegates which referenced data is permitted to a parameter
        that the consumer of the type can set.
    -   **Minuses:** Not separately enumerated in `safety_11`.
2.  **Flow-sensitive effect tracking by way of `.(as BadTask).count_ptr` or
    `.derived`** (`safety_11`, "Observation & conclusion")
    -   **Pluses:** Preserves full-fidelity alias tracking across
        derived-to-base followed by base-to-derived conversions (such as
        virtual calls); `.derived` avoids naming a specific derived field when
        less precision is wanted (and would be included in `^`...`any`).
    -   **Minuses:** `safety_11` noted `.(as BadTask).count_ptr` might be too
        specific or verbose for developers. Proposal #8118 noted that under
        Model 2, precision degraded sharply across type erasure because effects
        of operations on generic/erased types were not tightly bounded.

### Decision and rationale

Model 2's effect-based `.derived` capture tracking was rejected with Model 2 in
proposal #8118. (The `^A.(as T)` subset notation for dynamic casts carried
forward into [safety_40](../units/safety_40_catalog.md).)

Note also `safety_11`'s compile-time generic-erasure goal: non-generic
developers using
types like `Core.Box` and `Core.Buf` should act the same as if the generic code
were monomorphized with the specific argument type, preserving which specific
pointers in the contained type can reference which places.

## `template` effects for generic interfaces

-   **Status:** proposed (#8118)
-   **Units:** [safety_14](../units/safety_14_interface_effects.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

In Model 2, specifying effects on interfaces failed for five recorded reasons
(`safety_14`, "Example"): interfaces cannot reference concrete fields of
`Self`, implementation effects vary widely, blanket `impl`s introduce effects
from other interfaces, specialization adds further uncertainty, and operations
like `Swap` affect individual place sets without affecting their union.

### Options considered

1.  **`template` effects** -- delay checking of effects until after generic
    instantiation/monomorphization (optionally contained from being viral by
    asserting effects are bounded by an explicit effects expression;
    `safety_14`, "Option: `template` effects").
    -   **Pluses:**
        -   Easier onramp to memory safety by avoiding writing long and tricky
            function contracts.
        -   Precise effects based on the `impl`s used for concrete types.
    -   **Minuses:**
        -   Can fail based on new uses.
        -   Poor compile-failure diagnostics: can only say what happened, not
            what contract was violated or whether the bug is in caller or
            callee.
        -   Exposes the implementation as part of the function's contract,
            making evolution difficult.

### Decision and rationale

Rejected as part of Model 2 in proposal #8118, which replaced pure effects with
the hybrid model (type capabilities + `const` + ownership).

## `call` effects and effect-restriction hierarchy

-   **Status:** proposed (#8118)
-   **Units:** [safety_21](../units/safety_21_call_effect.md)
-   **Related:**
    [2025-11-05 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.ejnd4lzi66fn),
    [2025-11-13 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#bookmark=id.uqtvftutheaq),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

In Model 2, checking a generic or higher-order function that invokes parameters
or interface methods with `unknown` effects left almost nothing safely
allowed after the call (for example, calling two function arguments in
`ReturnFirst`, or reading a pointer from `x.GetPtr()` after `x.Reset()`).

### Options considered

1.  **`call` effects (`call(^f1()) call(^f2())`) with optional restriction
    arguments** (`default` / no-restriction, `no-free`, `no-move_from`,
    `no-write`; reads unrestricted because not explicitly marked), checked at
    the caller under the assumption that calls occur zero or more times in any
    order (`safety_21`).
    -   **Pluses:** Allows definition-checking generic functions like
        `ReturnFirst` and rejecting unsafe calls like `Outer()` calling `G`
        when `Reset` frees `^self.Some.Elt`.
    -   **Minuses:**
        -   Requires `call` effects to carry enough information for the caller
            to determine the specific `impl` selected.
        -   Rejects calls that would be safe in a specific call order if
            inlined (such as write-before-free in `ReturnFirst`).
        -   Per proposal #8118, ended up reproducing much of a function's body
            in its signature, exposed implementation details like call
            ordering, or weakened definition checking and diagnostics.
2.  **Unparameterized associated `Core.Effect` on interfaces** (`2025-11-05`,
    `josh11b`, `zygoloid`; `2025-11-13`, `chandlerc`, `burakemir`)
    -   Motivated on `2025-11-05` by a `"defer"` class invoking an arbitrary
        closure on destruction (`interface Destroy { let E: Core.Effect; fn
        Op(ref self) [[with(E)]]; }`). On `2025-11-13`, `chandlerc`
        favored modeling requirements as constrained associated effects on the
        interface, and `burakemir` sketched expressing constraints on effects by
        way of subtyping (`effect E with E(x, y, z) <= [[revoke(x)]]`).
    -   **Pluses:** Expresses interface-method effects in the generic system
        rather than copying call structure into `call` effects (`2025-11-05`,
        `2025-11-13`).
    -   **Minuses:** Because effects reference parameters, an unparameterized
        `T.E` had no way to bind to a specific parameter (for example, in
        `fn F2[T: Destroy](ref a: T, ref b: T)`, whether `T.E` refers to `a`,
        `b`, or both), prompting the `2025-11-05` pivot to
        `calls(a.(Destroy.op)())`. (Later addressed in Model 3 by
        place-parameterized associated effects; see
        [#associated-effects-on-interfaces-and-generic-move-invalidation](#associated-effects-on-interfaces-and-generic-move-invalidation).)

### Decision and rationale

Rejected as part of Model 2 in proposal #8118.

**Model-independent caveat in `safety_21` ("Other questions & concerns"):** A
consuming `var self` parameter on an interface method does not guarantee the
method can be called at most once, because a type can implement another copying
interface (`SecretCopy`) allowing a generic function to copy `i` and call
`Method` more than once.

## Erasing place-set parameters before lowering versus `checked-generic` specialization

-   **Status:** proposed (#8118) _(erasure decided; `const` specialization
    remains open)_
-   **Units:** [safety_47](../units/safety_47_separate_compilation.md),
    [safety_44](../units/safety_44_calling_cpp.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [README: Compile-time enforcement](../README.md#compile-time-enforcement),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md),
    [leads issue #6932](https://github.com/carbon-language/carbon-lang/issues/6932),
    [leads issue #6068](https://github.com/carbon-language/carbon-lang/issues/6068),
    [2026-01-12 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq),
    [2026-02-05 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.y2sjogske4tx),
    [2026-04-01 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.xibahqq1ut3),
    [`#safety` on 2026-04-03](https://discord.com/channels/655572317891461132/708431848715452476/1489655171066888284),
    [2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u)

### Problem

Whether place-set (`^A`) parameters -- especially explicit `[]` deduced function
parameters and parameters to types -- should be erased before lowering
(`runtime`) or default to `checked-generic` (included in specifics and
specialization, such as `disjoint` versus `may_overlap` and `const`).

### Options considered

1.  **Erase place-set parameters before lowering (`runtime`)** (`safety_47`,
    `README.md`, `p008118`)
    -   **Pluses:**
        -   Preserves separate compilation and ABI compatibility (`safety_47`,
            `README.md`, `p008118`).
        -   Supports reverse C++ interop, where C++ has no concrete place-set
            arguments to supply (`safety_44`, `safety_47`; see
            [safety unit 44: calling C++](https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0#heading=h.lczzvgaxqsn8)).
        -   Reduces proliferation of specifics, lowering compile overhead
            (`safety_47`).
        -   Matches Rust, which always erases lifetime parameters
            (`safety_47`).
        -   Avoids code generation assuming non-local aliasing or exclusivity
            invariants that unsafe or unannotated C++ code could violate
            (`p008118`).
        -   On `2026-01-12`, `zygoloid` noted modeling erased parameters as a
            conversion (`^B -> ^A`) or marking parameters erased in lowering
            with deduplication of interchangeable specifics, and `chandlerc`
            noted that compile-time-only policy parameters (such as taint
            tracking) would benefit from similar ergonomics; `2026-02-05`
            similarly noted `impl` lookup can ignore place sets and validate
            place-set arguments afterward based on variance.
    -   **Minuses:**
        -   Only static type information is available for `impl` selection:
            cannot select a `disjoint` specialization over `may_overlap` when
            arguments are in fact disjoint (so another call uses the
            specialization). Not fully coherent if mixed with non-erased
            parameters, and a potential loss of optimization, though the
            `may_overlap` path remains valid even when an alternative exists
            because `may_overlap` means "maybe overlapping, maybe not" and is
            used in cases that dynamically do not overlap but were not proven
            statically by the type system (`safety_47`, 2026-04-02 update).
2.  **Default explicit `[]` and type place-set parameters to `checked-generic`**
    (`safety_47`, following
    [leads issue #6932](https://github.com/carbon-language/carbon-lang/issues/6932)
    and proposal #7254; 2026-04-02 update; earlier `safety_33` explicit `()`
    `generic` place-set parameters and `safety_30` place-set `impl`
    specializations; not chosen)
    -   Earlier `safety_33` placed the `generic` keyword on explicit `()`
        function place-set parameters, and `safety_30` explored specializing
        `impl`s on matching place sets (for example,
        `impl forall [^X] ^X i32* as I(^X i32*)` and `Pair(^X, ^X) as I`,
        relying on optimistic specialization and pass-2 widening casts; see
        [alias_tracking.md#preferring-specialized-impl-by-way-of-widening-versus-blanket-impl](alias_tracking.md#preferring-specialized-impl-by-way-of-widening-versus-blanket-impl)).
    -   Proposal #7254 resolved generic-versus-runtime syntax using contextual
        defaults: `checked-generic` for compile-time entities (such as
        parameterized types) and deduced `[]` function parameters, and
        `runtime` for explicit `()` function parameters, with redundant
        keywords disallowed. Thus explicit `[]` deduced place-set parameters
        defaulted to `checked-generic` (requiring an explicit `runtime`
        modifier if erased), whereas the
        [2026-04-01 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.xibahqq1ut3)
        liked having
        [implicitly introduced place sets](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.u2oc7yjsqyij)
        in a function signature default to `runtime`.
    -   Under proposal #7254 (2026-04-02 update), parameters to types defaulted
        to `checked-generic`, so they would be included in the specific and
        their argument value would be an input into specialization.
    -   For the `forall`-in-`impl` question from
        [safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0),
        introducing place parameters (like `^A`) in `forall` would correspond
        to the `checked-generic` case, while developers would be encouraged to
        use implicit introduction to make them `runtime` (`safety_47`,
        2026-04-02 update).
    -   **Pluses:**
        -   Reduced separate-compilation concerns for types, since type
            definitions are typically in the same file as declarations (though
            `.api` forward declarations with `.impl` definitions are allowed;
            `safety_47`).
        -   Expected harder transition from `runtime` to `generic` than from
            `generic` to `runtime`, so trying `generic` first and changing if
            it lacked value or added too much overhead seemed sensible
            (`safety_47`).
        -   Allows specialization on `disjoint` versus `may_overlap` (and
            `const`), with a possible lint suggesting making a parameter
            generic when an erased `runtime` parameter misses a `disjoint` or
            `const` specialization (`safety_47`, 2026-04-02 update). Similarly,
            `2026-01-12` (`zygoloid`, `chandlerc`) noted a substitution model
            would allow templates to test place-set subset or overlap
            relationships (for example, picking a slower overlap-safe algorithm
            inside a template called from checked-generic code).
    -   **Minuses:**
        -   Concern linked in `#safety` on 2026-04-03 (details not copied into
            `safety_47`).
        -   Reverse C++ interop lacks place-set arguments for instantiation
            (`safety_44`; `2026-04-01` considered supplying a sentinel value
            such as `^unknown`, `^unsafe`, or `^Cpp` for C++ calls, but still
            favored erasure for separate compilation and to avoid proliferating
            specifics); increases specifics (`safety_47`).

### Decision and rationale

Proposal #8118 adopted erasure of compile-time safety annotations before
lowering (`README.md`, `p008118`).

In addition, the
[2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u)
(`josh11b`, `danakj`, `chandlerc`, answering a question from the NDC talk about
overloading on `shared`) recorded that Carbon will **initially not support
overloading on place-set properties**, citing concerns about lacking that
information due to flow sensitivity or when called from C++ (contrast
`safety_29`'s earlier allowance of static-type overloading with explicit casts;
see related open
[leads issue #6068](https://github.com/carbon-language/carbon-lang/issues/6068)).

**Open sub-question:** Whether to support specializing a function solely on
whether a particular place set is `const` (`safety_47`; note `safety_44`
records that `const` is the only place-set information present when C++ calls
Carbon, and `2026-04-01` noted combinatorics are more contained for `const`
versus non-`const` than for `disjoint` versus `may_overlap`, possibly allowing
an enumerable list of specializations).

## Effect propagation for higher-order functions (effect parameters versus `apply_effect`)

-   **Status:** decided _(mechanism proposed in `safety_53`; concrete syntax,
    ambiguous deduction, and lambda effect inference remain open)_
-   **Units:** [safety_53](../units/safety_53_higher-order_functions.md)
-   **Related:**
    [#call-effects-and-effect-restriction-hierarchy](#call-effects-and-effect-restriction-hierarchy),
    [decisions/safety_effects.md](safety_effects.md)

### Problem

How a higher-order function (such as `buf.Map` or `buf.Transform`) should allow
callbacks with varying safety effects, propagate those effects to callers, and
restrict them so the higher-order function's body checks (for example, repeated
calls in a loop not invalidating `f` by way of `^f.any` or invalidating a
`RefSpan` over `^self.Elts`).

### Options considered

1.  **No effects on callback (`call(x: T)` / `call(ref x: T)`)** (`safety_53`,
    "Map" and "Transform")
    -   **Pluses:** Safe; avoids unnecessary effects on the higher-order
        function.
    -   **Minuses:** Overly restrictive; rejects any callback that has effects
        (such as calling `Clear()` or `PushBack()`).

2.  **Fixed broad effect on callback (`invalidate(^any)`)** (`safety_53`,
    "Effect propagation with effect parameters" and "Transform effect
    propagation")
    -   For example, `MapWithBroadEffect` takes
        `FT: call(x: T) invalidate(^any)`, which expands to
        `invalidate(^(f, self.Elts).any)` when invoking `f(y)` on elements `y`
        of `^self.Elts` (allowing `BroadEffects`'s `invalidate(^a.Elts)` within
        `invalidate(^b.Elts.any)`).
    -   **Pluses:** Allows callers whose callback has a subset of the declared
        effects.
    -   **Minuses:** Overly broad invalidation in callers even when the
        callback has no effects (for example, `TooBroad` still invalidates `p`
        when the callback only calls `Core.Print($0)`).

3.  **`apply_effect(f(^self.Elts))`** (`safety_53`, "Alternative considered:
    Apply effect")

    ```carbon
    class buf(T: ...) {
      fn Transform[FT: call(ref x: T)]
                  (ref self, f: FT)
                  apply_effect(f(^self.Elts));
    }
    ```

    -   **Pluses:** Not separately enumerated beyond propagating effects
        matching calling `FT` with an object in `^self.Elts`.
    -   **Minuses:**
        -   Provides no way to add constraints on the effects to support body
            checking (such as `Transform`).
        -   Mixes types with values of those types, and places with objects in
            those places; would require manufacturing notional values (like
            C++'s `std::declval<FT>()`, for example, when only `FT` and not `f`
            is available) and similarly for places.
        -   Fails when the places referred to are local variables unnamable in
            the function signature (the problem addressed by generic effect
            parameters).

4.  **Effect parameters deduced from `Core.Call`'s extended return type**
    (`safety_53`, "Effect propagation with effect parameters" and "Body
    checking when callbacks have effects")
    -   **Pluses:**
        -   Effects of the higher-order function scale with the callback's
            effects, giving both expressivity (allowing a range of callback
            effects) and precision (no unnecessary additional effects when the
            callback has empty or narrower effects).
        -   Effects are part of the extended return type (an associated
            constant of `Core.Call`), so they are an output that can be
            captured by deduction into `E`.
        -   Restricting `E` by way of its type allows excluding effects that
            conflict with body checking (such as invalidating `^f.any` across
            loop iterations or `^self.Elts` during `Transform`).
    -   **Minuses:**
        -   Adds signature verbosity/ceremony (`safety_53`, "Extension:
            Associated effects" and "Alternative: typed place parameters on
            effects").
        -   Multiple uses of `E` with overlapping prefixes can yield zero, one,
            or multiple consistent deductions (`safety_53`, "Effect
            deduction").

### Decision and rationale

`safety_53` adopts option 4 (effect parameters deduced from `Core.Call`) and
rejects `apply_effect` (option 3) for the three reasons recorded above. (Note:
when the higher-order function itself has invalidation effects, as in
`Deduplicate`, the callback's reachable places `^COMPARE.any` must also be
required disjoint from the invalidated place set.) On `2026-12-19`, `josh11b`
refined how option 4 builds on pending
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389): rather
than placing `Core.Effect` inside `Core.ExtType` (or modifying `#5389`),
follow-on safety proposals introduce a separate `Core.ExtReturn` call-outcome
layer (embedding `Core.ExtType` as a single-branch, effect-free return and
supporting future sums of `(ExtType_i, Effect_i)` alternatives) and generalize
`Core.CallPrimitive`'s associated return output to `Core.ExtReturn`, while
keeping `()`-returning interfaces (`Core.AssignWith`, `Core.Destroy`,
`Core.Move`) on fixed effects or plain associated `Core.Effect` constants (see
[decisions/safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects](safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects)).
On `2026-12-24`, `josh11b` extended `ResultExtReturn: Core.ExtReturn` to all
single-method value- and reference-returning `*Primitive` operator, conversion,
indexing, and dereferencing interfaces (while keeping `()`-returning and
multi-method `*Primitive` interfaces on plain associated `Core.Effect`; see
[#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints](#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)).

**Open sub-questions in `safety_53`:**

-   **Lambda effect inference** ("Effect propagation with effect parameters",
    explicitly out of scope for `safety_53`): whether lambdas deduce their
    effects automatically from their bodies instead of declaring them
    explicitly.
-   **Ambiguous multi-use effect deduction** ("Effect deduction"): whether the
    compiler should solve across multiple uses of `E` with tie-breakers (prefer
    not using `^any`, prefer a more specific parameter, ideally yielding the
    most-specific effect on the higher-order function though choices might not
    be ordered), or use a simpler algorithm and let the developer supply `E`
    explicitly (noting automatic deduction is much friendlier to the developer,
    and
    syntax for explicit `E` is unspecified).

## Generic (place-parameterized) effect parameters versus concrete-place `call` constraints

-   **Status:** decided _(stated as "likely need" in `safety_53`; optional
    typed place parameters remain open)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_53](../units/safety_53_higher-order_functions.md)
-   **Related:**
    [#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)

### Problem

Carbon disallows `forall` in general parameter and facet types because of
specialization (`safety_30`, "Function types"; `safety_53`, "Generic effect
parameters"). How should `call` constraints and effect parameters handle
callbacks with `ref` parameters, whose place parameters are free to vary?

### Options considered

1.  **Require specific (possibly symbolic) places in every `call` constraint
    (`call(^S.Elts ref x: T)`) with non-generic effect parameters**
    (`safety_30`, "Function types" -- "Simple, but maybe too limited";
    `safety_53`, "Generic effect parameters", noting `BigEffects` did not need
    effect parameterization and arguing that disallowing `forall` in facet types
    would already fix places in every `call` constraint)

    ```carbon
    class buf(T: ...) {
      fn Transform[^S of buf(T), E: ?EFFECT_DECL?,
                   FT: call(^S.Elts ref x: T) ?WITH_EFFECT?(E)]
                  (^S ref self, f: FT)
                  ?APPLY_EFFECT?(E);
    }
    ```

    -   **Pluses:** Simple (`safety_30`); makes effect values simpler
        (`safety_53`).

    -   **Minuses:** May be too limited (`safety_30`); cannot invoke the
        callback on a place that cannot be named in the function signature,
        such as a local variable (`CallsTransformOnALocal`, `safety_53`):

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

2.  **Free place parameters on `call` constraints with generic
    (place-parameterized) effect parameters (`E(^x)`, applied to `^none` for
    locals)** (`safety_30`, "Function types" -- "Complex, but expressive",
    describing semantic and syntactic support for types with free place-set
    parameters and place-set-parameterized witnesses; `safety_53`, "Generic
    effect parameters")
    -   **Pluses:** Expressive (`safety_30`); preserves the natural free (often
        implicit) place parameters of `ref` parameters (such as `ClearBuf`);
        handles unnamable locals by way of `E(^none)` while retaining effects on
        places captured by `f` and external references in the local's type
        (`safety_53`). If ownership was transferred into the local from
        something reachable by the caller, the compiler can treat that transfer
        as an invalidation when `^none` is too narrow to prove treating it as a
        move is safe (`safety_53`).
    -   **Minuses:** More complex effect values (`safety_30`; `safety_53` by
        contrast with option 1); requires syntax and deduction rules for
        parameterized effects (`safety_53`).

### Decision and rationale

`safety_53` favors option 2 ("we likely need the effect parameter `E` to be
_generic_") for two recorded reasons:

-   The concern with `forall` in constraints is not being able to enforce
    `where` requirements on associated constants that could change with a
    specialization not visible at the call site, which does not apply to place
    parameters because place parameters are planned to be erased (`safety_53`;
    `safety_30` had earlier suggested preventing place-set parameters from
    being used as the anchor for the orphan rule, "so all specializations will
    be visible at the point of use", and asked "What does Rust do for this?").
-   Requiring concrete places in `call` constraints fails for unnamable local
    variables (`CallsTransformOnALocal`).

**Open sub-question -- typed versus untyped place parameters on effects**
(`safety_53`, "Alternative: typed place parameters on effects"): Untyped place
parameters in effect types gain types by way of effect deduction (similar to
untyped positional lambda parameters), avoiding extra ceremony in the normal
case where context is local to one function declaration. `safety_53` states
explicit place types should not be required on effect types, though optional
types might make sense for associated effects used with multiple function
members, and writing types on place parameters in _literal_ effect values is
likely important (for example, to access members of those places).

## Syntax for generic and restricted effect parameters

-   **Status:** decided _(`E(^y)` before `:` for parameter placement; exact
    effect type spelling, application keyword, and exclusion syntax remain
    open)_
-   **Units:** [safety_53](../units/safety_53_higher-order_functions.md),
    [safety_41](../units/safety_41_effect_syntax.md)
-   **Related:**
    [2026-11-19 generic effect syntax](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk),
    [2026-11-24 generic effect syntax continued](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.cackn5dja60k)

### Problem

How to spell effect parameter declarations (including place-parameterized
mappings and excluded effects such as not invalidating `^f.any` or
`^self.Elts`) and effect applications on `call` constraints and function
signatures (`?EFFECT_DECL_`...`_RESTRICTED?`, `?WITH_EFFECT?`, and
`?APPLY_EFFECT?` in `safety_53`, "Syntax proposals"). The
[2026-11-19 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk)
evaluated the syntax for both generic associated effects on interfaces (such as
`interface I { let E(^s):` ...`; fn Op(ref self) -> Self with_effect(E(^self))
}`) and higher-order functions (`buf(T).Transform`).

Starting points noted in `safety_53`: introduce an effect value type such as
`Core.Effect`; use the same keyword-introduced syntax for `?WITH_EFFECT?` and
`?APPLY_EFFECT?` (since `call` constraints aim to mirror function declarations
as closely as practical); and use subtraction (or another operator such as `/`)
from `Core.Effect` to specify _excluded_ effects rather than included effects.
The `2026-11-19` discussion also sketched `no invalidate(`...`)` for exclusions.

### Options considered

1.  **Parameters in the name declaration (`E(^y):` ...)** (`safety_53`, "Option:
    parameters in the name declaration"; `2026-11-19` option 1:
    `let E(^s): effect no invalidate(^s);` and `E(^y): effect no` ...`^y`...;
    `2026-11-24`)
    -   **Pluses:** Declares `E` as a generic with named inputs to the mapping
        (`safety_53`). Generalizes to generic associated types (and constants)
        and parameterized `alias` declarations, and matches the "name path"
        approach to `let`/`var` when redeclaring an entity (including a constant
        or variable) from another scope (`2026-11-24`).
    -   **Minuses:** `safety_53` initially worried it would be disruptive and
        inconsistent to support writing expressions like `E(^y)` before `:` in
        the name part of a pattern declaration; that concern was overturned on
        `2026-11-24`.
2.  **Positional parameters in the type (`Core.Effect(1)` / `effect(1)`)**
    (`safety_53`, "Option: positional parameters to effects"; `2026-11-19`
    option 2: `let E: effect(1) no invalidate(^$0);` and
    `E: effect(1) no` ... `^g0`...)
    -   **Pluses:** Avoids writing expressions like `E(^y)` before `:` in a
        pattern declaration; declares only the arity of the effect.
    -   **Minuses:** Parameters are unnamed, so any exclusions on that effect
        must reference them by number (`^$0`, or `^g0` in the `2026-11-19`
        `Transform` sketch).
3.  **Dedicated keyword effect type with parameter list (`E: effect(^y)` ...)**
    (`safety_53`, "Option: dedicated effect type starts with keyword and
    includes parameter list"; `2026-11-19` option 3:
    `let E: effect(^s) no invalidate(^s);`)
    -   **Pluses:** Places parameter names on the right side of `:` (avoiding
        parsing a parameterized construct on the left of `:`) and keeps them in
        scope for the rest of the subexpression for describing exclusions.
        Motivated by `josh11b` as introducing a name (like a lambda) to refer to
        the hole in the type (`2026-11-19`).
    -   **Minuses:** Uses the `effect` keyword for the type of an effect value
        instead of marking effect use on functions (which would need another
        keyword such as `with_effect`; note `safety_41` also lists `effect`
        among candidate footer keywords for effect lists).
4.  **Parameterized `Core.Effect(^s)` type (`let E: Core.Effect(^s) no
    invalidate(^s);`)** (`2026-11-19` option 4)
    -   **Pluses:** Raised by `chandlerc` to ask whether `effect` could simply
        rewrite to a parameterized class in `Core`.
    -   **Minuses:** Rejected because it does not introduce `^s` or `^y` into
        the scope of the declaration, only into the scope of the binding;
        `buf(T).Transform` passes two different arguments (`^x` and
        `^self.Elts`) to the `^y` parameter (`josh11b`). Also looks too similar
        to constructs like `buf(T)`, which rewrite to parameterized classes in
        `Core` (`chandlerc`).
5.  **`musteval call` lambda signature (`let E: musteval call(J: Core.PlaceSet)
    -> Core.Effect where` ...`;`)** (`2026-11-19` option 5)
    -   **Pluses:** Raised by `chandlerc` to test whether `call` syntax (with
        later sugar) fits if `E` is semantically a lambda.
    -   **Minuses:** Rejected because `E` is a generic, not a lambda: the
        compiler deduces through it (like `class buf(T:` ...`)`, where `T` is
        deducible).
6.  **Nested name scope in types for `^s` / `^y`** (`2026-11-19` option 6)
    -   **Pluses:** Avoids matching up two place parameters with the same name
        when they are mentioned only within two different parameter types, which
        `2026-11-19` noted might be too magical in general. (Resolved in favor
        of whole-signature scoping for implicit introduction on `2026-12-24`;
        see
        [places_and_place_sets.md](places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand).)
    -   **Minuses:** Requires an explicit introduction of a place parameter when
        it is used multiple times inside type expressions (reusing the same name
        in different type expressions would be an error unless it also appears
        outside a type expression, such as on a `ref` parameter or in an
        explicit `[^A]` introduction).

### Decision and rationale

**Decided:** Place parameters on a generic effect go in the name declaration
before `:` (option 1, `E(^y)`), following the
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk)
and
[2026-11-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.cackn5dja60k)
discussions. The deciding factor is that this approach generalizes to generic
associated types (and constants) and parameterized `alias` declarations; it also
aligns with the "name path" approach to `let`/`var` when redeclaring entities
from another scope (`2026-11-24`). Options 4 and 5 were rejected during the
`2026-11-19` discussion (`chandlerc`, `josh11b`).

Other aspects of the syntax -- such as deduced or captured parameters in `[`...`]`
on `let`/`var` statements (discussed on `2026-11-24`) -- are out of scope of
this decision, as are broader declaration forms sketched on `2026-11-19` (`let
effect E(^s): Core.Effect;` and `let class C(T: type);`).

Remaining open sub-questions:

-   Exact effect type spelling (`Core.Effect` versus `effect`).
-   Exact effect-application keyword (`effect(E)` versus `with_effect(E)`).
-   Exact exclusion syntax (`- invalidate(`...`)` versus `/` versus
    `no invalidate(`...`)`).

## Associated effects on interfaces and generic move invalidation

-   **Status:** decided _(2026-12-24, `josh11b`: destructive `Core.Move` uses
    fixed `move_from(^self) move(^self, ^return)`, and `()`-returning /
    multi-method standard `Core` `*Primitive` interfaces use defaulted
    associated `Core.Effect` constants; non-destructive C++ `T&&` / custom moves
    remain open)_
-   **Units:** [safety_53](../units/safety_53_higher-order_functions.md),
    [safety_14](../units/safety_14_interface_effects.md)
-   **Related:**
    [2025-11-05 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.ejnd4lzi66fn),
    [2025-11-13 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#bookmark=id.uqtvftutheaq),
    [2026-10-22 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
    [2026-11-05 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?pli=1&tab=t.uvyw2c4zrz9e#heading=h.blybmhq0k9uu),
    [#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints](#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)

### Problem

How to obtain greater precision than `unknown` or `invalidate(^any)` when the
effects of an interface method vary by implementation -- illustrated in
`safety_53` ("Extension: Associated effects") by moving a generic `U: Core.Move
& I`, where `buf(i32)` returns a pointer into `disjoint owned` `^Self.Elts`
(need not be invalidated by moving `u`) while `Core.Optional(i32)` returns a
pointer into `may_overlap owned` `^Self.Elt` (is invalidated by moving `u`).

### Options considered

For interfaces generally:

1.  **Broad `unknown` or `invalidate(^any)` effect** (`safety_53`)
    -   **Pluses:** Avoids additional signature complexity.
    -   **Minuses:** Less precise / conservative invalidation.
2.  **Associated `Core.Effect` constants on interfaces** (`safety_53`)
    -   **Pluses:** Increased precision when an interface method's effects are
        unknown.
    -   **Minuses:** More verbose tracking of effects in signatures; makes
        supporting effect literals important to specify associated effect
        values in `impl`s.

For generic `Core.Move` invalidation specifically (`safety_53`):

1.  **Conservative invalidation without a constraint**
    -   Move in a generic context invalidates `p`; `safety_53` notes it would
        be desirable to allow a constraint for cases where `p` remains valid.
2.  **Limit `Core.Move`'s effect to `^self` plus a disjoint constraint**
    -   Constrain the generic function so `^u.(I.F)()` is disjoint from `^u`
        (satisfied for `buf(i32)` by way of `disjoint`, rejected for
        `Core.Optional(i32)` by way of `may_overlap`).
    -   **Pluses / Minuses:** Simpler than option 3 by contrast; not further
        enumerated in `safety_53`.
3.  **Associated effect on `Core.Move` plus a disjoint constraint**
    -   Constrain the generic function so `Core.Move`'s associated effect is
        disjoint from `^u.(I.F)()`. On `2026-11-05` (`josh11b`, `chandlerc`,
        `danakj`), `where .E does not include invalidate(^.I1.any)` was noted as
        a subtyping constraint on the type of `T.E`: without it, `var v = ~u`
        has unknown effect `u.(Core.Move.E)`, conservatively checked as
        `invalidate(^u.any)`, which invalidates `var p: U.I1 = u.F()` because
        `u.F()`'s return is derived from its only argument `u` and thus bounded
        by `^u.any`.
    -   **Pluses:** More freedom and precision.
    -   **Minuses:** More complicated contracts.

### Decision and rationale

`safety_53` proposes associated `Core.Effect` constants as an opt-in extension
enabled by effect parameters (interfaces may still use `unknown` or
`invalidate(^any)`), and leaves the two `Core.Move` constraint approaches open.

On `2026-12-23` (`josh11b`, while reviewing pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)'s pre-flow
assignment witness lookup), three additional motivating cases for associated
`Core.Effect` constants on `Core.AssignWith` / `Core.AssignToUnformedWith` (and
`Core.Destroy`) were noted alongside `Core.Move`:

-   destroying an external owner (such as `Core.Rc(^Q, T)` invalidating
    `^Q.any`, arena-backed handles, or scope guards whose destruction mutates an
    external place set beyond `^self.owned.any`),
-   imported C++ `operator=` (or C++ destructors) carrying `unknown`, and
-   ownership-transferring `move` or pointer `[[overwrites]]` effects that vary
    by implementing type.

On `2026-12-24` (`josh11b`), destructive `Core.Move` was settled on fixed
`move_from(^self) move(^self, ^return)` (rejecting narrowing `Core.Move` to
`invalidate(^self)` because dropping the moved-to variable `v` would leave
pointers into `^u.Elts` dangling, and keeping any future C++ non-destructive
`T&&` or custom move on a separate associated-effect interface), and associated
`Core.Effect` constants were adopted across `()`-returning and multi-method
standard `Core` `*Primitive` interfaces (see the packet below).

## Standard `Core` interface safety design (`Core.ExtReturn`, associated `Core.Effect`, and two-tier constraints)

-   **Status:** decided _(2026-12-24, `josh11b` -- coordinated safety-interface
    design across standard `Core` interfaces, landing incrementally across
    `P6a`, `P6b`, `P7`, `P10`, `P11b`, `P11c`, `P12a`, `P12b`, `P13`,
    `P15`-`P17`, and `P21a`)_
-   **Units:** [safety_53](../units/safety_53_higher-order_functions.md),
    [safety_14](../units/safety_14_interface_effects.md)
-   **Related:**
    [PR #5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389),
    [Proposal #7362: Regularise Carbon destructors](https://github.com/carbon-language/carbon-lang/pull/7362),
    [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640),
    [core_interfaces.md](../process/core_interfaces.md),
    [#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect](#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect),
    [#associated-effects-on-interfaces-and-generic-move-invalidation](#associated-effects-on-interfaces-and-generic-move-invalidation)

### Problem

Pending proposal `#5389` splits most standard operator interfaces into two
tiers: compiler-targeted `*Primitive` interfaces over `Core.ExtType` paired with
type-level named constraints (`Core.Add`, `Core.Eq`, `Core.AssignWith`,
`Core.IndexWith`, `Core.As`, `Core.ImplicitAs`). A single-tier interface per
operator cannot satisfy both checked-generic ergonomics (effect-free signatures
without `where .Effect = ()` or `effect(T.Effect(`...`))` boilerplate, since
interface `default` values only default `impl` bodies and leave `T.Effect`
symbolic in checked generics) and C++ interoperability / full Carbon
expressiveness (imported C++ overloaded operators and destructors carrying
`unknown`, external-owner destructors, consuming `var` operands, and place-set
returns). Five coordinated choices were needed across all standard `Core`
interfaces:

1.  How single-method value- and reference-returning `*Primitive` interfaces
    represent safety effects (`Core.ExtType` + associated `Core.Effect` versus
    `Core.ExtReturn` versus strictly effect-free).
2.  How the accepted `#7362` destructor family (`Core.Destroy`,
    `Core.SubobjectDestroy`, `Core.StaticDestroy`, `Core.TrivialDestroy`,
    `Core.DynamicDestroy`) represents external-owner and C++ `unknown` effects.
3.  How simple/unformed/compound assignment and `Core.Inc`/`Core.Dec` represent
    safety effects.
4.  How `Core.Move` and `Core.Iterate` represent safety effects.
5.  How `Core.Default`, `Core.DefaultOrUnformed`, the six `#7640` unformed
    `unsafe interface`s, `Core.Copy`, `Core.MemberBind`, `Core.CommonType*`,
    `Core.ReferenceImplicitAs`, `Core.Match`, and marker/helper constraints
    interact with safety effects and `Core.ExtType`.

### Options considered

1.  **Single-method value/ref-returning `*Primitive` interfaces (`Deref`,
    `IndexWith`, `As`/`ImplicitAs`/`UnsafeAs`, arithmetic, bitwise):**
    -   _Option 1A:_ Keep `#5389`'s `ResultExtType: Core.ExtType` and add a
        defaulted `Core.Effect` constant.
        -   **Pluses:** Strictly additive over `#5389` without renaming
            `ResultExtType`; uniform with `()`-returning and multi-method
            interfaces.
        -   **Minuses:** Needs `^return` parameterization on `Effect` for
            consuming `var` operators/conversions and a later migration if
            operators ever support multi-alternative error returns.
    -   _Option 1B (adopted):_ Upgrade all single-method `ResultExtType`-bearing
        `*Primitive` interfaces to `ResultExtReturn: Core.ExtReturn` (unified
        with `Core.CallPrimitive`), with named constraints pinning
        `.ResultExtReturn = exttype(`...`)` (effect-free by `Core.ExtType`
        embedding); keep plain associated `Core.Effect` on `()`-returning and
        multi-method interfaces.
        -   **Pluses:** Unifies value/ref-returning operators with
            `Core.CallPrimitive`; handles `^return` and future multi-alternative
            returns natively; named constraints need no separate `.Effect = ()`
            clause; renames are inexpensive now while little depends on `#5389`
            and much more expensive later.
        -   **Minuses:** Renames `#5389`'s `ResultExtType` across 15 non-`Call`
            operator/conversion/indexing interfaces (plus `CallPrimitive`;
            `DerefPrimitive` and `UnsafeAsPrimitive` were not yet migrated by
            `#5389`), while `()`-returning and multi-method interfaces still use
            plain associated `Core.Effect`.
    -   _Option 1C (rejected):_ Keep these interfaces strictly effect-free.
        -   **Minuses:** Breaks C++ overloaded operators carrying `unknown`
            (such as `(ref out_stream) << x` and `std::map::operator[]`) and
            consuming `var` conversions emitting `move(^self, ^return)`.
2.  **`Core.Destroy` family (`#7362`-aligned):**
    -   _Option 2A (adopted):_ Two-tier associated `Core.Effect`:
        `Core.DestroyPrimitive` (`default Effect(^self) <= unknown = ()`) +
        `Core.SubobjectDestroy` (synthesizing subobject effect union and, as
        originally sketched, ignored-set intersection -- superseded on
        `2026-12-27` under Gap `#64` by monotonic `^SubobjectUsed` / `^Used` /
        `^TotalUsed` validity-set union with `Core.TrivialDestroy` pinning
        `.^TotalUsed = ^none`; see
        [decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers](safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers))
        -> `TotalEffect(^self)` composed on `unsafe fn Core.StaticDestroy`,
        paired with type-level named constraint `Core.Destroy`
        (`TotalEffect(^self) <= invalidate(^self.owned.any)`) and matching
        `Core.DynamicDestroyPrimitive` / `Core.DynamicDestroy`.
        -   **Pluses:** Everyday checked generics that create or destroy local
            or temporary `T` values (such as `SumThree`, `CopyAndDrop`, and
            `Core.Iterate`) stay boilerplate-free under `[T: Core.Destroy]`
            (accepting normal Carbon types and parameterless C++ classes whose
            `unknown` reduces to `^self.owned.any`), while generic containers
            (`Core.Box`, `Core.Buf`, `Core.Optional`, `Core.HeapArray`,
            `Core.DefaultOrUnformed`) constrain `Core.DestroyPrimitive` /
            `Core.DynamicDestroyPrimitive` and propagate `T.TotalEffect` for
            external-owner guards and C++ `~ClearGuard()`.
        -   **Minuses:** Adds `DestroyPrimitive` / `DynamicDestroyPrimitive`
            alongside `#7362`'s bare names (with non-primitive
            `Core.DynamicDestroy` less widely used than `Core.Destroy` because
            `Core.Box` itself wants `Core.DynamicDestroyPrimitive`).
    -   _Option 2B (rejected):_ Single-tier `Core.Destroy` carrying
        `Effect <= unknown` directly (no `DestroyPrimitive` split).
        -   **Pluses:** Keeps `#7362`'s exact interface names.
        -   **Minuses:** Every checked generic that destroys a local or
            intermediate temporary `T` (even `(a + b) + c` under
            `[T: Core.Add & Core.Destroy]`) must explicitly bound
            `where .TotalEffect <= invalidate(^self.owned.any)` or propagate
            `effect(T.TotalEffect(^none))`.
    -   _Option 2C (rejected):_ Fixed `invalidate(^self.owned.any)` on
        `Core.Destroy`.
        -   **Minuses:** Incompatible with C++ interop (`Cpp.ClearGuard(^v)`
            destructors carry `unknown`), forbids safe Carbon external-owner
            destructors (`ClearOnDrop(^items)`), and cannot propagate permissive
            `destroy` through generic containers.
3.  **Assignment (`Core.Assign*WithPrimitive`) and `Core.Inc` / `Core.Dec`:**
    -   Simple, unformed, and compound assignment generalize onto `Core.ExtType`
        plus defaulted `Effect(^self, ^other) <= unknown` (defaulting to
        `invalidate(^self.owned.any)` / `^self.Elt.owned.any`, fixed
        `init(^self)` on unformed variants, and `<= invalidate(^self.owned.any)`
        on named constraints; the `OpAssignWith` default blanket switches to
        `OpWithPrimitive` + `AssignWithPrimitive` composing operator and
        assignment effects, or propagates
        `AssignWithPrimitive(exttype(var T.Result)).Effect` if scoped to
        effect-free `OpWith(U)`).
    -   _Option 3A (adopted):_ `Core.IncPrimitive` / `Core.DecPrimitive` with
        `default Effect(^self) <= unknown = ()`, bounded
        `<= invalidate(^self.owned.any)` (or pinned `()`) on `Core.Inc` /
        `Core.Dec`.
    -   _Option 3B (rejected):_ Fixed `invalidate(^self.owned.any)` on
        `Core.Inc` / `Core.Dec` (incompatible with C++ `operator++`/`--` on
        pointer-carrying iterators `Cpp.Iter(^v)` carrying `unknown`).
4.  **`Core.Move` and `Core.Iterate`:**
    -   Destructive `Core.Move` carries fixed
        `move_from(^self) move(^self, ^return)` (keeping any future
        non-destructive C++ `T&&` / custom move on a separate associated-effect
        interface).
    -   `Core.IteratePrimitive` carries `default NewCursorEffect = ()` and
        `default NextEffect = invalidate(^cursor.owned.any)` (`<= unknown`,
        supporting owned-storage cursors and `CppRangeForIterate`);
        `Core.Iterate` pins `.NewCursorEffect = ()` and bounds
        `.NextEffect <= invalidate(^cursor.owned.any)` (so both pure `i32`
        cursors and heap-owning cursors satisfy `Core.Iterate`). By-reference
        `for` iteration stays in future work.
5.  **Remaining standard `Core` interfaces:**
    -   `Core.Default`, `Core.DefaultOrUnformed` (requiring
        `Core.DestroyPrimitive`), the six `#7640` unformed `unsafe interface`s,
        `Core.Copy` (with `^A maybe_unsafe` on `^A T*`), `Core.CommonType*`
        (adding built-in pointer-union `Core.CommonTypeWith` `impl`s), and pure
        type markers stay effect-free plain `type`.
    -   `Core.MemberBind` (`Core.BindToVal`, `Core.BindToRef`) and
        `Core.ReferenceImplicitAs` stay effect-free `Core.ExtType` (preserving
        receiver place sets, `const`, and `shared`).
    -   `Core.Match` (`BaseContinuation`, `Continuation`) stays deferred to
        future work alongside effect-parameterized continuations and
        `Core.ExtReturn`.

### Decision and rationale

Adopted **1B, 2A, 3A, 4, and 5** on `2026-12-24` (`josh11b`):

-   **1B** was selected over 1A because renames and breaking changes are
    inexpensive now before `#5389` and safety proposals land, and far more
    expensive later, making it better to unify value/ref-returning `*Primitive`
    interfaces onto `ResultExtReturn: Core.ExtReturn` immediately.
-   **2C and 3B** were rejected because C++ interoperability requires
    accommodating `unknown` on pointer-carrying C++ destructors and
    `operator++`/`--` iterators (since call-site `unsafe` does not waive
    interface/`impl` effect matching).
-   **2A** was selected over 2B because non-primitive `Core.Destroy` is heavily
    used across everyday checked generics that instantiate or destroy local or
    temporary `T` values (avoiding pervasive `.TotalEffect` boilerplate), while
    containers opt into `Core.DestroyPrimitive` / `Core.DynamicDestroyPrimitive`
    to propagate external-owner and C++ destructor effects.
-   **4 and 5** were adopted as recommended with no compelling alternatives.

### Agent analysis

-   **Post-decision refinements (`2026-12-24`):**
    -   On `Core.Inc` / `Core.Dec` (Option 3A), bounding
        `.Effect(^self) <= invalidate(^self.owned.any)` rather than pinning `()`
        accepts both pure types (`i32`) and reallocating types (`BigInt` or
        owned-stack iterators), matching `Core.AssignWith` and `Core.Destroy`.
    -   On polymorphic `base` / `abstract` classes,
        `Core.DynamicDestroyPrimitive.TotalEffect` must act as a virtual-effect
        bound covering all derived overrides (`Derived.TotalEffect <=
        Base.DynamicDestroyPrimitive.TotalEffect`), defaulting to
        `invalidate(^self.owned.any)` with concrete opt-in syntax for wider
        bounds (such as `unknown`) left open alongside Gap `#57`. Under the
        `2026-12-27` Gap `#64` decision, `Core.DynamicDestroyPrimitive` adds a
        matching upper-bounded `let ^TotalUsed validity;`
        (`Derived.TotalUsed <= Base.TotalUsed`, defaulting to full validity of
        `self`).

-   **Soundness hole in `Core.Destroy` local-temporary suppression with
    `unsafe owned` `abstract ^Q` (`2026-12-24`, tracked in Gap `#79`):**
    Fresh-context adversarial verification of Option 2A surfaced a zero-`unsafe`
    heap UAF affecting `Core.Destroy`'s
    `TotalEffect(^self) <= invalidate(^self.owned.any)` bound whenever a checked
    generic (such as `SumThree[T: Core.Add & Core.Destroy](a: T, b: T, c: T) ->
    T`) suppresses `invalidate(^tmp.owned.any)` on destroying a local temporary
    `tmp: T`. Because `Core.Rc` and `Core.Arc` declare `abstract unsafe disjoint
    owned ^Q` (`^Q <= ^self.owned`), `invalidate(^Q.any)` satisfies
    `<= invalidate(^self.owned.any)`, enabling two zero-`unsafe` heap UAFs:
    1.  _External-owner laundering by way of untyped `^Q`:_
        `Core.Rc(ClearOnDrop(^items))` satisfies `Core.Destroy` because untyped
        `^Q.any` absorbs `ClearOnDrop`'s erased external place sets
        (`^items.Elts.any`); an effect-free `Core.Add` allocates a fresh
        `refs == 1` `Core.Rc(ClearOnDrop(^items))` by way of `Core.Rc`'s shallow
        copy-depth mutability, and destroying local `(a + b)` runs
        `items.Clear()`, freeing a live caller pointer.
    2.  _Zero-`ClearOnDrop` pointer-slot leak:_ Even with plain
        `Core.Rc(Core.Buf(i32), abstract ^MyQ)`, an effect-free `Core.Add`
        (gating the write to the first addition, or called from a generic helper
        discarding `a + b`) can allocate a fresh `refs == 1`
        `Core.Rc(Core.Buf(i32), abstract ^MyQ)` and store `&fresh->Ref(0)` into
        a caller-reachable `Core.Rc(^MyQ.any i32*, abstract ^SlotQ)` by way of
        zero-effect pointer assignment (`^MyQ.Elts <= ^MyQ.any`); destroying
        local `(a + b)` frees `fresh`'s buffer and leaves a dangling pointer in
        the caller's slot.

    Candidate fixes (excluding `unsafe owned` from `Core.Destroy`'s bound so
    `Core.Rc`/`Core.Arc` stay on `Core.DestroyPrimitive`, versus disallowing
    local-temporary destruction suppression in checked generics unless `T` is
    single-owned) await human decision in
    [gaps/effects_and_polymorphism.md](../process/gaps/effects_and_polymorphism.md#79-coredestroy-local-temporary-suppression-allows-zero-unsafe-uaf-by-way-of-corerc-and-corearc-unsafe-owned-abstract-q).

## Place-set parameters on base classes and `dyn` interfaces

-   **Status:** decided _(core model in `safety_36`; five follow-up questions
    remain open)_
-   **Units:** [safety_36](../units/safety_36_inheritance.md),
    [safety_11](../units/safety_11_type_erasure.md)
-   **Related:**
    [#tracking-captures-across-type-erasure-basetaska-versus-derived-effects](#tracking-captures-across-type-erasure-basetaska-versus-derived-effects),
    [24_erased.md](../presentation/24_erased.md#type-erasure-in-inheritance-effects)

### Problem

How inheritance (`extend base: B`) and `dyn <interface>` should preserve the
invariant (needed by `safety_33b`) that all external/non-owned pointers in an
object fall within the union of the class's external place-set parameters.

### Options considered

`safety_36` defines two cases for a derived class referencing external place
sets (whether by way of its own place-set parameters `D(^X, ^Y, ^Z)` or
enclosing places captured directly by a local derived class as in `safety_11`)
extending a base class `B`:

1.  **Safe base class with encompassing place-set parameter
    (`base class B(^W) {}`, `extend base: B(^(X, Y, Z));`)**
    -   Forbids safe `extend base: B;` when `B` lacks place-set parameters
        covering all external places referenced by `D` (a derived class with no
        external places may safely extend an unparameterized `base class B {}`).
    -   **Pluses:** Preserves the external place-set invariant required by
        `safety_33b`.
    -   **Minuses:** Not separately recorded in `safety_36`.
2.  **Unsafe escape hatch (`extend unsafe base: B;`)**
    -   Allows extending an unparameterized base class with `unsafe`.
    -   **Pluses:** Particularly useful for extending C++ base classes in
        Carbon.
    -   **Minuses:** Requires `unsafe` (exact placement on derived-to-base
        conversions remains open).

For `dyn <interface>`, `safety_36` adopts the same model: `dyn` takes a
place-set parameter encompassing the union of external place sets of any
concrete type converted to that `dyn` type. Base `virtual` methods must declare
safety effects encompassing all derived `override` implementations (using
`unknown` when unbounded).

### Decision and rationale

Adopted the core inheritance and `dyn` model (`2026-12-12` human review,
updating `safety_36` and [inheritance.md](../inheritance.md)): encompassing base
and `dyn` place-set parameters, `unknown`/bounded virtual method effects, and
`extend unsafe base` for unparameterized/C++ bases. Five follow-up questions
remain open in [safety_36](../units/safety_36_inheritance.md#open-questions):

1.  How always-const, const-preserving, mutable, and `shared` qualifiers on
    `B(^W)` constrain
    derived fields and `override` methods.
2.  How `^b.any`, `^b.owned`, `^b.fields`, and virtual `Destroy` cover derived
    classes' owned members and fields.
3.  Whether `unsafe` is required only on `extend unsafe base: B;`, on every
    derived-to-base conversion, or both (and permissive versus strict C++ base
    class interaction).
4.  Exact variance rules for place-set widening (`^X <= ^W`) on derived-to-base
    conversions, virtual override subtyping, and `^A.(as D)` dynamic
    downcasts.
5.  Concrete `dyn <interface>` syntax (pending Carbon's general `dyn` design)
    and interaction with interface associated place-set constants
    (`safety_35`).

### Agent analysis

`safety_36` originally left inheritance and `dyn` marked `FIXME`. Agent analysis
(`2026-12-12`) reconciled `safety_36`'s sketch with `safety_11` (local derived
classes capturing enclosing places), `safety_33b` (external place-set
containment), and `24_erased.md` (virtual method effect bounds), and enumerated
the five open follow-up questions above; human review adopted the core model in
`safety_36` and [inheritance.md](../inheritance.md).
