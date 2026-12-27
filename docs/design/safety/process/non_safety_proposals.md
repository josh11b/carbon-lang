# Non-safety Carbon proposals related to memory safety

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [Prerequisites to the safety DAG](#prerequisites-to-the-safety-dag)
    -   [Summary table](#summary-table)
    -   [Prerequisite details](#prerequisite-details)
-   [Safety-informed non-blocking proposals](#safety-informed-non-blocking-proposals)
    -   [Summary table](#summary-table-1)
    -   [Non-blocking proposal details](#non-blocking-proposal-details)

<!-- tocstop -->

## Overview

This working document tracks non-safety Carbon proposals alongside the memory
safety proposal roadmap ([proposal_roadmap.md](proposal_roadmap.md)). It
separates two groups:

1.  **Prerequisites to the safety DAG:** Non-safety proposals (pending PRs or
    unauthored proposals) that one or more safety proposals depend on directly.
    Hard core-language prerequisites also appear as external/non-safety nodes in
    [proposal_roadmap.md](proposal_roadmap.md#dependency-dag).
2.  **Safety-informed non-blocking proposals:** Proposals that no safety
    proposal blocks on, but whose design is shaped by examples, library APIs, or
    constraints developed in the safety docs.

No separate non-safety proposal is planned for function-type syntax (`fn(`...`)`
types): Carbon represents callable constraints and type-erased callables using
`#5389`'s `call(`...`)` facet types rather than a separate `fn(`...`)` type
constructor. Similarly, `Core.ExtReturn` is part of the safety series (`P11b`,
where concrete safety effects justify separating call outcomes from
`Core.ExtType`) rather than a pre-safety core proposal. Likewise,
`require forall` over erased place-set parameters in named constraints is
safety-local in `P6b` (zero runtime witness overhead) rather than a separate
non-safety generics prerequisite.

## Prerequisites to the safety DAG

### Summary table

| ID | Status | Depends on | Safety users | What it supplies |
| :--- | :--- | :--- | :--- | :--- |
| `#8133` | Open PR | None | `P1` | Tripled bitwise operators (`&&&`, `\|\|\|`, `^^^`, `~~~`, `<<<`, `>>>`), freeing prefix `^` for place sets |
| `#5389` | Open PR (splitting into draft `#8183`–`#8189`, `#8210`) | None | `P6b`, `P10` (by way of `P6b` and `RefImplicitAs`), `P11b`, `P11c` (by way of `Deref`), `P12a`, `P16`, `P17`, `P21a` | First-class `Core.ExtType`, `fwd`, `implicit_into`/`implicit_from`, extended-type operator/conversion/indexing/member-bind/`call` primitives |
| `Deref` | Unauthored | `#5389` | `P11c`, `P17` | `Core.DerefPrimitive` (on `ResultExtType: Core.ExtType`) and `Core.Deref` (`val Self`), replacing `interface Pointer` and `Core.CppUnsafeDeref` |
| `#7640` | Open PR | None | `P7` (by way of `#8363`), `P12a`, `P12b`, `P19` | `Core.MaybeUnformed(T)`, `Core.UnformedInit`, `Core.IsUnformed`, `Core.DefaultOrUnformed`, `Core.AssignToUnformedWith`, `unsafe as`, `unsafe adapt`, `unsafe interface`, `unsafe impl` |
| `#8363` | Open PR (leads question `#8365`) | `#7640` | `P7`, `P11b`, `P12a`, `P12b`, `P16` | `unsafe fn`, prefix `unsafe` calls, `.unsafe`/`->unsafe` member calls, `Core.UnsafeCall`, `unsafe fn` on `Core.UnsafeAs.Op` |
| `RefImplicitAs` | Unauthored | `#5389` | `P10` | Migrates custom value representation (`Core.ReferenceImplicitAs`) onto `Core.ExtType` so value acquisition can return views tied to `^self` |
| `Move` | Unauthored | `#7640` | `P12a`, `P12b`, `P13` | Destructive move-from operator (`~` or equivalent) building on `#7640`'s unformed state, `Core.Move`, and bitwise relocation (`Core.TrivialRelocate`) |
| `Storage` | Unauthored | `#8363` (`#7640`) | `P12b` | Raw uninitialized aligned storage (`Core.Storage(T)`) without automatic destruction, plus placement initialization (`init`) |
| `ClassDefaults` | Unauthored (extends `#7521`) | `#7521` | `P14`, `P17` | Default values for class and generic parameters (including place-set parameters), avoiding mandatory explicit `abstract ^DefaultRcPlaceSet` / `^DefaultArcPlaceSet` on `Core.Rc` / `Core.Arc` |
| `Concurrency` | Unauthored | None | `P17`, `P18` | Memory model, `Core.Atomic` / `Core.AtomicInt`, `Core.Mutex`, `CreateThread`, and `Core.ThreadLocal` |

### Prerequisite details

-   **[#8133: Tripled bitwise operators](https://github.com/carbon-language/carbon-lang/pull/8133)**
    (`Open PR`, blocks `P1`): Moves bitwise operators to `&&&`, `|||`, `^^^`,
    `~~~`, `<<<`, and `>>>`, freeing prefix `^` for place-set expressions and
    removing the conflict in `/docs/design/expressions/bitwise.md`.
-   **[#5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389)**
    (`Open PR`, also being split into draft stack
    [#8183](https://github.com/carbon-language/carbon-lang/pull/8183)–[#8189](https://github.com/carbon-language/carbon-lang/pull/8189)
    and [#8210](https://github.com/carbon-language/carbon-lang/pull/8210);
    blocks `Deref`, `RefImplicitAs`, `P6b`, `P10`, `P11b`, `P11c`, `P12a`,
    `P16`, `P17`, `P21a`): Supplies first-class `Core.ExtType`,
    `exttype(`...`)`, `fwd`, `implicit_into`/`implicit_from` interface variance,
    `Core.IndexWithPrimitive` / `Core.IndexValWith` / `Core.IndexRefWith` /
    `Core.IndirectIndexWith`, `Core.MemberBind` / `Core.BindToVal` /
    `Core.BindToRef`, `Core.AsPrimitive` / `Core.ImplicitAsPrimitive`,
    `Core.AssignWithPrimitive`, `Core.CallPrimitive` / `call(`...`)`, and the
    `*Primitive` arithmetic, bitwise, comparison, and compound-assignment
    interfaces. Stays scoped to `Core.ExtType` (`ResultExtType`); `P6b`
    integrates place sets, `const`, and safety-local erased place-set
    `require forall`, leaving `P1`–`P6a` and `P7`–`P9` unblocked from `#5389`,
    and `P11b` later introduces `Core.ExtReturn` alongside `Core.Effect`.
-   **`Deref` (`Core.DerefPrimitive` and `Core.Deref`)**
    (`Unauthored`, after `#5389` / `#8188`, blocks `P11c`): Replaces the early
    `interface Pointer` sketch in
    [/docs/design/values.md](/docs/design/values.md#dereferencing-customization),
    the `**TODO:** Dereference: *p` in
    [/docs/design/README.md](/docs/design/README.md), and the temporary
    `Core.CppUnsafeDeref` stub in `core/prelude/operators/deref.carbon` with
    `Core.DerefPrimitive(implicit_into anchor Self: Core.ExtType)` outputting
    `ResultExtType: Core.ExtType`, paired with `Core.Deref` (`val Self`
    pointer-like dereferencing; single owners such as `Core.Box` implement
    `Core.DerefPrimitive` directly). `P11c` then lands place sets,
    const-preservation, and `Core.ConstDeref` once directly on `P11b`'s
    `ResultExtReturn: Core.ExtReturn` (leaving `P1`–`P12b` unblocked from
    `Deref`), and `P17` adds `shared` (see
    [core_interfaces.md](core_interfaces.md#corederefprimitive-and-corederef)).
-   **[#7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640)**
    (`Open PR`, blocks `#8363`, `Move`, `P7`, `P12a`, `P12b`): Supplies
    `Core.MaybeUnformed(T)`, `Core.UnformedInit`, `Core.IsUnformed`,
    `Core.DefaultOrUnformed`, `Core.AssignToUnformedWith`, `unsafe as` /
    `Core.UnsafeAs`, `unsafe adapt`, `unsafe interface`, and `unsafe impl`.
    Safety proposals `P12a` and `P12b` directly update `#7640`'s design docs to
    integrate place sets, `init`/`move_from` effects, hardening sites, and
    associated-effect unformed assignment.
-   **[#8363: Add `unsafe` functions and calls](https://github.com/carbon-language/carbon-lang/pull/8363)**
    (`Open PR`, blocks `Storage`, `P7`, `P11b`, `P12a`, `P12b`, `P16`; open
    call-site leads question
    [#8365](https://github.com/carbon-language/carbon-lang/issues/8365)): Adds
    `unsafe fn` declarations, prefix `unsafe` on non-member calls, `.unsafe` and
    `->unsafe` on member calls, `Core.UnsafeCall` (with `final` blanket from
    `Core.Call`, coordinated with `Core.CallPrimitive` / `Core.ExtReturn` in
    `P11b` and `P16`), and marks `Core.UnsafeAs.Op` `unsafe fn` (generalized
    onto `Core.UnsafeAsPrimitive` in `P12a`).
    -   _Sync note for safety docs:_ Working safety docs currently write prefix
        `unsafe self.alloc.Realloc(`...`)` (for example in
        [library_examples.md](../library_examples.md#coreheaparray)); sync
        member-call `unsafe` placement across safety docs once `#8365` / `#8363`
        settles.
-   **`RefImplicitAs` (`Core.ReferenceImplicitAs` on `Core.ExtType`)**
    (`Unauthored`, after `#5389`, blocks `P10`): Separate small proposal (kept
    out of `#5389` and separate from `Deref` so value-representation semantics
    do not delay Layer 1) migrating
    [custom value representations](/docs/design/values.md#value-representation-and-customization)
    from `fn Convert(ref self: const Self) -> T` onto `#5389`'s `Core.ExtType`
    so `P10` can tie returned view types (such as `String` ->
    `Core.Str(^self.Elts)`) to `^self` and its qualifiers.
-   **`Move` (`Core.Move`, move-from operator, and relocation)**
    (`Unauthored`, after `#7640`, blocks `P12a`, `P12b`, `P13`): Defines the
    destructive move-from operator (`~x` or final spelling) leaving moved-from
    places unformed per `#7640`, the `Core.Move` interface, and bitwise
    relocation (`Core.TrivialRelocate`, coordinated with Gaps `#38`, `#45`,
    `#47`). `P12a`/`P12b`/`P13` then add `move_from(^self)` and
    `move(^self, ^return)` safety effects and pointer-invalidation rules.
-   **`Storage` (`Core.Storage(T)` and placement initialization)**
    (`Unauthored`, after `#8363` / `#7640`, blocks `P12b`): Defines raw aligned
    uninitialized storage `Core.Storage(T)` that skips automatic destruction of
    `T`, together with placement `init` and `unsafe` teardown of resident
    payloads (used by `Core.Buf` and `OnceCell`). `P12b` then adds
    `may_overlap owned ^Elt of T`, `init(^self)` effects, and sum-type overwrite
    rules (Gap `#58`).
-   **`ClassDefaults` (default class and generic parameters)**
    (`Unauthored`, extends `#7521`, soft before `P13`, needed by `P14` / `P17`):
    `#7521` covers function arguments only. Extending parameter defaults to
    class and generic parameter lists (including place-set parameters) lets
    `Core.Rc(T, abstract ^Q = abstract ^DefaultRcPlaceSet)` (`P14`),
    `Core.Arc(T,` ...`)` (`P17`), `Core.Box(T, Dealloc = DefaultBoxDeallocate)`,
    and `Core.HashMap`/`Core.HashSet` omit default arguments cleanly. Not wired
    into Layer 0 because `P1`–`P13` can omit optional class parameters if
    needed.
-   **`Concurrency` (memory model, atomics, locks, and threads)** (`Unauthored`,
    needed before `P17`–`P18`): Defines Carbon's memory model, `Core.Atomic` /
    `Core.AtomicInt`, `Core.Mutex`, `CreateThread`, and `Core.ThreadLocal` as
    core runtime/library primitives before `P17`–`P18` layer on `shared`,
    `guarded` fields, and lock safety effects (`OnceCell` builds later on
    `Core.Storage`, `Core.Move`, `#5389` `call()`, and `P18`'s `unsafe=` in
    [library_examples.md](../library_examples.md#oncecell)). Not wired into
    Layer 0 of [proposal_roadmap.md](proposal_roadmap.md#dependency-dag) yet
    because Layer 3 (`P17`–`P18`) boundaries remain coarse pending Cluster 4
    `shared` discussions; wire it into the DAG when Layer 3 is finalized.

## Safety-informed non-blocking proposals

### Summary table

| ID / Topic | Status | Relevant safety docs / decisions | Key safety considerations |
| :--- | :--- | :--- | :--- |
| `#7521` | Open PR | [library_examples.md](../library_examples.md) | Function argument defaults only; follow-on `ClassDefaults` extends defaults to class/place-set parameters |
| `#8336` | Draft PR | [library_examples.md](../library_examples.md), [single_ownership.md](../single_ownership.md) | Prelude keyword aliases `str`, `strbuf`, `buf`, `box`, `hashmap` (`Core.HashMap`), `hashset` (`Core.HashSet`); sync `Core.Map`/`Core.Set` names in `library_examples.md` |
| `#7536` | Open PR | [library_examples.md](../library_examples.md#coreslice), [places.md](../places.md) | Non-owning `Core.Slice(T)` view; safety adds const-preserving `^Elt` parameter, `.Widen(`...`)`, and `Core.IndirectIndexWith` |
| `#8364` | Open PR | [README.md](../README.md#spatial-safety), [library_examples.md](../library_examples.md) | Runtime contracts, assertions (`Core.Assert`), and assumptions underpinning bounds checks and release-mode spatial safety |
| By-reference `Core.Iterate` | Unauthored | [core_interfaces.md](core_interfaces.md#coreiterate), [library_examples.md](../library_examples.md) | Extends value-only `#7381` `Core.Iterate` to `ref` / non-copyable elements using `#5389` `Core.ExtType` + `P11b` associated `Core.Effect` |
| Leading-dot lookup (`.Make(`...`)` / `.Unset`) | Unauthored | [library_examples.md](../library_examples.md), [initialization.md](../initialization.md) | Pure syntax sugar for static factory calls and `choice` alternatives; easily desugared in safety proposals |
| `if let` pattern binding | Unauthored | [library_examples.md](../library_examples.md), [ownership.md](../ownership.md) | Pure syntax sugar over `match` for `Core.Optional` / `choice`; easily desugared in safety proposals |
| User-defined sum types (`Core.Match`) | Future work | [core_interfaces.md](core_interfaces.md#future-work) | Deferred; when eventually designed, needs `Self: Core.ExtType` and effect-parameterized continuations returning `Core.ExtReturn` |

### Non-blocking proposal details

-   **[#7521: Default values for function arguments](https://github.com/carbon-language/carbon-lang/pull/7521)**
    (`Open PR`): Deliberately scoped to function parameter lists (excluding
    class/type parameters, local patterns, and `match` arms). Establishes the
    syntax and pattern-matching foundation that `ClassDefaults` extends for
    `Core.Rc`, `Core.Arc`, and `Core.Box`.
-   **[#8336: `Core` library keyword aliases](https://github.com/carbon-language/carbon-lang/pull/8336)**
    (`Draft PR`): Reserves `str` (`Core.Str`), `strbuf` (`Core.StrBuf`), `buf`
    (`Core.Buf`), `box` (`Core.Box`), `hashmap` (`Core.HashMap`), and `hashset`
    (`Core.HashSet`), leaving exact APIs to later proposals.
    -   _Sync note for safety docs:_
        [library_examples.md](../library_examples.md#coremap-and-coreset) and
        [single_ownership.md](../single_ownership.md#corebuf) currently name the
        hash containers `Core.Map` (`map`) and `Core.Set` (`set`); align to
        `Core.HashMap` (`hashmap`) and `Core.HashSet` (`hashset`) once `#8336`
        settles.
-   **[#7536: `Core.Slice(T)` type for indirect storage buffers](https://github.com/carbon-language/carbon-lang/pull/7536)**
    (`Open PR`): Introduces the non-owning contiguous buffer view
    `Core.Slice(T)`. Safety proposals add its const-preserving place-set
    parameter `Core.Slice(^Elt of T)` and `Core.IndexWithPrimitive` qualifiers
    (`P2`, `P3`, `P6a`, `P11c`, `P21b`), without blocking on `#7536`'s exact
    initial API.
-   **[#8364: Add runtime contracts, assertions, and assumptions](https://github.com/carbon-language/carbon-lang/pull/8364)**
    (`Open PR`): Supplies runtime assertion and contract facilities supporting
    release-build spatial safety checks (`Core.Assert` in container indexing and
    bounds checks across [library_examples.md](../library_examples.md)).
-   **By-reference / non-copyable `Core.Iterate`** (`Unauthored`): Accepted
    `#7381` restricts `Core.Iterate` to `ElementType: Core.Copy`. Once `#5389`
    (`Core.ExtType`) and `P11b` (associated `Core.Effect`) land, a follow-on
    proposal can add by-reference / non-copyable iteration yielding `ref`
    elements with place-set tracking over views and move-only containers,
    without blocking `P21a`'s safety-effect update to value `Core.Iterate`.
-   **Leading-dot member syntax (`.Make(`...`)` / `.Unset`) and `if let`**
    (`Unauthored`): Both appear for readability in working safety examples (see
    [library_examples.md](../library_examples.md#provisional-spellings-and-conventions))
    and deserve their own small syntax proposals, but every safety proposal can
    desugar them to explicit type-qualified calls and `match` statements if they
    have not landed yet.
-   **User-defined sum types (`Core.Match`)** (`Future work`): Not expected
    soon and does not block any safety proposal; built-in `choice` handles sum
    types throughout Layers 2–4. When eventually proposed, `Core.Match` /
    `Continuation` should take `Core.ExtType` and effect-parameterized
    `Core.ExtReturn` continuations (see
    [core_interfaces.md](core_interfaces.md#future-work)).
