# Safety design vision and invariants

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Vision and goals](#vision-and-goals)
-   [Load-bearing architectural invariants](#load-bearing-architectural-invariants)
-   [Explicit non-goals](#explicit-non-goals)
-   [Settled semantics versus provisional spellings and open areas](#settled-semantics-versus-provisional-spellings-and-open-areas)
-   [Human-authority and provenance boundaries](#human-authority-and-provenance-boundaries)

<!-- tocstop -->

This document is the design constitution for Carbon's memory safety work. Every
gap resolution, consistency fix, and proposal draft must preserve these
invariants and boundaries unless a human explicitly directs a change.

## Vision and goals

Per [the safety overview](../README.md) and
[Carbon's goals](/docs/project/goals.md), Carbon's safety design serves three
objectives:

-   **A memory-safe language (strict mode):** Enforce type, temporal, data-race,
    and immutable-borrow safety at compile time, spatial safety at runtime
    (including release builds), and initialization safety through a compile-time
    and runtime hybrid, delivering Rust-level safety guarantees without a
    garbage collector or mandatory reference counting.
-   **Smooth C++ interoperability and incremental migration:** Support
    non-exclusive mutable pointers, Clang-aligned thread-safety annotations,
    heuristic C++ translation, and a minimal `permissive` mode so C++ codebases
    can migrate incrementally without rewriting around Rust's exclusive-borrow
    model.
-   **Rust library ecosystem reuse:** Reuse Rust's safe cross-platform library
    ecosystem through safe [Rust interoperability](../rust_interop.md) rather
    than duplicating it in Carbon.

## Load-bearing architectural invariants

Do not propose fixes that violate these ten invariants:

1.  **Erasure before lowering ([erasure.md](../erasure.md)):** Place-set
    parameters and safety annotations govern compile-time validity only. They
    must not alter runtime layout, ABI, calling conventions, or lowered
    specifics, and code generation must not rely on non-local aliasing
    assumptions that unsafe or C++ code can violate.
2.  **Separate compilation and signature-only checking
    ([type_erasure.md](../type_erasure.md), [erasure.md](../erasure.md)):**
    Checking a function call, generic instantiation, invalidation, or
    cross-thread send relies strictly on `.carbon` API-file declarations
    (static types, place-set parameters, constraints, effects, and API-declared
    field and `owned` structure walked by `^x.any` and `^x.owned`) — never
    `.impl.carbon` callee bodies or private pointer contents beyond a concrete
    type's declared place-set parameters (so invalidation and send checks on
    concrete types inspect their place-set parameters rather than walking
    private fields, and opaque boundaries such as hidden `Core.Rc` fields or
    incomplete C++ Pimpls cannot be inspected).
3.  **Two-pass checking and static `impl` lookup
    ([flow_sensitivity.md](../flow_sensitivity.md),
    [mutability.md](../mutability.md#two-type-checking-and-impl-lookup),
    [erasure.md](../erasure.md#overloading-and-impl-selection)):** The typecheck
    pass runs type checking, template instantiation, and `impl` selection on
    static types alone (so a `[^A mutable]` `impl` matches only statically
    mutable queries); the flow-check pass tracks local flow-sensitive state
    (initialization, omitted local place sets, active immutable borrows, local
    `shared`, held locks, and initialization hardening sites) without re-running
    `impl` lookup. Carbon initially forbids specializing or overloading `impl`s
    on place-set properties (`const`, `shared`, overlap), with opt-in `const`
    specialization tracked as an open question.
4.  **Safety effects are strictly outputs
    ([mechanisms.md](../mechanisms.md),
    [safety_effects.md](../safety_effects.md)):** Effects tell callers how to
    update local state after a call and never depend on caller state. Keep the
    effect catalog small; use static type capabilities for enduring invariants
    and lifetime-scoped restrictions.
5.  **Non-exclusive mutable pointers; exclusivity belongs to single ownership
    ([mechanisms.md](../mechanisms.md), [ownership.md](../ownership.md)):**
    Support aliased mutable pointers without introducing Rust-style exclusive
    `&mut` borrows into pure Carbon. Gate `invalidate` on mutable access to an
    owner (mutable owners' owned places) so callers can bound invalidation with
    `const` or non-owning views (`Core.Slice`).
6.  **`const` and `shared` live on place sets, not object types
    ([mutability.md](../mutability.md),
    [data_race_safety.md](../data_race_safety.md)):** Do not introduce
    `Send`/`Sync` type traits or `const`-qualified object types
    (`Core.CppCompat.Const` is strictly a C++ interoperability adapter).
7.  **Memory leaks are memory-safe ([ownership.md](../ownership.md)):** Unique
    ownership prevents double-free without forbidding leaks or ownership cycles.
    Never assume a destructor is guaranteed to run for soundness in safe code
    (unless humans later adopt an opt-in linear/`noleak` mechanism).
8.  **Narrow `unsafe` ([README.md](../README.md#safe-and-unsafe-code),
    [cpp_interop.md](../cpp_interop.md#safe-signatures-and-unsafe-return)):**
    Keep `unsafe` capabilities semantically minimal and syntactically narrow
    with the `unsafe` keyword visible for audits (no parallel `unsafe` language
    dialect). Permissive mode stays minimal and requires `unsafe` in the syntax
    enabling permissive mode on a file or function, while permitting individual
    permissive functions to expose safe signatures (through `unsafe return` or
    compiler-validated returns).
9.  **Language-level rules and Carbon syntax conventions
    ([places.md](../places.md)):** Follow Carbon's rule against contextual
    keywords, keep grammar unambiguous against Carbon's lexer and parser
    (`toolchain/lex/token_kind.def`, `toolchain/parse/`), and specify semantics
    in language terms rather than toolchain-internal representation details
    (such as "canonical constant IDs").
10. **Annotations serve the compiler ([mechanisms.md](../mechanisms.md)):** Keep
    local code concise through contextual defaults (`^default`, parameter-named
    `^x`, implicit introduction) while keeping cross-boundary contracts
    explicit.

## Explicit non-goals

Do not invent mechanisms or reject valid Carbon patterns to chase these
non-goals (beyond the GC, leak, and ecosystem tradeoffs already stated above):

-   **Compile-time deadlock prevention (`EXCLUDES` constraints):** Leave lock
    ordering and deadlock detection to external linters.
-   **Locking reentrant mutexes with safety effects:** Non-reentrant locks use
    acquire/release safety effects, whereas locking reentrant mutexes does not
    use safety effects at all; safe reentrant mutexes enforce their contract in
    the type system through a lifetime-scoped locked-state object.
-   **Zero-runtime-check spatial safety:** Containers and slices enforce bounds
    at runtime by default, including in release builds.
-   **Protecting strict Carbon against undefined behavior inside buggy C++
    code:** Heuristic C++ translation targets relative soundness against
    non-buggy C++ as an aspirational goal, not immunity from arbitrary C++ UB.

## Settled semantics versus provisional spellings and open areas

| Category | Examples | Agent rule |
| :--- | :--- | :--- |
| **Settled semantics** (accepted in `#8118` or `Status: decided` in `decisions/`) | Model 3 hybrid effects + place sets; erasure before lowering; two-pass checking; `const`-West prefix syntax, `^(A, B)` unions, and global (non-contextual) place-set keywords; qualifier-only `.any`/`^default` narrowing (no type-based filtering); explicit-versus-implicit named place-set mutability (Design 2c), always-const omitted `const` in writable parameters, invariant non-pointer classes through `P1`-`P6c` (with opt-in class and container place-set variance deferred past `P13`), always-const-only inner-pointer covariance, parameter-only outer-to-inner covariant pointer-slot deduction with two-pass `<=` closure and repeated-type cyclic projection widening (no `impl`-head back-propagation), shallow default `var` parameters with opt-in `^ var` (flagged to revisit during proposal review), call-site `^x_tmp` transferred-ownership checks, and Rust owned by-value `^ var` FFI; local omitted flow-sensitive place sets restricted to outermost pointers, local `ref` outer place sets, built-in value aggregates, and by-value closure captures (no omitted inner place sets behind `*`/`ref` or in expression-position types), with forward-flow freezing (`^S = ^P_in`) of aliased flow-sensitive slots while any overlapping handle is live; terse `=>` extended-type inference; `Core.ExtReturn` separate from `Core.ExtType` with two-tier `*Primitive` + associated `Core.Effect` interfaces and fixed-effect destructive `Core.Move`; non-defaulting `exttype(`...`)` with uniform `exttype(val T) == exttype(^none val T)`, safety-local erased place-set `require forall`, and trimmed `Core.Deref`/`Core.ConstDeref`/`Core.Index*`/`Core.BindTo*` named constraints; instance-associated place-set constants with copy-depth direct substitution (const-preserving in both directions inside generic bodies); unified positive `[[uses(x, ^U)]]` (checked by entry invalidation) + orthogonal whole-object `[[overwrites(x)]]` + monotonic qualifier-agnostic `^Used`/`^SubobjectUsed`/`^TotalUsed` validity sets on destruction and `Core.IsUnformed`, with `Core.Box` storing `private var dealloc: Dealloc;` (`BoxDeallocate: Core.Move & Core.TrivialDestroy`); acyclicity on unowned/forward-declared edges; 3-state local initialization + hardening sites + unformed `unsafe interface`s; non-reentrant lock effects + `guarded` fields; `shared` place sets + unstructured `shared` effect; `^unsafe` properties; and every `Status: decided` packet in `decisions/`. | Preserve. Do not revisit unless a concrete soundness bug forces it, and flag the conflict to a human before changing settled rules. |
| **Provisional spellings and placeholder APIs** (listed in [library_examples.md](../library_examples.md#provisional-spellings-and-conventions)) | Planned `buf` keyword alias for `Core.Buf`; `~` / `move_from`, `[[uses]]` / `[[overwrites]]`, `let ^Used validity;`, `where locked(`...`)` / `readlocked(`...`)`, `unsafe=`, `Core.Effect`, `Core.ExtReturn`, `Core.DestroyPrimitive` / `Core.DynamicDestroyPrimitive` associated-effect syntax (including `+` effect composition), exact spellings for `any`/`none`/`owned` (and future `eternal`, or `^x.^any`, leads issue [#8347](https://github.com/carbon-language/carbon-lang/issues/8347)), standard library container/interface signatures. | Keep internally consistent across docs; mark clearly as provisional; do not treat placeholder syntax as settled. |
| **Open design areas** | Active items in [soundness_gaps.md](soundness_gaps.md), `danakj`-owned thread/data-race questions in [decisions/threads.md](../decisions/threads.md) and [decisions/initialization.md](../decisions/initialization.md), safe versus `unsafe` `Core.Box.Leak()` (and restricting `Leak()` to default-heap allocation), scoped-thread type mechanics, lifetime-scoped reentrant lock-guard capabilities, first-class immutable borrows (leads issue `#8149`), opt-in `const` specialization, per-branch effects on `Core.ExtReturn`, explicit `as T` versus implicit `Core.MaybeUnformed(T) -> T` reconciliation, C++ heuristic gaps, Rust FFI and operational aliasing gaps. | Document accurately as open; analyze options and counterexamples without unilaterally choosing among mutually exclusive tradeoffs. |

## Human-authority and provenance boundaries

-   **No silent ratification:** Agents may analyze counterexamples and draft
    options, but only humans ratify semantic changes, choose among mutually
    exclusive tradeoffs, or relax settled invariants.
-   **Strict provenance separation:** Follow
    [decisions/README.md](../decisions/README.md) (human-weighed options and
    rationale separate from `### Agent analysis`) and
    [README.md](README.md#directory-map) (public provenance URLs only; no
    internal-only URLs).
-   **Domain ownership:** Threading, data-race, and lock-initialization open
    questions marked for `danakj` in
    [decisions/threads.md](../decisions/threads.md) and
    [decisions/initialization.md](../decisions/initialization.md) remain open
    pending `danakj`'s input.
-   **Version control:** Follow [AGENTS.md](/AGENTS.md).
