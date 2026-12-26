# C++ interop and permissive mode decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Definite destruction effect (`destroy` versus `invalidate`) in permissive mode

-   **Status:** decided _(placeholder effect name; open permissive-mode
    sub-questions noted below)_
-   **Units:** [safety_45](../units/safety_45_permissive_mode.md)
-   **Related:**
    [Safety README: Safety modes](../README.md#safety-modes),
    [2026-03-03](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb),
    [2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe),
    2026-03-12
    ([a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.zg007dlz4pq1),
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3),
    [c](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo)),
    [`#safety` 2026-03-13](https://discord.com/channels/655572317891461132/708431848715452476/1482182671047065802),
    [2026-03-16](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f),
    [2026-03-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.qfh4u2nj12x6),
    2026-03-24
    ([a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.oi9xrxykij96),
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru)),
    [safety_effects.md](safety_effects.md#related-decisions-in-other-topic-files)

### Problem

Permissive mode aims to be slightly safer than C++ (no safety regression, while
avoiding cluttering migrated C++ code with `unsafe` markings), diagnosing code
that would definitely be undefined behavior if executed (such as returning `&x`
for a local variable going out of scope). Ordinary `invalidate(^A)` is
insufficiently precise for those diagnostics (`safety_45`).

### Options considered

1.  **Use only `invalidate(^A)` in permissive mode** (`safety_45`)
    -   **Pluses:** No additional effect.
    -   **Minuses:** Cannot distinguish definite undefined behavior from
        conservative approximation because `invalidate(^A)` can represent
        invalidating only some place in `^A`, a conditional invalidation, or a
        conservative approximation (for example, calling a C++ function whose
        behavior is unknown).
2.  **Add a `destroy(^A)` effect (placeholder name) meaning "definitely
    destroyed"** (`safety_45`)
    -   Generated automatically for local variables going out of scope; optional
        for developers to get more accurate checking in permissive mode.
    -   Generally applied to places rather than multi-place sets; requires a
        place owned by something writable; invalidates (without destroying)
        owned members unless a separate explicit `destroy` is written on the
        owned place set; subsumed by `invalidate` on the same places with a loss
        of precision.
    -   **Pluses:** Enables diagnosing definite use-after-free in permissive
        mode while still allowing pointers that could point to either valid or
        invalid objects.
    -   **Minuses:** Adds another effect; proving every place in a place set is
        affected is expected to be difficult.

### Decision and rationale

Adopted option 2 (`safety_45`), running the same checking computations in
permissive mode as in strict mode (to determine types and flow-sensitive state)
while recovering from strict-mode errors for: using invalidated pointers,
calling C++ functions without following heuristic parameter aliasing
restrictions, and calling Carbon functions with unsafe signatures. Invalidation
itself differs by set inclusion versus overlap (`2026-03-24` part 1, `josh11b`,
`danakj`): permissive mode invalidates a pointer `p` only when the invalidated
place set _contains the whole_ place set of `p` (allowing pointers that
conditionally point to one valid and one invalid place), whereas strict mode
invalidates `p` when the invalidated place set _overlaps any_ part of `p`'s
place set. Calling unsafe C++ in permissive mode produces `^Cpp.any` (which is
never invalidated) so permissive code can use those pointers without marking
every call `unsafe` (`2026-03-24` part 1).

On `2026-12-23` (`josh11b`, aligning with updated pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)),
permissive mode adopted the parallel definite-versus-maybe rule for
initialization safety alongside the general `README.md` principle that
permissive mode may relax a strict compile-time error into a memory-safe
fail-stop runtime check: _definitely unformed_ and _uninitialized_ direct
formed uses remain compile-time errors (except _definitely unformed_ passed
directly to an explicit non-`const` C++ `T&`/`T*` parameter, never implicit
`ref self` / `this`, transitioning to _maybe unformed_), whereas direct formed
uses of _maybe unformed_ places of static type `T` (never static
`Core.MaybeUnformed(T)`) are permitted without `unsafe as T` for all types
(guarded by an implicit local fail-stop `Core.IsUnformed` check when statically
available without changing flow state, and unchecked with initialization
hardening otherwise). Returning an unchecked _maybe unformed_ value (where `T`
does not statically satisfy `Core.IsUnformed`, including member-wise composites
without whole-object `Core.IsUnformed` and `Core.UnformedInit`-only generics)
requires `unsafe return` or an unsafe signature rather than passing category-3
compiler-validated return.

**Open questions recorded in `safety_45`:**

-   Whether permissive mode allows calling Carbon functions while ignoring
    parameter aliasing restrictions.
-   Whether to allow or forbid casting place-set arguments to different values.
-   Whether to allow or forbid mutations to objects that are immutably borrowed
    (noting forbidding means trusting static analysis on which place sets may
    overlap).
-   Which `Core` APIs (perhaps basic deallocation APIs) should carry `destroy`.

## Safe signatures and `unsafe` returns in permissive mode

-   **Status:** decided
-   **Units:** [safety_45](../units/safety_45_permissive_mode.md)
-   **Related:**
    [2026-03-16 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f),
    [2026-03-18 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.qfh4u2nj12x6),
    [2026-03-24 memory safety part 1](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.oi9xrxykij96)

### Problem

How permissive-mode functions should communicate whether their signature is
trusted by callers when the function body calls unannotated C++ or uses relaxed
checking.

### Options considered

`safety_45` ("Safe signatures and unsafe returns") specifies supporting three
function categories (allowing a single `unsafe return` in category 2 instead of
marking every C++ call in the body, per `2026-03-24` part 1):

1.  **Unsafe signature** -- callers must mark calls `unsafe` ("the signature
    isn't accurate, but trust me this call is okay").
2.  **Safe signature with an `unsafe` return statement** -- marks that the
    signature is accurate even when the checker cannot prove it (for example, a
    wrapper around a C++ function whose safety contract is unknown, or returning
    a value involving `^Cpp.any` or conditional invalidation).
3.  **Safe signature with compiler-validated return statement** -- compiler
    checks that the return fulfills the contract while permissive mode still
    allows other body operations that would require `unsafe` in strict mode.

Alternative considered and rejected on `2026-03-16` (`danakj`, `geoffromer`,
`josh11b`, `dwblaikie`, `chandlerc`):

4.  **Allow permissive code to call C++ freely while requiring `unsafe` on every
    strict-to-permissive (and strict-to-C++) call** (rejected)
    -   **Pluses:** Avoids requiring `unsafe` inside permissive bodies.
    -   **Minuses:** Makes it harder to use heuristics that classify only some
        C++ calls as `unsafe` and enforce an inferred contract on callers;
        conflates `permissive` with `unsafe`; and fails to diagnose clearly
        buggy permissive code (such as returning a reference to a local variable
        in `Buggy`, which C++ warnings already catch and Carbon must reject so
        it does not feel less safe than C++; `2026-03-16`).

### Decision and rationale

Support categories 1–3 (`safety_45`) rather than marking all
strict-to-permissive calls `unsafe` (`2026-03-16`).

## Mapping C++ const-reference parameters

-   **Status:** decided _(open sub-question for functions returning `const&`
    or `const*`)_
-   **Units:** [safety_38](../units/safety_38_cpp_const_params.md),
    [safety_44](../units/safety_44_calling_cpp.md)
-   **Related:**
    [2026-02-10 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.b1zq5ir8exkn),
    [`#safety` Discord discussion](https://discord.com/channels/655572317891461132/708431848715452476/1478484198686724116),
    [Discord conclusion (2026-03-04)](https://discord.com/channels/655572317891461132/708431848715452476/1478863530294775898),
    [2026-03-12 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3)

### Problem

C++ `const&` parameters can bind to temporaries, whereas Carbon distinguishes
value parameters from `const ref` parameters. Should a C++ `const&` parameter be
exposed to Carbon callers as a value parameter or as `const ref`? On
`2026-02-10` (`josh11b`, `burakemir`, `danakj`, `chandlerc`), attendees also
highlighted that although Carbon does not expose the address of values, C++ can
take and return the address of a `const&` parameter bound to a temporary copy
(for example, `auto F(const int& i) -> int*;` called with `F(0 as i32)`).

### Options considered

1.  **Map unannotated `const&` to Carbon value parameters, and
    `[[lifetimebound]]` `const&` to `const ref` overlapping the return**
    (`safety_38`, Discord conclusion 2026-03-04)
    -   A Carbon value-expression argument maps to a C++ rvalue expression when
        performing overload resolution to select the callee.
    -   **Pluses:** Matches Clang `[[lifetimebound]]` annotations and
        narrow-default correspondence (`2026-03-12`); avoids treating every C++
        `const&` argument as potentially leaked into the return (`2026-02-10`
        noted that conservatively unioning a temporary copy's local place into
        the return place set would immediately invalidate pointers returned from
        calls like `F2(0 as i32, &j)` even when the return came from `j`, making
        unannotated C++ functions less usable in strict Carbon than equivalent
        Carbon functions).
    -   **Minuses:** Relies on `[[clang::lifetimebound]]` (or heuristics under
        option 2) to catch C++ functions that return the address of a `const&`
        parameter bound to a temporary (`2026-02-10`).
2.  **Treat `const&` parameters as `const ref` for functions returning `const&`
    (or `const*`)** (`safety_38` 2026-04-27 update; `safety_44` 2026-03-30
    update and `F1`/`F2` examples)
    -   **Pluses:** Allows assuming a `const&` (or `const*`) return may refer
        into one of the `const&` parameters even without `[[lifetimebound]]`.
    -   **Minuses:** Not separately enumerated in `safety_38` or `safety_44`
        (though `safety_44` notes temporary-key lookups such as
        `std::unordered_map` can be prematurely invalidated when a return
        conservatively aliases all parameters).

### Decision and rationale

Option 1 was concluded in `#safety` Discord (`safety_38`) and reaffirmed in the
`2026-03-12` open discussion. Option 2 remains open for C++ functions
returning `const&` or `const*` (both `safety_38` and `safety_44` raise it as an
open question; non-`const&`-returning examples in `safety_44` map unannotated
`const&` to value parameters).

## Heuristic safety classification and aliasing for calling C++

-   **Status:** decided _(heuristics; open sub-questions noted below)_
-   **Units:** [safety_44](../units/safety_44_calling_cpp.md)
-   **Related:**
    [2026-02-02](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.mfbayrpy9oib),
    [2026-03-03](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb),
    [2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe),
    2026-03-12
    ([a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3),
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo)),
    [`#safety` 2026-03-13](https://discord.com/channels/655572317891461132/708431848715452476/1482182671047065802),
    [2026-03-16](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f),
    [2026-03-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.qfh4u2nj12x6),
    [2026-03-23](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.2h2cnpxizeba),
    2026-03-24
    ([a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.oi9xrxykij96),
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru)),
    [alias_tracking.md](alias_tracking.md#cross-topic-references)

### Problem

How Carbon should heuristically synthesize safety signatures for unannotated C++
types and functions, and which C++ functions can be called from strict Carbon
without an `unsafe` marker.

### Options considered

`safety_44` specifies the following heuristics (eagerly synthesizing a Carbon
type with at most one combined place-set parameter if any field has external
place-set parameters -- combining field parameters to avoid depending on private
field implementation details per `2026-03-24` part 2 -- and giving C++ calls the
`unknown` safety effect, which conservatively invalidates owned memory of
non-`const` owners per `2026-03-24` part 1's `UniquePtr` example):

1.  **Safe versus `unsafe` C++ signature classification**
    -   If any translated parameter type has a place-set parameter, calling the
        function requires `unsafe`.
    -   Exception: reference parameters and implicit `this` (translated as
        `ref self`) are allowed without `unsafe`, unlike pointers.
    -   **Rationale (`safety_44`, `2026-03-16`, `2026-03-24` parts 1 and 2):**
        Avoid boilerplate trivial Carbon wrappers when there is nothing clearly
        concerning in the signature; when a synthesized type has a place-set
        parameter, there is a safety annotation decision to express in a
        wrapper. `2026-03-24` part 2 stated the design goal that if C++ code
        could be replaced by Carbon code with the same signature and behavior
        and check without `unsafe`, Carbon should not require extra `unsafe`
        markers to call it (and noted GSL ownership annotations could identify
        owning pointers in C++ types such as `std::unique_ptr` without writing a
        manual Carbon wrapper). `2026-03-16` framed `unsafe` placement around
        culpability (assuming C++ follows well-settled norms, not
        organization-specific style guides): when C++ code is already buggy on
        its own, forcing `unsafe` in Carbon callers has low value because the
        fix belongs in C++, whereas `unsafe` in Carbon callers is valuable when
        non-buggy C++ has a contract hazard for callers (`2026-03-18` stated the
        aspirational goal that strict mode should not exhibit an initial memory
        safety bug without passing through either `unsafe` or buggy C++).
        References are considered safer than pointers because they are not
        nullable, are not expected to be freed or otherwise invalidated by the
        callee, and are less likely to be captured into a global; `delete this;`
        is rare enough that ergonomic benefits outweigh the safety cost.
    -   **Rejected earlier alternatives:**
        -   `2026-03-16` straw proposal (`josh11b`): classify non-`const` `&`
            parameters as `unsafe` alongside pointer parameters and returns
            (while keeping `const&` parameters and `&` returns safe/permissive);
            superseded on `2026-03-24` by allowing non-`const` `&` parameters
            safely under the aliasing heuristics below.
        -   `2026-03-18` per-parameter unsafe place sets (`josh11b`,
            `chandlerc`, `zygoloid`): classify place sets as safe versus unsafe
            (putting unsafe place sets on C++ pointer parameters so strict
            callers cannot use that place set afterward without `unsafe`, while
            permissive mode allows unsafe place sets such as `^Cpp.any` and
            requires `unsafe` to convert back to safe).
2.  **Parameter aliasing heuristic ("shared XOR mutable" from Rust)**
    -   `const&` parameters may overlap; mutable reference parameters must be
        disjoint from each other and from `const` parameters (ignored in
        permissive mode).
    -   **Alternative noted in `2026-03-24` part 1 (`danakj`):** Allow
        unconstrained parameter aliasing with `^default` so aliasing
        restrictions do not slow migration to strict Carbon.
    -   **Pluses / Minuses:** `safety_44` notes the rules are a guess aimed at
        allowing common aliasing without violating C++ expectations. Reaffirmed
        on `2026-12-21` (`josh11b`): Carbon keeps the conservative "shared XOR
        mutable" assumption about unannotated C++ implementations, restricting
        strict callers as necessary.
3.  **Return aliasing heuristic**
    -   Default `const&` and `const*` returns use `^default` (`^any`), assuming
        aliasing with all arguments (matching Carbon defaults).
    -   On `2026-12-21` (`josh11b`, `chandlerc`), Carbon replaced separate
        `const`-parameter exclusion on mutable `T&` and `T*` returns with the
        uniform qualifier-only `^default.any` narrowing rule shared with Carbon
        (target qualifier _mutable_ for C++ non-`const` returns including `T&`,
        `T*`, `std::span<T>`, and synthesized classes, and target qualifier
        _always-const_ for C++ `const`
        returns, with no type-based filtering; see
        [places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering](places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering)).
        This keeps automatic place-set assignment for unannotated C++ functions
        aligned with Carbon's defaults while staying broadly permissive of
        different `const`-correct C++ implementations (still assuming public
        C++ APIs do not use `mutable` or `const_cast<T>` to return a mutable
        reference to a `const` parameter, and heuristically treating mutable
        reference returns as non-`shared` across threads per `2026-03-24` part
        2, attendees: `josh11b`, `zygoloid`, `chandlerc`).
    -   **Rejected alternative (`safety_44`, superseded by `safety_33b` on
        `2026-03-31`):** Assume no overlap on C++ returns (noting C++ returns
        could reference C++ globals and are otherwise unconstrained) so calls
        valid in C++ are not rejected (avoiding overly conservative invalidation
        such as temporary string keys in `std::unordered_map`). Rejected in
        favor of uniform `^default.any` across C++, permissive, and strict
        Carbon, with permissive Carbon or a Carbon wrapper as the workaround
        (see
        [places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults](places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults)).
4.  **Capturing heuristic**
    -   `const&` parameters are assumed not captured (inherently bug-prone in
        C++ because they can bind to temporaries); captures are modeled only
        into other parameters or returns with external place-set parameters.

### Decision and rationale

Adopted the heuristics above in `safety_44`, while leaving the following open
questions and future work:

-   Translation of rvalue reference (`&&`) parameters (considering `ref` with a
    `move_from` effect, after `safety_44` struck through `var` parameters on
    `2026-03-29`) and `&&` returns (related to supporting non-destructive move
    for the long tail of C++ types; see
    [initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop](initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop)).
-   Representing C++ globals (`^Cpp.any`) and capture-to-global effects
    (`captures(^A, ^Cpp.my_global)`; the
    [2026-02-19 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)
    noted invalidating an unknown global can simply invalidate all globals,
    without needing finer precision or roots for unowned objects).
-   Whether C functions (unlike C++ functions) should invalidate pointer
    parameters.
-   How to coherently associate developer-defined `unsafe adapt` wrapper types
    with C++ types, and optional C++ annotations for overriding heuristics (for
    example, GSL ownership annotations per `2026-03-24` part 2, or validating
    inline C++ accessors that only perform operations from an allow-list per
    `2026-03-03`).

### Agent analysis

-   **Aspirational strict-mode soundness wording (`2026-12-15`):** Agent
    conflict auditing noted that [cpp_interop.md](../cpp_interop.md#overview)
    stated `2026-03-18`'s relative soundness goal unconditionally ("never in
    strict Carbon") even though shallow-`const` C++ types (`std::unique_ptr`,
    `std::shared_ptr`, `std::span`), zero-parameter returns, Pimpl opacity, and
    global mutation can violate it without `unsafe`. Human review aligned
    `cpp_interop.md` with the `2026-03-18` aspirational-goal framing while
    leaving those heuristic gaps open in `process/soundness_gaps.md` gap 4.
-   **Translated signature consistency (`2026-12-13`, updated `2026-12-21`):**
    Agent review updated [cpp_interop.md](../cpp_interop.md#parameter-aliasing)
    and [cpp_interop.md](../cpp_interop.md#returns) to show `unknown`
    consistently on translated C++ signatures and narrowed
    [mutability.md](../mutability.md#mutability-on-place-sets) so the `const&`
    value-parameter rule applies to functions not returning `const&` or `const*`
    (marking C++ `const` methods and `const&`-returning functions as open). The
    `2026-12-13` note that `Cpp.X()` narrowed `^v.any` to `^v` through typed
    `^A of Cpp.std.vector(i32)` was superseded on `2026-12-21` (`josh11b`,
    `chandlerc`), which rejected implicit type-based filtering on `.any` (see
    [places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering](places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering)).

## Projecting const-preserving Carbon APIs to C++17

-   **Status:** decided _(`2026-12-26`; C++ type-mapping for parameterized
    const-preserving Carbon classes and function-pointer parameters remains open
    for C++ type-mapping design)_
-   **Units:** [safety_44](../units/safety_44_calling_cpp.md),
    [safety_47](../units/safety_47_separate_compilation.md)
-   **Related:**
    [cpp_interop.md#calling-carbon-from-c](../cpp_interop.md#calling-carbon-from-c),
    [erasure.md#overloading-and-impl-selection](../erasure.md#overloading-and-impl-selection),
    [inheritance.md#virtual-method-safety-effects](../inheritance.md#virtual-method-safety-effects),
    [philosophy_and_goals.md](/docs/design/interoperability/philosophy_and_goals.md#interoperability-with-and-migration-from-existing-c-code)

### Problem

Carbon erases place-set annotations before lowering so each Carbon function or
method compiles to one ABI symbol, while const-preserving Carbon accessors and
algorithms (`Row.Cell`, `Core.Box.Ref`, `Pick`, `SwapPtr`) have three
signature-level mutability states (mutable, always-const, const-preserving).
Because Carbon's C++ interoperability targets C++17 (including generated C++17
headers for non-Carbon toolchains, ruling out C++23 deducing `this`), exposing
only a single C++ signature either blocks mutable callers, blocks `const`
callers, or strips `const`.

### Options considered

1.  **Synthesize inline C++17 forwarding overloads delegating to the single
    erased Carbon symbol, capped at a small overload limit (Option 3A)**
    (`2026-12-26`, `josh11b`, adopted):
    -   Emit 1 C++ signature when all const-preserving inputs are covariant
        read-only and do not flow without `const` into the return or invariant
        slots; emit inline C++17 forwarding overloads (capped at 8 overloads,
        matching `k <= 3` unconstrained independent groups) calling the single
        erased Carbon symbol otherwise, using `const_cast` in `const` thunks
        before restoring `const` on outputs; diagnose on C++ export/import
        above the cap (requiring a bridge or simpler signature).
    -   For `virtual` (and `abstract`) const-preserving methods projecting to 2
        or more overloads, expose non-virtual inline forwarding overloads over
        the single erased virtual vtable slot and disallow direct C++ subclass
        overrides (`k = 0` virtual methods remain overridable in C++).
    -   Taking `&Func` follows standard C++ overload resolution (target type
        disambiguates; untyped `auto fp = &Pick;` is ambiguous).
    -   **Pluses:** Preserves single-symbol erasure and C++17 compatibility
        (including generated headers), supports mutable and `const` C++ callers
        with zero bridge boilerplate, avoids vtable bloat, and stays
        forward-compatible if Carbon later adds opt-in `const` specialization.
    -   **Minuses:** Untyped `&Func` is ambiguous in C++; high-arity
        const-preserving APIs above 8 overloads need a C++ bridge; C++
        subclasses cannot directly override const-preserving virtual methods.
2.  **Project every const-preserving function to a single C++ signature**
    (Option 3B, rejected):
    -   **Minuses:** Leaves Carbon accessors unusable for either mutable or
        `const` C++ callers without manual C++ bridge wrappers.
3.  **Project every const-preserving function as a C++17 function template**
    (Option 3C, and C++17 template fallback above the cap, rejected):
    -   **Minuses:** Breaks implicit conversions during C++ template argument
        deduction (such as mixed mutable/`const` or derived-to-base calls),
        still leaves `&Func` needing explicit template arguments, and
        complicates generated headers for mixed toolchains.

### Decision and rationale

Adopted Option 3A (`2026-12-26`, `josh11b`): inline C++17 forwarding overloads
delegating to the single erased Carbon symbol, capped at 8 overloads (`k <= 3`
unconstrained groups) with a C++ export/import diagnostic requiring a bridge
above the cap, non-virtual forwarding overloads over one virtual vtable slot
disallowing direct C++ subclass overrides for multi-overload virtual methods,
and standard C++ overload resolution for `&Func`.

### Agent analysis

Fresh-context adversarial auditing (`2026-12-26`, syntax-verified with
`clang++ -std=c++17`) surfaced two soundness hardenings incorporated into
[cpp_interop.md](../cpp_interop.md#calling-carbon-from-c):

-   **Monotone lattice under `<=` constraints:** Naive `2^k` enumeration over
    independent const-preserving variables strips `const` and causes C++ UB
    whenever the Carbon signature relates place sets with `<=` (such as
    `Widen[^A, ^B]` with `[[^A <= ^B]]` or `Both(const ref a, const ref b) ->
    (ref i32, ^a ref i32)` where `^a <= ^default`). Enumerating only monotone
    {mutable, always-const} assignments satisfying every `<=` constraint
    (mutable `<=` always-const) and keeping one overload per distinct (C++
    return mutability, invariant C++ parameter mutability) tuple (choosing the
    unique most-`const` valid assignment) eliminates the unsound
    `(const int*, int*)` overload (`Widen` and `Both` project to 3 unambiguous
    C++17 overloads) and uniformly covers parameter-named singletons (`^a`,
    `^*p`, `^self`), `^default`, `const ^any`, and always-const `val` returns.
-   **`const_cast` limited to C++-similar types:** `const_cast` is valid C++17
    on similar pointer and reference types (`int*`/`const int*`,
    `int&`/`const int&`, `int*&`/`const int*&`, plus component-wise by-value
    tuple/struct returns), whereas parameterized Carbon classes projected to
    distinct C++ class instantiations (`Core::Buf<const int*>&` versus
    `Core::Buf<int*>&`, `Core.Slice`, `Core.Optional`) and function-pointer
    parameters (`void (*)(const int*)` versus `void (*)(int*)`) cannot use
    `const_cast` or `reinterpret_cast` without C++ strict-aliasing or
    call-site UB and therefore remain in the open C++ type-mapping ABI scope.

## Related decisions in other topic files

-   Default return place set (`^default.any`) versus narrow, `^permissive`,
    `^unsafe`, `^volatile`, and Rust-style defaults: see
    [places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults](places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults).
-   Qualifier-only narrowing on `^default` and `.any` (no type-based filtering,
    aligning C++ automatic labeling with Carbon defaults): see
    [places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering](places_and_place_sets.md#qualifier-only-narrowing-on-default-and-any-no-type-based-filtering).
-   Non-destructive move alongside destructive move for C++ interop (decided
    on
    [2026-03-10](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf)):
    see
    [initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop](initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop).
