# Places and place sets decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Representing infinite recursive place sets

-   **Status:** `open`
-   **Units:**
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md)

### Problem

Loops iterating through recursive data structures (such as `ListNode` with
`e = e.next`) produce unbounded place sets such as
`{^*n, ^*n.A, ^*n.A.A, ...}`.

### Options considered

1.  **Regular-language place sets**
    -   **Pluses:** Allows loops and conditionals, with `break` and `continue`.
    -   **Minuses:** Approximation that erases the number of iterations and
        which branch was taken for conditionals.
2.  **Conservative `.any` (`^*n.any`)**
    -   **Pluses:** Conservatively includes everything possible.
    -   **Minuses:** Not recorded beyond being conservative.
3.  **Prefix/suffix middle ground (`^self.?.(ListNode.A)`)**
    -   **Pluses:** Represents the start (potentially multiple components if in
        the common prefix) and end of the path, with `?` matching any name
        sequence between them.
    -   **Minuses:** Not recorded in `safety_06`.

### Decision and rationale

Not decided in `safety_06`.

## Non-singleton place-set assignment appends rather than overwrites

-   **Status:** `decided` _(recorded as an insight in `safety_06`; open
    follow-up noted below)_
-   **Units:**
    [safety_06](../units/safety_06_singly_linked_list_and_infinite_regular_place_sets.md)

### Problem

When assigning through a non-singleton place set (such as a container or a path
using `.?.` or `.any`), should the destination place set be replaced or
appended to?

### Options considered

1.  **Replace / remove previous places**
    -   **Pluses:** Valid when assigning a single pointer, whose place set is
        definitely updated.
    -   **Minuses:** For containers and paths with `.?.` or `.any`, only one
        member of the set is assigned and it is unknown which one. Due to
        uncertainty about both the assigned source and which destination is
        replaced (or whether other sources still reference the previous
        destination), no place can be assumed removed.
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
`[[mix]]`/`[[move]]`.

**Open question from `safety_06`:** Whether to distinguish linked place sets of
a single pointer (or optional pointer, which can only point to a single place
at a time) from a container that can hold multiple members at once.

## Terminology: "place set" versus "place group"

-   **Status:** `proposed (#8118)`
-   **Units:** [safety_42](../units/safety_42_place_terminology.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md),
    [safety_summit_2025_07](../units/safety_summit_2025_07.md)
-   **Related:**
    [README: Compile-time enforcement](../README.md#compile-time-enforcement),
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

-   **Status:** `decided` _(2025-12-04)_
-   **Units:**
    [safety_28](../units/safety_28_type_equality_and_place_sets.md)

### Problem

Whether place-set parameters should be part of types (affecting type equality)
or live as an annotation / higher layer on top of types.

### Options considered

1.  **Place sets are part of types (`C(^A) != C(^B)` when `^A != ^B`)**
    (`safety_28`)
    -   Preserves canonical constant-id type equality; friction is mitigated by
        local expansion on calls and union-deduction (including
        `DeduceSame[T: type](_: T, _: T)` deducing `T = ^(A, B) i32*`, subject
        to invariance rules in
        [safety_30](../units/safety_30_points-to_and_aliasing.md) and
        [safety_33](../units/safety_33_place_set_parameter_declarations.md)).
    -   **Pluses:** Needed to replace the `call` effect in generics.
    -   **Minuses:** Concern about friction as types become unwieldy.
2.  **Place sets as an annotation / higher layer on top of types**
    (`safety_28`)
    -   **Pluses / Minuses:** Not separately recorded in `safety_28`.

### Decision and rationale

Adopted option 1 (`safety_28`, 2025-12-04), because making place sets part of
types is needed to replace the `call` effect in generics.

## Implicit class `PlaceSet` parameter versus explicit class place-set parameters

-   **Status:** `proposed (#8118)`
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

-   **Status:** `proposed (#8118)`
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

-   **Status:** `decided`
-   **Units:** [safety_46](../units/safety_46_place_set_members_of_types.md),
    [safety_35](../units/safety_35_place_set_associated_constants.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_55](../units/safety_55_globals.md)
-   **Related:**
    [2026-03-30 discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.avj550ies5c),
    [2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
    [2026-01-06 to 2026-01-07 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)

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
        methods); allows pointer fields to reference later fields; allows
        forward-declaring a local place set in a function body so pointers can
        be declared without relying on flow-sensitive place sets.
    -   **Minuses:** Not separately recorded in `safety_46`.
3.  **Inline `alias ^fields = ...` before referenced fields, evaluating its
    right-hand side at the class's `}` (like a method body)** (`safety_31`)
    -   **Pluses:** Allows `alias ^fields =` to precede referenced fields.
    -   **Minuses:** Types are known only later, preventing `^fields.foo` in
        method signatures (`safety_31`).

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
remains `open`.

## Acyclicity of forward-declared place sets

-   **Status:** `decided`
-   **Units:** [safety_46](../units/safety_46_place_set_members_of_types.md),
    [safety_52](../units/safety_52_rc_ref-counted_ownership.md)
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
the variable's own place set, whereas unrestricted untyped forward declarations
in `safety_46` (`let ^P; ^P var p: Optional(Rc(C(^P)))` or
`let ^B; ^B var b: buf(C(^B))`, as well as mutually recursive `^P`/`^Q`
declarations) would make such self-referential types writeable. Inside generic
containers (`buf(T)`), the element's `^B` is an erased external place set
(`^b.Elts.erased_external`), so `C(^B)`'s `Move` or `Destroy` could dereference
a pointer back to `b` while `b` is mid-reallocation or mid-destruction (and
cyclic unowned pointers with non-trivial destructors similarly risk observing
`partial` state during destruction).

### Options considered

1.  **Forbid cyclic forward-declared place sets**
    -   A variable or field cannot be added to a forward-declared place set that
        appears (directly or transitively) in its own type.
    -   **Pluses:** Most restrictive safe starting point (leaving options 2 and
        3 available as future relaxations if experience demonstrates a need);
        preserves `safety_52`'s and `2026-05-18`'s non-self-referential
        invariant; avoids mid-reallocation and mid-destruction reentrancy
        hazards; preserves all concrete motivating examples in `safety_46` and
        `safety_55` (public API before private fields, layout ordering of
        pointers before targets, local pointers before loop variables,
        small-string optimization, forward-declared globals, and heap graphs
        using `abstract` place sets).
    -   **Minuses:** Disallows cyclic unowned-pointer graphs declared with
        forward-declared place sets (such as mutually pointing sibling fields or
        locals `^A var a: Node(^B); ^B var b: Node(^A);` or intrusive stack
        cycles `^N var a: ListNode(^N); ^N var b: ListNode(^N);`), narrowing
        `safety_46`'s original mention of cyclic dependencies.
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

Adopted option 1 as the most restrictive safe option, preserving options 2 and 3
as future relaxations if experience deems them necessary.

## Interface associated place-set constants and containment

-   **Status:** `open` _(draft `FIXME` in `safety_35`)_
-   **Units:**
    [safety_35](../units/safety_35_place_set_associated_constants.md),
    [safety_33b](../units/safety_33b_place_sets_in_returns.md)

### Problem

How interfaces declare associated place-set constants and what `impl`s may bind
them to while keeping generic checking sound when concrete external place sets
are erased.

### Options considered

`safety_35` did not enumerate rejected alternatives; it sketches:

1.  **Declare with `let ^<id> [const | mutable] [of <type>];` in the interface,
    and restrict `impl` values to `^self.any` or arguments to the interface**
    (`safety_35`, `safety_33b`)
    -   `^self.any` is the union of `^self`, `^self.fields.any`,
        `^self.owned.any`, and `^self.erased_external.any`.
    -   **Pluses:** Ensures generic return checking (`safety_33b`) is sound.
    -   **Minuses / open points:** Modifier placement (`const` / `mutable`) is
        open in `safety_33`; `safety_35` remains marked `FIXME`.

### Decision and rationale

Draft design in `safety_35` (containment in `^self.any` is required by
`safety_33b`; `safety_35` also allows referencing interface arguments).

## Const-West syntax and tuple unions versus pipes and plus

-   **Status:** `decided` _(open sub-questions noted below)_
-   **Units:**
    [safety_32](../units/safety_32_place_set_argument_syntax.md),
    [safety_31](../units/safety_31_const_and_mutable.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md),
    [safety_24](../units/safety_24_reducing_effects.md)
-   **Related:**
    [2026-01-07 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.7q4mbviescdu),
    [2026-01-08 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.xq8k1d4m1jyk),
    [2026-01-12 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq),
    [2026-01-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z),
    [2026-01-29 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1)

### Problem

Choosing a concrete syntax for place-set arguments and unions to replace the
placeholder `|`...`|` pipe and `^A + ^B` notation introduced in `safety_24` and
`safety_30`.

### Options considered

1.  **`|`...`|` pipe syntax and `^A + ^B` unions** (`safety_24`, `safety_30`)
    -   **Pluses:** Visually separates place-set arguments and parameters (good
        for exposition) and allows them to be optional (`safety_32`).
    -   **Minuses:** Had not gained favor from leads (`safety_32`).
2.  **`const` West prefix syntax (`[const] [^<expr>] [<type>] *`,
    `[const] [^<expr>] ref`, `-> [^<expr>] val`) and `^(A, B)` tuple unions**
    (`safety_32`, `2026-01-20` discussion)
    -   Place-set names share the scope's single namespace (`^A` introduces a
        notional object `A`), and `^` is a prefix operator over ordinary
        expressions (so `^(A, B)` is an ordinary tuple expression of notional
        objects; special member names such as `.any` are parsed in all name
        paths and rejected outside `^` expressions during checking).
    -   Type compatibility for `^A T` / `^A ref x: T` allows same type, adapter
        conversions, derived-to-base plus adapter, or base-to-derived plus
        adapter (rejecting unrelated types or sibling derived types).
    -   **Pluses:** Separates safety annotations from the rest of the type;
        concise (minimal extra punctuation); `const ref` matches verbal "const
        reference"; looks largely like C++ (and C++ "`const` West" when place
        sets are omitted).
    -   **Minuses / constraints:** Safety tokens must be lexically distinguished
        from adjacent type expressions (preventing `^A + ^B` due to `+`);
        requires replacing `^` for binary negation (bit-flip) and likely
        bit-xor.

### Decision and rationale

Adopted option 2 (`safety_32`). Named place sets on value bindings are
disallowed (`safety_33`), though bare `^` is allowed on `val` parameters for
deep non-overlap (see
[alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations](alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations)).
Open sub-questions in `safety_32`: omitting the space before `^` (`const^A`),
and replacing `^` for bit-flip / bit-xor (pending
[proposal #8133](https://github.com/carbon-language/carbon-lang/pull/8133); see
[2026-11-12](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.8iwpeulxc8hd)
and
[2026-12-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.t2n1oeayebcy)
discussions).

## Single `^default` eliminating `^mutable_default`

-   **Status:** `decided`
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
    [2026-02-04 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o)

### Problem

How to allow mixing `const` and mutable parameters in the same default or named
place set (for example, calling `fn F(const ref x: i32, ref y: i32)` with one
`const` and one mutable argument) without duplicate default place sets.

### Options considered

1.  **Separate `maybe_const` `^default` containing `^mutable_default`**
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
2.  **Make `^default` `const` instead of `maybe_const`**
    (`safety_31`, earlier rejected alternative)
    -   **Pluses:** Avoids a separate `const ^default`.
    -   **Minuses:** Less const-preserving by default and works less well with
        `ref |maybe_const| r`.
3.  **Make `const ^A` a superset of `^A`** (`safety_33`, `2026-02-04`)
    -   **Pluses:** Handles mixed `const`/mutable explicit `^A`.
    -   **Minuses:** Considered "too surprising and complicated" (`safety_33`).
4.  **Single `^default` deduced as `maybe_const` with per-binding subset
    constraints (`^x <= ^default` / `^x <= ^A`)** (`safety_33`, `2026-02-04`)
    -   `ref x` without `const` makes `^x` mutable; `const ref x` makes `^x`
        `maybe_const` (or `const` if `^A` itself is declared `const`).
    -   `val` parameters enter `^default` (`const`, disjoint from mutable, may
        overlap non-mutable); `var` parameters enter `^default` (disjoint from
        all other parameter place sets).
    -   **Pluses:** Eliminates `^mutable_default` and `maybe_const` syntax;
        adding `^A` across parameters and returns preserves meaning.
    -   **Minuses:** Not separately enumerated in `safety_33`.

### Decision and rationale

Adopted option 4 (`2026-02-04` discussion, `safety_33`). This also superseded
earlier `safety_30` wording that gave value bindings a separate default place
set disjoint from `^default` (`val` parameters are now included in `^default`,
disjoint from mutable parameters and allowed to overlap non-mutable parameters
in `^default`, while excluded from `ref` returns per `safety_33b`). On
`2026-03-26`, `safety_33b`, `safety_40`, and `safety_42` also removed earlier
separate `^var`, `^val`, and undecided `^ref` place-set names once `^default`
covered `var`, `val`, `ref`, and unannotated external place-set parameters
together.

## Packaging type with place-set parameters and pointer parameter mutability

-   **Status:** `decided` _(open syntax sub-questions noted below)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_34](../units/safety_34_place_set_shortcuts.md)
-   **Related:**
    [2026-02-03 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.adg134w8kduj),
    [2026-02-04 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o)

### Problem

1.  Whether a type parameter can be packaged with its place-set parameter
    (`^A [const | mutable] [of T]`).
2.  Whether an unannotated `[^A]` (or implicitly introduced `^A`) on a
    **function pointer parameter** (`p: ^A i32*`) inherits `^A`'s `maybe_const`
    mutability or mirrors `ref` parameters (`^A ref x`).

### Options considered

**Packaging type with place-set parameter (`safety_33`):**

-   Explicit in `(...)`, deduced in `[...]`; default mutability of the parameter
    is `maybe_const` (no mutation in body); omitted / type-only arguments
    default to `mutable` unless the parameter is `const`.
-   **Pluses (`safety_33`):** Commonly specified together; avoids positional
    ambiguity when omitting parts; keeps multiple pointer/type pairs aligned
    (analogy to `std::span`).

**Unannotated `[^A]` on function pointer parameters (`safety_33` versus
`safety_34`):**

1.  **Model A — Inherit `^A`'s `maybe_const` (`safety_33` original wording,
    earlier `safety_34` `fn F[^A](p: ^A i32*)` examples):**
    `fn F[^A](p: ^A i32*) -> ^A i32*` is const-preserving and forbids mutating
    `*p` in the body.
    -   **Pluses:** Matches `class Slice(^A of T) { var p: ^A T*; }`.
    -   **Minuses:** Differs from `^A ref x` (which is mutable); breaks the
        `2026-02-03` principle that adding `^A` to `fn F(p: i32*)` preserves
        meaning; prevents implicit `^A` from taking a mutable pointer (requiring
        explicit `[^A mutable]`); prevents mutating `*q` in
        `fn F(p: const ^A i32*, q: ^A i32*)` without `[^A mutable]`.
2.  **Model B — Mirror `ref` parameters by way of `^*p <= ^A` (`safety_34`
    implicit-introduction rule and `BufWriter` /
    `fn F(p: const ^A i32*, q: ^A i32*)` examples; `safety_33` `^*p` unification
    note):** `p: ^A i32*` makes `^*p` mutable (`<= ^A`); `p: const ^A i32*`
    makes `^*p` `maybe_const` (`<= ^A`), so `fn F(p: const ^A i32*) -> ^A i32*`
    is const-preserving. Non-pointer class parameters (such as
    `class Slice(^A of T)`) retain `maybe_const` `^A`.
    -   **Pluses:** Uniform with `ref` parameters and `p: i32*` /
        `p: const i32*`; preserves the adding-`^A` principle; supports implicit
        `^A` for mutable pointers (for example, `BufWriter`) and mixed
        `const`/mutable pointer parameters in one `^A`.
    -   **Minuses:** Differs from explicit non-pointer class type arguments
        inside class definitions.

### Decision and rationale

Adopted packaging `^A [const | mutable] [of T]` (`safety_33`) and **Model B**
for function pointer parameters so pointer parameters match `ref` parameters and
const-preserving signatures write `const` uniformly on the input (`p: const ^A*
-> ^A*`).

**Open syntax sub-questions from `safety_33`:** inline
`^<id1> of <id2>: <constraint>` versus separate `[<id2>: <constraint>]`;
modifier ordering (`[const | mutable] ^<id>` versus `^<id> [const | mutable]`
versus `^<id> [of T] [const | mutable]` — `safety_33` originally placed
`[const | mutable]` before `^<id>`, then moved it after `^<id>` to distinguish
it from casting to `const` using `const ^<id>`); omitting parens for `str`;
explicit default placeholder and struct-pattern parameter syntax (`{^A ...}`
versus `^{A ...}`).

-   **Open question (`safety_31`):** `CallsCallbackThatCanMutate`
    (`fn CallsCallbackThatCanMutate[T: type, ^A,
    FT: call(^A T*)](p: ^A T*, f: FT)`) wants mutability polymorphism for a
    single callback-forwarding function, which does not directly map to Model B
    pointer parameters.

## Untyped place sets as `VoidBase` in pointer types

-   **Status:** `decided`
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

## Pointer variance and forbidding multi-deduced unions in parameters

-   **Status:** `decided` _(open sub-questions noted below)_
-   **Units:**
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)

### Problem

Which place-set parameter positions support variance, how deduced place-set
parameters are resolved from constraints, and where overlap constraints live.

### Options considered

-   **Variance (`safety_33`):** Only pointer types are variant (when an implicit
    cast is legal); non-pointer parameterized types (`C(^A)`), `ref` bindings,
    and pointer-to-pointer positions are invariant (future work: user-defined
    variance).
-   **Unions of deduced place sets in parameters (`safety_33`):** Equality
    constraints determine invariant deduced parameters; otherwise the union of
    containment constraints (minimal set). Unions of more than one deduced place
    set (`^(A, B)`) are forbidden in parameters because deduction is ambiguous
    (allowed in returns). This superseded `safety_30`'s earlier rule that
    `^(A, B) ref x:` defined `^x` as an alias for `^(A, B)`; under `safety_33`,
    `^x` is a singleton place contained in the written place set (`^x <= ^A`).
-   **Overlap constraints (`[[may_overlap]]`, `[[disjoint]]`,
    `[[^A <= ^B]]`):** Placed in `[[...]]` (extending `safety_25`'s output-only
    effects) because parameter-named and implicit place sets lack declaration
    sites and trailing annotations reduce signature distraction (see
    [safety_effects.md#function-effect-annotation-syntax](safety_effects.md#function-effect-annotation-syntax)
    for open syntax alternatives).

### Decision and rationale

Adopted the rules above (`safety_33`). Open sub-questions: whether to also
forbid unions of one deduced plus one explicit place set (set difference —
likely forbid until a use case appears), and whether to support `[[^A == ^B]]`
(complexity concern for general paths versus short alias use case).

## Default return place set (`^default.any`) versus narrow and mode-specific defaults

-   **Status:** `decided`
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
    -   **Minuses:**
        -   Problems caused by broad defaults surface as caller failures and
            are not detected when checking the callee's definition. Accepted as
            necessary because the goal is not the strictest contract from the
            definition, but something in between what the callers and callees
            require, hoping the extra steps from discovering that a broad
            return does not work for some callers are offset by cases where the
            broad default does not need to be overridden at all.
        -   Carbon callers of C++ code assume returns alias parameters, causing
            spurious invalidations — for example, if a temporary is passed to
            the function, the return is invalidated once that temporary is
            destroyed, whether or not the temporary was referenced by the
            return, rejecting code that works in C++ when moved to Carbon
            (workaround: allow the code for callers in permissive Carbon mode).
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
    -   **Minuses:** Semantic discontinuity from functions in C++.

### Decision and rationale

Adopted option 1 (`^default.any` uniformly; `safety_33b`, removing
`^permissive` from `safety_40` on `2026-03-26`), citing low context
sensitivity, callee evolution freedom, C++ intuition, and especially the
ergonomic benefits on the `safety_34` / Rustonomicon examples. (See also the
open question in `safety_44` on whether C++ returns should assume no overlap in
[cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c](cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c).)

## `erased_external`, recursive `.any`, and return mutability rules

-   **Status:** `decided` _(open sub-questions noted below)_
-   **Units:**
    [safety_33b](../units/safety_33b_place_sets_in_returns.md),
    [safety_32](../units/safety_32_place_set_argument_syntax.md)
-   **Related:**
    [2026-02-04 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o),
    [2026-02-23 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.oj25mux4jt2e)

### Problem

How generic code expresses returns derived from external place sets erased by
generics, which parameter place sets enter `ref`/type-param versus `val`
returns, and how returns determine `const` versus const-preserving mutability.

### Options considered

`safety_33b` defines (without competing rejected alternatives enumerated):

-   **`^x.erased_external` (placeholder syntax) and recursive `^x.any`:**
    `^x.any` is the union of `^x`, `^x.fields.any`, `^x.owned.any`, and
    `^x.erased_external.any` (where `erased_external` applies to places whose
    root type is symbolic), enabling sound generic checking paired with
    `safety_35`'s associated-constant containment rule.
-   **Return exclusion rules:** `ref` and type-parameter returns — including
    `-> ^any ref` (`2026-02-23`, attendees: `josh11b`, `zygoloid`, `chandlerc`)
    — exclude `val` (no addresses) and `var` (destroyed at end of function)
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
-   **Always-`const` versus const-preserving returns (and no `mutable` modifier
    on returns):** `const` on the return or a `const`-declared place set yields
    always-`const`; otherwise mutability matches the caller's place sets
    (const-preserving).
    -   **No `mutable` modifier on returns (`2026-02-04`, attendees: `josh11b`,
        `zygoloid`, `chandlerc`):** Rejected adding a `mutable` modifier on
        return types to restrict a mixed-mutability signature (such as
        `fn Tricky[ref self](const ref rhs: Self) -> ref i32` or `F8` in
        `safety_33b`) to mutable inputs. Although unannotated `-> ref` being
        const-preserving over `^(self, rhs)` can be slightly surprising, it is
        the desired behavior for const-preserving functions; callers wanting an
        always-mutable return from `self` write its place set directly
        (`-> ^self ref i32` or `-> ^y ref i32` — noting that naming an explicit
        `^A` on `ref self` additionally makes `self` and `rhs` disjoint). C++
        interop uses a separate translation excluding `const` parameters from
        mutable returns because C++ does not use the const-preserving
        interpretation (see `safety_44`).

### Decision and rationale

Adopted the rules above (`safety_33b`). **Open sub-questions:** whether
`^A.erased_external` includes all external place sets when `^A` is untyped;
whether pointers and other types (or variant versus invariant positions) differ
for return exclusions; whether explicit `const` on a `val` return should be
invalid (`safety_32` states it should not be written); naming return place sets
for effects (`^return` from `safety_39` versus return-only deduced place sets);
and undecided `^eternal` (and whether `const ^any` includes `^eternal`).

## Existential return place sets for disjoint subsets

-   **Status:** `decided` _(Carbon will support existential return place sets
    for `split_at_mut`-style disjoint subsets; concrete syntax and
    private-global return handling remain `open`)_
-   **Units:** [safety_33b](../units/safety_33b_place_sets_in_returns.md)
    _(related: [safety_34](../units/safety_34_place_set_shortcuts.md))_
-   **Related:**
    [2025-11-21 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.gpnogridy9gd)

### Problem

How a function (such as a `split_at_mut` equivalent on a slice or `Buf`) can
return multiple views or pointers whose place sets are mutually disjoint while
each overlaps (is contained in) an input place set — communicating non-overlap
to callers without seeing the function definition — and how that interacts with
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
`open`. Implicitly inventing an unconstrained place set only in a return
(`fn F() -> ^A i32*`) remains illegal (`safety_34`). Also `open` from
`2025-11-21`: whether existential return place sets are needed for returning
pointers to private globals from an `impl` file (beyond `const ^eternal` in
`safety_33b` and public place-set aliases / `abstract` place sets in
`safety_46`, `safety_52`, and `safety_55`).

## Place-set shortcuts (implicit introduction, disjoint caret, any, member shorthand)

-   **Status:** `decided` _(open sub-questions noted below)_
-   **Units:**
    [safety_34](../units/safety_34_place_set_shortcuts.md),
    [safety_33](../units/safety_33_place_set_parameter_declarations.md),
    [safety_30](../units/safety_30_points-to_and_aliasing.md)
-   **Related:**
    [2026-01-20 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z),
    [2026-02-03 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.adg134w8kduj),
    [2026-02-04 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o),
    [2026-02-23 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.oj25mux4jt2e),
    [2026-11-19 generic effect syntax discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk),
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
        `fn F(const ^A ref x: ..., ^A ref y: ...)` because `^A`'s first use is
        `const` / `maybe_const`). Chose instead to determine `^A` consistently
        across all uses in the signature — supporting the `2026-02-03` principle
        that adding `^A` across parameters and returns should not change
        meaning, and refined on `2026-02-04` so implicitly introduced `^A` is
        always equivalent to `[^A]` with per-binding `^x <= ^A` mutability
        constraints.
    -   **Type inference and member access (`2026-01-20`, attendees:
        `chandlerc`, `josh11b`, `zygoloid`):** An implicitly introduced `^X`
        acquires the type of its first binding (`^X ref a: C`), becomes untyped
        if also used with a different type (`^X ref a: C, ^X ref b: D`), and
        for simple member access (`^X.y`) must have been introduced earlier and
        have a single consistent type across the signature (rejecting both
        `^X ref a: C, ^X.y ref e: E, ^X ref b: D` and
        `^X ref a: C, ^X ref b: D, ^X.y ref e: E`).
    -   **Scope within type expressions (`open`, `2026-11-19`, attendees:
        `chandlerc`, `josh11b`):** Whether an implicitly introduced place set in
        a type expression is scoped to the whole function signature (as in
        `safety_34` examples such as
        `fn F(t: C(^A)*, u: (^A i32*)*) -> ^A i32*;`) or restricted to a nested
        name scope for that type expression.
        -   _Pluses of reduced scope:_ Avoids matching up two place parameters
            with the same name mentioned only within two different parameter
            types, which `2026-11-19` option 6 noted might be too magical in
            general.
        -   _Minuses of reduced scope:_ Requires an explicit introduction of a
            place parameter when it is used multiple times inside type
            expressions; reusing the same name in different type expressions
            would be an error unless it also appears outside a type expression
            (either on something like a `ref` parameter or in an explicit `[^A]`
            introduction).
        -   See also
            [erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).
2.  **Bare `^` (trailing space required) for anonymous disjoint parameters**
    versus inventing an unused name `^X`:
    -   **Pluses of `^`:** No invented name; avoids two names for the same
        object; being disjoint is visible without checking whether `^X` repeats.
        Trailing space disambiguates `p: ^ C*` from `p: ^C*`.
    -   **Return inclusion sub-decision:** On `2026-02-23`, leads initially
        leaned toward excluding `^` from default returns; `safety_34` later
        decided `^` stays **included** in `^default` for returns (matching
        `presentation/21_aliasing_again.md`) because using `^` to exclude
        parameters from returns was unclear in examples.
3.  **`^any` in parameters** (chosen over `^_` on `2026-02-23`) versus unused
    `^S` with `[[may_overlap(^C, ^S)]]` (extra boilerplate) or `^default`
    (overly restrictive because it disallows overlap with `^C`):
    -   `^any` may overlap parameters marked `^` (excluding `^` compromises the
        accuracy of the name "any" and yields confusing returns).
4.  **`^X` shorthand for `^self.X` in `class` scope**
    ([2026-01-06 to -07 discussions](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.1j0j60hx0kfg)):
    member names have no standalone meaning without an instance.

### Decision and rationale

Adopted all four shortcuts (`safety_34`). **Open sub-questions:** restricting
implicitly introduced names to start with uppercase or `_` (to catch typos);
scoping implicitly introduced place sets inside type expressions to a nested
name scope for that type expression rather than the whole function signature;
interface place-set parameters (`Factory(^F of T: type)`) versus generic
associated types (`Result(^F)`, scoping `^F` to only methods that need it at the
cost of adding GATs); omitting `^F` in `impl` to use `^default`; and omitting
`forall [T: type]` in `final impl Ptr(^A) as Factory(^F i32)`.

## Related decisions in other topic files

-   Shared ownership with `abstract` and `unsafe owned` place-set parameters:
    see
    [ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters](ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).
-   `Box.Leak` and converting `^unsafe` place sets (including union
    restriction): see
    [ownership.md#boxleak-and-converting-unsafe-place-sets](ownership.md#boxleak-and-converting-unsafe-place-sets).
