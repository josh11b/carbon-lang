# Safety effects decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Dropping `<-` and `smoosh` pointer-assignment effects

-   **Status:** decided
-   **Units:** [safety_24](../units/safety_24_reducing_effects.md)

### Problem

How to eliminate `<-` and `smoosh` pointer-assignment effects from function
signatures when assigning pointers through pointers (`dst = src`).

### Options considered

1.  **Keep `<-` and `smoosh` assignment effects**
    -   **Pluses:** Preserves the ability to say `dst` and `src` _must_ not
        alias before the call, while allowing them to alias afterward.
    -   **Minuses:** Retains pointer-assignment effects in the effect catalog
        (see also
        [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)
        on effect catalog verbosity).
2.  **Require `^dst->any` to already overlap `^src->any` on `dst = src`**
    (similar to Rust requiring `src`'s lifetime not be shorter than `dst`'s;
    note `safety_24` wrote "overlap", while
    [safety_30](../units/safety_30_points-to_and_aliasing.md) requires the LHS
    static place set to be a **superset** of the RHS -- `p_static_a =
    p_static_ab` is rejected even though `^a` overlaps `^(a, b)`)
    -   **Pluses:** Eliminates `<-` and `smoosh` assignment effects.
    -   **Minuses:** Removes the expressivity of asserting that `dst` and `src`
        must not alias as inputs while allowing them to alias after the
        assignment.

### Decision and rationale

Adopted option 2 (`safety_24`): require function signatures to express the
overlap on inputs (using place-set parameters on types, widened to the union
for local inferred place sets).

## `const` capabilities instead of `write` effects

-   **Status:** proposed (#8118)
-   **Units:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md),
    [safety_53](../units/safety_53_higher-order_functions.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

Whether mutation should be modeled with `write` safety effects on calls (and
whether callback mutation restrictions should live in effect types) or with
`const` capabilities in types and places.

### Options considered

1.  **`write` safety effects (Model 2)** (`p008118`)
    -   **Pluses:** Reduced code duplication for `const`-correctness and
        delayed commitment to required capabilities until calling a method
        requiring them (`p008118`).
    -   **Minuses:** Contributed to proliferation of effects in the effect
        catalog and larger API contracts; left generic APIs without a type
        mechanism for callers to bound what could be mutated (`p008118`).
2.  **`const` capabilities in types/places (Model 3)** (`p008118`, `safety_25`)
    -   **Pluses:** Reduces effect proliferation and API contract size; gives
        clients of a generic API a way to limit what that API can do by way of
        the type it is instantiated with (`p008118`).
    -   **Minuses:** Requires `const` annotations rather than delaying by way of
        write effects (per option 1 above).
3.  **Encoding callback mutation restrictions in effect types (for example,
    `Core.Effect + const ^A`)** (`safety_53`, "Restricting mutations by
    callback")
    -   **Pluses:** Not separately recorded in `safety_53`.
    -   **Minuses:** Rejected because mutations are not tracked in the effect
        system (`safety_53`).

### Decision and rationale

Proposal #8118 adopted `const` instead of `write` effects (with immutable
borrows from value bindings tracked flow-sensitively), for the effect-catalog
and generic-bounding reasons recorded above.

**Open sub-question (`safety_53`, "Restricting mutations by callback"):** How
to declare that places transitively reachable by a callback argument `f` only
overlap a place set `^X` in `const` places (restricting the arguments passed to
`f` is done in the parameter types of `f`'s `call` facet type); tracked with
callback mutability in
[capabilities.md#callback-mutability-and-const-overlap-constraints](capabilities.md#callback-mutability-and-const-overlap-constraints).

## `invalidate` effect versus lifetime type capabilities

-   **Status:** proposed (#8118)
-   **Units:**
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
-   **Related:** [README: Temporal safety](../README.md#temporal-safety),
    [2026-01-30 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.r75cnxg1msoc),
    [2026-02-05 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.2crkw4sb2a6i),
    [leads issue #8149](https://github.com/carbon-language/carbon-lang/issues/8149)

### Problem

How to represent pointer invalidation in the hybrid model: as a safety effect
marking when invalidation occurs, or as type capabilities (like Rust lifetimes)
indicating a value stays valid for the duration of its use.

### Options considered

1.  **`invalidate` safety effect** (`safety_25`, `README.md`)
    -   **Pluses:** Fits `safety_25`'s observation that effects represent
        strictly _outputs_ updating caller flow-sensitive state that are
        difficult to encapsulate in a return type. On `2026-01-30`, `danakj`
        argued that for APIs like Rust Linux kernel's `IdPool::find_unused_id`
        (returning an `UnusedId` tied to a mutable `Bitvector`), invalidating
        the returned `UnusedId` on any mutating method of `IdPool` is enough to
        diagnose misuse (including destructor use) if `IdPool` is mutated while
        `UnusedId` is still used.
    -   **Minuses:** On `2026-01-30` (`burak`, `danakj`), `burak` noted that
        invalidation and Rust-style exclusive borrows are incomparable rather
        than one being strictly more expressive: `IdPool::find_unused_id` uses a
        borrow that temporarily blocks mutating the bitvector until `UnusedId`
        is no longer live, and `2026-02-05` (`danakj`, `josh11b`, `bqe`) noted
        Carbon cannot directly express that temporary lock using immutable
        borrows (values can be copied) or by invalidating the bitvector
        (invalidation is permanent).
2.  **Lifetime type capabilities (as in Rust)** (`safety_25`)
    -   **Pluses:** Expresses temporary borrow-until-dropped contracts such as
        `IdPool::find_unused_id` where ending the returned handle unlocks the
        borrowed container (`2026-01-30`, `2026-02-05`).
    -   **Minuses:** Not separately enumerated in `safety_25` (see
        [leads issue #8149](https://github.com/carbon-language/carbon-lang/issues/8149)
        for related immutable-borrow trade-offs).

### Decision and rationale

Proposal #8118 (`README.md`, "Temporal safety") adopted an `invalidate` effect
specifying the invalidated place set, gated by write access to an owner (see
also `p008118` on limiting invalidation by way of `const` or non-owning view
types).

### Agent analysis

Agent consistency review (`2026-12-13`) noted that
[rust_interop.md](../rust_interop.md#invalidate-effect-on-the-passed-place)'s
`invalidate` effect on the passed mutable place for Rust `&mut T` goes beyond
proposal #8118's owner-gated `^any.mutable.owned` rule, and updated
`rust_interop.md` to label it explicitly as an FFI-boundary extension. No human
decision has yet authorized extending `invalidate` beyond `^any.mutable.owned`
(tracked in `process/soundness_gaps.md` gap 10).

## Function effect annotation syntax

-   **Status:** decided _(proposed resolution pending acceptance on
    [#7063](https://github.com/carbon-language/carbon-lang/issues/7063);
    overlap-constraint syntax, indentation, terse `=>` functions, and exact
    keyword spellings remain open)_
-   **Units:** [safety_41](../units/safety_41_effect_syntax.md)
    ([original Google Doc](https://docs.google.com/document/d/1rgonUoknwKor3qzHcHROMbdHmUoMg9SDUgQqAcJr1nY/edit?tab=t.0)),
    [safety_40](../units/safety_40_catalog.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [leads issue #7063](https://github.com/carbon-language/carbon-lang/issues/7063),
    [2025-11-13 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#bookmark=id.uqtvftutheaq),
    [2025-11-20 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.2u8rz5qkkl8t),
    [2026-03-19 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.bysljqnl8bol),
    [2026-04-15 memory safety syntax](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7),
    [2026-04-20 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.4t01bksawn2p),
    [2026-05-12 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.145y92gfgusv),
    [erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters)

### Problem

How to write safety effects and place-set overlap notes on function
declarations.

### Options considered

**Overall form:**

1.  **`[[`...`]]` attribute syntax** (`safety_40` placeholder; rejected)
    -   **Pluses:** Not separately recorded in `safety_41`. (`safety_30` notes
        that placing `disjoint` in trailing `[[`...`]]` lets it reference `^p`
        for `ref p` parameters not yet in scope before `(`.)
    -   **Minuses (`safety_41`):** Easy to confuse with C++ attributes; makes
        effects appear as if modifiers on the return type; makes line
        wrapping/formatting harder (lengthens the first line of the signature);
        puts multiple effects on a long single line.
2.  **Keyword-introduced footer with comma-separated effect list** (`safety_41`
    original proposal; rejected)
    -   Form: `fn F(ref c: C) -> ref C <keyword> <effect>, <effect> {` ... `}`
    -   **Pluses (`safety_41`):** Belongs at the end because effects reference
        parameter names and introduce no names; allows formatting to group
        effects on separate lines; reduces clutter on the type signature; speeds
        scanning for the return type and for effects; avoids extra wrapper
        syntax around each effect; isolates diffs to the type signature from
        diffs to effects; preserves attribute syntax space for C++ attributes;
        effect keywords need only be reserved inside the effect section.
    -   **Minuses:** Requires an extra introducer keyword; `2026-03-19` also
        raised concern about people confusing `effect` with `affect`, and
        `safety_53` noted `effect` could collide with `effect(E)` / `effect(^y)`
        for generic effect parameters.
    -   **Introducer keyword candidates considered (`safety_41`,
        `2026-03-19`):**
        -   Retained candidates before dropping the introducer: `effect`,
            `effects`, `results`, `which` (`2026-03-19` preferred `which`,
            `effect`, or `effects` over post-call wording; imperative or passive
            verbs such as `which invalidates` or `then invalidate` fit different
            introducers).
        -   Rejected / struck through in `safety_41`: ~~`after`~~ and ~~`then`~~
            (rejected on `2026-03-19` because effects happen _during_ the call,
            not after), ~~`post`~~ (reserved for postconditions, `2026-03-19`),
            ~~`with`~~ (rejected on `2026-03-19` because Python's `with`
            suggests a scoping construct for RAII / scoped implicit parameters),
            and ~~`where`~~ (rationale not recorded).
    -   **Variant (`#7063` comment, 2026-04-15):** Folding `pre(`...`)` and
        `post(`...`)` side-effect-free contract assertions into the same
        `effects` block (for example,
        `effects invalidate(^*a), pre(Core.Assert(b > 10)), post(Core.Assert(b < 10));` --
        see
        [#7063 comment](https://github.com/carbon-language/carbon-lang/issues/7063#issuecomment-4254580005)).
        Not adopted because `pre` is not specific to a return and should appear
        before `post` (`2026-04-15`, `2026-04-20`; `2026-03-19` also noted
        temporal ordering `pre`, `effects`, `post`). `2026-04-20` also noted
        Kotlin placing contracts inside the function body rather than the
        signature (avoiding caller-semantics and ABI impact).
3.  **Per-effect keywords after the return type with no introducer or
    delimiters** (`2026-04-15`, reviewed `2026-04-20`; adopted)
    -   Form: `-> <return type> [<effect-keyword>(<args>)` ...`]` (for example,
        `fn MyFunction(`...`) -> ReturnType invalidates(^XYZ) {` ... `}`).
    -   **Pluses:** Retains the trailing-footer formatting, scanning,
        diff-isolation, and C++-attribute-space benefits of option 2 without
        requiring a separate introducer keyword; placed after `-> <return type>`
        so ownership-transfer-to-return effects know the return type.
    -   **Minuses:** Not separately recorded on `2026-04-15` (each effect uses
        its own keyword).

**Placement of place-set overlap notes versus safety effects (`safety_41`,
`2026-03-19`, `2026-04-15`, `2026-04-20`):**

1.  **Option 1 (rejected): Group overlap notes together with effects in one
    footer** (for example, `fn F(ref c: C) -> ref C <keyword> <effect>,
    <overlap note>`)
    -   **Pluses (`safety_41`):** Less syntax.
    -   **Minuses (`safety_41`, `2026-03-19`):** Muddies meaning (requires a
        vaguer keyword or labels overlap notes as if they were effects);
        `2026-03-19` noted keeping overlap notes separate reads better (at least
        with `which` and `effect(s)`), analogizing overlap notes versus effects
        to `pre` versus `post`.
2.  **Option 2 (open): Separate footer keyword for overlap notes after
    `-> <return>`** (for example, `fn F(ref c: C) -> ref C <keyword>
    <overlap note>` ...)
    -   Keyword candidates recorded in `safety_41`: `for`, `when`,
        `need`/`needs` (struck through: ~~`with`~~, ~~`where`~~).
    -   **Pluses (`safety_41`):** Clear difference in meaning from effects.
    -   **Minuses (`safety_41`):** More syntax.
3.  **Option 3 (open): Place overlap notes after parameters, before
    `-> <return>`** (for example, `fn F(ref c: C) <keyword> <overlap note> ->
    ref C` ...; see also `where ^A <= ^B` sketch in `safety_40`)
    -   Keyword candidates recorded in `safety_41`: `where`, `for`, `when`,
        `need`/`needs` (struck through: ~~`with`~~).
    -   **Pluses (`safety_41`, `2026-03-19`):** Overlap notes apply only to
        parameters (not the return, extended return, or post-return effects); no
        parsing disambiguation from the return (`)` without `->` next signals an
        overlap note); `2026-03-19` noted this position could also hold generic
        constraints not attached to a single type (avoiding evaluating the
        return if unsatisfied, though unlike overlap notes those could affect
        overload selection).
    -   **Minuses (`safety_41`):** Longer type-signature line to wrap; more
        syntax.

**Additional sub-options (open):**

-   **Indentation (`safety_41`):** Keyword at column 0 (matching
    [`where` in Rust](https://doc.rust-lang.org/std/keyword.where.html),
    maximizing space before wrapping) versus 4-space indent (matching
    `clang-format` after `(`):
    -   `safety_41` also sketched hanging-indent variants with `<keyword>`
        indented by 4 and `<effect>` at column 0 or indented by 6, as well as
        single-line forms.
-   **Terse function syntax `=>` (`2026-03-19`):** Put effects before `=>`,
    disallow effects with `=>`, or infer effects automatically from the
    expression (noted as preferable on `2026-03-19`). _(Separate from the
    return `Core.ExtType` -- category and place set -- which `=>` infers from
    the expression per
    [places_and_place_sets.md#terse--return-extended-type-inference](places_and_place_sets.md#terse--return-extended-type-inference).)_
-   **Effect keyword spellings:** `2026-04-15` wrote `invalidates(^XYZ)`, while
    `safety_40` and presentation slides (`15_invalidation.md`) write
    `invalidate(^Elts)`; `2026-05-12` (`chandlerc`, `josh11b`, `danakj`) also
    raised shortening long effect keywords such as `invalidate`.
-   **Terminology ("safety effects" versus "function capabilities" / "capability
    contracts"):** On `2025-11-13` and `2025-11-20`, `chandlerc` proposed
    renaming safety effects to "function capabilities" or "capability contracts"
    (fitting generic code better by describing subsets of capabilities a
    function may use rather than exact actions, and avoiding tying Carbon to
    existing effect-system literature so Carbon can define its own meanings),
    while noting a tension with object capabilities versus ambient authority;
    `danakj` similarly described effects as moving from type capabilities to
    "function capabilities" (`2025-11-13`).

### Decision and rationale

Adopted option 3 for effects (`-> <return type> [<effect-keyword>(<args>)`
...`]`, with no introducer keyword and no delimiters) and rejected grouping
overlap notes with effects (`2026-04-15 memory safety syntax`, reviewed on
`2026-04-20`, pending formal acceptance on `#7063`). `fn` consumes as far as it
can (so effects on nested `fn`s attach to the inner function), effects appear on
every declaration (`2026-03-19`), and `pre` stays separate from trailing
effects. Whether overlap constraints get their own keyword (`danakj` leaned
toward needing a separate keyword on `2026-04-20`) or live in function-level
`where` clauses, indentation style, terse `=>` handling, and exact effect
keyword spellings remain open.

### Agent analysis

-   **Parse collision of `where` directly after a type (`toolchain/parse/`):**
    Under Carbon's operator precedence (`toolchain/parse/handle_expr.cpp`,
    `precedence.cpp`, `handle_function.cpp`, `handle_impl.cpp`), writing a
    safety `where` clause immediately after `-> <Type>` or `impl` ...
    `as <FacetType>` parses as Carbon's binary `WhereExpr` operator on the type
    or facet type. That gives a concrete grammar reason for striking ~~`where`~~
    after `-> <return>` above, and applies equally to lock preconditions written
    after a return type (such as `-> i32 where locked(g_mu)`) and to constraints
    on `impl` ... `as <FacetType>` (which has no trailing `)` and therefore
    requires a dedicated keyword if safety constraints appear there).
    Restricting `where` strictly to immediately after `)` (Option 3 above) or
    adopting a dedicated safety keyword avoids the collision.

## Ownership transfer effects (`mix` versus `move`)

-   **Status:** decided _(both `mix` and `move` adopted)_
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [2025-11-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.2u8rz5qkkl8t),
    [ownership.md#related-decisions-in-other-topic-files](ownership.md#related-decisions-in-other-topic-files)

### Problem

How function signatures should express ownership transfer without conservatively
invalidating all pointers to the transferred owned objects.

### Options considered

1.  **`invalidate(`...`)` alone** (`safety_39`)
    -   **Pluses:** No additional effects; subsumes `mix`.
    -   **Minuses:** Loses precision (invalidates pointers even when the owned
        object remains alive at the same address).
2.  **`mix(^A)`** (`safety_39`, 2026-03-14 update; similar to unit 19 `smoosh`)
    -   **Pluses:** Does not require that every place be transferred; supports
        conditional transfers (`MaybeSwap`) and partial or cyclic transfers
        (`PopBack`, `SwapBoxes`); widens flow-sensitive pointers instead of
        invalidating them.
    -   **Minuses:** Diagnosed as an error if `^A` is known to include a place
        invalidated by the call (such as a destroyed `var` parameter), so it
        cannot keep pointers alive across transfers out of an invalidated `var`.
3.  **`move(^A, ^B)`** (`safety_39`, 2026-03-14 update)
    -   **Pluses:** Updates flow-sensitive pointers from `^A.xi` to `^B.xi`
        (more precise swaps, and lets pointers survive transfer out of an
        invalidated `var`); subsumed by `mix(^(A, B).owned)` with loss of
        precision.
    -   **Minuses:** Requires all places in mutable `^A` to be moved (generally
        singleton place sets); cannot be used for conditional moves.

### Decision and rationale

Adopted both `mix(^A)` and `move(^A, ^B)` (`safety_39`, 2026-03-14 update) to
cover both conditional/partial transfers and precise singleton moves.

### Agent analysis

Agent reviews (`2026-12-13`) introduced two tightenings in the design docs not
separately decided in `safety_39`:

-   Changed multi-argument `mix(^A,` ...`, ^Z)` from `safety_39`'s tentative
    "could also support" to a declarative shorthand for `mix(^(A,` ...`, Z))` in
    [single_ownership.md](../single_ownership.md#conditional-transfer-with-mix)
    and [safety_effects.md](../safety_effects.md#catalog-of-safety-effects), and
    stated in the catalog that `mix(^A)` acts on owned places in
    `^any.mutable.owned`.
-   Previously required disjoint place sets with deep bare `^` on `SwapBoxes`,
    `SwapBoxes2`, `MaybeSwap`, and container `Swap` signatures in
    `single_ownership.md` and `library_examples.md`. On `2026-12-26`, restored
    `safety_39`'s plain `fn Swap(ref self, ref other: Self)` on container
    methods (whose field-swap implementations handle aliasing and
    same-container `rows.Ref(i).Swap(ref rows.Ref(j))` safely and avoid
    rejecting `Core.Buf(^items.Elts i32*).Swap` under erased-external
    substitution) while keeping deep bare `^` on the 3-move `~` helpers
    `SwapBoxes`, `SwapBoxes2`, and `MaybeSwap` (because Carbon forbids
    type-based non-overlap, shallow `[[disjoint(^b1, ^b2)]]` cannot rule out
    `^b2` overlapping `^b1.Elt` when `var temp = ~b1;` emits
    `move(^b1, ^temp)`).

## Assignment overwrite contracts and operations on invalidated pointers

-   **Status:** decided _(2026-12-27, `josh11b`: unified positive
    `[[uses(x, ^U)]]` + orthogonal whole-object `[[overwrites(x)]]` +
    monotonic qualifier-agnostic `^Used`/`^SubobjectUsed`/`^TotalUsed`
    validity sets on destruction and `Core.IsUnformed`, plus `Core.Box`
    `private var dealloc: Dealloc;` with instance-level `BoxDeallocate.Used`;
    final surface syntax for `[[uses]]`, `[[overwrites]]`, and
    `let ^Used validity;` remains provisional)_
-   **Units:** [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_39](../units/safety_39_ownership.md),
    [safety_40](../units/safety_40_catalog.md),
    [safety_47](../units/safety_47_separate_compilation.md)
-   **Related:**
    [2025-11-24 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.ebos4sja4bqe),
    [2025-12-08 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.9jqqns7h6no7),
    [2025-12-08 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx),
    [2026-03-31 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.jsl7woy9s50g),
    [2026-04-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl),
    [2026-10-22 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
    [ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters)

### Problem

Normal `ref` invariance widens `^flow.*p` to `^(a, b)` on `Assign(ref p, &b)`
(required for soundness if `Assign` is a no-op). Stronger contracts are needed
to avoid widening or to allow overwriting an invalidated pointer -- for example,
holding a dangling dead pointer into a vector across `push_back` before
reassigning it to a new element, or updating a local class holding both a string
and a pointer into the vector where replacing the object must destroy the old
string while the pointer field is invalid (`2026-03-31`, `chandlerc`, `josh11b`,
`danakj`). More broadly,
invalidation applies per-object at a moment in time without poisoning the type
(so two objects of the same type `^b.Elts i32*` created before and after
`b.PushBack(4)` have different validity) and invalidates any existing object
whose type has an external place-set argument overlapping the invalidation --
including objects with private pointer fields under separate compilation
(`2026-04-21`, `2026-10-22`). There will definitely be a way for individual
methods (such as destructors or assignment) to opt into being called on a
parameter that has a place parameter that has been invalidated, while what that
looks like remains open (`2026-04-21` noted allowing only functions that ignore
or overwrite `^A`, before `2026-10-22` revisited method calls on invalidated
`self`).

### Options considered

Candidate contracts from `safety_30` (progressive disclosure), `safety_40`, and
the
[2026-10-22 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5)
(attendees: `josh11b`, `danakj`):

1.  **Overwrite `lhs` on all control paths _after reading old `lhs`_**
    (`safety_30`)
    -   For owning types that deallocate old `lhs`.
    -   **Pluses / Minuses:** Not separately enumerated beyond supporting
        owning types.
2.  **Overwrite `lhs` _without reading `lhs` at all_
    (`[[overwrites(^self, ^A)]]` paired with `[[ignores(^A)]]`)**
    (`safety_30`, `safety_40`; aligned with `2026-10-22`'s note on checked
    signature contracts distinguishing methods that dereference fields using an
    invalidated place parameter from those that do not)
    -   Enables overwriting and calling non-dereferencing methods (such as
        destructors) after invalidation.
    -   **Pluses:** Better supports a type where only one pointer was
        invalidated (`safety_40`).
    -   **Minuses:** Not separately recorded.
3.  **`out` parameter instead of `[[overwrites]]`** (`safety_40`)
    -   **Pluses / Minuses:** Not separately recorded.
4.  **`MaybeInvalid(T)` type wrapper** (`safety_40`, `2025-11-24`)
    -   **Pluses:** Representing invalid pointers with a distinct type restricts
        reading until assigned a valid value, and placing it next to the type
        gives the flexibility to mark only a specific field as an invalid
        pointer (`2025-11-24`, `burakemir`, `josh11b`, `danakj`).
    -   **Minuses:** `[[overwrites]]` better supports a type where only one
        pointer was invalidated (`safety_40`).
5.  **Allow calling methods on invalidated `self` when `self` is marked
    `unused`** (`2026-10-22`, rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Rejected because `unused` is used to silence warnings
        (`2026-10-22`).
6.  **Disallow method calls on invalidated `self` (default)** (`2026-10-22`)
    -   By default, an object with a place argument overlapping an invalidation
        is invalidated (and cannot run a non-trivial destructor unless leaked or
        the destructor accepts invalid `self`; shared ownership such as `Rc`
        opts out of default invalidation with an `abstract` owning parameter).
    -   **Pluses:** Only unowned references get invalidated, so owners can
        always destroy (`2026-10-22`).
    -   **Minuses:** Without an opt-in override (such as option 2), prevents
        calling methods on an object that do not dereference the invalidated
        field (including destructors of non-trivial wrappers holding an unowned
        pointer).
7.  **Built-in non-overridable `=` paired with `Copy.CopyInPlace`**
    (`2025-12-08`, `danakj`, `josh11b`, `geoffromer`, `dwblaikie`)
    -   Modeled on Rust's built-in `=` and `Clone::clone_from`, letting built-in
        `=` replace LHS flow-sensitive place sets while `CopyInPlace` allows
        reusing `self`'s internal storage and mapping C++ `operator=(const T&)`;
        also noted needing a `var` RHS overload for moves so `b1 = ~b2` moves
        only a `Box`'s pointer even when `T` is large or non-assignable.
    -   **Pluses:** Allows built-in `=` to shrink or replace implied LHS place
        sets while supporting storage reuse.
    -   **Minuses:** Questioned whether removing place sets is always sound if
        `CopyInPlace` does nothing; out-parameters still would not shrink place
        sets (`2025-12-08`).
8.  **`Assign.Op` taking `ref self: MaybeUnformed(T*)` with
    `initialize(^self)`** (`2025-12-08` memory safety, `danakj`, `josh11b`,
    `burakemir`)
    -   **Pluses:** Gives reading `self` before assignment increased scrutiny
        and handles unformed `self`.
    -   **Minuses:** An invalidated pointer is not equal to the unformed state
        value; overwriting a non-`MaybeUnformed` pointer field to make it
        unformed breaks class invariants, and for a class with non-trivial
        destruction (such as `class C { var p: i32*; var b: Box(i32); }`),
        calling `C`'s destructor to make `C` unformed is unsafe because the
        destructor could use the invalidated pointer field (`2025-12-08`).
9.  **Unified positive `[[uses(x, ^U)]]` + orthogonal whole-object
    `[[overwrites(x)]]` + monotonic qualifier-agnostic `^Used`/`^TotalUsed`
    validity sets, with `Core.Box` `private var dealloc: Dealloc;`
    (`2026-12-27`, adopted)**
    -   Replaces negative `[[ignores]]` and two-argument
        `[[overwrites(^self, ^A)]]` with one positive validity-set concept
        (`[[uses(x, ^U)]]` checked by entry invalidation, plus orthogonal
        whole-object `[[overwrites(x)]]` on mutable `ref x`). Destruction
        (`Core.DestroyPrimitive`, `Core.SubobjectDestroy`,
        `Core.DynamicDestroyPrimitive`) and `Core.IsUnformed` parameterize
        `[[uses]]` with monotonic qualifier-agnostic `^Used` / `^SubobjectUsed`
        / `^TotalUsed` validity sets (defaulting custom `Op`s to full validity
        `^self.any` and compiler-generated `"no_op"` `impl`s, built-in `^A T*`,
        and `Core.TrivialDestroy` to `^none`).
    -   **Pluses:** One unified positive developer mechanism across ordinary
        functions, generic containers, and destructors (rather than splitting
        negative `[[ignores]]` for functions from positive `^Used` for
        destructors); sound under overlapping parameters
        (`Work(^C, ^S) [[may_overlap(^C, ^S)]]` instantiated with
        `Work(^x, ^x)`), erased generic type parameters (`GenericPair(T, ^A)`),
        and multi-field composition (`Split(^A, ^B)` without requiring a
        place-set universe complement); handles partial invalidation cleanly
        (unlike `Core.MaybeInvalid(T)`).
    -   **Minuses:** Adds a qualifier-agnostic validity-set kind
        (`let ^Used validity;`, provisional spelling) and requires containers
        with custom `DestroyPrimitive.Op` to forward element `TotalUsed`.
    -   **Sub-options weighed on `2026-12-27`:**
        -   _Provide both `[[uses]]` and `[[ignores]]` (rejected):_ Keeping
            negative `[[ignores]]` alongside `[[uses]]` re-introduces soundness
            hazards on overlapping place sets (`Work(^x, ^x)`), erased type
            parameters (`GenericPair(T, ^A)`), and multi-field destructor
            composition without adding expressivity over positive `[[uses]]`.
        -   _`Core.Box` / `BoxDeallocate` Option A (static type-level
            `BoxDeallocate.Used` with stateless `Dealloc.Op(p: T*)`, rejected)
            versus Option B (`private var dealloc: Dealloc;` with instance
            method `BoxDeallocate.Op(self, p: T*)` and instance-level
            `default let ^Used validity = ^self.any;`, adopted):_ Option B
            reuses standard instance-relative `^Used` and supports stateful
            deallocators without making zero-size empty fields
            (`DefaultBoxDeallocate`, `Deallocator(^Elts)`) require unique
            addresses or enlarge `Core.Box`.

### Decision and rationale

On
[2026-10-22](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
reusing `unused` on `self` (option 5) was rejected because `unused` is used to
silence warnings, leaving **no method calls on invalidated `self`** (full
validity) as the default.

On `2026-12-27` (`josh11b`, resolving Gap `#64`), adopted **option 9**:

-   **Unified positive `[[uses(x, ^U)]]` + `^Used` / `^TotalUsed`:** Rejected
    `Core.MaybeInvalid(T)` (option 4, which does not handle partial
    invalidation on multi-pointer aggregates and still needs compositional
    container teardown), rejected negative `[[ignores]]` (option 2) and keeping
    both `[[ignores]]` and `[[uses]]`, and unified both ordinary functions and
    destructors on positive `[[uses(x, ^U)]]` checked by entry invalidation
    with orthogonal whole-object `[[overwrites(x)]]`, parameterized on
    `Core.DestroyPrimitive` / `Core.SubobjectDestroy` /
    `Core.DynamicDestroyPrimitive` and `Core.IsUnformed` by monotonic
    qualifier-agnostic validity sets `^Used` / `^SubobjectUsed` / `^TotalUsed`
    (with compiler-generated `"no_op"` `impl`s, built-in `^A T*`, and
    `Core.TrivialDestroy` automatically binding `^none`, and custom `Op`s
    defaulting to full validity `^self.any`).
-   **`Core.Box` Option B (`private var dealloc: Dealloc;`):** Adopted
    instance-level `BoxDeallocate.Op(self, p: T*)` with a
    `private var dealloc: Dealloc;` field (and public `alias ^Deallocator =
    ^dealloc;`) on `Core.Box(T, Dealloc)`, noting that zero-size empty fields
    should not be required to have unique addresses or enlarge the containing
    object while also supporting stateful deallocators cleanly.

Final surface syntax for `[[uses(x, ^U)]]`, `[[overwrites(x)]]`, and
`let ^Used validity;` remains provisional.

### Agent analysis

-   **Historical provisional tightenings (`2026-12-13`, superseded by
    `2026-12-27` decision):** Earlier agent reviews narrowed provisional
    `[[overwrites(^self, ^A)]]` to check `self` independently of `rhs` and
    restore only singleton `^self`, and added `invalidate(^self.owned.any)` on
    `Core.AssignWithPrimitive.Op` (extended-type move-only `var other`
    assignment and unformed-target dispatch were subsequently settled in
    [decisions/initialization.md](initialization.md); unordered `invalidate`
    plus `move` on owning move-assignment remains open in Gap `#63`).
-   **Soundness hardenings incorporated during Gap `#64` specification
    propagation (`2026-12-27`):** Fresh-context adversarial verification of
    option 9 surfaced and resolved seven soundness edges:
    1.  _Entry-invalidation and laundering closure:_ Entry invalidation covers
        internal sibling pointers (`^self.b.Elt`) alongside external parameters
        and erased type parameters; normal functions (other than
        `Core.DestroyPrimitive.Op`) cannot exit leaving any caller-reachable
        place (a `ref` parameter, a dereferenceable pointer, view, or `Core.Rc`
        target, an owned subobject thereof, or a global) with a newly
        invalidated internal sibling pointer; invalidating a sibling
        target propagates onto live pointers/refs/owners containing that class;
        `&expr` and `let ref r = expr;` (plus non-narrowing closure captures)
        are forbidden whenever `Invalidated(expr)` is non-empty; and call-site
        argument materializations (`Core.Move.Op`, `Core.Copy.Op`,
        `Core.ImplicitAsPrimitive.Convert`) are checked against their own
        validity preconditions before passing into `[[uses]]`.
    2.  _Qualifier-agnostic validity sets and full validity:_ Validity sets
        carry no `const`/`mutable`/`shared` qualifier (preventing a
        zero-`unsafe` heap UAF where `const ^self.any` dropped `shared ^Q` on
        `SharedReader` into `Core.Arc`), and full validity explicitly
        substitutes both explicit and nested unowned external place sets
        alongside `^self.any` (clearing Gap `#64` off `P3` Tier 1 risk).
    3.  _Runtime `poison`-niche boundary:_ Added a `T: Core.TrivialDestroy`
        `"no_op"` (`^Used = ^none`) arm on `Core.Optional(T)`, forbade
        `Core.Optional` / multi-alternative sum types unconditionally from
        packing a discriminant into an unowned pointer niche of any
        non-trivially-destructible type (preserving place-set-independent
        layout), and added `default let ^Used validity = ^self.any;` on
        `Core.IsUnformed` (`^A T*` binds `^A`, synthesized `Core.IsUnformed`
        unions both `Core.UnformedInvalid.StructT` and
        `Core.UnformedHarden.StructT`), folding every invoked
        `Core.IsUnformed.Used` (including recursively across member-wise
        composites) into unformed-safe destruction validity.
    4.  _`Core.Box` `dealloc` teardown safety and `BoxDeallocate.Op` pointee
        scoping:_ Constrained `BoxDeallocate` with
        `require impls Core.Move & Core.TrivialDestroy;` (preventing
        `T.TotalEffect` from invalidating `self.dealloc`'s subobject teardown),
        and scoped `BoxDeallocate.Op`'s pointee precondition as
        `[[uses(*p, ^p->(Core.DestroyPrimitive.TotalUsed))]]` (keeping `p`
        valid to dereference while supporting self-referential `T` whose
        internal pointer starts invalidated).
    5.  _Whole-object `[[overwrites(x)]]` and flow-sensitive replacement:_
        Requires every subobject of `x` valid on normal exit, clears all of
        `Invalidated(arg)` on singleton `^arg` (handling pointer-to-pointer
        restoration and overlapping fields), and replaces a flow-sensitive
        local's place set only when `^arg` is a singleton disjoint from all
        other writable parameters in the call.
    6.  _`Core.DestroyPrimitive.Op` exit check:_ For every field or base `f`,
        checks only invalidations _newly added to `Invalidated(f)` during `Op`_
        against `f`'s `TotalUsed` (avoiding both contradiction when
        `^Used < ^SubobjectUsed` and false rejection when `Op` clears an owned
        field such as `self.items.Clear()`).
    7.  _Pre-existing multi-element container/array teardown UAF logged as Gap
        `#80`:_ Adversarial review also surfaced that `Core.Buf`,
        `Core.HeapArray`, `RingBuffer`, `Core.Map`, `Core.Set`, and
        `array(T, 2)` allow `T.TotalEffect` of one element to invalidate a
        sibling element's `TotalUsed` mid-teardown; logged separately as Layer
        2 Gap `#80` rather than adding an unratified container constraint under
        Gap `#64`.

## Alternative return paths, error returns, and per-branch effects

-   **Status:** open _(2026-04-15 noted benefits to distinguishing alternative
    returns by name/designator instead of type and considered special
    error-return syntax distinct from Swift's `throws`; 2026-04-21 confirmed
    functions need multiple return paths with different effects)_
-   **Units:** [safety_41](../units/safety_41_effect_syntax.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [2025-09-10 open discussion ("effects in return forms")](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.s17tjb1gmgrw),
    [2025-09-11 open discussion ("Memory safety")](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#bookmark=id.78o44njrscot),
    [2026-04-15 memory safety syntax](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7),
    [2026-04-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl),
    [2026-05-12 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.145y92gfgusv),
    [threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation](threads.md#lock-constraints-and-effects-versus-lock-wrappers-and-mutex-invalidation)

### Problem

Safety effects attach to function returns, and some operations require different
effects on different return paths -- for example, `init(^A)` gated on a
success return (`safety_26`, `safety_40`) and `TryAcquireLock` needing multiple
return paths with different lock effects so callers branch to know which effect
occurred (`safety_43`, `2026-04-21`). How Carbon distinguishes alternative
return paths and error returns in function signatures and bodies (`2026-04-15`),
and how per-branch effects attach to them, remains open.

### Options considered

Recorded in the
[2026-04-15 memory safety syntax](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)
discussion (attendees: `chandlerc`, `josh11b`, `zygoloid`, discussing
`safety_41`):

**Distinguishing alternative return paths:**

1.  **Distinguish alternative returns with a name (such as a designator)**
    -   **Pluses:** Less ambiguous than distinguishing by type (`2026-04-15`).
    -   **Minuses:** Not separately recorded.
2.  **Distinguish alternative returns by type**
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** More ambiguous (`2026-04-15`); nested wrappers such as
        `Optional(Optional(T))` also cause trouble given Carbon's implicit
        `T -> Optional(T)` conversions (and potentially the inverse when
        destructuring a return) -- converting `nullopt` to
        `Optional(Optional(T))` is ambiguous, whereas converting `nullptr` to
        `Optional(Optional(T*))` is not (`2026-04-15`).

**Error-return syntax:**

1.  **Special syntax for saying a function returns an error (distinct from
    Swift's `throws`)**
    -   **Pluses:** Supports distinguishing success returns and error returns in
        the body of a function (`2026-04-15`).
    -   **Minuses:** Swift's `throws` has a lot of baggage (`2026-04-15`); exact
        Carbon syntax is not yet designed.
2.  **General alternative returns without special error-return syntax**
    -   **Pluses / Minuses:** Not separately enumerated beyond the motivation
        above (`2026-04-15`).

### Decision and rationale

Remains open. On
[2026-04-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl)
(attendees: `josh11b`, `danakj`), `TryAcquireLock` confirmed that functions need
multiple return paths with different effects so callers can branch to know which
effect took place (`safety_43`; see also conditional `init(^A)` on success
returns in `safety_26`). On
[2026-04-15](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7),
attendees noted benefits to distinguishing alternative return paths with a name
(such as a designator) instead of by type for reduced ambiguity, liked
distinguishing success returns from error returns in function bodies, and noted
Carbon may want special error-return syntax while avoiding the baggage of
Swift's `throws`. (The
[2026-05-12](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.145y92gfgusv)
discussion also noted interaction with errors and alternative returns as an open
safety-syntax question, observing that LLVM does not support using flag
registers across function boundaries.)

Earlier open-discussion notes on
[2025-09-10](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.s17tjb1gmgrw)
and
[2025-09-11](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#bookmark=id.78o44njrscot)
layered function effects into return/category effects, safety effects, and
control/alternative effects so safety effects can be predicated on which return
alternative is taken. Following that layering, on `2026-12-19` `josh11b` decided
to keep pending
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389) scoped to
`Core.ExtType` (expressions, bindings, parameters, and products) and model
function call outcomes in a separate follow-on `Core.ExtReturn` layer (into
which `Core.ExtType` embeds as a single-branch, effect-free return): single
`(Core.ExtType, Core.Effect)` pairs initially, with sums of
`(ExtType_i, Effect_i)` return alternatives (covering error returns,
associative-container operations that behave differently when a key is already
present, `TryAcquireLock`, and conditional `init`) planned as future work on
`Core.ExtReturn`. On `2026-12-24`, `josh11b` extended `ResultExtReturn:
Core.ExtReturn` from `Core.CallPrimitive` to all single-method value- and
reference-returning `*Primitive` operator, conversion, indexing, and
dereferencing interfaces, while keeping `()`-returning and multi-method
`*Primitive` interfaces (`Core.Assign*WithPrimitive`, `Core.DestroyPrimitive`,
`Core.IncPrimitive`/`Core.DecPrimitive`, `Core.EqWithPrimitive`,
`Core.OrderedWithPrimitive`, `Core.IteratePrimitive`) on plain associated
`Core.Effect` constants and destructive `Core.Move` on fixed
`move_from(^self) move(^self, ^return)` (see
[decisions/erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints](erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints)).
On `2026-12-26`, `josh11b` further scoped `Core.ExtReturn` strictly to the
safety design rather than a pre-safety prerequisite because safety effects alone
justify its extra complexity over `Core.ExtType` ahead of alternative returns.

## Runtime semantics of invalidated pointers (poison and comparison)

-   **Status:** decided _(clear consensus on 2026-03-31: invalidated pointers
    become LLVM `poison`; comparison with an invalid pointer is not UB, while
    control flow on the resulting boolean is UB)_
-   **Units:** [safety_39](../units/safety_39_ownership.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [2026-03-31 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.jsl7woy9s50g),
    [#assignment-overwrite-contracts-and-operations-on-invalidated-pointers](#assignment-overwrite-contracts-and-operations-on-invalidated-pointers),
    [alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows](alias_tracking.md#aliasing-model-as-a-superset-of-tree-borrows)

### Problem

What are the runtime semantics and undefined behavior (UB) boundaries for
holding or comparing an invalidated pointer, and how does this interact with
compiler optimizations and quarantine allocators?

### Options considered

Recorded in the
[2026-03-31 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.jsl7woy9s50g)
(attendees: `chandlerc`, `josh11b`, `danakj`):

1.  **Make pointer comparison with an invalid pointer immediate UB** (rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Prevents moving pointer comparisons across function calls
        such as `abort()` (`2026-03-31`).
2.  **Make neither pointer comparison nor control flow on the resulting boolean
    UB** (rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Prevents important replacement optimizations
        (`2026-03-31`).
3.  **LLVM `poison` model: invalidated pointers become `poison`; comparison is
    not UB, while control flow on the resulting boolean is UB** (adopted)
    -   Pointers themselves are not unsafe; only an unsafe operation that
        invalidates a pointer (such as freeing its allocation) can cause UB if
        the pointer is used later -- `poison` itself is not UB, and without
        freeing there is no UB (`2026-03-31`).
    -   **Pluses:** Allows moving pointer comparisons across function calls
        (such as `abort()`) while still enabling important replacement
        optimizations (`2026-03-31`).
    -   **Minuses / lowering note:** A quarantine allocator in Carbon prevents
        UB through use of pointers derived from that allocator, which requires
        avoiding turning freed pointers from a quarantine allocator into LLVM
        `poison` (`2026-03-31`).

### Decision and rationale

Adopted option 3 (`2026-03-31`) for the optimization trade-offs recorded above:
invalidated pointers become LLVM `poison` (not immediate UB), comparing an
invalid pointer is not UB, and control flow on the resulting boolean is UB. When
lowering code backed by a quarantine allocator, freed pointers must avoid
becoming LLVM `poison` so using them cannot trigger UB.

On `2026-12-28` (`josh11b`), noting that Rust interoperability remains deferred
for later deep investigation (where earlier decisions may be revisited) and
that this LLVM `poison` decision is not load-bearing on the rest of Carbon's
safety design (making it easy to reverse in the future), observed that if it
proves problematic for Rust interoperability, it could potentially be raised in
a non-blocking leads question issue without blocking early safety work.

### Agent analysis

Agent analysis (`2026-12-28`) flagged a runtime-semantics conflict with safe
Rust: Rust defines raw-pointer equality, branching, and hashing on pointers
after deallocation (for example, holding `raw: *const i32 = &*b`, freeing `b`
in Carbon, and branching on `raw == other`). A boundary-only LLVM `freeze`
cannot contain this under ownership transfer and LTO because Carbon cannot know
which allocations Rust previously observed as raw pointers; reconciling it
without restricting cross-boundary allocations would require avoiding `poison`
on freed pointers (for example, keeping equality, branching, and hashing
defined while retaining UB on operations such as dereference, `inbounds`
arithmetic, and pointer subtraction, matching Rust and C++26 P2434).

## Ordering of user-supplied effects and implied return effects

-   **Status:** decided _(Resolution on 2025-11-04)_
-   **Units:** [safety_40](../units/safety_40_catalog.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2025-11-04 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.wr74efd6jnq4),
    [#ownership-transfer-effects-mix-versus-move](#ownership-transfer-effects-mix-versus-move)

### Problem

Composing safety effects can be order-dependent: a function taking a `var x: T`
parameter (such as `Box(U)`) has an implied destruction effect on `x` when the
function returns, whereas returning `~x` transfers ownership of `^x.owned` to
the return so owned memory survives. How should user-supplied effects on a
function signature compose with each other and with implied return effects?

### Options considered

Recorded in the
[2025-11-04 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.wr74efd6jnq4)
(attendees: `josh11b`, `zygoloid`):

1.  **Treat default implied effects as those of an empty body, modified by
    non-empty bodies** (not adopted)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Makes it hard to specify how those implied effects are
        modified when the body is non-empty (`2025-11-04`).
2.  **Ordered list of user-supplied effects** (not adopted)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Goes against the desire to keep the list of effects written
        on a function signature unordered (`2025-11-04`).
3.  **Unordered user-supplied effects all running before implied return
    effects** (adopted)
    -   **Pluses:** Keeps written signature effects unordered while letting
        ownership-transfer / move effects update what remains before `var`
        parameters are destroyed at return, making the effects of consuming,
        moving, and cloning functions more uniform (`2025-11-04`; aligns with
        `safety_39`'s `move(^A, ^B)`).
    -   **Minuses:** Not separately recorded.

### Decision and rationale

Resolution (`2025-11-04`): adopted option 3 -- user-supplied effects written in
a function declaration are unordered and all happen before the implied effects
that occur upon function return (such as destroying `var` parameters).

## Related decisions in other topic files

-   Effect propagation for higher-order functions (effect parameters versus
    `apply_effect`): see
    [erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect](erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect).
-   Generic (place-parameterized) effect parameters versus concrete-place `call`
    constraints: see
    [erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints](erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints).
-   Syntax for generic and restricted effect parameters (decided for `E(^y)`
    parameter placement per
    [2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk)
    and
    [2026-11-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.cackn5dja60k);
    type, application keyword, and exclusion spellings open): see
    [erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).
-   Associated effects on interfaces and generic move invalidation (decided
    `2026-12-24` for destructive `Core.Move` and standard `Core` interfaces;
    non-destructive C++ `T&&` / custom move open): see
    [erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation](erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation).
-   Standard `Core` interface safety design (`Core.ExtReturn`, associated
    `Core.Effect`, and two-tier constraints; decided `2026-12-24`): see
    [erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints](erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints).
-   Definite destruction effect (`destroy` versus `invalidate`) in permissive
    mode: see
    [cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode](cpp_interop_and_permissive_mode.md#definite-destruction-effect-destroy-versus-invalidate-in-permissive-mode).
-   Effects versus types for lifetime-scoped safety properties (decided
    principle per
    [2026-12-04](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)):
    see
    [flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties](flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties).
