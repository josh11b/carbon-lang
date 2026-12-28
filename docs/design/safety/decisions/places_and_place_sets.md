# Places and place sets decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Representing infinite recursive place sets

-   **Status:** decided
-   **Units:**
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [2025-10-06 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.3utc3s2uysh3),
    [Safety Unit No. 19: effect catalog](https://docs.google.com/document/d/1_RemG4UWRir9K5CchAzBtLfJxHdbBo0D3L80mBNqYzY/edit?tab=t.0)

### Problem

Loops iterating through recursive data structures (such as `ListNode` with
`e = e.next`) produce unbounded place sets such as
{`^*n`, `^n->A`, `^n->A.A`, ...}.

### Options considered

1.  **Regular-language place sets**
    -   **Pluses:** Allows loops and conditionals, with `break` and `continue`.
    -   **Minuses:** Approximation that erases the number of iterations and
        which branch was taken for conditionals (`safety_06`). Shape analysis to
        derive a loop's summary/automaton/regular expression is heavyweight,
        especially for developers to understand its limitations (`2025-10-06`).
2.  **Conservative `.any` (`^n->any`)**
    -   **Pluses:** Conservatively includes everything possible.
    -   **Minuses:** Not recorded beyond being conservative.
3.  **Prefix/suffix middle ground (`^A.B.any.(as C).M`, originally sketched as
    `^self.?.(ListNode.A)`)**
    -   **Pluses:** Represents the start (potentially multiple components in the
        common prefix, such as the path prefix upon entering a loop) and an
        ending typed member (`(as C).M`), with `.any.` matching any intermediate
        path segments between them (`safety_06`, `2025-10-06`, Safety Unit
        No. 19).
    -   **Minuses:** Not recorded in `safety_06`.
4.  **Bounded path depth (`2025-10-06`)**
    -   **Pluses:** Limits the analysis to a finite set of objects.
    -   **Minuses:** Loses precision past the depth limit (open question on
        `2025-10-06` whether developers could move subexpressions into variables
        to
        recover precision).

### Decision and rationale

Use option 3 with the `^A.B.any.(as C).M` syntax. The compiler determines a
fixed point automatically, generally using the prefix from the path upon
entering the loop and a suffix of `.(as C).M` (consistent across all elements in
the set). This avoids heavyweight general regular-language shape analysis while
retaining more precision than a bare `.any`.

## Non-singleton place-set assignment appends rather than overwrites

-   **Status:** decided _(recorded as an insight in `safety_06`; open
    follow-up noted below)_
-   **Units:**
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md)

### Problem

When assigning through a non-singleton place set (such as a container or a path
using `.any`, including `^A.B.any.(as C).M`), should the destination place set
be replaced or appended to?

### Options considered

1.  **Replace / remove previous places**
    -   **Pluses:** Valid when assigning a single pointer, whose place set is
        definitely updated.
    -   **Minuses:** For containers and paths with `.any` (including
        `^A.B.any.(as C).M`), only one member of the set is assigned and it is
        unknown which one. Due to uncertainty about both the assigned source and
        which destination is replaced (or whether other sources still reference
        the previous destination), no place can be assumed removed.
2.  **Append without removing existing places**
    -   **Pluses:** Avoids unsoundly removing places that may still be
        referenced.
    -   **Minuses:** Not recorded in `safety_06`.

### Decision and rationale

Append the new place without removing anything (`safety_06`), because of the
source/destination uncertainty above.

Later units changed pointer-assignment modeling:
[safety_24](../units/safety_24_reducing_effects.md) dropped pointer-assignment
effects, [safety_30](../units/safety_30_points-to_and_aliasing.md) replaces
local flow-sensitive place sets on ordinary pointer assignment, and
[safety_39](../units/safety_39_ownership.md) widens or adds by way of
`mix`/`move`.

**Open question from `safety_06`:** Whether to distinguish linked place sets of
a single pointer (or optional pointer, which can only point to a single place
at a time) from a container that can hold multiple members at once.

## Terminology: "place set" versus "place group"

-   **Status:** proposed (#8118)
-   **Units:** [safety_42](../units/safety_42_place_terminology.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md),
    [safety_summit_2025_07](../units/safety_summit_2025_07.md)
-   **Related:**
    [README: Compile-time enforcement](../README.md#compile-time-enforcement),
    [2025-11-03 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.qeqr45nxfm7q),
    [2026-02-18 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.ve4fx5rzox4a),
    [`#naming` on Discord](https://discord.com/channels/655572317891461132/963846118964350976/1484974247917916350)

### Problem

Choosing terminology for a single runtime object location and a compile-time
set of runtime object locations.

### Options considered

1.  **"alias set" / `AliasSet`, "object alias set" / "object place set", and
    "abstract alias set" / "abstract place set"** (placeholder terminology from
    `safety_summit_2025_07`, `safety_33`, `safety_33b`, `safety_34`; replaced
    in `safety_42`)
    -   **Pluses:** Used as a placeholder name from the July 2025 summit until
        semantics settled (`safety_42`).
    -   **Minuses:** "alias set" can be confused with the `alias` declaration
        sometimes used to define them (`safety_42`); "abstract place set" risks
        confusion with abstract classes (`safety_33`, `2026-02-18`).
2.  **"place" and "place set"** (`safety_42`, `README.md`)
    -   "place" specifically replaces "object alias set" / "object place set"
        (representing a single runtime object location); "place set" represents
        a compile-time set of possible places (`safety_42`).
    -   **Pluses:** Avoids confusion with `alias` declarations (`safety_42`).
    -   **Minuses:** Repeated "s" sound; can sound like "play set"
        (`safety_42`).
3.  **"place group"** (`safety_42`, suggested in `#naming`)
    -   **Pluses:** Avoids the repeated "s" sound / sounding like "play set"
        (`safety_42`).
    -   **Minuses:** Not recorded in `safety_42`.
4.  **"region"** (`2025-11-03`, attendees: `burakemir`, `danakj`, `josh11b`)
    -   Raised as a candidate replacement for "alias set", citing both
        Tofte–Talpin region-based memory management and more recent papers using
        "regions" loosely for "groups of objects".
    -   **Pluses:** Established literature term for groups of objects
        (`2025-11-03`).
    -   **Minuses:** Used inconsistently across the literature; attendees
        deferred renaming until semantics were pinned down (`2025-11-03`).

### Decision and rationale

`safety_42` replaced "alias set" and "object alias set" with "place" and
"place set" (avoiding confusion with `alias` declarations), and proposal #8118
adopted "place set" (`README.md`). Rationale for preferring "place set" over
"place group" was not recorded in `safety_42`. Remaining open naming questions:
shortening "place set parameters" to "place parameters" or "places parameters"
(`safety_42`), avoiding "abstract place set" collision with abstract classes
(`safety_33`, `2026-02-18`), and names for untyped versus typed/deduced place
sets, the place part, and the mutability aspect (`safety_33`).

## Place-set parameters as part of types versus layered annotations

-   **Status:** decided _(2025-12-04)_
-   **Units:**
    [safety_28](../units/safety_28_type_equality_and_place_sets.md)
-   **Related:**
    [2025-12-01 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.r4he4drtdgtx),
    [2025-12-02 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.ss4ddytvtu1v),
    [2025-12-03 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zfoeypvogeq)

### Problem

Whether place-set parameters should be part of types (affecting type equality)
or live as an annotation / higher layer on top of types (such as expression
forms, `impl`-body effects, or facet/refinement types), and how local variables
infer place-set arguments when passed to constrained generics.

### Options considered

1.  **Place sets are part of types (`C(^A) != C(^B)` when `^A != ^B`)**
    (`safety_28`, `2025-12-01`, `2025-12-02`)
    -   Preserves canonical constant-id type equality; friction is mitigated by
        local expansion on calls and union-deduction (including
        `DeduceSame[T: type](_: T, _: T)` deducing `T = ^(A, B) i32*`, subject
        to invariance rules in
        [safety_30](../units/safety_30_points-to_and_aliasing.md) and
        [safety_33](../units/safety_33_place_set_parameter_declarations.md)).
    -   **Pluses:** Needed to replace the `call` effect in generics
        (`safety_28`); when a generic interface method returns `Self` (such as
        `interface J(T: type) { fn F(self) -> Self; }`), knowing return type
        equals input type preserves place sets without extra constraints
        (`2025-12-02`).
    -   **Minuses:** Concern about friction as types become unwieldy
        (`safety_28`, `2025-12-03`).
2.  **Place sets in expression forms, `impl` effects, or facet/refinement types
    on top of types** (`safety_28`, `2025-12-01`, `2025-12-02`, `2025-12-03`)
    -   `2025-12-01` explored putting place-set values in expression forms
        (using form conversion `A1'` rather than type conversion); `2025-12-02`
        examined declaring place-set effects inside `impl` bodies (not used for
        `impl` lookup); `2025-12-03` explored associated compile-time place-set
        fields and refinement types (unifying `const`, `partial`,
        `MaybeUnformed`, and place-set constraints).
    -   **Pluses:** Keeps the declared type simple (such as `Pair`), decouples
        type checking from place-set checking (toolchain already has one form
        per expression, `2025-12-01`); matches the ergonomic pressure hierarchy
        where brevity matters most on types, less on constraints, and least on
        `impl`s, avoiding multiplying types (`chandlerc`, `2025-12-03`).
    -   **Minuses:** Prevents specializing on place sets unless explicitly
        parameterized (`2025-12-01`); under `impl`-body effects, generic calls
        like `p.(J(T).F)()` have unknown place-set effects and must
        conservatively smoosh place sets unless callers write explicit `where`
        effect constraints (`2025-12-02`); place sets cannot be both
        flow-sensitive and an input to type checking (`2025-12-01`).

**Local place-set inference options (`2025-12-01`, attendees: `chandlerc`,
`josh11b`, `zygoloid`):** When calling `G[T: I](x)` on
`var x: Pair = {.p = &p, .q = &q}` where `impl` requires `Pair|^X, ^X|`:

-   **`A1` / `A1'`:** Infer `|^p, ^q|` and implicitly widen/convert at the call
    (`A1` type conversion; `A1'` form conversion).
-   **`A2`:** Infer `|^p, ^q|` and reject the call unless `x` is explicitly
    cast.
-   **`B1` (rejected):** Retroactively infer `|^p + ^q, ^p + ^q|` at `x`'s
    declaration using knowledge of future statements -- rejected as a violation
    of information accumulation.
-   **`B2` / `B3`:** Flow-sensitively change `x`'s type (`B2`) or widen the
    contents of its place-set arguments (`B3`) at the call.
-   **`C` (rejected):** Require explicit place-set arguments on local `var x` --
    rejected as too verbose.

### Decision and rationale

Adopted option 1 (`safety_28`, 2025-12-04), because making place sets part of
types is needed to replace the `call` effect in generics.

## Place-set type equality rules

-   **Status:** decided _(2026-12-14)_
-   **Units:**
    [safety_28](../units/safety_28_type_equality_and_place_sets.md)
-   **Related:**
    [#place-set-parameters-as-part-of-types-versus-layered-annotations](#place-set-parameters-as-part-of-types-versus-layered-annotations),
    [#wideningunion-versus-flow-sensitive-type-identity](#wideningunion-versus-flow-sensitive-type-identity),
    [places.md](../places.md#type-equality)

### Problem

Given that place-set parameters are part of types, when are two types differing
only in their place-set arguments (such as `C(^X)` and `C(^Y)`) considered equal
-- specifically, whether scope facts, `[[may_overlap]]`, mutual `[[<=]]`, or
flow-sensitive facts can equate them.

### Options considered

1.  **Simplification-based equality** (`2026-12-14`, adopted)
    -   Two types differing only in place-set arguments are equal if and only if
        those arguments simplify to the same place-set expression under:
        syntactic equivalences (`^p->f` and `^(*p).f`, class-member shorthand
        `^Elts` and `^self.Elts`, projection-list expansion `^pair.(a, b)` and
        `^(pair.a, pair.b)`), set-union and qualifier identities (order,
        grouping, duplicates, empty elements `^(A, none) == ^A` and
        `^(A, const none) == const ^A` in non-empty unions, and union qualifier
        normalization), projection
        distribution over unions (`^(A, B).f` and `^(A.f, B.f)`), `.any`
        idempotence (`^A.any.any` and `^A.any`), `alias` and associated
        place-set expansion, and any future `[[^A == ^B]]` equality rewrite
        constraints.
    -   Distinct place-set parameters stay distinct types even when
        `[[may_overlap(^X, ^Y)]]`, mutual `[[^X <= ^Y, ^Y <= ^X]]`, or
        flow-sensitive facts relate them; those facts instead govern aliasing,
        implicit widening, and safety checking.
    -   **Pluses:** Keeps `[[may_overlap]]`, mutual `[[<=]]`, and flow-sensitive
        facts out of type equality and `impl` selection, and specifies the rule
        at the language level rather than in terms of a toolchain's internal
        constant-ID representation.
    -   **Minuses:** Not separately recorded.
2.  **Scope-fact equivalence** (`safety_28`, "Type equality and
    constraints/facts"; not adopted)
    -   Treat `C(^X)` and `C(^Y)` as equal whenever facts or constraints in
        scope (including flow-inferred facts or mutual `[[<=]]`) show `^X` and
        `^Y` equivalent.
    -   **Pluses:** Not separately recorded beyond matching semantic equivalence
        under constraints.
    -   **Minuses:** Conflicts with deferring `[[^A == ^B]]` constraints and
        with keeping `[[may_overlap]]`, mutual `[[<=]]`, and flow-sensitive
        facts out of type equality and `impl` selection.

### Decision and rationale

Adopted option 1 (`2026-12-14`) in [places.md](../places.md#type-equality), also
removing the implementation-specific "canonical constant ID" phrasing so the
language specification supports alternative toolchain implementations without
exposing internal representation details. (Note: `safety_28`'s older "Type
equality and constraints/facts" text has not yet been updated to match.)

### Agent analysis

Prototype-compiler and agent review (`2026-12-14`) identified the contradiction
in [places.md](../places.md#type-equality) between canonical constant-ID
equality and `safety_28`'s present-tense scope-fact equivalence sentence, and
noted that `[[may_overlap(^X, ^Y)]]` was omitted from the equal-versus-disjoint
framing. That review proposed canonicalizing set-union identities, `alias`
expansion, and future `[[^A == ^B]]` rewrites while excluding mutual `[[<=]]`,
`[[may_overlap]]`, and flow facts; human review adopted those rules and replaced
the toolchain-specific "canonical constant ID" wording with language-level
simplification rules. A Step 6 audit (`2026-12-28`) corrected the algebraic
contradiction in `^(A, const none)` (previously listed as simplifying to `^A`
despite `const ^(A, B) == ^(const A, B)`) so `^(A, const none)` simplifies to
`const ^A`, keeping covariant `array(const (^a i32*)*, 0)` deduction aligned
between the typecheck pass and flow-check pass.

## Implicit class `PlaceSet` parameter versus explicit class place-set parameters

-   **Status:** proposed (#8118)
-   **Units:**
    [safety_summit_2025_07](../units/safety_summit_2025_07.md),
    [safety_28](../units/safety_28_type_equality_and_place_sets.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#ante-inspired-rust-like-model-with-non-exclusive-mutable-borrows)

### Problem

Whether every class should have an implicit `PlaceSet` parameter representing
the storage location of the `var` holding it, or whether classes only take
explicit place-set parameters for external references while a `var`'s own place
and field sub-places (`^c`, `^c.d`, `^c.e`) come from the binding where the
object lives.

### Options considered

1.  **Implicit `PlaceSet` parameter on every class** (`safety_summit_2025_07`,
    Model 1)
    -   Every class has an implicit `PlaceSet` parameter `A` for the `var` it is
        stored in, with each `var` field receiving `A.field` (`{a.field forall a
        in A}`), while pointer members carry their own independent `PlaceSet`.
    -   **Pluses / Minuses:** Not separately enumerated beyond establishing
        field sub-place non-overlap (`c.d` versus `c.e`) and parent aliasing
        (`c` with `c.d`/`c.e`).
2.  **Explicit class place-set parameters only; object storage place comes from
    the `var` / `ref` binding** (`safety_28`, `safety_33`, proposal #8118)
    -   Classes without external pointers take no place-set parameters; field
        sub-places (`^c.d`, `^c.e`) are derived from the object's place `^c`
        rather than a parameter on the class type.
    -   **Pluses / Minuses:** Not separately contrasted in `safety_28` (follows
        from separating object places from external place-set parameters in
        Model 3).

### Decision and rationale

Adopted option 2 with Model 3 (`safety_28`, `safety_33`, proposal #8118).

## Widening/union versus flow-sensitive type identity

-   **Status:** proposed (#8118)
-   **Units:**
    [safety_28](../units/safety_28_type_equality_and_place_sets.md)
-   **Related:**
    [proposal #8118](/proposals/p008118-memory-safety-intro.md#safety-effects-model-with-flow-sensitive-checking)

### Problem

When flow-sensitive facts differ across program points (such as branches and
loops), whether place-set parameters on types should be widened to match static
types or whether type identity itself should become flow-sensitive (`safety_28`,
appended `[bqe]` notes).

### Options considered

1.  **Widen / abstract facts (for example, union) to match declared types**
    (like lifetime parameters in Rust)
    -   **Pluses / Minuses:** Not separately enumerated in the `[bqe]` note.
2.  **Tolerate differences directly**
    -   **Pluses:** Not recorded in the `[bqe]` note.
    -   **Minuses:** Makes type identity / equality flow-sensitive (`safety_28`,
        conflicting with keeping flow-sensitive state out of `impl` selection
        per `p008118`).

### Decision and rationale

Option 1 aligns with proposal #8118's separation of flow-sensitive state from
type-system decisions; option 2 was not adopted.

## Separate declaration and definition of place sets

-   **Status:** decided
-   **Units:** [safety_46](../units/safety_46_place_set_members_of_types.md),
    [safety_35](../units/safety_35_place_set_associated_constants.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_55](../units/safety_55_globals.md)
-   **Related:**
    [2026-01-06 to 2026-01-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg),
    [2026-01-29 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.ud1ozxda9n7s),
    [2026-03-30 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.avj550ies5c),
    [2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
    [2026-10-22 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9eptfv44ad5),
    [#8344: Place set declaration and definition syntax in scopes](https://github.com/carbon-language/carbon-lang/issues/8344)

### Problem

When public member place sets are defined with `alias ^A = ^(x, y);`, private
fields must be declared before the public place sets and before the public
methods that reference them, and pointer fields cannot reference fields declared
later (`safety_46`). Similarly, inside a function body, a pointer may need to be
declared before all local variables it will later point to (for example, inside
a loop).

### Options considered

1.  **Inline `alias ^A = ^(x, y);` after referenced fields** (`safety_46`,
    "Instead of")
    -   **Pluses:** Determines the place set's type automatically from the
        referenced fields (or untyped if field types differ).
    -   **Minuses:** Forces private fields before public place sets and public
        methods; requires pointer fields to be declared after the variables
        they point to, which may be undesirable for layout or cyclic
        dependencies.
2.  **Forward declaration with `let ^A [of T];` and membership by way of
    `^A var`** (`safety_46`, "Proposal: Separate declaration and definition of
    place sets" and 2026-04-02 update)
    -   **Pluses:** Lets a class's public API appear first without referencing
        private implementation details (enabling the ordering style: public
        place sets/fields, public methods, private place sets/fields, private
        methods); keeps public place-set names opaque and distinct from private
        field names so implementation details can change (`2026-03-30`); allows
        pointer fields to reference later fields; allows forward-declaring a
        local place set in a function body so pointers can be declared without
        relying on flow-sensitive place sets.
    -   **Minuses / open syntax note:** On `2026-10-22` (`josh11b`, `danakj`),
        noted that forward-declaring a place set and later adding members
        expresses a "contains" relationship rather than `alias`'s "equals"
        relationship, leaving room for a more uniform syntax between attaching
        fields and attaching `owned` place sets (tracked in
        [#8344](https://github.com/carbon-language/carbon-lang/issues/8344)).
3.  **Inline `alias ^fields =` ... before referenced fields, evaluating its
    right-hand side at the class's `}` (like a method body)** (`safety_31`)
    -   **Pluses:** Allows `alias ^fields =` to precede referenced fields.
    -   **Minuses:** Types are known only later, preventing `^fields.foo` in
        method signatures (`safety_31`).

**Public-only place sets in public signatures (`2026-01-29`, `2026-03-30`):**

-   `2026-01-29` (`josh11b`, `danakj`) considered allowing public methods to
    return private place sets (by analogy to returning the value of a private
    field, which a caller can bind to a variable without naming the private
    field, `danakj`), noting that a public name is still needed once a caller
    stores the returned pointer in a field of another type that references the
    containing type (`josh11b`).
-   `2026-03-30` (`danakj`, `josh11b`) concluded that public methods should only
    reference public place-set names in effects and returns because callers need
    to repeat those place-set names when repeating effects or return signatures,
    and public place sets should stay opaque so private field names can change.

### Decision and rationale

Adopted option 2 (`safety_46`), together with requiring that public functions
only mention public place sets, for the API-ordering, layout, and
local-declaration reasons recorded above (with cyclic membership subsequently
disallowed; see
[#acyclicity-of-forward-declared-place-sets](#acyclicity-of-forward-declared-place-sets)).

**Destruction-order soundness (`2026-05-26`):** The
[2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd)
(`josh11b`, `danakj`) examined whether forward-declared place sets could break
reverse-order destruction (for example, an earlier field of type `C(^B)` whose
destructor uses `^B` followed by a field in `^B`, or a global pointer naming a
forward-declared place defined later) and confirmed they remain sound:
destroying the later field or global invalidates `^B`, so safety checking
rejects any subsequent destructor or use touching `^B` (unless the destructor
states that it does not touch `^B`). Whether globals are destroyed at all
remains open.

## Acyclicity of forward-declared place sets

-   **Status:** decided _(extended to flow-sensitive place-set updates)_
-   **Units:** [safety_46](../units/safety_46_place_set_members_of_types.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_28](../units/safety_28_type_equality_and_place_sets.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [2026-05-18 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5),
    [2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
    [#separate-declaration-and-definition-of-place-sets](#separate-declaration-and-definition-of-place-sets),
    [ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles](ownership.md#forbidding-ownership-cycles-versus-unique-ownership-allowing-cycles),
    [ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters)

### Problem

`safety_52` ("Smart pointer destruction cycles") and the
[2026-05-18 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5)
(for `buf`) assumed a variable or field cannot hold an object whose type names
the variable's own place set (or a descendant of it). Four mechanisms can
otherwise create such cycles: unrestricted untyped forward declarations in
`safety_46` (`let ^P; ^P var p: Optional(Rc(C(^P)))`, `let ^B; ^B var b:
buf(C(^B))`, or mutually recursive `^P`/`^Q` declarations); pass-2
flow-sensitive place-set widening in `safety_30` (originally including
expanding `C()` on `Optional(Rc(C()))` to `^p`, expanding `Outer()` to
descendant `^o.x.Elts`, expanding `Core.Buf(Node())` to `^b.Elts.x.Elts`, or
forming a mutual cycle `a <-> b` -- local omission inside `Core.Rc` and
invariant classes was later rejected in the typecheck pass on `2026-12-27`,
leaving local pointers and built-in aggregates covered by flow-sensitive
acyclicity; see
[alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions](alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions));
`move`/`mix` flow-sensitive rewrites (`o1.x.Swap(ref o2.x)` rewriting
`o2: Outer(^o1.x.Elts)` into `Outer(^o2.x.Elts)`); and unowned pointers
targeting an `abstract` place set (`Core.Rc(Outer(^Q), abstract ^Q)`,
`Core.Rc(Core.Buf(Elem), abstract ^G)`, or cross-`abstract` `^G1 -> ^G2` owned
paired with unowned `^G2 -> ^G1`). Inside generic containers (`buf(T)`) or
classes with reverse-order field destructors (`Outer(^P)`), the external
parameter `^P`/`^B` is treated as disjoint from internal fields or erased
(`^b.Elts.erased_external`), so `Move` or `Destroy` can dereference
already-freed or mid-reallocation storage even with read-only destructors.

### Options considered

1.  **Forbid self-containment and non-`unsafe owned` dependency cycles
    (forward-declared, flow-sensitive, `move`/`mix`, and unowned `abstract`)**
    -   Enforce two invariants on every declaration, assignment, join, pass-2
        flow-sensitive expansion, and `move`/`mix` flow-sensitive update:
        (a) no place `x` (including an owned place set such as `^b.Elts`) may
        carry an unowned external place-set argument targeting `x`, an ancestor
        of `x`, or a descendant of `x`; and (b) in the dependency graph over
        variables, forward-declared place sets, `abstract` place sets, and
        (within a class) sibling fields -- with unowned reference edges,
        forward-declared membership edges, and `unsafe owned` `abstract` edges
        -- reject any cycle containing an unowned reference edge or a
        forward-declared membership edge (allowing cycles only when every edge
        is an `unsafe owned` `abstract` edge).
    -   **Pluses:** Most restrictive safe starting point (leaving options 2 and
        3 available as future relaxations if experience demonstrates a need);
        closes forward-declared, flow-sensitive, `move`/`mix`, descendant,
        mutual, and unowned-`abstract` cycle paths under one rule; preserves
        `safety_52`'s and `2026-05-18`'s non-self-referential invariant; avoids
        mid-reallocation and mid-destruction reentrancy hazards; preserves all
        concrete motivating examples in `safety_30`, `safety_46`, `safety_52`,
        and `safety_55` (public API before private fields, layout ordering of
        pointers before targets, earlier flow-sensitive locals pointing to later
        locals, local pointers before loop variables, sibling-field
        self-references, small-string optimization, forward-declared globals,
        and pure `Core.Rc` heap graphs built solely through `unsafe owned`
        `abstract` edges).
    -   **Minuses:** Disallows cyclic unowned-pointer graphs declared with
        forward-declared, flow-sensitive, or `abstract` place sets (such as
        mutually pointing sibling fields or locals
        `^A var a: Node(^B); ^B var b: Node(^A);`, intrusive stack cycles
        `^N var a: ListNode(^N); ^N var b: ListNode(^N);`, single-parameter
        `fn F[^A](a: ^A C(i32, ^A)*, b: ^A i32*)` called on `&c`, or unowned
        back-pointers into `Core.Rc`'s `abstract ^Q`), narrowing `safety_46`'s
        original mention of cyclic dependencies.
2.  **Forbid cycles only through owned place sets or containers**
    -   Allow flat cyclic unowned-pointer graphs with forward-declared place
        sets, while forbidding cycles passing through an `owned` place set or
        container (or forbidding overlap between `^self` and
        `^self.Elts.erased_external` on container `Move`/`Destroy`).
    -   **Pluses:** Supports cyclic unowned-pointer sibling and stack graphs
        when destructors are trivial (or if destruction invalidates `^self`
        before running the destructor body).
    -   **Minuses:** More complex rule; still requires handling mid-destruction
        reentrancy through cyclic unowned pointers when destructors are
        non-trivial.
3.  **Allow unrestricted cyclic forward-declared place sets**
    -   Keep `safety_46` unrestricted, rely on `invalidate` plus non-overlap
        instead of declaration-order impossibility in `safety_52`, and forbid
        `^self` / `^self.Elts.erased_external` overlap on container operations
        (or maintain container reentrancy invariants such as varying `buf` size
        during moves, as raised on `2026-05-18`).
    -   **Pluses:** Maximum expressivity for forward-declared place sets.
    -   **Minuses:** Requires additional overlap or reentrancy rules across
        containers (`buf`, `Box`, `Rc`) and destructors.

### Decision and rationale

Adopted option 1 (`2026-12-13`) as the most restrictive safe option, preserving
options 2 and 3 as future relaxations if experience deems them necessary.

### Agent analysis

Agent cross-document auditing (`2026-12-13`) surfaced the conflict between
unrestricted forward-declared or flow-sensitive cycles (`safety_46`,
`safety_30`, `safety_28`) and the non-self-referential invariant assumed by
`safety_52` and `2026-05-18`. That audit enumerated all four cycle-forming paths
above (untyped forward declarations, pass-2 widening, `move`/`mix` rewrites, and
unowned pointers targeting `abstract ^Q` such as `Core.Rc(Outer(^Q), abstract
^Q)` and cross-`abstract` cycles) and framed options 1 through 3; human review
adopted option 1 and extended the rule across `places.md`, `alias_tracking.md`,
`single_ownership.md`, `multiple_ownership.md`, and `test_cases.md`.

## Interface associated place-set constants and containment

-   **Status:** decided _(core model in `safety_35` -- instance-associated and
    bounded by `^self.any` or interface arguments; `2026-12-27` `josh11b`
    resolved Open Q2 with direct substitution matching copy-depth immutability
    and postponed Open Q3 `^eternal` out of Layer 1; two follow-up questions
    remain open)_
-   **Units:**
    [safety_35](../units/safety_35_place_set_associated_constants.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [2026-02-19 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)

### Problem

How interfaces declare associated place-set constants, whether they are
projected from the receiver instance or only from the implementing type, what
`impl`s may bind them to while keeping generic checking sound when concrete
external place sets are erased, and how a const-preserving associated place set
(`let ^Elts of T;`) behaves when instantiated with views versus owners under
`const ref self` versus `ref self`.

### Options considered

1.  **Instance-associated place sets (`^self.Elts` / `^x.(I.Elts)`), declared
    with `let ^<id> [const | mutable] [of <type>];` and bounded by `^self.any`
    or interface arguments** (`safety_35`, `safety_33b`)
    -   `^self.any` is the union of `^self`, `^self.fields.any`,
        `^self.owned.any`, and `^self.erased_external.any`.
    -   **Pluses:** Ensures generic return checking (`safety_33b`) is sound both
        when an `impl` binds to an external place set (`Slice(^A)`) and when it
        binds to `^self`, `^self.fields`, or `^self.owned` with multiple
        instances `x: T`, `y: T` in scope.
    -   **Minuses / open points:** Cross-instance overlap (`disjoint`/`owned`
        annotations) and exact surface syntax / `dyn` compatibility remain open.
2.  **Purely type-level associated place-set constants (`^T.impl(I.B)`)**
    (earlier `safety_33b` sketch; evaluated `2026-12-12`)
    -   **Pluses:** Simpler projection syntax when an `impl` only references
        type-level external place sets such as `Slice(^A)`.
    -   **Minuses:** Unsound when an `impl` binds to `^self`, `^self.fields`, or
        `^self.owned` and two instances `x: T`, `y: T` exist in scope, because
        `y`'s return place set would match `^T.impl(I.B)` and convert to
        `^x.any`. (By contrast, declaring `let ^Target` outside a named
        constraint's `require forall [^S` ...`]` clause is structurally
        non-`^self`-dependent and safely type-level because `val Self -> ref
        Result` cannot reference `^self` or single-owned `^self.owned`.)
3.  **Open Q2 instantiation rule for const-preserving `let ^Elts of T;`
    (`2026-12-27`, `josh11b`):**
    -   _Rule A (direct substitution, adopted):_ Substituting `^self = ^c`
        directly into the `impl`'s binding makes owners (`where ^Elts =
        ^self.Elts`) inherit `^c`'s mutability while views (`where ^Elts = ^A`)
        keep `^A`'s own mutability (an always-const `^B ref cms: Core.Slice(^x
        i32)` with `[^B const]` stays mutable `^x`; `Core.Slice(const ^e i32)`
        and `Core.Str()` stay always-const `const ^e`), matching copy-depth
        immutability. Inside a checked generic body, `^c.(I.Elts)` stays
        const-preserving in both directions (neither promoted to mutable on
        mutable `^c` nor degraded to always-const on `[^A const]`).
        -   **Pluses:** Matches copy-depth immutability uniformly for owners and
            views; no extra `const` propagation surprises on shallow views;
            sound across both mutable and `[^A const]` generic callers.
        -   **Minuses:** A generic caller with an always-const `[^A const]`
            receiver `^A ref c: C` cannot assume `^c.(I.Elts)` is always-const
            when calling callbacks across an active immutable borrow of
            `c.Front()`.
    -   _Rule B (intersect `^c` and `^Elts` mutability, rejected):_ Downgrades
        `^c.(I.Elts)` to always-const whenever `^c` is always-const, even for
        views (making an always-const `^B ref cms: Core.Slice(^x i32)`
        always-const).
        -   **Pluses:** Guarantees an always-const receiver `c: C` never yields
            mutable access through `^c.(I.Elts)`.
        -   **Minuses:** Contradicts copy-depth immutability on views (diverging
            from concrete `cms.Ref(0)`).

### Decision and rationale

Adopted option 1 (`2026-12-12` human review, reconciling `safety_35`,
`safety_33b`, and `safety_40`) and option 3 Rule A (`2026-12-27`, `josh11b`):

-   Interface associated place-set constants are tied to the receiver instance
    rather than only the type, and `impl` bindings are restricted to `^self.any`
    or arguments to the interface itself.
-   Named constraints may declare a type-level (non-`^self`-dependent)
    associated place set `let ^Target` outside `require forall [^S` ...`]`,
    deduced to the exact minimal place set under `implicit_from` covariance.
-   Instantiating a const-preserving `^c.(I.Elts)` substitutes `^self = ^c`
    directly into the `impl`'s binding (matching copy-depth immutability), while
    inside a checked generic body `^c.(I.Elts)` stays const-preserving in both
    directions (neither promoted to mutable on mutable `^c` nor degraded to
    always-const on `[^A const]`).

Two follow-up questions remain open in
[safety_35](../units/safety_35_place_set_associated_constants.md#open-questions)
(Open Q2 resolved `2026-12-27`; Open Q3 `^eternal` postponed out of Layer 1 on
`2026-12-27`, `josh11b`, into
[places.md#future-work](../places.md#future-work)):

1.  Cross-instance overlap and whether interfaces or generic bounds can specify
    `disjoint` or `owned` guarantees on associated place sets.
2.  Exact surface syntax for receiver projection, `impl` binding, generic
    `where` constraints, and `dyn` compatibility.

### Agent analysis

-   **Instance association and open follow-ups (`2026-12-12`):** `safety_35`
    originally carried a `FIXME` without enumerating alternatives. Agent
    analysis surfaced the two-instance (`x: T`, `y: T`) soundness counterexample
    against purely type-level `^T.impl(I.B)` and enumerated the four open
    follow-up questions above; human review confirmed instance association and
    kept the four open questions in `safety_35` and [places.md](../places.md).
-   **Type-level `C(^Self.Elts)` in `higher_order_functions.md`
    (`2026-12-15`):** Agent conflict auditing caught that
    [higher_order_functions.md](../higher_order_functions.md#extension-interface-effects-and-associated-effects)
    wrote `impl Core.Buf(i32) as I where .I1 = C(^Self.Elts)`, which would
    equate distinct instances `u1.F()` and `u2.F()` under an unparameterized
    associated type `U.I1` and permit heap use-after-free when `u2` is
    destroyed. `higher_order_functions.md` was updated to mark that snippet as
    placeholder shorthand that must remain instance-scoped, pending the open
    choice between place-parameterized associated types and interface place-set
    parameters.
-   **`shared` containment on non-`shared` associated place sets
    (`2026-12-26`):** Synced
    [places.md](../places.md#associated-place-set-constants) and
    [test_cases.md](../test_cases.md#16-deduced-place-set-promotion-omitted-const-in-non-writable-parameters-and-qualifier-only-any-narrowing)
    with `shared` / non-`shared` mutual exclusivity so an `impl` cannot bind a
    non-`shared` associated place set (mutable, const-preserving, or
    always-const) to a `shared` place set such as `Core.Arc`'s `shared ^Q`
    (any opt-in `shared` associated place-set form stays deferred to `P17`
    alongside Gaps `#14` and `#66`).

## Const-West syntax and tuple unions versus pipes and plus

-   **Status:** decided _(open sub-questions noted below)_
-   **Units:**
    [safety_32](../units/safety_32_place_set_argument_syntax.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_24](../units/safety_24_reducing_effects.md)
-   **Related:**
    [2025-12-01 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.r4he4drtdgtx),
    [2026-01-07 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.7q4mbviescdu),
    [2026-01-08 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.xq8k1d4m1jyk),
    [2026-01-12 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq),
    [2026-01-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z),
    [2026-01-29 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1),
    [2026-12-16 `#syntax` discussion](https://discord.com/channels/655572317891461132/709488742942900284/1582799210770726993),
    [2026-12-16 `#syntax` dotted-path discussion](https://discord.com/channels/655572317891461132/709488742942900284/1582842618050511102)
    (refined `2026-12-17` in `#syntax`),
    [#8347: Keywords for place-set expressions](https://github.com/carbon-language/carbon-lang/issues/8347)

### Problem

Choosing a concrete syntax for place-set arguments and unions to replace the
placeholder `|`...`|` pipe and `^A + ^B` notation introduced in `safety_24` and
`safety_30`.

### Options considered

1.  **`|`...`|` pipe syntax and `^A + ^B` unions** (`safety_24`, `safety_30`;
    rejected)
    -   **Pluses:** Visually separates place-set arguments and parameters (good
        for exposition) and allows them to be optional (`safety_32`).
    -   **Minuses:** Had not gained favor from leads (`safety_32`); does not
        nest well (for example, a slice of a slice associates much more clearly
        inside parentheses, `chandlerc`, `2026-01-12`); `MyType|^A|` without a
        space precludes an infix `|` operator (`2025-12-01`).
2.  **`const` West prefix syntax (`[const] [^<expr>] [<type>] *`,
    `[const] [^<expr>] ref`, `-> [^<expr>] val`) and `^(A, B)` tuple unions**
    (`safety_32`, `2026-01-08`, `2026-01-20`; adopted, refined `2026-12-14`,
    `2026-12-16`, and `2026-12-17` below)
    -   Place-set names share the scope's single namespace (`^A` introduces a
        notional object `A`), and `^` was originally sketched as a prefix
        operator over ordinary expressions (so `^(A, B)` is an ordinary tuple
        expression of notional objects, with special member names such as `.any`
        parsed in name paths and rejected outside `^` expressions during
        checking).
    -   Type compatibility for `^A T` / `^A ref x: T` allows same type, adapter
        conversions, derived-to-base plus adapter, or base-to-derived plus
        adapter (rejecting unrelated types or sibling derived types; refined on
        `2026-12-18` to separate place-set compatibility from value/pointer
        conversions -- see
        [#separating-place-set-type-compatibility-from-pointer-and-reference-conversions](#separating-place-set-type-compatibility-from-pointer-and-reference-conversions)).
    -   **Pluses:** Separates safety annotations from the rest of the type (so
        skipping them leaves `i32*` together, `2026-01-08`); concise (minimal
        extra punctuation; `chandlerc` liked omitting the space in `const^A` on
        `2026-01-08`); `const ref` matches verbal "const reference"; looks
        largely like C++ (and C++ "`const` West" when place sets are omitted).
    -   **Minuses / constraints:** Safety tokens must be lexically distinguished
        from adjacent type expressions (preventing `^A + ^B` due to `+`);
        requires replacing `^` for binary negation (bit-flip) and likely
        bit-xor.
3.  **`<type> <place-set> *` (`x: i32 const ^A*`, `ref x: i32 const ^A`)**
    (`2026-01-08`, attendees: `josh11b`, `zygoloid`, `chandlerc`; initially
    preferred by `zygoloid`; not adopted)
    -   **Pluses:** `const` stays next to the non-mutable type; unambiguous
        without parentheses; place sets can be omitted unambiguously; taking the
        address of `ref x` just appends `*`.
    -   **Minuses:** `*` is hard to find (separated from the type by safety
        annotations); on `ref`, the place set is maximally far from `ref`
        (unlike next to `*`); needs an optional space between `^X` and `*`.
4.  **`<type> * <place-set>` (`x: i32* const ^A`,
    `ref x: (i32* const ^A) ^B`)** (`2026-01-07`, `2026-01-08`; not adopted)
    -   **Minuses:** Reads as if the pointer itself is `const`; `ref x: i32* ^A`
        is ambiguous when one place set is omitted (parenthesizing `i32*` should
        not change meaning for a postfix modifier unless `*` changes between
        binary and unary).
5.  **`ref <place-set> x:` paired with `<type> <place-set> *` or
    `<type> * <place-set>`** (`2026-01-08`; not adopted)
    -   **Pluses:** Avoids option 4's `ref`-of-pointer omission ambiguity and
        option 3's separated `*`.
    -   **Minuses:** Larger edit distance when switching between a pointer
        parameter and a `ref` parameter.
6.  **Prefix `* <place-set> <type>` (`x: * const ^A i32`, with `ref` place set
    after `:` or after `ref`)** (`2026-01-08`; not adopted)
    -   **Pluses:** Unambiguous without parentheses and allows unambiguous
        omission; small edit distance between `ref` and pointer bindings.
    -   **Minuses:** Likely too different from C++; puts safety annotations
        earlier in declarations than desired.
7.  **`<place-set> const <type>*` (`x: ^A const i32*`, `^A const ref x: i32`)**
    (`2026-01-08`; not adopted)
    -   **Pluses:** Skips directly to "`const` West" C++ when ignoring `^A`.
    -   **Minuses:** Uses one extra space compared to `const^A`.

**Other rejected syntax sub-options (`2025-12-01`, `2026-01-07`,
`2026-01-08`):**

-   **`'` sigil instead of `^` (`2026-01-08`):** Rejected because multiple place
    sets in a row would be ambiguous with character literals.
-   **`*`-slot placeholder syntax (`2026-01-07`):** Explicitly rejected forms
    such as `slice(slice(i32, *), *)` and
    `ref p: (i32*, slice(i32, *)) const ^A(^B, ^D)` (as well as trailing stacked
    annotations like `i32** ^A ^B` or `i32** @ ^A ^B` sketched on `2025-12-01`
    and `2026-01-07`).
-   **`const` inside unions (`ref |(const ^A) + (const ^B)|` / `^const(A)`
    versus `const` outside the place set, `2026-01-07`):** Preferred separating
    `const` from the place set so unions do not have to repeat the qualifier on
    every member (noting also that qualifiers depend on form category: `val`
    does not take `const` or `unformed`).

**`^` operand-delimiting options (`2026-12-16` and `2026-12-17` `#syntax` and
offline discussion):**

Because a place-set prefix sits directly before a type expression, parsing `^`
as taking an arbitrary Carbon expression creates two ambiguities:

-   `^A (i32, i32)*`: `(` can be parsed as a function call on `A` rather than as
    a tuple pointee type following `^A`.
-   `^A .T`: `.T` can be parsed as member access `A.T` (because Carbon's fluent
    style permits whitespace and line breaks before `.`) rather than as
    contextual `.Self.T` in a `where` requirement.

Six options were considered:

1.  **Forbid whitespace before `(` in function calls (not function
    declarations)** (offline discussion; not adopted as the `^` rule)
    -   **Pluses:** Improves error recovery after a missing semicolon when the
        next line starts with `(`; space before `(` does not appear in existing
        Carbon call sites (only rarely in function declarations).
    -   **Minuses:** Solves only the `^A (i32, i32)*` call ambiguity, not the
        `^A .T` leading-dot member-access ambiguity. May still be evaluated
        independently for general call parsing, but not as the `^` rule.
2.  **Allow only `^word` (single word, no space) or `^(expr)`** (`2026-12-16`;
    not adopted)
    -   **Pluses:** Simplest operand delimiter; avoids all whitespace and `.`
        ambiguities.
    -   **Minuses:** Forces parentheses on too many common place-set
        expressions, especially `^(A.any)` and `^(A.m)`.
3.  **Parse `^A .T` as `^(A.T)` (requiring `^A (.T)` for contextual lookup) or
    distinguish horizontal versus vertical whitespace** (`2026-12-16`; not
    adopted)
    -   **Minuses:** Contextual `.T` in `where` requirements would be common and
        confusing if absorbed by `^A`; introducing a one-off horizontal versus
        vertical whitespace distinction is undesirable.
4.  **Replace leading-`.` contextual lookup (`.Self`, `.X`) with an explicit
    keyword or sigil (such as `ctx.X`, `_.X`, or requiring `.Self.X`)**
    (`2026-12-16`; not adopted)
    -   **Minuses:** Fluent style still relies on line-breaking before `.`
        (where `.` switches from unqualified to qualified lookup); `_` already
        denotes unnamed/discarded bindings (many distinct `_` bindings can
        coexist in scope), making `_.T` confusing; an explicit context keyword
        adds verbosity.
5.  **No-whitespace dotted path only (`^word(.word)*`, with `->` and numeric
    segments provisional), requiring outer parentheses `^(`...`)` for all other
    operands** (`2026-12-16`; superseded `2026-12-17` by option 6)
    -   **Pluses:** Resolves both `^A (i32, i32)*` and `^A .T` (including across
        line breaks) while keeping common paths such as `^A.any` and `^A.m`
        concise and unparenthesized.
    -   **Minuses:** Still requires outer parentheses around prefix dereference
        (`^(*p)`), type subsets (`^(A.(as T))`), interface projections
        (`^(x.(I.Elts))`), multi-member projections (`^(pair.(a, b))`), and
        projections on unions (`^((A, B).f)`), and duplicates grammar rules
        between unparenthesized paths and parenthesized operands.
6.  **Unary expression with no top-level whitespace** (`2026-12-17` `#syntax`;
    adopted)
    -   The operand of `^` is a Carbon unary expression (the `unary` circle in
        Carbon's
        [expression precedence diagram](/docs/design/expressions/README.md#precedence)
        and above, excluding postfix pointer type `*` so `^A*` and `^(A, B)*`
        remain pointer types) with **no top-level whitespace** anywhere in
        `place-expr` (no whitespace after `^` or between any two top-level
        tokens outside grouping delimiters `(`...`)` and `[`...`]`; ordinary
        whitespace and operator-fixity rules apply inside grouping delimiters).
    -   **Pluses:** Resolves both `^A (i32, i32)*` and `^A .T` (including across
        line breaks) with one unified rule; keeps `^p->any`, `^return.0`,
        `^*p`, `^A.(as T)`, `^x.(I.Elts)`, `^pair.(a, b)`, and `^(A, B).f`
        unparenthesized; rejects unreadable whitespace-containing constructs
        such as `^each x each T*` (requiring `^(each x) each T*`); aligns `^`
        directly with Carbon's existing unary expression grammar rather than
        inventing a separate dotted-path sub-grammar.
    -   **Minuses:** Uses top-level whitespace sensitivity to terminate `^`'s
        operand (for example, `^(A, B).f` attaches `.f` while `^(A, B) .T*`
        splits before `.T*`, and `^A(i32, i32)*` without a space parses as a
        call inside `^` rather than a tuple pointee type).

### Decision and rationale

Adopted option 2 (`safety_32`). Named place sets on value bindings are
disallowed (`safety_33`), though bare `^` is allowed on `val` parameters for
deep non-overlap (see
[alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations](alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations)).

Human review on `2026-12-14` and the `2026-12-16` / `2026-12-17` `#syntax`
discussions refined the grammar and keyword rules in
[places.md](../places.md#prefix-const-and--syntax) and
[places.md](../places.md#single-namespace-and-unions):

-   **Ordered type prefixes (`2026-12-14`):** `[shared | const] [<place-expr>]`
    (with bare disjoint `^` also allowed in parameter positions when followed by
    whitespace or a closing bracket or separator, and
    `[abstract] [const | shared] <place-expr>` in non-pointer place-set argument
    positions) parses as an ordered type-prefix sequence binding tighter than
    postfix `*`.
-   **`^` operand syntax (`2026-12-17`, refining `2026-12-16`'s dotted-path
    rule):** `^` takes a Carbon unary expression (the `unary` circle and above,
    excluding postfix pointer type `*`) with **no top-level whitespace**
    anywhere in `place-expr` (ordinary whitespace and operator-fixity rules
    apply inside `(`...`)` and `[`...`]`). This confirms unparenthesized `->`
    (`^p->any`, `^p->Elts`), numeric tuple projections (`^return.0`), prefix
    dereference (`^*p`, `^*a.b`), type subsets (`^A.(as T)`,
    `^alloc.Elts.(as T)`), interface projections (`^x.(I.Elts)`), multi-member
    projection lists (`^pair.(a, b)`), and projections on parenthesized unions
    (`^(A, B).f`), while requiring parentheses for unions (`^(A, B)`) and
    expressions containing top-level whitespace (`^(each x)`). Top-level
    whitespace terminates `^`'s operand, keeping `^A (i32, i32)*`, `^A .T*`, and
    `^(A, B) .T*` unambiguous while rejecting `^A. B*`, `^* p`, and
    `^each x each T*`. Postfix `.` and `->` bind tighter than prefix `*`
    (matching Carbon's expression precedence), and `projection-list` requires at
    least two comma-separated paths to disambiguate `^x.(I.Elts)`.
-   **Single namespace (`2026-12-14`):** Introducing `^A` reserves `A` in that
    lexical scope as a notional reference valid only inside `^` expressions (not
    in `typeof(A)` or value expressions).
-   **Global keywords (`2026-12-14`, updated `2026-12-18`, `2026-12-27`):**
    Special place-set roots (`any`, `none`, and initially `eternal`) and special
    projections (`any`, `owned`) are global keywords rather than contextual
    keywords -- consistent with Carbon's rule against contextual keywords --
    resolving as projections only inside `^` while leaving ordinary member
    lookup (with `r#` raw identifiers for colliding names) untouched outside
    `^`. On `2026-12-18`, `.fields`, `.erased_external`, and `.mutable` were
    dropped from surface syntax to keep the language smaller and simpler until a
    demonstrated need arises: `.fields` was unused outside spec prose (`^x`
    already overlaps all fields of `x`, classes can declare named place sets for
    private fields, and requiring a return to be an inline field rather than
    owned storage such as `Core.Box` leaks an implementation detail into method
    contracts), `.erased_external` had no practical surface-code use (erased
    external place sets remain part of `^x.any` and deep non-overlap semantics),
    and `.mutable` had no code or diagnostic uses because mutating effects
    (`invalidate`, `mix`) already filter to mutable owners automatically (note
    `mutable` remains a candidate keyword for place-set parameter and
    declaration modifiers). On `2026-12-27` (`josh11b`), `eternal` was postponed
    out of Layer 1 (`P1`/`P3`) into
    [places.md#future-work](../places.md#future-work) to settle alongside
    `shared` globals and Rust interop (Gap `#49`), leaving `any` and `none` as
    the new global special roots in `P1`.

Open sub-questions: omitting the space before `^` (`const^A`), replacing `^` for
bit-flip / bit-xor (pending
[proposal #8133](https://github.com/carbon-language/carbon-lang/pull/8133); see
[2026-11-12](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.8iwpeulxc8hd)
and
[2026-12-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.t2n1oeayebcy)
discussions), and whether to choose less collision-prone keyword spellings or
distinct syntax such as `^x.^any` (tracked in
[#8347](https://github.com/carbon-language/carbon-lang/issues/8347)).

### Agent analysis

Prototype-compiler and agent verification against the Carbon parser and lexer
(`2026-12-14`, `2026-12-16`, and `2026-12-17`) informed the grammar and keyword
refinements above:

-   **Call ambiguity, non-associative `TypePrefix`, and numeric tuple lexing:**
    Checking `HandleExprInPostfixLoop` (`toolchain/parse/handle_expr.cpp`)
    originally surfaced the `^A (i32, i32)*` / `^B (const ^A i32*)*` call
    ambiguity, and checking `toolchain/parse/precedence.cpp` showed `TypePrefix`
    is non-associative (to reject `const const T`), requiring an ordered prefix
    sequence rather than right-associative `TypePrefix`. Follow-up review on
    `2026-12-14` added `Core`, `Cpp`, and `package` keyword roots, required no
    whitespace after `^` to keep bare `^ (i32, i32)*` unambiguous, and fixed
    `^*p.any` examples to `^p->any` under Carbon's `.` > `*` precedence; the
    `2026-12-16` and `2026-12-17` `#syntax` decisions then superseded the
    restricted-postfix rule with the no-top-level-whitespace unary-expression
    rule to resolve `^A .T` and `^each x` as well. Checking
    `Lexer::CanFormRealLiteral()` (`toolchain/lex/lex.cpp`) confirmed that
    numeric literals immediately following `.` or `->` without whitespace
    already lex as `IntLiteral` tokens rather than `RealLiteral`, so chained
    tuple paths such as `^return.0.1` lex cleanly without lexer changes. Note
    that in Carbon's precedence diagram, `TypePostfix` (`T*`) also feeds into
    the `unary` circle, so `^`'s operand must exclude `TypePostfix` `*` so
    `^A*` and `^(A, B)*` keep `*` as the outer pointer type.
-   **Global keywords and shadowing:** Checking `toolchain/lex/token_kind.def`
    showed that `any`, `none`, `eternal`, `fields`, `erased_external`, `owned`,
    and `mutable` were unreserved (`.fields`, `.erased_external`, and `.mutable`
    projections were subsequently dropped from surface syntax on `2026-12-18`,
    `eternal` was postponed out of Layer 1 on `2026-12-27`, and `mutable`
    remains a parameter/declaration modifier). Agent review
    noted that allowing a local variable or struct field named `any` to shadow
    `^any` or `.any` inside `^` is a soundness hazard (silently narrowing
    `invalidate(^x.any)`), and flagged notional `A` escaping into `typeof(A)` or
    value expressions. Human review chose global keywords over contextual
    keywords to match Carbon's keyword policy and added the open question on
    alternative spellings or `^x.^any`.

## Restricting `^A.mutable` to safety-effect expressions

-   **Status:** superseded _(2026-12-18 -- `.mutable` projection dropped from
    surface syntax)_
-   **Units:** [safety_40](../units/safety_40_catalog.md),
    [safety_32](../units/safety_32_place_set_argument_syntax.md)
-   **Related:**
    [#const-west-syntax-and-tuple-unions-versus-pipes-and-plus](#const-west-syntax-and-tuple-unions-versus-pipes-and-plus),
    [places.md](../places.md#terminology),
    [places.md](../places.md#single-namespace-and-unions)

### Problem

Whether `^A.mutable` (the subset of mutable places in `^A`, used in expressions
such as `invalidate(^any.mutable.owned)`) is valid only in safety-effect
expressions or also in pointer, reference, and other type expressions (such as
`fn G[^A](p: ^A.mutable i32*)`).

### Options considered

1.  **Restrict `^A.mutable` to safety-effect expressions** (`2026-12-14`,
    adopted)
    -   Valid only in safety-effect expressions, where it filters individual
        constituents before forming a union's view qualifier. Invalid in
        pointer, reference, and other type expressions (such as
        `^A.mutable i32*`).
    -   **Pluses:** Consistent with a place-set union in a type carrying a
        single combined mutability qualifier (always-const if either constituent
        is always-const; const-preserving for mutable union const-preserving).
    -   **Minuses:** Not separately recorded.
2.  **Allow `^A.mutable` in pointer and reference types** (`2026-12-14`, not
    adopted)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** Would require defining per-constituent semantics when `^A`
        is always-const or const-preserving, conflicting with types carrying a
        single combined mutability qualifier on place-set unions.

### Decision and rationale

Adopted option 1 (`2026-12-14`) in [places.md](../places.md#terminology) and
[places.md](../places.md#single-namespace-and-unions), because a place-set union
in a type carries a single combined mutability qualifier.

**Superseded (`2026-12-18`):** Dropped the `.mutable` projection from surface
syntax entirely to keep place-set syntax smaller and simpler until a
demonstrated need arises -- mutating effects (`invalidate`, `mix`) already
filter to mutable owners automatically, and neither source code nor compiler
diagnostics required writing `^A.mutable`.

### Agent analysis

Prototype-compiler and agent review (`2026-12-14`) flagged that `places.md`
defined `^A.mutable` without stating whether pointer or reference types such as
`fn G[^A](p: ^A.mutable i32*)` are allowed, noting that permitting `.mutable` in
type expressions conflicts with place-set unions carrying a single combined
mutability qualifier. Human review adopted restricting `.mutable` strictly to
safety-effect expressions.

## Single `^default` eliminating `^mutable_default`

-   **Status:** decided
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_32](../units/safety_32_place_set_argument_syntax.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_40](../units/safety_40_catalog.md),
    [safety_42](../units/safety_42_place_terminology.md)
-   **Related:**
    [2026-01-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z),
    [2026-02-04 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o),
    [2026-02-10 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.b1zq5ir8exkn),
    [2026-02-19 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)

### Problem

How to allow mixing `const` and mutable parameters in the same default or named
place set (for example, calling `fn F(const ref x: i32, ref y: i32)` with one
`const` and one mutable argument) without duplicate default place sets.

### Options considered

1.  **Separate const-preserving `^default` containing `^mutable_default`**
    (`safety_31`, renamed from `^default` following the
    [2026-01-20 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z);
    `^const_default` in `safety_32`)
    -   **Superseded placeholder syntax** (`safety_31`):
        -   Used explicit `maybe_const` syntax (`ref |maybe_const| r: C`,
            `[^A: maybe_const]`, `[^A: mutable]`) and a `const ^A` modifier
            only, banning `[^A: const]` and `maybe_const ^A`.
        -   Distinguished `^default` from `^mutable_default` (`^default`
            contained both `^mutable_default` and value parameters while
            remaining disjoint from explicit place-set parameters):
            -   `-> ref C`: `mutable ⊆ ^mutable_default`
            -   `-> ref |const| C`: `const ⊆ ^default`
            -   `-> val C`: `const ⊆ ^default`
    -   **Pluses:** Allows `const` and mutable parameters to overlap.
    -   **Minuses:** Complicated defaults; adding an explicit `^A` changed
        meaning when mixing `const` and mutable parameters (`2026-02-04`).
2.  **Make `^default` always-const instead of const-preserving**
    (`safety_31`, earlier rejected alternative)
    -   **Pluses:** Avoids a separate `const ^default`.
    -   **Minuses:** Less const-preserving by default and works less well with
        `ref |maybe_const| r`.
3.  **Make `const ^A` a superset of `^A`** (`safety_33`, `2026-02-04`)
    -   **Pluses:** Handles mixed `const`/mutable explicit `^A`.
    -   **Minuses:** Considered "too surprising and complicated" (`safety_33`).
4.  **Single `^default` deduced as const-preserving with per-binding subset
    constraints (`^x <= ^default` / `^x <= ^A`)** (`safety_33`, `2026-02-04`)
    -   `ref x` without `const` makes `^x` mutable; `const ref x` makes `^x`
        const-preserving (or always-const if `^A` itself is declared `const`).
    -   `val` parameters enter `^default` (always-const, disjoint from mutable,
        may overlap non-mutable); `var` parameters enter `^default` (disjoint
        from all other parameter place sets in `safety_33`, later refined on
        `2026-12-28` to shallow non-overlap with opt-in `^ var`; see
        [`var` parameter aliasing default](#var-parameter-aliasing-default-shallow-var-with-opt-in--var)).
    -   **Pluses:** Eliminates `^mutable_default` and `maybe_const` syntax;
        adding `^A` across parameters and returns preserves meaning
        (`2026-02-04`); the extra indirection (`^x ref x` with `^x <= ^default`
        rather than `^default ref x`) lets invalidating `^x` directly imply
        invalidating containing place sets without necessarily invalidating
        other members of `^default`, and provides concrete names (`^A.B`,
        `^*p`) for diagnostics (`2026-02-10`).
    -   **Minuses:** In mixed-mutability signatures such as
        `fn Tricky(ref self, const ref rhs: Self) -> ref i32`, unannotated
        `-> ref` being const-preserving over `^(self, rhs)` rather than always
        mutable can be slightly surprising (callers write `-> ^self ref i32`
        when always-mutable is desired, `2026-02-04`).

### Decision and rationale

Adopted option 4 (`2026-02-04` discussion, `safety_33`). This also superseded
earlier `safety_30` wording that gave value bindings a separate default place
set disjoint from `^default` (as well as a `2026-02-10` sketch keeping value
parameters in a separate `^value` overlapping non-mutable `^default` with `val`
returns defaulting to `^(value, default)`, and a `2026-02-19` note excluding
`var` parameters from `^default` because a `var` cannot be returned): `val` and
`var` parameters now enter `^default` while being excluded from `ref` returns
per `safety_33b`. On `2026-03-26`, `safety_33b`, `safety_40`, and `safety_42`
also removed earlier separate `^var`, `^val`, and undecided `^ref` place-set
names once `^default` covered `var`, `val`, `ref`, and unannotated external
place-set parameters together.

## Packaging type with place-set parameters and pointer parameter mutability

-   **Status:** decided _(open syntax sub-questions noted below)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md)
-   **Related:**
    [2025-12-03 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zfoeypvogeq),
    [2026-01-29 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1),
    [2026-01-29 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.ud1ozxda9n7s),
    [2026-02-03 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.adg134w8kduj),
    [2026-02-04 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o),
    [2026-02-05 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.y2sjogske4tx),
    [2026-02-05 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.2crkw4sb2a6i)

### Problem

1.  Whether a type parameter can be packaged with its place-set parameter
    (`^A [const | mutable] [of T]`).
2.  Whether an unannotated `[^A]` (or implicitly introduced `^A`) on a
    **function pointer parameter** (`p: ^A i32*`) inherits `^A`'s
    const-preserving mutability or mirrors `ref` parameters (`^A ref x`).

### Options considered

**Packaging type with place-set parameter (`2026-01-29`, `safety_33`):**

1.  **Separate type and place-set parameters (`class Slice(T: type, ^A: T)`)**
    (`2026-01-29`, not adopted)
    -   **Minuses:** Ambiguous parameter order when a class takes multiple
        type/place-set pairs; putting place sets last does not match pointer
        syntax (`josh11b`, `2026-01-29`).
2.  **Form parameter instead of two parameters** (`geoffromer`, `2026-01-29`,
    not adopted)
    -   **Minuses:** Callers do not always want to specify a type when
        specifying a place set (`josh11b`, `2026-01-29`).
3.  **`AliasSetOf(T)` wrapper (`^A: AliasSetOf(T)`)** (`2026-01-29`, not
    adopted)
    -   **Minuses:** Too verbose (`2026-01-29`), leading to the shorter `of`
        operator.
4.  **Packaged typed place set (`^A [const | mutable] [of T]`)** (`2026-01-29`,
    `safety_33`, adopted)
    -   Explicit in `(`...`)`, deduced in `[`...`]`; default mutability of the
        parameter is const-preserving (no mutation in body); omitted / type-only
        arguments default to mutable unless the parameter is `const`.
    -   Per `safety_33` (clarified `2026-12-15` in
        [alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions)),
        a const-preserving parameter may satisfy a mutable place-set constraint
        inside a function signature's parameter type (for example,
        `fn G[^A](x: RingQueue(^A u8))`), constraining the caller's argument to
        carry a mutable place set; inside a function or `impl` body,
        always-const and const-preserving never convert to mutable (see
        [capabilities.md#two-type-versus-three-type-approach-for-const-and-mutable](capabilities.md#two-type-versus-three-type-approach-for-const-and-mutable)).
    -   **Pluses (`2026-01-29`, `safety_33`):** Commonly specified together;
        avoids positional ambiguity when omitting parts (letting callers omit
        the place set and write only the type like C++); matches pointer syntax
        and keeps multiple pointer/type pairs aligned (analogy to `std::span`).
    -   **Minuses (`2026-01-29`):** Generic-forwarding risk (`chandlerc`) --
        passing a packaged type/place-set argument from a generic straight into
        `Slice` looks easy even when unlikely to be right, whereas generic
        forwarding benefits from singular and non-singular things looking
        distinct.

**Named place-set mutability on pointer and type-expression parameters
(`safety_33` / `safety_34` / `2026-12-24`):**

1.  **Model A -- Uniform type-expression rule everywhere (`safety_33` original
    wording, Option 1 in `2026-12-23` leads-question analysis):** Both
    explicit `[^A]` and implicit `^A` default to const-preserving; `^A` carries
    `^A`'s own mutability and `const ^A` is always-const across all type
    expressions (`p: ^A T*`, `Core.Slice(^A T)`, `Core.Optional(^A T*)`,
    `call(^A T*)`, fields, locals, returns).
    -   **Pluses:** One uniform rule across all type expressions; solves
        `Push`, `Set`, `SetConst`, `Core.Slice.FromRawParts`, and all three
        `CallsCallback*` cases.
    -   **Minuses:** Breaks the `2026-02-03` principle that adding `^A` to
        `fn F(p: i32*)` or `fn F(p: const i32*)` preserves meaning; requires
        `[^A mutable]` on mutating multi-pointer functions.
2.  **Model B -- Mirror `ref` parameters on top-level `p: [const] ^A T*`
    (`safety_34` `2026-02-03`/`2026-02-04`; superseded `2026-12-24`):**
    `p: ^A T*` made `^*p <= ^A` mutable and `p: const ^A T*` made `^*p <= ^A`
    const-preserving, while non-pointer class arguments (`Core.Slice(^A T)`)
    kept the type-expression rule.
    -   **Pluses:** Preserved the adding-`^A` principle on top-level pointers
        and matched `ref` bindings.
    -   **Minuses:** Diverged between `^A T*` and `Core.Optional(^A T*)` /
        `Core.Slice(^A T)` / nested pointers (`ref a: ^A T*`); blocked member
        constructors inside const-preserving parameterized classes
        (`Core.Slice.FromRawParts`), polymorphic `Push`/`Set`, and
        `CallsCallbackThatCanMutate`.
3.  **Design 1 -- Flip declaration default to mutable with a `const?`
    declaration modifier** (`2026-12-23`, not adopted): Uniform type
    expressions with `^A` mutable by default and `^A const?` const-preserving.
    -   **Pluses:** Uniform type expressions and mutable `p: ^A T*`.
    -   **Minuses:** Requires `const?` on every const-preserving view class,
        `impl`, and generic helper (risking forgotten `const?`), and rejects
        `const ^A` on always-const inputs unless `[^A const]` is declared.
4.  **Design 2 (Way 1) -- Explicit `[^A]` uniform const-preserving; implicit
    `^A` mutable or always-const** (`2026-12-23`, not adopted): Explicit `[^A]`
    uses uniform type-expression rules; implicit `^A` is always-const when
    every non-constraint use is always-const and mutable otherwise (no
    constness deduction without `[^A]`).
    -   **Pluses:** Keeps type expressions uniform even on implicit `^A` and
        makes bare `p: ^A T*` mutable without `[^A mutable]`.
    -   **Minuses:** Rejects `fn Pick(b: bool, x: const ^A i32*, y: const ^A
        i32*) -> ^A i32*` without `[^A]`, forces `[^A]` on `MedianConst` for
        invariant `Core.Slice`, and keeps an asymmetry between `ref` (`const ^A
        ref`) and pointers/slices (`^A i32*`, `Core.Slice(^A i32)`) on
        const-preserving `Median[^A]`.
5.  **Design 2c -- Explicit `[^A]` uniform type-expression rule; implicit `^A`
    in `fn` parameter lists mirrors omitted place-set defaults** (`2026-12-24`,
    `josh11b`, `chandlerc`; adopted):
    -   **Explicitly declared place-set parameters** (`fn F[^A](`...`)`,
        `impl forall [^A]` ..., `class C(^Elt of T)` and its methods/members,
        plus implicit `^A` in `impl` headers) follow the uniform
        type-expression rule everywhere (`^A` carries `^A`'s own mutability,
        `const ^A` is always-const), while `ref` bindings keep `^A ref` mutable
        and `const ^A ref` const-preserving (`^x <= ^A`).
    -   **Implicitly introduced `^A` in `fn` parameter lists** (whole-signature
        scope; pure overlap/subset constraints `[[`...`]]` excluded) mirrors
        omitted place-set defaults: bare `^A` in a non-always-const parameter
        type expression or direct mutable-constrained position resolves `^A` to
        mutable (`[^A mutable]`, keeping `const ^A` always-const); otherwise,
        any `const ^A` in a non-writable parameter position (`p: const ^A T*`,
        `s: Core.Slice(const ^A T)`, `opt: Core.Optional(const ^A T*)`) or
        `const ^A ref x: T` resolves `^A` to const-preserving (`[^A]`) and
        gives those parameter uses `^A`'s const-preserving mutability (while
        `const ^A` in writable parameter positions, `call(`...`)` facet types,
        returns, and locals stays always-const); otherwise, any mutable `^A ref`
        use resolves to mutable; and only always-const uses resolve to
        always-const.
    -   **Pluses:** Preserves the adding-`^A` principle 1-for-1 across `ref`,
        pointers, and `Core.Slice` (`Median`, `MedianConst`, `MedianMut`,
        `Pick`, `PickConst`, `PickMut`, `SetConst`) without needing `[^A]`,
        while explicit `[^A]` / `class C(^Elt)` cleanly solves
        `Core.Slice.FromRawParts`, `Push`, `Set`, `SwapPtr`, and all three
        `CallsCallback*` patterns under one uniform type-expression rule.
    -   **Minuses:** Splits implicit `fn` `^A` from explicit `[^A]` (`const ^A`
        in a non-writable parameter is const-preserving for implicit `^A` and
        always-const under `[^A]` or in locals/returns), and requires
        whole-signature scoping for implicit `^A` (closing the `2026-11-19`
        reduced type-expression scoping option).
6.  **Design 3 -- Three use-site forms (`^A`, `const? ^A`, `const ^A`)**
    (`2026-12-23`, not adopted): Eliminates `const` overloading at use sites
    at the cost of repeating `const?` on every field, parameter, and return in
    const-preserving classes and functions.

### Decision and rationale

Adopted packaging `^A [const | mutable] [of T]` (`safety_33`), and on
`2026-12-24` (`josh11b`, `chandlerc`) replaced Model B with **Design 2c**:
explicitly declared place-set parameters (`[^A]`, `class C(^Elt)`, `impl`
headers) follow the uniform type-expression rule so generic APIs (`Push`,
`Set`, `Core.Slice.FromRawParts`, `CallsCallbackThatCanMutate`) work uniformly
across pointers and wrappers, while implicitly introduced `^A` in `fn`
parameter lists mirrors omitted place-set defaults so adding `^A` to `Median`,
`Pick`, `PickConst`, `SetConst`, or `Core.Slice` parameters preserves meaning
without boilerplate.

**Open syntax sub-questions from `safety_33`:** inline
`^<id1> of <id2>: <constraint>` versus separate `[<id2>: <constraint>]`;
modifier ordering (`[const | mutable] ^<id>` versus `^<id> [const | mutable]`
versus `^<id> [of T] [const | mutable]` -- `safety_33` originally placed
`[const | mutable]` before `^<id>`, then moved it after `^<id>` on `2026-02-04`
to distinguish a declaration from casting to `const` with the `const ^<id>`
operator); omitting `()` for types whose only parameter is a place set such as
`str` or `fn F(c: C)` (recursively defaulting omitted place sets to `^default`
in signatures, `2026-01-29`, `2026-02-05`); explicit spelling for local
flow-sensitive defaults (`^flowsensitive` or numbered `^~1`, `^~2` where `~`
means flow-sensitive, `danakj`, `2026-02-05`, so callers can specify a later
parameter while keeping independent defaults for earlier ones); and named /
struct-pattern parameter syntax (`{^A` ...`}` versus `^{A` ...`}` --
`2025-12-03` noted naming lets callers mention only a subset and lets types add
place sets as they evolve).

### Agent analysis

Agent reviews (`2026-12-13`, `2026-12-15`, and `2026-12-24`) led to four sets
of refinements in the design docs:

-   **Omitted place sets in invariant parameter positions:** In
    [places.md](../places.md#explicit-place-set-parameters-and-arguments) and
    [places.md](../places.md#comparison-with-rust-lifetime-elision), agent
    consistency review changed `Core.Str()` in an invariant parameter position
    from `Core.Str(const ^default)` to a fresh `^_1 const <= ^default` (matching
    [alias_tracking.md](../alias_tracking.md#variance-and-implicit-conversions),
    because binding an invariant parameter directly to `^default` breaks when
    multiple arguments contribute to `^default`, while returns still default to
    `const ^default.any`).
-   **Pointer parameters naming an enclosing const-preserving parameter:** While
    drafting [library_examples.md](../library_examples.md#coreslice), agent
    review surfaced Model B's conflict on `Core.Slice(^Elt of T).FromRawParts`,
    which motivated replacing Model B with Design 2c (`2026-12-24`), moving
    `FromRawParts(ptr: ^Elt T*, size: i32) -> Self` directly inside `Core.Slice`
    (dropping the `Core.SliceFromRawParts` workaround).
-   **Signature-only const-preserving-to-mutable scope:** Agent conflict
    auditing (`2026-12-15`) caught that `alias_tracking.md` omitted
    `safety_33`'s signature-parameter-type scope
    (`fn G[^A](x: RingQueue(^A u8))`) and thereby contradicted `mutability.md`'s
    body-level ban on converting const-preserving to mutable; subsequent
    analysis (`2026-12-19`) resolved this with full-signature-and-body
    promotion in
    [Promoting deduced const-preserving parameters and omitted `const` class arguments](#promoting-deduced-const-preserving-parameters-and-omitted-const-class-arguments).
-   **Design 2c soundness hardenings (`2026-12-24`):** Fresh-context
    adversarial auditing of the Design 2c rule sketch surfaced seven soundness
    hardenings incorporated into [places.md](../places.md),
    [mutability.md](../mutability.md), and
    [alias_tracking.md](../alias_tracking.md):
    1.  Downgrading const-preserving `^A` to always-const during an active
        immutable borrow in a body (blocking mutation through const-generic
        `FT: call(_: ^A T*)` or `Mutator(^A)` while `*p` is borrowed).
    2.  Excluding `const ref`, `shared ref`, `call(`...`)` facet types, and
        non-always-const pointer/class indirections (`const (`...`*)*`,
        `Core.Slice(const `...`)`, implicit `Core.Slice(const ^B `...`)`) from
        non-writable parameter positions by way of a signature-only recursive
        definition (preventing Gap `#29`-style `Core.CppCompat.Const` mutation
        and broken `IdSliceRef`/`IdSharedSlice`/`IdPtrRef`/`IdFn` identity
        returns).
    3.  Making implicit `fn` `^A` resolve once without re-running Unified B2
        after `const`-stripping, while including direct mutable-constrained
        positions across the whole signature (`-> RingQueue(^A i32)`) in the
        mutable bucket.
    4.  Order-independent covariant `const ^A T*` deduction (checking
        `arg_ps <= const ^F` when fixed, and contributing `arg_ps` with its own
        mutability without stripping `const` when unfixed).
    5.  Keeping `impl` headers on explicit `[^A]` type-expression rules so
        `impl Core.Slice(^A i32) as I` stays const-preserving.
    6.  Requiring explicit declarations for `shared` / `abstract` place sets
        and for `[`...`]` deduced lists (including `call(`...`)` constraints),
        and requiring at least one deducible parameter use for implicit `^A`.
    7.  Confirming `const ^Elt ref x: T` widens `&x` to `^Elt T*` for
        const-preserving `^Elt` with call-site mutability containment
        (`Core.Slice.FromRef`).

## Always-const `str` versus const-preserving `slice`

-   **Status:** decided _(strong inclination on 2026-01-29; reflected in
    `safety_33` and `safety_34`)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md)
-   **Related:**
    [2026-01-29 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1),
    [2026-02-02 a open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.wpmfcwjutvne),
    [2026-02-04 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o)

### Problem

Whether `str` (`Core.Str`) and `slice` (`Core.Slice`) should share the same
mutability policy on their place-set parameter, or whether `str` should be
always-const while `slice` is const-preserving (defaulting to mutable when
unannotated).

### Options considered

Recorded on
[2026-01-29](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1)
(attendees: `josh11b`, `chandlerc`, `geoffromer`, `jonmeow`, `dwblaikie`,
`danakj`) and
[2026-02-04](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o):

1.  **Treat `str` and `slice` uniformly (both const-preserving or both
    defaulting to always-const)** (not adopted)
    -   **Pluses:** One uniform default across both view types (`2026-02-02 a`
        noted context sensitivity when defaults differ).
    -   **Minuses:** Defaulting `slice` to always-const adds friction when
        migrating from C++ (where mutable slices are common because Carbon uses
        values for immutable cases, `2026-01-29`); defaulting `str` to mutable
        conflicts with string literals and typical string usage (`2026-01-29`).
2.  **Make `str` always-const (`^A const of char`) while `slice` is
    const-preserving (`^A of T`, defaulting to mutable when unannotated)**
    (adopted; `2026-01-29` also noted having no default for `slice` as
    reasonable)
    -   **Pluses:** Strings are `const` far more often than other types --
        `std::string_view` and all its predecessors are `const`-only with little
        friction, while mutable callers use `slice`/`span` (needing only a
        convenient conversion to `str`, `chandlerc`, `2026-01-29`);
        `View(char) == View(const char)` while
        `Slice(char) != Slice(const char)` (`2026-02-04`).
    -   **Minuses:** Different mutability defaults between `str` and `slice`
        (`2026-02-02 a`).

### Decision and rationale

Adopted option 2 (`2026-01-29`, `2026-02-04`, `safety_33`, `safety_34`): `str`
is always-const while `slice` is const-preserving (defaulting to mutable when
unannotated), matching C++ experience with `std::string_view` versus mutable
`span` and Carbon's use of values for immutable cases.

## Untyped place sets as `VoidBase` in pointer types

-   **Status:** decided
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_32](../units/safety_32_place_set_argument_syntax.md)
-   **Related:**
    [2026-01-29 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1),
    [Carbon goals: encouraging appropriate usage rather than restricting misuse](/docs/project/goals.md#code-that-is-easy-to-read-understand-and-write)

### Problem

When `^A` is an untyped place set, whether `^A*` (and `const ^A*`) is valid as
a pointer to `Core.CppCompat.VoidBase` (`2026-01-29`, `safety_33`) or an error
requiring an explicit pointed-to type (`safety_32`).

### Options considered

1.  **Treat untyped `^A` like `^A of Core.CppCompat.VoidBase` (allowing `^A*`,
    while disallowing `VoidBase` from deducing a type parameter)**
    (`2026-01-29`, `zygoloid`; `safety_33`)
    -   **Pluses:** Avoids an arbitrary restriction on `^A*`, improving
        orthogonality in line with Carbon's goal to
        [focus on encouraging appropriate usage of features rather than restricting misuse](/docs/project/goals.md#code-that-is-easy-to-read-understand-and-write);
        useful for type-erased pointers analogous to C/C++ `void*`; accidental
        omission of the pointee type is still diagnosed if code attempts to
        dereference the pointer.
    -   **Minuses:** Writing `^A*` when `^A` is untyped will often be a mistake
        that is caught upon dereference or type mismatch rather than at the
        pointer type itself.
2.  **Forbid `^A*` when `^A` is untyped** (prior wording in `safety_32`)
    -   **Pluses:** Immediately diagnoses accidental omission of the pointed-to
        type when `^A` is untyped.
    -   **Minuses:** Adds a restriction diverging from `safety_33`'s
        `Core.CppCompat.VoidBase` model for untyped place sets and prevents
        using `^A*` for `void*`-style pointers.

### Decision and rationale

Adopted option 1 (matching `safety_33` and `2026-01-29`): an untyped place set
`^A` behaves like `^A of Core.CppCompat.VoidBase` (so `^A*` is valid as a
pointer to `Core.CppCompat.VoidBase`, analogous to C/C++ `void*`), except that
`VoidBase` cannot be used to deduce a type parameter. Allowing `^A*` avoids an
arbitrary restriction for orthogonality
([Carbon goals](/docs/project/goals.md#code-that-is-easy-to-read-understand-and-write))
while still diagnosing accidental mistakes when dereferenced.

## Separating place-set type compatibility from pointer and reference conversions

-   **Status:** decided _(2026-12-18)_
-   **Units:**
    [safety_32](../units/safety_32_place_set_argument_syntax.md)
-   **Related:**
    [PR #6357: C++ Interop: Mapping pointer types](https://github.com/carbon-language/carbon-lang/pull/6357),
    [places.md#type-compatibility-and-aas-t](../places.md#type-compatibility-and-aas-t),
    [initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment](initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment),
    [capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst](capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst)

### Problem

`safety_32` permitted combining any typed place set with an adapter-related
explicit type symmetrically without separating place-set type compatibility from
value, reference, or pointer conversions. Separately, declaring two
`Core.ImplicitAs` implementations for `^A T* -> ^A Core.CppCompat.VoidBase*`
(mutable) and `^A T* -> const ^A Core.CppCompat.VoidBase*` collided after
place-set erasure, failed to preserve `shared`, and left
`core/prelude/types/cpp/void.carbon`'s `TODO` on `const`-correct widening
unaddressed in generics.

### Options considered

1.  **Separate place-set type compatibility from underlying `as` / `unsafe as`
    conversions, and make `VoidBase*` widening a built-in qualifier-preserving
    pointer conversion** (`2026-12-18`; adopted)
    -   **Pluses:** Keeps `^A.(as T)` safe as a place-set subset (including for
        `unsafe adapt` chains such as `alias ^Elts = ^alloc.Elts.(as T);`) while
        requiring actual value, reference, and pointer conversions to satisfy
        the underlying directional conversion rules; parallels
        `Derived* -> Base*` as a built-in pointer conversion (with
        compiler-synthesized `Core.ImplicitAs` witnesses for `Core.Optional` and
        generic `ImplicitAs` queries, lowering uniformly to a pointer bitcast
        with zero erasure collision); preserves `const` and `shared` and avoids
        committing unconstrained checked-generic `T: type` to mutable
        `VoidBase*` widening (matching `core/prelude/types/cpp/void.carbon`'s
        `TODO`).
    -   **Minuses:** Checked generics that specifically convert a generic
        mutable `^A T*` to mutable `Core.CppCompat.VoidBase*` cannot rely on
        unconstrained `T: type` (requiring a non-`Const` constraint once C++
        `const` adapters are introduced).
2.  **Keep symmetric adapter compatibility or two `Core.ImplicitAs` `impl`s for
    `VoidBase*`** (prior draft; rejected `2026-12-18`)
    -   **Pluses:** Fewer conversion rules in `places.md`.
    -   **Minuses:** Permits zero-`unsafe` unformed overwrites and C++ `const`
        stripping across `unsafe adapt` boundaries; two `VoidBase*` `impl`s
        collide after place-set erasure and drop `shared`.

### Decision and rationale

Adopted option 1 on `2026-12-18`: place-set type compatibility (`^A T*`,
`^A ref x: T`, `^A.(as T)`) governs only which types can inhabit a place set
(allowing both safe `adapt` and `unsafe adapt` chains) without granting a safe
value, reference, or pointer conversion. Widening
`^A T* -> ^B Core.CppCompat.VoidBase*` (`^A <= ^B`) is a built-in
qualifier-preserving pointer conversion requiring `shared` to match, never
stripping `const`, and requiring `T` to be non-`Const` (not unconstrained
generic `T: type`) whenever the target is not always-const (const-preserving,
mutable, or `shared`), while non-`shared` always-const
`const ^B Core.CppCompat.VoidBase*` accepts all `T: type`.
See the coupled decisions for `Core.MaybeUnformed(T)` in
[initialization.md](initialization.md#directional-coremaybeunformedt-conversions-and-pr-7640-alignment)
and `Core.CppCompat.Const(T)` / `Core.CppCompat.NonConst` in
[capabilities.md](capabilities.md#corecppcompatconstt-as-a-type-with-structural-corecppcompatnonconst).

### Agent analysis

Agent soundness auditing (`2026-12-18`) verified that expressing `VoidBase*`
widening as one user-level `impl forall [^A, T: type] ^A T* as
Core.ImplicitAs(Core.CppCompat.VoidBase*)` fails under Carbon's own rules: `^A`
(const-preserving) is mutually exclusive with `shared` place sets, a single
`impl` cannot branch its output type on a constraint, and `Core.Optional(U) ->
Core.Optional(T)` (`core/prelude/types/optional.carbon`) checks `U:
Core.ImplicitAs(T)` on full target pointer types (where place sets live on
`type`, not extended reference types). Modeling `VoidBase*` widening as a
built-in pointer conversion paralleling `Derived* -> Base*` with
compiler-synthesized `Core.ImplicitAs` witnesses resolves all three issues while
lowering uniformly to a pointer bitcast.

## Pointer variance and forbidding multi-deduced unions in parameters

-   **Status:** decided _(open sub-questions noted below)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [2026-02-05 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.y2sjogske4tx),
    [2026-07-14 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.5ezdqvkkw0kl)

### Problem

Which place-set parameter positions support variance, how deduced place-set
parameters are resolved from constraints, and where overlap constraints live.

### Options considered

-   **Variance (`safety_33`, `2026-02-05`, `2026-07-14`):** Only pointer types
    are variant (when an implicit cast is legal); non-pointer parameterized
    types (`C(^A)`), `ref` bindings, and pointer-to-pointer positions are
    invariant (future work: user-defined variance).
    -   **Invariance-first rationale (`2026-07-14`, `danakj`, `josh11b`):**
        Starting with invariance is definitely sound; variance can be added
        later for expressivity subject to ergonomic considerations, and
        grounding place sets in sets of places with clear subsetting
        relationships is expected to simplify lifetime/variance rules in the
        type system.
    -   **Covariance / contravariance note (`2026-02-05`):** Place sets are
        covariant and contravariant in the same way as types (for example,
        pointer to `const` pointer preserves variance, while pointer to mutable
        pointer makes the inner pointer invariant); Carbon currently supports
        callers passing a smaller place set (covariance), with no syntax or
        feature yet for contravariance (accepting a superset, such as a place
        set representing an output/return position).
-   **Unions of deduced place sets in parameters (`safety_33`):** Equality
    constraints determine invariant deduced parameters; otherwise the union of
    containment constraints (minimal set). Unions of more than one deduced place
    set (`^(A, B)`) are forbidden in parameters because deduction is ambiguous
    (allowed in returns). This superseded `safety_30`'s earlier rule that
    `^(A, B) ref x:` defined `^x` as an alias for `^(A, B)`; under `safety_33`,
    `^x` is a singleton place contained in the written place set (`^x <= ^A`).
-   **Overlap constraints (`[[may_overlap]]`, `[[disjoint]]`, `[[^A <= ^B]]`):**
    Placed in `[[`...`]]` (extending `safety_25`'s output-only effects) because
    parameter-named and implicit place sets lack declaration sites and trailing
    annotations reduce signature distraction (see
    [safety_effects.md#function-effect-annotation-syntax](safety_effects.md#function-effect-annotation-syntax)
    for open syntax alternatives).

### Decision and rationale

Adopted the rules above (`safety_33`). Reaffirmed on `2026-12-22` and
`2026-12-27` (`josh11b`): non-pointer parameterized classes and containers stay
invariant through Layer 1 (`P1`-`P6b`, preserving the `2026-07-14`
invariance-first rollout and keeping class/container variance out of Layer 1).
Opt-in, compiler-checked place-set covariance on both external class place-set
parameters (candidate syntax:
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389)'s
`implicit_from`, mirroring `implicit_into` for future contravariance) and
erased-only type parameters of uniquely owning containers (enabling omitted
inner place sets in `Core.Optional(i32*)`, `Core.Box(i32*)`, and
`Core.Buf(i32*)` alongside by-value widening without a separate
unique-ownership feature; see
[alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions](alias_tracking.md#restricting-local-flow-sensitive-omitted-place-sets-to-widenable-positions))
is deferred to a dedicated post-`P13` proposal once `owned`, `implicit_from`,
`invalidate`, `~`, `move`, and `Core.Buf` have landed. Open sub-questions:
whether to also forbid unions of one deduced plus one explicit place set (set
difference -- likely forbid until a use case appears), and whether to support
`[[^A == ^B]]` (complexity concern for general paths versus short alias use
case).

### Agent analysis

Agent analysis (`2026-12-22`) verified that while
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389)'s
`Core.ImplicitAsPrimitive` removes the move-only `Convert(self)` limitation for
adapters such as `RingQueue` and `Core.BufWriter`, user-written
`Core.ImplicitAsPrimitive` `impl`s still cannot cleanly replace built-in
place-set covariance or `.Widen()`/`.AsConst()` helpers:

-   Pass-1 `impl` lookup and coherence erase place-set parameters
    ([erasure.md](../erasure.md#overloading-and-impl-selection)), causing
    `Core.Slice(^A T) as Core.ImplicitAsPrimitive(Core.Slice(^B T))` to collide
    with `final` identity `T as ImplicitAs(T)`
    ([generics/details.md](/docs/design/generics/details.md)).
-   Flow-sensitive destination place sets (once opt-in class covariance enables
    omitted local class place sets such as
    `var copy: Core.Slice(const i32) = s;`) omit the target place set in Pass 1
    and select identity rather than a custom widening `impl`.
-   `if`/`else` (`CommonTypeWith`) and multi-argument union deduction
    (`Frob`, `DeduceSame`, `Same[^A](s1, s2)`) require computing a third union
    type rather than converting one operand to the other.
-   Non-transitivity of `Core.ImplicitAs`
    ([implicit_conversions.md](/docs/design/expressions/implicit_conversions.md#extensibility))
    blocks chaining `String -> Core.Str(^self.Elts)` with a user
    `Core.Str(^self.Elts) -> Core.Str(^B)` conversion.

By contrast, opt-in place-set covariance on external place-set parameters
(`implicit_from ^Elt`) and erased-only type parameters of uniquely owning
containers (verified against `.carbon` API fields and non-`unsafe` `owned`
declarations, emitting `invalidate(^src.owned.any)` on widening moves across
`disjoint owned` storage and guarding `base`/`abstract`/`dyn` inheritance,
while keeping `ref`, mutable `*`, `Core.Rc`, and layout-changing `T`
conversions invariant) is a zero-cost representation-preserving no-op with no
Pass-1 coherence or adapter overhead, strictly backwards-compatible to add in
a dedicated post-`P13` proposal (and synthesizes `Core.ImplicitAsPrimitive`
witnesses automatically). Until that proposal lands, safe bodies returning
invariant views from narrower sources write explicit return place sets
(`-> Core.Slice(^b.Elts i32)`) or call explicit widening helpers (`.AsConst()`,
`.Widen()`).

## Default return place set (`^default.any`) versus narrow and mode-specific defaults

-   **Status:** decided
-   **Units:**
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_44](../units/safety_44_calling_cpp.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:**
    [cpp_interop_and_permissive_mode.md](cpp_interop_and_permissive_mode.md#related-decisions-in-other-topic-files),
    [2026-03-03 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb),
    [2026-03-06 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe),
    [2026-03-12 discussion (a)](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.zg007dlz4pq1),
    [2026-03-12 discussion (b)](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3),
    [2026-03-12 discussion (c)](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo),
    [`#safety` starting on 2026-03-13](https://discord.com/channels/655572317891461132/708431848715452476/1482182671047065802),
    [2026-03-16 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f)

### Problem

What default place set a function return should receive when no place set is
written explicitly, and whether C++, permissive Carbon, and strict Carbon should
share the same default.

### Options considered

Recorded in `safety_33b` (see linked open discussions and `#safety` thread
above):

1.  **`^default.any` broad default across C++, permissive, and strict Carbon**
    _(Note: C++ non-const reference/pointer returns exclude `const` parameters;
    see [safety_44](../units/safety_44_calling_cpp.md#returns).)_
    -   **Pluses:**
        -   Mode consistency and low context sensitivity.
        -   More likely to be usable without being overridden (either as a good
            approximation of the actual contract for a subset of functions, or
            because callers happen not to need the strongest contract in
            practice). Reduced verbosity on
            [examples in safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.v0m49tz0l8ag),
            particularly
            [the lifetime elision examples from The Rustonomicon](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.xqymghaafs3c),
            was a compelling deciding factor.
        -   Matches the intuition from C++ that returns are broadly allowed to
            reference parameters.
        -   Broader returns than strictly required give callees freedom to
            evolve implementations without changing callers.
        -   Promotes inside-out permissive-to-strict migration (callees /
            call-graph leaves first, so functions do not have to be revisited,
            letting many bodies turn on strict mode without updating contracts,
            `danakj`, `2026-03-12` (a)), avoids dishonest permissive APIs
            (`danakj`, `2026-03-12` (a)), and lets permissive functions return
            results of strict annotated callees without failing type checking
            (`zygoloid`, `2026-03-12` (b)).
    -   **Minuses:**
        -   Problems caused by broad defaults surface as caller failures and
            are not detected when checking the callee's definition (and can
            require updating an API's signature incrementally as different
            strict callers hit aliasing conflicts, `2026-03-12` (a)). Accepted
            as necessary because the goal is not the strictest contract from the
            definition, but something in between what the callers and callees
            require, hoping the extra steps from discovering that a broad
            return does not work for some callers are offset by cases where the
            broad default does not need to be overridden at all.
        -   Carbon callers of C++ code assume returns alias parameters, causing
            spurious invalidations -- for example, if a temporary is passed to
            the function, the return is invalidated once that temporary is
            destroyed, whether or not the temporary was referenced by the
            return, rejecting code that works in C++ when moved to Carbon
            (workaround: allow the code for callers in permissive Carbon mode).
        -   Turning off caller-side checks in permissive mode prevents detecting
            regressions after adding safety annotations (shared with narrow
            defaults, `2026-03-12` (b)).
        -   Still may not model everything a return could reference (for
            example, globals), so even the broad default could be misleading.
2.  **`^any` as default** (`safety_33b`)
    -   **Pluses:** Easy to explain; broad.
    -   **Minuses:** Breaks the principle that explicitly named place sets
        should be labeled in all places where they are used (including returns).
3.  **Narrow defaults (for example, `^eternal` in strict Carbon)**
    (`safety_33b`)
    -   Returns by default narrowly reference parameters, treating C++ return
        aliasing as unknown and not modeled at all.
    -   In permissive mode, would relax checking of return aliasing in _callee
        definitions_ (carrying over the inability to check C++ definitions),
        dual to broad defaults where checking of _callers_ is relaxed in
        permissive mode. Leaves an open choice of whether to mark calls to
        permissive or C++ functions from strict Carbon as `unsafe` in source
        code.
    -   **Pluses:**
        -   Generally allows sequences of C++ calls that are allowed in C++,
            without assumed aliasing causing invalidations.
        -   Errors from checking a function's definition show how its signature
            needs to be expanded; giving each function its strongest contract
            starting from the leaves of the call tree is a bottom-up greedy
            algorithm most likely to reach checked memory safety in the fewest
            steps.
        -   Clear incremental migration path: updating a function in permissive
            Carbon to mark more return aliasing immediately improves checking
            of its callers, and once the function and the functions it calls
            are updated, the compiler can report it is ready to be moved to
            strict Carbon to prevent backsliding (though incomplete because
            some checking is disabled in permissive mode regardless).
    -   **Minuses:**
        -   More function annotation is required in strict Carbon because the
            default is rarely, if ever, usable; less ergonomic strict code
            conflicts with the goal of getting all code to strict Carbon.
        -   Targets the strongest contract rather than a broader contract that
            allows freedom to evolve the implementation (unlike the broad
            default, which sometimes needs no override at all).
        -   Promotes outside-in migration (callers before callees) and dishonest
            permissive APIs whose bodies lie about their returns, making strict
            callers hit unexpected memory-safety failures (`danakj`,
            `2026-03-12` (a)); disabling callee-side checks in permissive mode
            also prevents detecting regressions after adding safety annotations
            (`2026-03-12` (b)).
4.  **Mixed broad-callee / narrow-caller default for C++ and permissive
    Carbon** (proposed by `zygoloid` on
    [2026-03-12 (b)](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3);
    combined with `^permissive` in `safety_33b`)
    -   When using the default, callee definitions treat the return as broad
        (can return anything) while callers treat it as narrow (no aliasing),
        generally disabling checking; writing an explicit return place set makes
        it the contract for both caller and callee.
    -   **Pluses:** Once defaults are replaced in permissive mode, transitioning
        to strict mode needs no further changes; replacing a default does not
        have to propagate through additional permissive layers still using
        defaults.
    -   **Minuses:** Requires no default (or a very narrow default) in strict
        mode, yielding verbose strict contracts (`2026-03-12` (b) and (c),
        `safety_33b`); mode-dependent defaults confuse readers; compromises
        safety checking of strict callers without marking anything `unsafe`
        (`safety_33b`).
5.  **`^permissive` "very broad" default for C++ and permissive Carbon**
    (proposed on
    [2026-03-12 (c)](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo),
    attendees: `josh11b`, `chandlerc`, `zygoloid`; `safety_33b`)
    -   Permissive Carbon and C++ default to `^permissive` while strict Carbon
        keeps a usable default (`^default`, initially `^unnamed`), allowing code
        migrating from permissive mode to opt into `^permissive` explicitly in
        strict mode and incrementally replace it with enforced contracts there.
    -   In `2026-03-12` (c), `^permissive` is "very broad": strict callers can
        use it without `unsafe` when no narrowing is needed (for example,
        immediately dereferencing the pointer and copying the value out), while
        marking uses with `unsafe` narrows it to something that does not alias
        (so calls originating from strict mode are either memory safe or hit a
        bug in permissive code past an `unsafe` operation). _(Note: `safety_33b`
        later described `^permissive` using the broad-callee / narrow-caller
        semantics of option 4 above.)_
    -   **Pluses:** Supports incremental adoption of enforced safety annotations
        in strict mode while retaining a usable default in strict mode.
    -   **Minuses:** Significantly different defaults from strict Carbon confuse
        readers who must be aware of mode context (`safety_33b`).
6.  **`^unsafe` default for C++ and permissive Carbon** (`void*` of place sets;
    unknown contents, not attempting to model it)
    -   Any conversion to or from `^unsafe` is unsafe, allowed implicitly
        without being marked in permissive Carbon and C++, while conversions
        adding or removing `^unsafe` require `unsafe as` in strict Carbon.
    -   **Pluses:** Simple; explicitly reflects not modeling the contents.
    -   **Minuses:** Requires too much `unsafe` boilerplate in strict Carbon
        when calling C++ or permissive Carbon, distracting from situations that
        actually merit greater scrutiny. _(Contrast `safety_52`'s later
        `^unsafe` for `Box.Leak`; see
        [ownership.md#boxleak-and-converting-unsafe-place-sets](ownership.md#boxleak-and-converting-unsafe-place-sets).)_
    -   **Variant (`^unsafe(any)`, `2026-03-06`):** Considered defaulting C++
        returns to `^unsafe(any)` -- like `^any`, except invalidations require
        `unsafe` to override rather than forbidding use outright (not needed in
        permissive mode). Noted that invalidated places may already be
        accessible with `unsafe`, and `any` can still be a lie if unobservable
        C++ state invalidates the pointer, making all uses unsafe regardless.
7.  **`^volatile` default for C++ and permissive Carbon** (idea raised by
    `chandlerc` on
    [2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe);
    named `^volatile` on
    [2026-03-12 (b)](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3))
    -   Attempts to model what can safely be assumed about a C++ return in the
        absence of bugs in the C++ code without making an inaccurate aliasing
        claim ("not a lie"): returning a pointer to fundamentally unknown data
        that is safe to dereference and copy values out of immediately after the
        C++ call, until any C++ call or any operation that invalidates any place
        set (after which dereferencing would be `unsafe`, though possibly
        allowed in permissive mode).
    -   **Pluses / Minuses:** Further trade-offs not separately enumerated in
        `safety_33b`.
8.  **`^self_or_solo.any` (Rust-style lifetime elision)**
    -   Matches
        [the rules for Rust](https://doc.rust-lang.org/nomicon/lifetime-elision.html):
        returns are derived from the lifetime of `self` if present, otherwise
        the single input lifetime parameter if there is only one, with no
        default if there are multiple input lifetime parameters and none of
        them are for `self`.
    -   **Pluses:** Compromise narrow default for strict Carbon under narrow
        defaults, retaining most of the benefit of compiler enforcement on the
        transition; usable not infrequently (based on Rust's experience with
        real code); matches Rust.
    -   **Minuses:** Semantic discontinuity from functions in C++; because
        Carbon place sets are more fine-grained than Rust lifetimes (for
        example, distinguishing different fields with the same lifetime), even
        single-input functions often have a more specific output place set than
        `^self_or_solo.any` (`2026-03-03`).

### Decision and rationale

Adopted option 1 (`^default.any` uniformly; `safety_33b`, removing
`^permissive` from `safety_40` on `2026-03-26`), citing low context
sensitivity, callee evolution freedom, C++ intuition, and especially the
ergonomic benefits on the `safety_34` / Rustonomicon examples. (See also the
rejected `safety_44` alternative of assuming no overlap on C++ returns in
[cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c](cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c).)

## `erased_external`, recursive `.any`, and return mutability rules

-   **Status:** decided _(open sub-questions noted below)_
-   **Units:**
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_32](../units/safety_32_place_set_argument_syntax.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)
-   **Related:**
    [2026-02-04 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o),
    [2026-02-23 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.oj25mux4jt2e),
    [ownership.md#corerc-and-corearc-destruction-invalidating-qany](ownership.md#corerc-and-corearc-destruction-invalidating-qany)

### Problem

How generic code expresses returns derived from external place sets erased by
generics, which parameter place sets enter `ref`/type-param versus `val`
returns, and how returns determine `const` versus const-preserving mutability.

### Options considered

`safety_33b` defines (without competing rejected alternatives enumerated):

-   **`^x.erased_external` (placeholder syntax) and recursive `^x.any`:**
    `^x.any` is the union of `^x`, `^x.fields.any`, `^x.owned.any`, and
    `^x.erased_external.any` (where `erased_external` applies to places whose
    root type is symbolic as well as untyped place sets `^A`, including all
    external place sets of places in an untyped `^A`), enabling sound generic
    checking paired with `safety_35`'s associated-constant containment rule and
    sound recursive invalidation on untyped place sets such as `Core.Rc`'s and
    `Core.Arc`'s `^Q`.
    -   **Untyped `^A.erased_external`:** Including all external place sets of
        places in an untyped place set `^A` is required so `Core.Rc` and
        `Core.Arc`'s `invalidate(^Q.any)` covers external owners mutated by a
        payload's destructor (such as `T` holding `^items Core.Buf(i32)*` and
        calling `self.items->Clear()` on destruction; see
        [ownership.md#corerc-and-corearc-destruction-invalidating-qany](ownership.md#corerc-and-corearc-destruction-invalidating-qany)).
        Excluding external place sets from untyped `^A.erased_external` would
        leave `invalidate(^Q.any)` unsound for that case unless `Core.Destroy`
        separately used a typed projection such as `^Q.(as T).any`.
-   **Return exclusion rules:** `ref` and type-parameter returns -- including
    `-> ^any ref` (`2026-02-23`, attendees: `josh11b`, `zygoloid`, `chandlerc`)
    -- exclude `val` (no addresses) and `var` (destroyed at end of function)
    place sets while retaining their external and `erased_external` place sets;
    `val` returns retain `val` place sets (immutably borrowing them) and exclude
    only `var`.
    -   **`-> ^any ref` rationale (`2026-02-23`):** Callers passing a value
        disjoint from `ref` parameters should be able to assume it is not
        referenced by a `ref` return without having to add `^` labels to `val`
        parameters (while `^any` may still overlap a `val` parameter `^x` if
        another `ref` parameter overlaps `^x`, and still includes places
        referenced _by_ `x` such as `^x.erased_external.any`). C++ or unsafe
        escape hatches should not dictate `^any`'s assumption for safe Carbon
        code; unsafe code that actually returns a reference to a `val` parameter
        must write an explicit place set such as `^(any, x)` or placeholder
        `^unsafe_any` (requiring distinguishing "value places" from "reference
        places").
-   **Always-const versus const-preserving returns (and no `mutable` modifier
    on returns):** `const` on the return or a `const`-declared place set yields
    always-const; otherwise mutability matches the caller's place sets
    (const-preserving). On `2026-12-26` (`josh11b`), confirmed per-slot return
    always-const narrowing: writing `const` on one element of a compound return
    (such as `fn SplitPoint(const ref point: {.x: i32, .y: i32}) -> (ref i32,
    const ref i32) { return (point.x, point.y); }`) makes only that return slot
    (`^return.1`) always-const without affecting sibling slots (`^return.0`),
    `^point`, or `^point.any`, which remain const-preserving.
    -   **No `mutable` modifier on returns (`2026-02-04`, attendees: `josh11b`,
        `zygoloid`, `chandlerc`):** Rejected adding a `mutable` modifier on
        return types to restrict a mixed-mutability signature (such as
        `fn Tricky(ref self, const ref rhs: Self) -> ref i32` or `F8` in
        `safety_33b`) to mutable inputs. Although unannotated `-> ref` being
        const-preserving over `^(self, rhs)` can be slightly surprising, it is
        the desired behavior for const-preserving functions; callers wanting an
        always-mutable return from `self` write its place set directly
        (`-> ^self ref i32` or `-> ^y ref i32` -- noting that naming an explicit
        `^A` on `ref self` additionally makes `self` and `rhs` disjoint). C++
        interop uses a separate translation excluding `const` parameters from
        mutable returns because C++ does not use the const-preserving
        interpretation (see `safety_44`).

### Decision and rationale

Adopted the rules above (`safety_33b`), resolving the untyped
`^A.erased_external` question so `^A.erased_external` includes all external
place sets of places in an untyped place set `^A` (needed for soundness of
`invalidate(^Q.any)` on `Core.Rc` and `Core.Arc`; see
[ownership.md#corerc-and-corearc-destruction-invalidating-qany](ownership.md#corerc-and-corearc-destruction-invalidating-qany)).
On `2026-12-18`, `.erased_external` was dropped from surface syntax because it
had no practical surface-code uses; erased external place sets remain part of
the semantics of `^x.any` and deep non-overlap. On `2026-12-26` (`josh11b`),
adopted per-slot return always-const narrowing (`SplitPoint`) as recorded above.
**Open sub-questions:** whether
pointers and other types (or variant versus
invariant positions) differ for return exclusions; whether explicit `const` on a
`val` return should be invalid (`safety_32` states it should not be written);
naming return place sets for effects (`^return` from `safety_39` versus
return-only deduced place sets); and undecided `^eternal` (and whether
`const ^any` includes `^eternal` -- postponed out of Layer 1 on `2026-12-27`
[`josh11b`] into [places.md#future-work](../places.md#future-work), leaving
read-only static storage such as string literals to satisfy deduced or omitted
always-const `Core.Str` place-set arguments without a surface `^eternal` root,
while keeping open `josh11b`'s `2026-12-27` option to unify `^eternal` under
`shared ^eternal` paired with a rule identifying `shared` data without `guarded`
fields or interior mutability as immutable for globals and Rust interop, versus
splitting `const ^eternal` and `shared ^eternal`).

### Agent analysis

The `2026-12-12` agent soundness audit identified that leaving untyped
`^A.erased_external` unresolved would make `Core.Rc` and `Core.Arc`'s
`invalidate(^Q.any)` unsound whenever a payload destructor mutates an external
owner (`T` holding `^items Core.Buf(i32)*` and calling `self.items->Clear()`).
Human review adopted defining untyped `^A.erased_external` to include all
external place sets of places in `^A`.

On `2026-12-26`, review of Gap `#17` traced the apparent contradiction in
[places.md](../places.md#erased-external-place-sets-and-xany) back to a
distillation omission from
[safety_33b](../units/safety_33b_place_sets_in_returns.md) (`In F, ^x.any
includes ^x.erased_external = ^A`) and
[safety_53](../units/safety_53_higher-order_functions.md) (`^g.erased_external`
substituting `f`'s external place sets for deep non-overlap). Restored explicit
call-site substitution of erased external place sets (preserving per-constituent
`(mutability, shared)` qualifiers) in
[places.md](../places.md#erased-external-place-sets-and-xany),
[type_erasure.md](../type_erasure.md#checked-generic-bodies), and
[alias_tracking.md](../alias_tracking.md#deep-versus-shallow-non-overlap).

On `2026-12-27`, agent readiness analysis for postponing `^eternal` (moving Gap
`#49` off Tier 1 to Tier 3 for `P17`/`P18`/`P20`) analyzed the deep-immutability
boundary required for `josh11b`'s unified `shared ^eternal` option (excluding
`guarded` fields, interior mutability such as
`Core.UnsafeCell`/`Core.Atomic`/`Core.Mutex`, and non-`shared` pointers,
external place sets, or `Core.Rc`, while preserving `shared` exclusivity and
invalidation across a one-way `shared` to always-const conversion) and mapped
its coupling to Gaps `#8`, `#15`, `#16`, `#42`, `#59`, `#66`, and `#78`.

## Qualifier-only narrowing on `^default` and `.any` (no type-based filtering)

-   **Status:** decided _(`2026-12-21`; `shared` target narrowing remains
    coupled to Gaps `#14`/`#66`/`#78`)_
-   **Units:** [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_44](../units/safety_44_calling_cpp.md)
-   **Related:**
    [places.md#type-compatibility-and-aas-t](../places.md#type-compatibility-and-aas-t),
    [alias_tracking.md#overlap-and-default-aliasing](../alias_tracking.md#overlap-and-default-aliasing),
    [cpp_interop.md#returns](../cpp_interop.md#returns),
    [cpp_interop_and_permissive_mode.md](cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c),
    [capabilities.md#open-const-and-borrow-refinements](capabilities.md#open-const-and-borrow-refinements)

### Problem

Under [places.md](../places.md#single-namespace-and-unions), place-set unions
carry a single combined mutability (`const ^(A, B) == ^(const A, B)`), and
`shared` place sets are mutually exclusive with non-`shared` place sets. When
`^default` or `.any` collects reachable places of mixed qualifiers — such as a
mutable container alongside a `Core.Str` (always-const external place set), a
`Core.Arc` (`shared` owned storage), a `const` parameter, or a generic `T` —
single-qualifier `.any` poisons mutable returns to always-const, errors on
`shared`, and fails on mutable-constrained return types such as `RingQueue` or
C++ non-`const` returns (`T&`, `T*`, `std::span<T>`, synthesized C++ classes).
At the same time, using a place set's type (`of T`) to filter incompatible-type
places out of `.any` or infer non-overlap raises soundness concerns across
adapters, sum types, C++ unions, C++ casts, and `unsafe` code.

### Options considered

1.  **Per-constituent `^default` and `.any` with qualifier-only narrowing (no
    type-based filtering)** (`2026-12-21`, `josh11b`, `chandlerc`; adopted)
    -   Keep explicit user-written unions `^(A, B)` single-qualifier.
    -   Give wildcard reachability sets (`^default` and `.any`) per-constituent
        `(mutability, shared)` qualifiers (single-owned places and fields
        inherit from their owner; external place sets and `Core.Rc.owned` keep
        their own; `Core.Arc.owned` stays `shared`).
    -   In a target slot expecting a given qualifier, `^P.any` keeps only the
        constituents whose static qualifier inside the function is convertible
        to that qualifier (mutable <= const-preserving <= always-const, with
        `shared` separate) — with **no filtering by type**:
        -   Target qualifier _mutable_ (Carbon mutable-constrained parameters
            such as `RingQueue`/`Cpp.X`, all C++ non-`const` returns, and Carbon
            omitted `-> ref`/`T*`/`Core.Slice(T)` returns when `^default` has a
            mutable contributor and no const-preserving contributor): keeps only
            statically mutable, non-`shared` constituents (and only mutable
            erased external place sets of symbolic `T` at instantiation).
        -   Target qualifier _const-preserving_ (Carbon const-preserving returns
            when `^default` has a const-preserving contributor): keeps
            statically mutable and const-preserving, non-`shared` constituents
            (excluding statically always-const and `shared`, while retaining
            polymorphic erased external place sets of symbolic `T`).
        -   Target qualifier _always-const_ (Carbon and C++ `const` returns):
            keeps all non-`shared` constituents as always-const.
        -   Invalidation effects (`invalidate(^P.any)`) cover all reachable
            mutable and `shared` owners without conflict.
    -   **Pluses:** Keeps automatic place-set assignment for unannotated C++
        function signatures aligned with Carbon's default as closely as
        possible while staying broadly permissive of different `const`-correct
        C++ implementations (`josh11b`); avoids relying on place-set types to
        filter `.any` or infer non-overlap, limiting how violations of
        assumptions about unsafe code, adapters, sum types, C++ unions, or C++
        casts can escalate into undefined behavior (`josh11b`, `chandlerc`).
    -   **Minuses:** Conservatively retains unrelated-type places in
        `^default.any` (for example, `UseCppCapture` in
        [cpp_interop.md](../cpp_interop.md#calling-c-functions-and-tracking-captures)
        tracks full `^v.any` unless wrapped to return `Cpp.X(^v)`); generic
        `const ref` functions using omitted `^default.any` still retain
        symbolic `T`'s `const` erased external place sets unless they write a
        precise non-`.any` return such as `-> ^b.Elts ref T`.
2.  **Filter `.any` by target type (`of T`) in addition to qualifier**
    (rejected `2026-12-21`, `josh11b`, `chandlerc`)
    -   **Pluses:** Drops unrelated-type `const` erased external place sets
        (such as `Core.Str`'s `char`) in generic `const ref` wrappers and drops
        unrelated-type owned storage (such as `^v.owned` of `i32`) in
        `Cpp.CreateX(ref v)`.
    -   **Minuses:** Relies on type-based filtering or non-overlap that is
        unreliable across adapters, sum types, C++ unions, C++ casts, and
        `unsafe` code, increasing how violations of assumptions about unsafe
        code escalate into undefined behavior (`josh11b`, `chandlerc`).
3.  **Keep single-qualifier `.any` and either reject `^P.any` in mutable
    positions or gate it on a structural absence-of-`const`/`shared` check**
    (rejected `2026-12-21`, `josh11b`)
    -   **Pluses:** Keeps `.any` single-qualifier.
    -   **Minuses:** Fails on automatic place-set assignment for unannotated
        `const`-correct C++ functions (which lack explicit `^arr` labels and
        routinely combine `const` parameters, `std::string_view`,
        `std::shared_ptr`, or containers of views with mutable returns) and
        creates concrete-versus-generic cliffs in Carbon.

### Decision and rationale

Adopted option 1 on `2026-12-21` (`josh11b`, `chandlerc`). Carbon does not
filter place sets or infer non-overlap using types at this time: adapters, sum
types, C++ unions, C++ casts, and `unsafe` code make type-based filtering
unreliable, and avoiding it limits how violations of assumptions about unsafe
code escalate into undefined behavior. Using qualifier-only narrowing on
per-constituent `^default` and `.any` satisfies the C++ interoperability goal
that automatic place-set assignment for unannotated C++ function signatures
match Carbon's defaults as closely as possible while staying broadly permissive
of different `const`-correct C++ implementations.

### Agent analysis

Agent analysis (`2026-12-21`) additionally noted that implicit type-based
filtering would leak private field types into public contracts (for example,
adding a private `Entry` field to `Stats` would silently widen
`Lookup(ref stats: Stats, ref table: Core.Buf(Entry)) -> ref Entry` and break
callers), and verified that dropping type filtering keeps
`GetInt[T: I](const ref x: T) -> ^x.any i32*` sound while confining the
mutability-precision cost to generic `const ref` wrappers using `^default.any`
(avoided by writing precise non-`.any` returns such as `Core.Buf.Ref`'s
`-> ^Elts ref T`).

Subsequent adversarial review (`2026-12-23`) identified five soundness
refinements reflected in [places.md](../places.md) and
[alias_tracking.md](../alias_tracking.md):

-   **Const-preserving instantiation:** Excluding always-const constituents
    applies only to constituents statically known always-const in the generic
    signature; at instantiation of symbolic `T`, all non-`shared` erased
    external place sets and `Core.Rc` owned place sets (including always-const
    ones) must be retained so const-preserving generics (`GetInt`) cannot strip
    `const`.
-   **`Core.CppCompat.Const(T)` subobjects and associated place sets:**
    `Core.CppCompat.Const(T)` subobjects stay always-const inside `.any` rather
    than inheriting their enclosing owner's mutability, and `impl` bindings of
    a const-preserving associated place set `let ^B` must preserve qualifier
    containment within `^self.any` (rejecting binding const-preserving `let ^B`
    to always-const subobjects not visible as `const` in `Self`'s public
    signature, such as `Core.CppCompat.Const(T)` fields, `const ^Sum`
    invariants, or private `^eternal` fields).
-   **`Core.Rc.owned` retention on value and `var` parameters:** Non-`val`
    returns exclude value/`var` places, fields, and non-transferred
    single-owned places, while retaining external place sets, erased external
    place sets, and multiple-ownership (`Core.Rc`) owned place sets so
    returning `*r` from a value parameter `r: Core.Rc(T)` (or generic `x: T`
    instantiated with a wrapper holding `Core.Rc`) stays tracked for
    invalidation.
-   **No `const`-stripping during deduction of promoted mutable `^A`:** Passing
    `^A` to a `const` class parameter (`Core.Str(^A)`) normalizes the argument
    to `const ^A`, invariant `const`-wrapped positions (`Core.Str(^A)`,
    `Core.Slice(const ^A T)`) cannot deduce promoted mutable `^A`, covariant
    `const ^A T*` checks `arg_ps <= const ^F` when `^A` is fixed and preserves
    `arg_ps`'s own mutability without stripping `const` when widening unfixed
    `^A`, and `const ^A ref x` with promoted mutable `^A` rejects always-const
    arguments (`^x <= ^A`) while staying read-only in the body.
-   **Per-constituent `^default` versus single-qualifier `[^A]`:** Keeping
    `^default` per-constituent (selecting target qualifier _mutable_ only for
    unannotated non-`const`, non-`val` uses of `^default.any`, and dropping any
    special "only `const` -> `const`" branch) preserves mixed `val` returns,
    `const` returns, tuple returns, and `Core.Rc` value parameters without a
    refactoring cliff.

## Promoting deduced const-preserving parameters and omitted `const` class arguments

-   **Status:** decided _(`2026-12-19` to `2026-12-26`)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md)
-   **Related:**
    [Packaging type with place-set parameters and pointer parameter mutability](#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability),
    [Qualifier-only narrowing on `^default` and `.any` (no type-based filtering)](#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering),
    [places.md#explicit-place-set-parameters-and-arguments](../places.md#explicit-place-set-parameters-and-arguments),
    [places.md#implicit-introduction-on-first-use](../places.md#implicit-introduction-on-first-use),
    [alias_tracking.md#variance-and-implicit-conversions](../alias_tracking.md#variance-and-implicit-conversions)

### Problem

1.  Allowing a deduced const-preserving `[^A]` to satisfy a mutable-constrained
    class parameter in a function signature
    (`fn G[^A](ref x: RingQueue(^A u8))`) while keeping `^A` const-preserving in
    the body prevented the body from naming `RingQueue(^A u8)` in locals or
    calling mutable methods on it.
2.  Stating unconditionally that omitted non-pointer type arguments default to
    mutable contradicted `-> ^default.any` for returns and prevented
    `s: Core.Slice(const i32)` from accepting both mutable and always-const
    slices with const-preserving returns while `Core.Slice` remains invariant.

### Options considered

**Promoting deduced const-preserving parameters (`2026-12-19` to
`2026-12-22`):**

1.  **Unified B2 -- Promote `[^A]` (and select target qualifier _mutable_ for
    `^default`) on either a direct mutable-constrained signature position or
    all-mutable contributing parameters** (`josh11b`, adopted):
    -   An unannotated deduced `[^A]` (explicit `[^A]` or implicitly introduced
        in a `fn` or `impl` header -- never explicit `[^A const]` and never an
        enclosing `class`/`impl` parameter) promotes to mutable across the
        entire signature and body when either: (1) `^A` appears directly in a
        mutable-constrained signature position (such as `RingQueue(^A u8)`), or
        (2) its contributing parameters include at least one mutable contributor
        and zero const-preserving contributors.
    -   For per-constituent `^default`, having at least one mutable contributor
        and zero const-preserving contributors selects target qualifier
        _mutable_ for unannotated non-`const`, non-`val` uses of `^default.any`.
    -   A value parameter's own place `^x` (and a `var` parameter's own place)
        does not count as a const-preserving or mutable contributor blocking
        `^default` promotion (`2026-12-22`, `josh11b`), since `^x` is already
        excluded from non-`val` returns; explicit external place sets in `x`'s
        type (such as `Core.Slice(const i32)` or `Core.Slice(i32)`) still
        contribute according to their own mutability.
    -   **Pluses:** Matches developer expectations that declarations written
        with `ref` and without `const` yield mutable places in returns and
        bodies (`josh11b`); aligns with open-discussion and safety-unit
        consensus; resolves `fn G[^A](ref x: RingQueue(^A u8))` cleanly across
        signature and body without extra `[^A mutable]` boilerplate.
    -   **Minuses:** Slightly broader rule than B1 (promotion depends on
        whether any const-preserving contributor is present).
2.  **Option B1 -- Promote `[^A]` only on a direct mutable-constrained
    signature position** (`2026-12-19`, not adopted; retained as a valid
    alternative if later motivated):
    -   Keeps `^default` and `[^A]` const-preserving unless directly constrained
        mutable by a type parameter such as `RingQueue(^A u8)`.
    -   **Pluses:** Single-clause statement.
    -   **Minuses:** Leaves declarations with only mutable `ref` parameters
        keeping `^default` const-preserving rather than mutable.
3.  **Option C -- Require explicit `[^A mutable]` everywhere** (`2026-12-19`,
    rejected by `josh11b`):
    -   **Minuses:** Works against concise place-set annotations in function
        signatures.

**Omitted arguments on const-preserving class parameters (`2026-12-20`):**

1.  **Non-return mutable default (2a) plus fresh const-preserving
    `^_1 <= ^default` for omitted `const` in non-writable parameter positions
    (2b Option P1)** (`josh11b`, adopted):
    -   Scope the omitted non-pointer mutable default to non-return contexts
        with a default place set (parameters and locals); returns default to
        `^default.any` / `const ^default.any`.
    -   In non-writable parameter positions (such as by-value
        `Core.Slice(const i32)` or `Core.Optional(const i32*)`), omitted `const`
        introduces a fresh const-preserving `^_1 <= ^default`.
    -   **Pluses:** Lets `fn SubSlice(s: Core.Slice(const i32)) ->
        Core.Slice(i32)` and `fn Sum(s: Core.Slice(const i32)) -> i32` accept
        both mutable and always-const slices and preserve mutability on returns
        even while `Core.Slice` remains invariant.
    -   **Minuses:** Left omitted `const` behind writable indirection
        (`ref a: const i32*`, `ref s: Core.Slice(const i32)`, `pp: (const
        i32*)*`, `s: Core.Slice(const i32*)`, `r: Core.Rc(const i32*)`) to be
        settled separately (resolved `2026-12-26` below).

**Omitted `const` in writable parameter positions (`2026-12-26`):**

1.  **Always-const (`^_1 const <= ^default`) in writable parameter positions,
    keeping `var x: T` writable** (`josh11b`, adopted):
    -   In any writable parameter position (`ref`, `const ref`, `shared ref`,
        `var`, behind mutable or const-preserving pointers, or inside type
        arguments of classes with `unsafe owned` or non-always-const external
        place sets), omitted `const` introduces a fresh always-const
        `^_1 const <= ^default` (not blocking `^default` promotion to mutable).
        Always-const `ref` parameters (`[^B const]` or enclosing `^B const`)
        start non-writable, matching always-const pointer parameters.
    -   **Pluses:** Consistent with implicitly named `const ^A` in writable
        parameter positions (Design 2c), preserves C++ qualification-conversion
        soundness (`const int*&`, `const int**`, `std::span<const int>&`),
        allows callees to store always-const values back into `ref` parameters,
        keeps `IdSliceRef` / `IdPtrRef` valid, and avoids poisoning `^default`
        promotion.
    -   **Minuses:** Single-parameter const-polymorphic handle mutators such as
        `Advance(ref s: Core.Slice(const i32))` must declare explicit `[^A]`
        (`fn Advance[^A](ref s: Core.Slice(^A i32))`).
2.  **Const-preserving (`^_1 <= ^default`) in all parameter positions**
    (rejected):
    -   **Pluses:** Allows `Advance(ref mut_slice)` without `[^A]`.
    -   **Minuses:** Conflicts with C++ `[conv.qual]` soundness, breaks Design
        2c's adding-`^A` consistency, blocks assigning always-const values to
        `ref p: const i32*`, and poisons `^default` promotion.
3.  **Hybrid split across writable containers** (rejected):
    -   **Minuses:** Adds syntactic special cases without avoiding C++
        `[conv.qual]` or local-`var` inconsistencies.

### Decision and rationale

Adopted Unified B2 (retaining B1 as a documented alternative) and Option P1 with
non-return scoping (`2026-12-19` to `2026-12-22`, `josh11b`). Declarations that
omit `const` in their parameter list produce mutable places in returns and
bodies as developers expect, value parameters do not block `^default` from
selecting mutable since they are already excluded from non-`val` returns, and
omitted `const` on non-writable view parameters accepts both mutable and
always-const inputs while preserving mutability. On `2026-12-24` (`josh11b`,
`chandlerc`), top-level pointer parameter mutability was resolved by adopting
Design 2c -- narrowing Unified B2 promotion to explicitly declared `[^A]` and
`impl` headers while moving implicitly introduced `fn` `^A` to its single-pass
resolution rule (see
[Packaging type with place-set parameters and pointer parameter mutability](#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability)).
On `2026-12-26` (`josh11b`), omitted `const` in writable parameter positions was
settled as always-const (`^_1 const <= ^default`, keeping `var x: T` writable)
for consistency with implicitly named place sets and stronger general soundness.

### Agent analysis

Adversarial review (`2026-12-23`, updated `2026-12-26`) verified that:

-   Under non-pointer class invariance, safe bodies returning omitted-argument
    views (`Core.Str()`, `Core.Slice(i32)`, `Core.BufWriter()`) cannot
    implicitly widen `^_1 <= ^default` to `^default.any` and therefore use
    explicit return place sets or explicit zero-`unsafe` `.Widen(`...`)` helpers
    ([library_examples.md](../library_examples.md#coreslice)), and
    `Core.Rc(const i32*)` is a writable indirection (due to shallow copy-depth
    borrowing) rather than a non-writable parameter position.
-   For `call(`...`)` facet types, Design 2c's writable context applies to
    _outer_ implicit `^A`, while omitted place sets and parameter `^any` written
    inside them scope freshly to the inner callable's own parameter list and
    return.
-   `var p: const i32*` starts writable for omitted `const` (introducing static
    always-const `^*p == ^_1 const <= ^default`), while remaining covariant at
    call sites for top-level pointers because `var p` copies the pointer by
    value (matching C++ `void F(const int* p)`), unlike `ref p: const i32*` or
    `var s: Core.Slice(const i32)`.

## Existential return place sets for disjoint subsets

-   **Status:** decided _(Carbon will support existential return place sets
    for `split_at_mut`-style disjoint subsets; concrete syntax and
    private-global return handling remain open)_
-   **Units:** [safety_33b](../units/safety_33b_place_sets_in_returns.md)
    _(related: [safety_34](../units/safety_34_place_set_shortcuts.md))_
-   **Related:**
    [2025-11-21 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.gpnogridy9gd)

### Problem

How a function (such as a `split_at_mut` equivalent on a slice or `Buf`) can
return multiple views or pointers whose place sets are mutually disjoint while
each overlaps (is contained in) an input place set -- communicating non-overlap
to callers without seeing the function definition -- and how that interacts with
`safety_34` forbidding implicitly introducing an unconstrained `^A` only in a
return (`fn F() -> ^A i32*`).

### Options considered

1.  **Support existential return place sets for disjoint subsets**
    (`2025-11-21`, attendees: `burakemir`, `josh11b`, `danakj`; placeholder
    sketch `fn Split(in: Buf(T)) -> (Span(T, ^in.Elts?1), Span(T, ^in.Elts?2))`)
    -   Returns introduce fresh existential place sets that are mutually
        disjoint and contained in an input place set (distinct from implicitly
        introducing an unconstrained `^A` in `fn F() -> ^A i32*`, which remains
        illegal per `safety_34`).
    -   **Pluses:** Lets callers pass split halves to APIs requiring disjoint
        parameters or parallel scoped tasks while tying invalidation of both
        halves to the parent place set (`2025-11-21`).
    -   **Minuses:** Concrete syntax and type-checking rules are not yet
        specified.
2.  **Omit existential return place sets** (rely on `unsafe` for disjoint slice
    splits)
    -   **Pluses:** Avoids adding existential place-set syntax and rules.
    -   **Minuses:** Cannot express `split_at_mut`-style safe disjoint
        sub-ranges in signatures without losing non-overlap information at the
        caller (`2025-11-21`).

### Decision and rationale

**Decided:** Carbon will support existential return place sets for
`split_at_mut`-style disjoint subsets (option 1), with concrete syntax left
open. Implicitly inventing an unconstrained place set only in a return
(`fn F() -> ^A i32*`) remains illegal (`safety_34`). Also open from
`2025-11-21`: whether existential return place sets are needed for returning
pointers to private globals from an `impl` file (beyond `const ^eternal` in
`safety_33b` and public place-set aliases / `abstract` place sets in
`safety_46`, `safety_52`, and `safety_55`).

## Terse `=>` return extended-type inference

-   **Status:** decided _(`2026-12-23`, `josh11b`; safety effects on `=>` remain
    open in
    [safety_effects.md](safety_effects.md#function-effect-annotation-syntax),
    and place-set deduction for `-> auto` / `-> fwd auto` remains open)_
-   **Units:** None _(resolves alternative deferred from
    [proposal #5434](/proposals/p005434-ref-parameters-arguments-returns-and-val-returns.md#-infers-form-not-just-type)
    and pending
    [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389))_
-   **Related:**
    [proposal #3848 (Lambdas)](/proposals/p003848-lambdas.md),
    [proposal #5434 (`=>` infers form, not just type)](/proposals/p005434-ref-parameters-arguments-returns-and-val-returns.md#-infers-form-not-just-type),
    [PR #5389 (Generic across extended types)](https://github.com/carbon-language/carbon-lang/pull/5389),
    [places.md#terse--returns](../places.md#terse--returns),
    [flow_sensitivity.md#auto-deduction](../flow_sensitivity.md#auto-deduction),
    [safety_effects.md#function-effect-annotation-syntax](safety_effects.md#function-effect-annotation-syntax)

### Problem

[Proposal #5434](/proposals/p005434-ref-parameters-arguments-returns-and-val-returns.md#-infers-form-not-just-type)
kept terse `=>` functions deducing only the return type (always returning an
initializing `var` expression, matching `-> auto`) because inferring a `ref` or
`val` return from the expression after `=>` would often require marking
parameters `bound` (or inferring `bound`), and pending
[PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389) carried
that deferral forward until memory safety matured. With place sets replacing
`bound` and belonging to `Core.ExtType`, how should `=>` determine the return's
extended type -- including ephemeral references (which have no return category)
and private fields or place sets in public `=>` methods?

### Options considered

1.  **Infer return `Core.ExtType` (category and place set) from `expr`, decay
    ephemeral references to `var`, and reject private place sets in public `=>`
    functions** (`2026-12-23`, `josh11b`; adopted)
    -   `=>` determines the return's extended type (`Core.ExtType`) from the
        extended type of the expression after `=>`, including both its category
        (`val`, `ref`, `var`, and compound tuple/struct forms) and its place set
        and qualifiers (with durable entire references normalizing to `ref`,
        runtime phase kept, and copying `val` returns carrying no borrow place
        set).
    -   Ephemeral references (such as `MakePair().0`) decay to initializing
        `var T` (Option 1A), while dangling `val`/`ref`/pointer returns into
        `var` parameters or temporaries are rejected.
    -   Public `=>` functions and methods cannot infer a return place set naming
        a `private` field or `private` place set (Option 2A), matching the
        `2026-03-30` public-only place-set rule for explicit signatures.
    -   **Pluses:** Resolves the deferral in `#5434` and `#5389` now that place
        sets eliminate `bound` parameter annotations; preserves ergonomic terse
        member/element returns from temporaries (`MakePair().0`); keeps public
        visibility simple without resolving multi-enclosing-place-set ambiguity
        (`josh11b`).
    -   **Minuses:** Public getters returning a `private` `ref` or non-copying
        `val` field cannot use terse `=>` without an explicit `->` signature.
2.  **Keep `=>` returning initializing `var` (`-> auto`)** (`#5434` / `#5389`
    interim rule; superseded `2026-12-23`)
    -   **Pluses:** Simple pre-safety rule avoiding `bound` annotations
        (`#5434`).
    -   **Minuses:** Explicitly deferred to the memory safety design because
        terse `=>` functions could not return references or borrowed values
        (`#5434`, `#5389`).
3.  **Reject ephemeral references after `=>`** (Option 1B; rejected
    `2026-12-23`, `josh11b`)
    -   **Pluses:** No implicit category decay on `=>`.
    -   **Minuses:** Rejects common expressions such as
        `fn First() => MakePair().0;`, forcing block syntax or explicit
        conversions.
4.  **Widen private place sets in public `=>` methods to an enclosing public
    place set or `^self.any`** (Option 2B; deferred to future work `2026-12-23`,
    `josh11b`)
    -   **Pluses:** Broad widening to `^self.any` lets developers write terse
        public getters without worrying about place sets until they need more
        precision (`josh11b`).
    -   **Minuses:** Narrow widening must answer ambiguity questions when
        multiple enclosing public place sets exist; broad widening to
        `^self.any` is pretty broad and ignores applicable defined public place
        sets (`josh11b`).

### Decision and rationale

Adopted option 1 on `2026-12-23` (`josh11b`). Determining the return
`Core.ExtType` (both category and place set) from the expression after `=>`
resolves the alternative deferred in `#5434` and `#5389`. Decaying ephemeral
references to `var` (1A) preserves existing `=>` ergonomics where no ephemeral
return category exists, and rejecting private place sets in public `=>`
functions (2A) is much simpler for now, leaving widening (2B, including broad
`^self.any` widening) as future work. Placed in `P5` alongside `auto` deduction
and two-pass flow sensitivity.

### Agent analysis

Agent adversarial review (`2026-12-23`) additionally noted:

-   Changing `=>` to infer extended types breaks the pre-safety equivalence
    `=> expr` == `-> auto { return expr; }` in `/docs/design/functions.md` and
    requires updating `/docs/design/functions.md` and `/docs/design/values.md`
    when `P5` lands.
-   Return-validity and public-visibility checks must apply recursively across
    compound tuple/struct extended types, pointer and class place-set arguments,
    and returned capturing functions (including by-object `[var x]` capture
    fields, whose anonymous field place `^self.x` must not leak as a private
    name from a public `=>` function).
-   Under Option 2A, `fn DerefRc(r: Core.Rc(i32)) => *r;` and
    `fn DerefArc(a: Core.Arc(i32)) => *a;` are blocked until Gap `#65` exposes
    public default place sets instead of `private abstract ^DefaultRcPlaceSet` /
    `^DefaultArcPlaceSet`.
-   Refactoring `fn First(const ref a: i32, const ref b: i32) => a;` into
    `-> ref i32 { return a; }` widens the return place set from `^a` to
    `^default.any`, and editing a public `=>` expression directly changes its
    inferred API contract.
-   Under `P1`-`P6a` class place-set invariance, `=>` improves view ergonomics
    (for example,
    `fn SliceStr(s: Core.Str(), start: i64, count: i64) => s.SubStr(start, count);`
    infers `Core.Str(^_1)` matching `s`'s fresh parameter rather than widening
    to `const ^default.any`).

## Place-set shortcuts (implicit introduction, disjoint caret, any, member shorthand)

-   **Status:** decided _(open sub-questions noted below)_
-   **Units:**
    [safety_34](../units/safety_34_place_set_shortcuts.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [2026-01-06 to 2026-01-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg),
    [2026-01-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z),
    [2026-02-02 a open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.wpmfcwjutvne),
    [2026-02-03 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.adg134w8kduj),
    [2026-02-04 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o),
    [2026-02-23 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.oj25mux4jt2e),
    [2026-11-19 generic effect syntax discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk),
    [#8344: Place set declaration and definition syntax in scopes](https://github.com/carbon-language/carbon-lang/issues/8344),
    [presentation/21_aliasing_again.md](../presentation/21_aliasing_again.md)

### Problem

How to minimize the source footprint of safety annotations (since the compiler
is the primary audience; explicitly rejecting hiding annotations in a separate
file, `safety_34`).

### Options considered

1.  **Implicit introduction on first use:** An undefined `^A` in a signature
    implicitly introduces `[^A]`; explicit declarations remain required for
    explicit parameters (for example, `class C(^A of i32)`) and interface/type
    members.
    -   **Whole-signature consistency versus fixing on first encounter
        (`2026-02-03`, attendees: `josh11b`, `chandlerc`; refined
        `2026-02-04`):** Rejected fixing an implicitly introduced `^A`'s
        properties from its lexically first encounter (which would reject
        `fn F(const ^A ref x:` ...`, ^A ref y:` ...`)` because `^A`'s first use
        is always-const / const-preserving). Chose instead to determine `^A`
        consistently across all uses in the signature -- supporting the
        `2026-02-03` principle that adding `^A` across parameters and returns
        should not change meaning, and refined on `2026-02-04` so implicitly
        introduced `^A` was equivalent to `[^A]` with per-binding `^x <= ^A`
        mutability constraints (later refined on `2026-12-24` as Design 2c
        below so explicit `[^A]` and `impl` headers use uniform type-expression
        rules while implicit `^A` in `fn` parameter lists mirrors omitted
        place-set defaults).
    -   **Type inference and member access (`2026-01-20`, attendees:
        `chandlerc`, `josh11b`, `zygoloid`):** An implicitly introduced `^X`
        acquires the type of its first binding (`^X ref a: C`), becomes untyped
        if also used with a different type (`^X ref a: C, ^X ref b: D`), and
        for simple member access (`^X.y`) must have been introduced earlier and
        have a single consistent type across the signature (rejecting both
        `^X ref a: C, ^X.y ref e: E, ^X ref b: D` and
        `^X ref a: C, ^X ref b: D, ^X.y ref e: E`).
    -   **Explicit-only `^A` for const-generic functions (`2026-02-02 a`,
        revisited and adopted as Design 2c on `2026-12-24`, `josh11b`,
        `chandlerc`):** Originally rejected on `2026-02-02 a` / `2026-02-04` in
        favor of making implicit `^A` equivalent to `[^A]` (with Model B
        pointer parameters). Revisited on `2026-12-24` as **Design 2c**:
        explicitly declared `[^A]` (and `impl` headers) uses uniform
        const-preserving type-expression rules, while implicitly introduced `^A`
        in `fn` parameter lists mirrors omitted place-set defaults (bare `^A`
        mutable, `const ^A` in non-writable parameter positions
        const-preserving, always-const-only uses always-const; see
        [Packaging type with place-set parameters and pointer parameter mutability](#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability)).
    -   **`^A` disjoint from `^default` (`2026-02-23`, attendees: `josh11b`,
        `zygoloid`, `chandlerc`):** Considered letting an explicitly named `^A`
        overlap `^default` (for parameters or default returns) to reduce the
        need for `^any`, and rejected it: "once you start being explicit, you
        have to finish by being explicit" (`chandlerc`), aligning syntactic
        additions with narrowing from maximum overlap toward safety (`josh11b`).
    -   **Scope within type expressions (decided `2026-12-24` in favor of
        whole-signature scope; originally open `2026-11-19`, attendees:
        `chandlerc`, `josh11b`):** Adopting Design 2c on `2026-12-24` resolved
        this in favor of whole-signature scoping for implicitly introduced `^A`
        in `fn` parameter lists, since implicit `^A` in `fn Pick(b: bool,
        x: const ^A i32*, y: const ^A i32*) -> ^A i32*`, `Median`, and
        `SetConst` spans multiple parameter and return type expressions (while
        requiring explicit `[^A]` in `[`...`]` deduced lists and for `shared` /
        `abstract` place sets). See also
        [erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).
2.  **Bare `^` for anonymous disjoint parameters** versus inventing an unused
    name `^X`:
    -   **Pluses of `^`:** No invented name; avoids two names for the same
        object; being disjoint is visible without checking whether `^X` repeats.
    -   **Whitespace rule (`2026-12-26`, `josh11b`):** Originally described as
        requiring a trailing space, which made type-argument uses such as
        `C(^ )` awkward. Refined to match Carbon's
        [symbolic operator whitespace rules](/docs/design/lexical_conventions/symbolic_tokens.md#overview):
        prefix `^<place-unary-expr>` has no whitespace after `^`, so `^` parses
        as bare disjoint `^` whenever it is followed by whitespace
        (disambiguating `p: ^ C*` from `p: ^C*`, and `^ (i32, i32)*` from
        `^(A, B)`) or immediately by a closing bracket or separator (`,`, `;`,
        `:`, `)`, `]`, `}` -- allowing `C(^)`, `C(const ^)`, `Core.Str(^)`, and
        `Pair(^, ^B)` with no trailing space; before postfix `*`, bare disjoint
        `^` requires an explicit pointee type because `^*` starts prefix
        dereference and `^ *` violates postfix `*`'s no-leading-whitespace
        rule).
    -   **Return inclusion sub-decision:** On `2026-02-23`, `zygoloid` and
        `chandlerc` initially leaned toward excluding `^` from default returns
        as a simpler story to explain (while `josh11b` noted including it covers
        more use cases by distinguishing `^` from `^A`); `safety_34` later
        decided `^` stays **included** in `^default` for returns (matching
        `presentation/21_aliasing_again.md`) because using `^` to exclude
        parameters from returns was unclear in examples.
3.  **`^any` in parameters** (chosen over `^_` on `2026-02-23`) versus unused
    `^S` with `[[may_overlap(^C, ^S)]]` (extra boilerplate) or `^default`
    (overly restrictive because it disallows overlap with `^C`):
    -   **Why `^any` over `^_` (`2026-02-23`):** Other uses of `_` mean "unused"
        and remain valid for callers if replaced by a fresh unused name, whereas
        `^any` means "may overlap anything" (the opposite of a fresh disjoint
        name). Caveat noted: the name `^any` can be misleading in cases where it
        excludes something (such as `val` places in `ref` returns).
    -   `^any` may overlap parameters marked `^` both at the call site and
        inside the callee, so bare `^` is deeply disjoint from all other
        parameters except `^any` (excluding `^` compromises the accuracy of the
        name "any" and yields confusing returns; symmetric rule clarified
        `2026-12-15` in
        [places.md](../places.md#disjoint--and-overlapping-any-in-parameters)).
    -   **Parameter `^any` desugaring (`2026-12-26`, `josh11b`):** Each
        syntactic occurrence of `[const | shared] ^any` in a function parameter
        list desugars to a fresh deduced parameter `^_i` with symmetric deep
        `[[may_overlap(^_i, ^P)]]` against every other parameter `^P` (while
        preserving value-parameter immutable-borrow non-overlap and forbidding
        `^any` in class fields and locals):
        -   _Mutability (adopted: match parameter-default mutability; rejected:
            pointer/class split and const-preserving everywhere):_ Bare `^any`
            is always-const in `const`-declared class parameters and mutable
            elsewhere; `const ^any` is const-preserving in non-writable
            parameter positions and on `const ^any ref`, and always-const in
            writable parameter positions. Keeps `Core.Slice(i32)`,
            `Core.Slice(^ i32)`, `Core.Slice(^A i32)`, and
            `Core.Slice(^any i32)` uniform without introducing use-site
            `mutable ^any` syntax.
        -   _`shared` (adopted: reject `shared` on non-`shared` `^any` /
            `const ^any`, allow explicit `shared ^any` -> `[shared ^_i]`;
            rejected: forbidding `shared ^any`):_ Preserves `shared`
            exclusivity while supporting `SharedHolder(shared ^any)`.
        -   _Return `^default` membership (adopted: exclude `^_i` from
            `^default`, keep in explicit `-> ^any`; rejected: include `^_i` in
            `^default`):_ `^any` is specifically for places the function does
            not use or need to constrain, so callers do not expect them in
            default returns and they should not block `^default` promotion.
        -   _Classes with disjoint parameters such as `Pair(^C, ^any)` (adopted:
            intersect `^_i`'s generated `[[may_overlap]]` with enclosing class
            preconditions; rejected: ill-formed):_ Matches the "unused by the
            function" use case with minimal hassle while honoring `Pair`'s own
            non-overlap invariant.
4.  **`^X` shorthand for `^self.X` in `class` scope**
    ([2026-01-06 to -07 discussions](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):
    member names are already in scope inside the class, have no standalone
    meaning without an instance, and writing `self.` is more burdensome in
    signatures than in function bodies.

### Decision and rationale

Adopted all four shortcuts (`safety_34`), and on `2026-12-26` (`josh11b`)
settled parameter `[const | shared] ^any` desugaring (mirroring
parameter-default mutability, rejecting `shared` on non-`shared` `^any` while
allowing `shared ^any`, excluding `^_i` from `^default` while keeping it in
return `^any`, and intersecting `[[may_overlap]]` with enclosing class
non-overlap preconditions). **Open sub-questions:** restricting
implicitly introduced names to start with uppercase or `_` (to catch typos);
interface place-set parameters (`Factory(^F of T: type)`) versus generic
associated types (`Result(^F)`, scoping `^F` to only methods that need it at the
cost of adding GATs); omitting `^F` in `impl` to use `^default`; omitting
`forall [T: type]` in `final impl Ptr(^A) as Factory(^F i32)`; and whether to
use a `place` introducer in function signatures
([#8344](https://github.com/carbon-language/carbon-lang/issues/8344) -- on
`2026-12-24`, `josh11b` noted two reasons to consider `place`: clarifying when a
place parameter is introduced, such as distinguishing whether a place parameter
in a higher-order function belongs to a parameter's function type or to the
outer signature, and improving error recovery because `^A` is normally followed
by `ref` except when introducing an explicit place parameter).

### Agent analysis

Agent conflict auditing (`2026-12-15`) led to two updates in
[places.md](../places.md#place-set-shortcuts):

-   **Symmetric overlap between `^any` and bare `^` (`2026-12-15`, hardened
    `2026-12-26`):** The `2026-12-15` audit found that allowing `^any` to
    overlap bare `^` at call sites without exempting `^any` from bare `^`'s
    callee-side disjoint guarantee enabled heap use-after-free
    (`fn BreakDisjoint(^ ref x: Core.Box(i32), p: ^any i32*) { x = .Make(2);
    Core.Print(*p); }`). Human review kept `2026-02-23`'s decision allowing
    `^any` to overlap `^` and updated `places.md` symmetrically. Fresh-context
    adversarial auditing of the `2026-12-26` desugaring surfaced five
    soundness hardenings incorporated into
    [places.md](../places.md#disjoint--and-overlapping-any-in-parameters):
    1.  _`var` parameter `disjoint owned` storage:_ Moving `~b` into `var b:
        Core.Box(i32)` transfers `disjoint owned ^b.Elt` without invalidating
        caller pointers into it, so `^_i` must still be allowed to overlap
        `disjoint owned` storage (and its subobjects or `.any`) transitively in
        `^v.owned.any` (and symbolic `^v.owned.any`), excluding only `^v`
        itself, direct fields, and `^v`'s own inline `may_overlap owned` places
        (before any `disjoint owned` hop).
    2.  _`shared` exclusivity:_ `shared ^_i` overlaps non-`shared` `^P.any`
        only at `shared` constituents (`Core.Arc`, `shared` external sets, or
        symbolic `T`'s `.any`), and non-`shared` `^_i` overlaps `shared ^P.any`
        only at non-`shared` locked `guarded` places.
    3.  _Enclosing class suppression direction:_ Suppress `[[may_overlap(^_i,
        ^P)]]` only for an excluded partner `^E`, a constituent of a union
        `^E`, or a subset `^P <= ^E` (not a superset `^E <= ^P`).
    4.  _Grammar and `abstract` scope:_ Restrict parameter `^any` to standalone
        `[const | shared] ^any` in function parameter lists (excluding `impl`
        headers, `[`...`]` outside `call(`...`)` constraints, `abstract ^any`,
        unions, projections, subsets, and `[[`...`]]` constraints), and add
        `const ^any` alongside omitted `const` and implicit `const ^B` in the
        non-writable recursion.
    5.  _`Work` example alignment:_ Updated `class Work(^C of Context, ^S const
        of Scope)` in `places.md` and `test_cases.md` (matching its read-only
        `scope` pointer and fixing `GoodWork`'s omitted local `let work:
        Work()`).
-   **Implicit `^A` mutability:** The `2026-12-15` audit caught that
    `places.md`'s rule ("acts as mutable if never used with `const` in any
    parameter", carried over from `safety_34`) forced `^A` to mutable on
    `fn ReadSlice(s: Core.Slice(^A i32)) -> ^A ref i32` and left mixed-parameter
    void functions unclassified. Human review initially rewrote `places.md`
    strictly around `[^A]` matching the `2026-02-04` decision; on `2026-12-24`,
    human review superseded that rule for `fn` parameter lists by adopting
    Design 2c (above), keeping explicit `[^A]` and `impl` headers on uniform
    type-expression rules while letting implicit `^A` in `fn` parameter lists
    mirror omitted place-set defaults.

## Extended-type literals, value place sets, and `require forall` in constraints

-   **Status:** decided _(`2026-12-27`, `josh11b`)_
-   **Units:** None (arose reconciling `#5389` `Core.ExtType` with place sets
    and Gap `#14`)
-   **Related:**
    [places.md#place-set-argument-syntax](../places.md#place-set-argument-syntax),
    [erasure.md#overloading-and-impl-selection](../erasure.md#overloading-and-impl-selection),
    [capabilities.md#const-preserving-corederef-coreindexwith-and-corememberbind](capabilities.md#const-preserving-corederef-coreindexwith-and-corememberbind),
    (pending) proposal
    [#5389](https://github.com/carbon-language/carbon-lang/pull/5389)

### Problem

How `exttype(`...`)` literals spell place sets and qualifiers so identical
tokens denote the same `Core.ExtType` value in every context, how `exttype(val
T)` stays sound when the same `Core.ExtType` variable appears in both parameter
and return positions (such as `fn Id(generic E: Core.NoVarExtType, fwd x: E) ->
fwd E`), and
how named constraints universally quantify erased place-set parameters without
requiring general higher-ranked `type` witness tables.

### Options considered

1.  **Non-defaulting `exttype(`...`)`, uniform `exttype(val T) ==
    exttype(^none val T)`, and safety-local erased place-set `require forall`**
    (`2026-12-27`, `josh11b`, adopted)
    -   `exttype(`...`)` is a non-defaulting context (like class fields):
        every `ref` requires an explicit `^` place set (`exttype(^A ref T)`
        inherits `^A`'s mutability; `exttype(const ^A ref T)` is always-const;
        `exttype(shared ^A ref T)` is `shared`), nested pointer/view arguments
        cannot omit place sets, and `const ^A val T` / `shared ^A val T` are
        rejected.
    -   Bare `exttype(val T)` uniformly means `exttype(^none val T)` in both
        `Core.ConvertsInto` and `Core.ConvertsFrom`. Copying types (`i32`,
        `char`, `^A T*`, `Core.Slice`, `Core.Str`, `Core.View`) collapse
        `exttype(^A val T)` to `exttype(val T)`, while non-copying or symbolic
        types do not convert `^A val T -> val T`, blocking zero-`unsafe` heap
        UAF through `Id(exttype(val Core.Box(Big)), b)`.
    -   `Core.ConvertsInto` / `Core.ConvertsFrom` enforce place-set containment
        and mutability monotonicity, reject `^unsafe` unless `maybe_unsafe`,
        and do not convert `shared ^A ref T` to non-`shared` `^B val T`.
    -   Named constraints may write `require forall [^S` ...`]` strictly over
        erased place-set parameters (unifying `Core.ValSelf(I)` onto
        `forall [^S const of Self] exttype(^S val Self)` and `Core.RefSelf(I)`
        onto `forall [^S of Self] exttype(^S ref Self)`), lowering to a single
        unquantified witness in the typecheck pass with zero runtime overhead.
    -   **Pluses:** Identical `exttype(`...`)` tokens always produce the same
        `Core.ExtType` value; sound under symmetric forwarding; zero runtime
        witness overhead; LL(1)-unambiguous syntax (`forall` is already a
        keyword) forward-compatible with general higher-ranked facets later;
        avoids adding a blocking non-safety `RequireForall` prerequisite.
    -   **Minuses:** Named constraints accepting arbitrary `val` inputs must
        quantify `^S const of Self` / `^U const of U`, and non-copying `val`
        `*Primitive` `impl`s write `fwd self: Self` (bound to
        `exttype(^S val` ...`)` by the `impl` header) to tie
        `^self = ^S`; general `require forall [T:` ...`]` over `type` parameters
        remains future work.
2.  **Context-dependent omitted `^` inside `exttype(`...`)` or asymmetric
    `exttype(val T)`** (rejected)
    -   Allowing bare `exttype(ref T)` / `exttype(const ref T)` to mean
        different place sets in parameter versus return positions makes the
        same literal token sequence denote different `Core.ExtType` values by
        context. Allowing `^A val T -> exttype(val T)` in `ConvertsInto` while
        dropping the borrow in `ConvertsFrom` causes zero-`unsafe` heap UAF in
        `fn Id(generic E: Core.NoVarExtType, fwd x: E) -> fwd E`.
3.  **Separate non-safety `RequireForall` prerequisite proposal for general
    `type` parameters** (rejected `2026-12-27`, `josh11b`)
    -   **Pluses:** Generalizes `require forall` to arbitrary `type` parameters
        in core Carbon generics upfront.
    -   **Minuses:** Blocks the safety series on higher-ranked witness-table
        representation for `type` parameters, which memory safety does not
        need.

### Decision and rationale

Adopted option 1 (`2026-12-27`, `josh11b`): keep `exttype(`...`)` strictly
non-defaulting and context-independent, define `exttype(val T)` uniformly as
`exttype(^none val T)` (collapsing only for copying value representations), and
introduce `require forall [`...`]` safety-locally in `P6b` strictly for erased
place-set parameters so `Core.ExtType` integration lands cleanly with zero
runtime witness overhead.

### Agent analysis

Agent verification (`2026-12-28`) recorded two soundness boundaries needed to
keep `Core.ExtType` conversions and `require forall` checks aligned with
[places.md](../places.md#prefix-const-and--syntax) and
[test_cases.md](../test_cases.md#30-extended-type-literals-corederef--coreindex--corememberbind-and-safety_35-q2-substitution):

-   **No `exttype(var T) -> exttype(^B val T)` conversion for non-copying or
    symbolic `T`:** `Core.ConvertsInto` and `Core.ConvertsFrom` convert
    `exttype(var T)` to `exttype(^B val T)` only when `T` is statically known
    to have a copying value representation (where `exttype(^B val T)` collapses
    to `exttype(val T)`). Evaluating an initializing `var T` argument for a
    `val` parameter materializes a caller-scoped temporary
    `exttype(^tmp val T)` rather than `exttype(^none val T)` or a
    callee-bounded `^S.any val T` (preventing dangling `var Big` returns in
    `ComputedBigRange` and symmetric `Core.ExtType` forwarders).
-   **Two-polarity checking of const-preserving `require forall [^S of T]`:**
    Checking a const-preserving `require forall [^S of T]` against a concrete
    type `T` verifies both concrete non-`shared` polarities of `^S`: mutable
    `^S` (where `^S.any` narrows to target qualifier mutable and drops
    always-const external sets such as `Core.Str`'s `const ^Elt`, preventing
    always-const views from satisfying mutable-capable constraints such as
    `Core.IndexRefWith`) and always-const `^S` (rejecting `impl`s that require
    mutable `^S`).

## `var` parameter aliasing default (shallow `var` with opt-in `^ var`)

-   **Status:** decided _(`2026-12-28`, `josh11b` -- flagged to revisit during
    proposal review given differing opinions on the team)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md),
    [safety_54](../units/safety_54_rust_interop.md)
-   **Related:**
    [places.md#var-and-pointer-parameters](../places.md#var-and-pointer-parameters),
    [alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters](../alias_tracking.md#call-site-initialization-and-ownership-transfer-for-var-parameters),
    [rust_interop.md#owned-by-value-parameters](../rust_interop.md#owned-by-value-parameters),
    [alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations](alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations)

### Problem

`safety_33` described a `var` parameter's place `^x` both as a fresh local
allocation disjoint from all other parameter place sets and as a member of
`^default` (where parameters may overlap). Treating `var` as deeply disjoint
inside callees without call-site transferred-ownership checking allowed
zero-`unsafe` heap use-after-free (`TakeAndRead(~b, p)`), conflicted with
multiple `Core.Rc` / `std::shared_ptr` `var` parameters sharing
`^DefaultRcPlaceSet` and generic container insertions (`Core.Buf.PushBack`), and
left owned by-value Rust FFI parameters (`Box<T>`, `Vec<T>`) unspecified.

### Options considered

1.  **Shallow `var x` by default with opt-in `^ var x` for deep non-overlap**
    (`2026-12-28`, `josh11b`, adopted)
    -   `^x` and `x`'s inline subobjects (fields, tuple elements,
        `Core.Array.Elts`, `extend base:`, and inline `may_overlap owned`
        layers before any `disjoint owned` hop) are disjoint from all other
        parameter place sets; transitively reachable `disjoint owned` storage
        (excluding explicitly named `[abstract ^Q]`, with `shared` `Core.Arc`
        `^Q` following `shared` overlap) and erased external place sets belong
        to `^default` (while mutable places in `^x.any` remain disjoint from
        immutably borrowed value parameters). Bare `^` (`^ var x: T`) opts into
        deep non-overlap (`^x.any` disjoint from all other parameters except
        `^any`).
    -   **Pluses:** Matches `ref`/`^ ref` and `val`/`^ v` uniformly; local
        safety checking immediately tells a function author when a body needs
        `^ var`, rather than silently imposing caller restrictions discovered
        much later at call sites; opting in with `^ var` is much lighter than
        opting out of a deep default with `[[may_overlap]]`; `Core.Rc` /
        `std::shared_ptr`, `Core.Buf.PushBack`, generic `MakePair[T]`, and
        `b.PushBack(b.PopBack())` all work unannotated; C++ import heuristics
        can still add `^ var` selectively (just as `cpp_interop.md` adds
        `^ ref` to C++ mutable `T&` while pure Carbon `ref` stays `^default`).
    -   **Minuses:** Pure Carbon functions mutating or destroying a single-owner
        `var` parameter alongside an unannotated pointer or `ref` parameter
        (such as `TakeAndRead(var x: Core.Box(i32), p: i32*)`) must write
        `^ var x` (or `p: ^ i32*`), and pure Carbon `var` differs from what
        unannotated C++ single-owner by-value bodies assume.
2.  **Full deep `var x` by default (`^x.any` disjoint from all other parameter
    place sets, opt-out `[[may_overlap]]`)** (`2026-12-28`, not adopted)
    -   **Pluses:** Concrete single-owner functions (`TakeAndRead`) and C++
        single-owner by-value bodies (`std::unique_ptr`, `std::vector`,
        `std::string`, and owned fields of concrete structs) work unannotated
        without adding a third non-overlap granularity; concrete external place
        sets (`std::string_view`, `int*`, concrete pointer fields) stay outside
        `^x.any` and remain unaffected.
    -   **Minuses:** Rejects every call passing two default `Core.Rc` /
        `std::shared_ptr` `var` parameters -- even completely distinct
        allocations (`Core.Rc.Make(1)`, `Core.Rc.Make(2)`) sharing
        `^DefaultRcPlaceSet`; rejects every generic container insertion
        (`Core.Buf.PushBack`, `RingBuffer.PushBack`, `Core.Map.Insert`) and
        multi-`var` generic (`MakePair[T]`) instantiated with pointers,
        `Core.Str`, `Core.Slice`, or `Core.Rc` (whose erased external or
        `unsafe owned` sets sit inside `^x.any`) unless each signature
        explicitly opts out with `[[may_overlap]]`; and forces caller rejections
        to surface late instead of locally at the callee definition.
3.  **Statically single-owned deep `var x` (excluding `unsafe owned` and
    `erased_external`) with opt-in `^ var x`** (`2026-12-28`, not adopted)
    -   **Pluses:** Concrete single-owner functions work unannotated while
        `Core.Rc` / `std::shared_ptr` and generic `Core.Buf.PushBack` /
        `MakePair[T]` also work unannotated.
    -   **Minuses:** Introduces a third non-overlap granularity specifically
        for `var`; creates concrete-versus-generic cliffs (`Push[T]` versus
        concrete `Push(Core.Box(i32))` on `b.PopBack()`, and `TakeBox[T]`
        versus `TakeBox(Core.Box(i32))`); and couples whether an external
        callee's body compiles to whether a parameter type privately contains
        any `Core.Rc` or generic field.

### Decision and rationale

Adopted option 1 (`2026-12-28`, `josh11b`): `var` parameters default to shallow
non-overlap with opt-in `^ var` for deep non-overlap. Two considerations drove
the choice despite real tradeoffs: (1) a preference for being restrictive on
function bodies rather than callers when there is no C++ continuity concern,
because safety checking locally reports when a signature is too restrictive on
the body whereas overly restrictive caller contracts surface only later when a
call is rejected, and (2) opting into deep non-overlap with `^ var` is lighter
and easier than opting out of a deep default with `[[may_overlap]]`. Because
other team members hold differing opinions on this tradeoff, flag this decision
as a question that may need to be revisited when drafting the proposal.

### Agent analysis

Agent verification (`2026-12-28`) checked `toolchain/check/cpp/`
(`overload_resolution.cpp`, `import.cpp`, `export.cpp`), `toolchain/parse/`
(`handle_pattern.cpp`, `handle_var.cpp`, `handle_binding_pattern.cpp`), and
fresh-context adversarial soundness attacks, establishing five supporting
requirements reflected in the specs:

-   **Call-site `^x_tmp` transferred-ownership model:** Initializing a `var`
    parameter materializes a fresh call-local temporary `^x_tmp` before
    checking call-entry constraints. `move` (`~src`, `Core.Move.Op`,
    `move(^src, ^return`...`)`) relocates `^src` and inline subobjects while
    transferring every transitively reachable `disjoint owned` subtree
    (crossing fields, tuples, `Core.Array.Elts`, `extend base:`, and
    `may_overlap owned` layers such as `Core.Optional(Core.Box(i32))` and
    `Core.MaybeUnformed(Core.Box(i32))`). `move` and `mix` apply to **all live
    bindings and all already-evaluated earlier argument temporaries** (blocking
    left-to-right reverse-order exploits such as `ReverseDisjoint(p, ~b)` and
    non-pointer wrapper bypasses such as `Cursor(^b.Elt)`), replacing a
    flow-sensitive constituent overlapping a transferred `disjoint owned`
    subtree `^src_sub` of `^src` only when `^src` is a statically known
    singleton with `^p <= ^src_sub` (widening otherwise) and invalidating
    non-covering fixed handles.
-   **Symbolic-`T` erased external and `unsafe owned` retention:** Every
    initializing expression, call return (`Core.Copy.Op`, `Clone`,
    `Core.Buf.Get`, `Core.Box(T).Make`), or local `var` containing a symbolic
    `T` inherits erased external and erased `unsafe owned` place sets from the
    producing call's return place-set specification (or `T`'s type-level sets
    for zero-arg calls) and retains them on local variables so `var copy: T =
    a; ClearAndRead(~copy, p);` cannot launder them.
-   **Scoped implied `var` return destruction:** Implied `var x` return
    destruction emits `invalidate` on `^x_tmp` (local slot and inline
    subobjects) and unmoved single-owned `disjoint owned` storage, excluding
    erased external place sets (avoiding spurious invalidation on
    `Core.TrivialDestroy` pointer generics) and requiring callees that destroy
    external-owner `Core.DestroyPrimitive` types or `Core.Rc` / `Core.Arc` `^Q`
    on return to declare those effects explicitly (keeping `Core.Box.Make` and
    `Core.Buf.PushBack` non-invalidating on `ClearOnDrop` and `Core.Rc`).
-   **Grammar and signature boundaries:** `[^] var (<id> | _ | self)[: <type>]`
    has no token or grammar ambiguity in `toolchain/parse/` (canonical
    `unused ^ var x: T`; forbidden on destructuring `var` patterns, `var ^ x`,
    non-parameter `var` patterns/declarations, and `exttype(var T)`); bare `^`
    is contravariant on `call(`...`)`, `impl`, and `override`; explicit
    `[abstract ^Q]` stays disjoint from `^default`; and `shared` `Core.Arc`
    `^Q` stays in `shared` overlap.
-   **Rust owned by-value FFI:** Rust owned by-value parameters (`Box<T>`,
    `Vec<T>`, `String`, structs transitively owning heap allocations) map to
    `^ var x: T` with `shared`-globals exclusion and implied `var` return
    destruction (omitting `move(^x, ^return)` unless Tree Borrows provenance
    preservation is separately established; relocation and callback contracts
    remain coupled to Rust FFI follow-on work).

## Related decisions in other topic files

-   Shared ownership with `abstract` and `unsafe owned` place-set parameters:
    see
    [ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).
-   `Box.Leak` and converting `^unsafe` place sets (including union
    restriction): see
    [ownership.md#boxleak-and-converting-unsafe-place-sets](ownership.md#boxleak-and-converting-unsafe-place-sets).
