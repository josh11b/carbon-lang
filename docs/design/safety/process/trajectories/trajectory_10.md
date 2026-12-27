# Trajectory 10: Gap `#64` unification (`[[uses]]` + `^Used` + `Core.Box` Option B) and Layer 2 Gap `#80` (`2026-12-27`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 10.1: Gap `#64` unification (`[[uses]]` + `^Used`/`^TotalUsed`) and `Core.Box` Option B ratification](#phase-101-gap-64-unification-uses--usedtotalused-and-corebox-option-b-ratification)
-   [Phase 10.2: Adversarial Step 4 check, 5-commit Gap `#64` propagation, and Step 6 diff review](#phase-102-adversarial-step-4-check-5-commit-gap-64-propagation-and-step-6-diff-review)

<!-- tocstop -->

Trajectory log for conversation `6c1d53d1-d384-437b-a8af-b86d7eb8e00f` indexed
from [trajectories.md](../trajectories.md) (resumed above `yqllpspn`,
completing Gap `#64` and clearing it off Tier 1 retroactive risk on `P3`).

## Phase 10.1: Gap `#64` unification (`[[uses]]` + `^Used`/`^TotalUsed`) and `Core.Box` Option B ratification

**Turns:** `T10.001`–`T10.008` (`2026-12-27`) | **Commits:** (design ratification; propagated in `lmswmops..xuzooqrz`)

> **T10.001:** We are continuing the Phase 1 / Layer 1 (`P1`–`P6b`, covering
> core place sets, mutability, erased external place sets, aliasing, flow
> sensitivity, place-set deduction/variance, and `Core.ExtType` integration)
> blocking soundness gaps from
> `docs/design/safety/process/proposal_roadmap.md`. [...] focus first on
> **Gap `#64`** [...]

> **T10.002:** I am leaning toward confirming option 1, but the explanation
> about "Monotonic required-valid ^Used / ^TotalUsed validity sets on
> destruction" is missing necessary context to understand.

> **T10.003–T10.005:** Confirming none of ^Used / ^SubobjectUsed / ^TotalUsed
> are surface syntax usable in Carbon source code? [...] Would developers have
> to set these associated constants manually? [...] I'm a bit concerned about
> having separate developer-visible mechanisms `^Used` and `[[ignores(`...`)]]`
> for controlling something very similar, depending on whether it is a
> destructor or not.

> **T10.006:** I agree the checking should be computed using which places are
> used, I'm just wondering if there is a more unified way for the developer to
> specify it. Would it make sense to provide both `[[uses(`...`)]]` and
> `[[ignores(`...`)]]`?

> **T10.007–T10.008:** I agree with unifying on `[[uses(x, ^U)]]` and `^Used`.
> Can you explain the secondary `Core.Box` detail? [...] Option B. I don't think
> we want zero-size empty fields to be required to have unique addresses or make
> the object containing them bigger anyway.

**Summary:** Before walking through Gap `#64`, verified the primary files and
caught three bugs in Trajectory 9's draft `^Used` sketch: `default let ^Used
const = const ^self.any` dropped `shared` constituents (enabling a
zero-`unsafe` `Core.Arc` UAF on `SharedReader(shared ^Q)`), entry checks missed
internal sibling pointers (`BoxAndPtr`), and `^(^Used, ...)` violated
[places.md](../../places.md) union EBNF. Unpacking `^Used` / `^SubobjectUsed` /
`^TotalUsed` mechanics, defaults, and surface syntax led `josh11b` to question
splitting negative `[[ignores]]` for functions from positive `^Used` for
destructors. Concrete counterexamples (`Work(^C, ^S) [[may_overlap(^C, ^S)]]`
on `Work(^x, ^x)`, erased `GenericPair(T, ^A)`, and `Split(^A, ^B)`) showed
negative `[[ignores]]` fails under overlapping or erased place sets, converging
on unifying both mechanisms into positive `[[uses(x, ^U)]]` (checked by entry
invalidation) + orthogonal whole-object `[[overwrites(x)]]` + qualifier-agnostic
`let ^Used validity;` on `Core.DestroyPrimitive`, `Core.SubobjectDestroy`,
`Core.DynamicDestroyPrimitive`, and `Core.IsUnformed`. On the secondary
`Core.Box` deallocator choice, `josh11b` ratified **Option B**
(`private var dealloc: Dealloc;` + `alias ^Deallocator = ^dealloc;` + instance
method `BoxDeallocate.Op(self, p: T*)`), keeping zero-size empty fields
zero-overhead while supporting stateful deallocators.

## Phase 10.2: Adversarial Step 4 check, 5-commit Gap `#64` propagation, and Step 6 diff review

**Turns:** `T10.009` (`2026-12-27`) | **Commits:** `lmswmops..xuzooqrz`

> **T10.009:** After that, do the end of conversation routine.

**Summary:** Ran Workflow 1 Step 4 (fresh-context soundness adversary) on the
unified rule sketch before editing files, surfacing and closing 7 soundness
edges (blocking `&expr` / `let ref` laundering, checking `Core.Copy` /
`Core.Move` / `Core.ImplicitAsPrimitive` argument materialization first,
constraining `BoxDeallocate` with `Core.Move & Core.TrivialDestroy`, `[[uses(*p,
^p->(Core.DestroyPrimitive.TotalUsed))]]` pointee scoping, `Core.Optional`
`TrivialDestroy` arm + `poison`-niche boundary + `Core.IsUnformed.Used`,
singleton-disjoint flow-sensitive replacement on whole-object
`[[overwrites(x)]]`, and splitting pre-existing multi-element container/array
`ClearOrRead` teardown UAF into Layer 2 Gap `#80`). Propagated Gap `#64` across
23 files in a 5-commit stack (`lmswmops` specs, `mtvuymtx` `Core` interfaces +
`library_examples.md`, `vqtlwurz` `decisions/`, `szuqnuvz` `test_cases.md`
Sections 15 & 32, `xuzooqrz` `process/` + Gap `#80` + roadmap clearing `#64` off
Tier 1). Step 6 fresh-context adversarial diff review caught 12 verified defects
— including an Invariant 1 layout-dependence violation (`"unless ^A <=
TotalUsed"` on `Core.Optional` niches), a pointer-target escape past the
`ref`-only sibling-pointer exit invariant, member-wise composite /
`Core.UnformedHarden.StructT` `Core.IsUnformed` omissions, a false rejection of
`self.items.Clear()` in `Core.DestroyPrimitive.Op`'s exit check, out-of-line
`^Elt` in `Core.Optional`, `alias_tracking.md` `[[overwrites]]` drift, arg-less
`[[may_overlap]]`, `P12a`/`P12b` `Core.IsUnformed.Used` split mismatch, and 4
`test_cases.md` bugs (`self` in free `DerefOther`, `arena.Allocate(&o)`
invariance, `*selector` early `DerefPrimitive` failure, and
`OverwriteAndClobber` non-distinguishing replacement) — all folded directly into
their introducing commits (`jj squash --into`) with zero conflicts, passing
[validate_roadmap.py](../validate_roadmap.py) and `prek` cleanly across all 23
files.
