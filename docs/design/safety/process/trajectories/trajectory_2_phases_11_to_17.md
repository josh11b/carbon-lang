# Trajectory 2 (Phases 2.11 to 2.17): Syntax, `#7640`, Design 2c, and reorganization (`2026-12-18` to `2026-12-24`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 2.11: Syntax decisions, `#8336` adoption, and leads questions `#8344` & `#8347`](#phase-211-syntax-decisions-8336-adoption-and-leads-questions-8344--8347)
-   [Phase 2.12: Prerequisite `#7640` and resolving Gap `#19` (first `P1` blocker)](#phase-212-prerequisite-7640-and-resolving-gap-19-first-p1-blocker)
-   [Phase 2.13: PR `#7640` adoption, `#5389` `Core.ExtReturn`, and cross-agent review protocol](#phase-213-pr-7640-adoption-5389-coreextreturn-and-cross-agent-review-protocol)
-   [Phase 2.14: Gap `#67` Items 1 and 2, no type filtering, and post-`P6` variance deferral](#phase-214-gap-67-items-1-and-2-no-type-filtering-and-post-p6-variance-deferral)
-   [Phase 2.15: Terse `=>` returns, design-doc authoring standard, and PR `#7640` (`eade577b`) sync](#phase-215-terse--returns-design-doc-authoring-standard-and-pr-7640-eade577b-sync)
-   [Phase 2.16: Design 2c, inline-code rules, `Core` interfaces split, and `#8344` `place` in signatures](#phase-216-design-2c-inline-code-rules-core-interfaces-split-and-8344-place-in-signatures)
-   [Phase 2.17: PR `#7640` (`8e68d6dc`) sync, `Core.MaybeUnformed` `^Elt`, workflow speedup, and doc reorganization](#phase-217-pr-7640-8e68d6dc-sync-coremaybeunformed-elt-workflow-speedup-and-doc-reorganization)

<!-- tocstop -->

Historical archive of Trajectory 2 Phases 2.11–2.17 split from
[trajectories.md](../trajectories.md).

## Phase 2.11: Syntax decisions, `#8336` adoption, and leads questions `#8344` & `#8347`

**Turns:** `T2.322`–`T2.361` (`2026-12-17`–`2026-12-18`) | **Commits:**
`znqpqnps..uuouttvy`

> **T2.323:** Let's call dots and words decided as allowed without parens.
> Provisionally I think we will likely allow `->` in addition to `.` and numbers
> in addition to words (to support `^return.0`), but I'm checking with others
> before calling it decided. I don't think we will allow other cases without
> parens. I think that at least resolves gaps enough to proceed, so update all
> the docs (using the provisional rules for the docs in safety/ but documenting
> them as provisional in decisions/).

> **T2.334:** Consider the issue done, I'll finish it myself. Sorry, I misspoke.
> I meant `Core.Buf` will not have foundational ownership. `Core.Box` will have
> foundational ownership. I wanted to correct it in the local docs.
> `Core.HeapArray(Core.Storage(T))` would do what we want, using its `size: i32`
> field to store the capacity of the buf. Also, I think we should rename
> `Core.UnsafeAlloc` to `Core.UnsafeHeapArray` to match.

> **T2.338:** The leads issue landed as
> https://github.com/carbon-language/carbon-lang/issues/8344 . Any fixes to make
> or lessons to learn?

> **T2.340:** I've noticed this has happened before: you say "Because @
> (sxrpxszp) currently holds..." but @ is currently an empty change ztszwxlt.
> While we are learning [lessons], can we fix that too?

> **T2.353:** Drop `.erased_external`, I don't see an application for it in
> practice. `.mutable` I'm less sure of, can we think of uses that might need
> it? Would it need to appear in diagnostics?

> **T2.354:** Drop it. We can always add it back later if we see a demonstrated
> need and it is better to be smaller and simpler until then.

> **T2.359:** Why do things keep being left out?

**Summary:** Settled `^` place-expression parsing rules in `#syntax` (first
dotted paths in `znqpqnps`, then unary expressions without top-level whitespace
and mandatory parens around `^each x` in `wonpyzwq`; verbatim chat omitted for
retention). Adopted proposal `#8336` keyword aliases (`box(T)`, `buf(T)` in
usage examples; `rvwsynwy`, `opwpponl`) and ingested `danakj`'s Unit 44/56
Google Doc updates (`xqrqlpwl`, `mylvqrkl`). Drafted and linked leads issue
`#8344` on place-set declaration syntax (`sxrpxszp` moving `Core.Buf` onto
`Core.HeapArray(Core.Storage(T))` and renaming `Core.UnsafeAlloc` to
`Core.UnsafeHeapArray`; `ztszwxlt` adding Workflow 6 and live `@` verification
in `jj_review.md`; `rwktpwnt` linking `#8344`). Before filing keyword-spelling
leads issue `#8347`, pruned three unnecessary projection keywords: `^x.fields`
(`pxuplrrx`), `^x.erased_external` (`ysusyttq`), and `^A.mutable` (`qspprmpu`),
then linked `#8347` (`sxmmtpsr`), cleaned up missed cross-file references
(`wupszvvm`), and tightened post-edit cross-file sweep rules across
`personality.md`, `jj_review.md`, [README.md](../README.md), and
[workflows.md](../workflows.md) (`uuouttvy`).

## Phase 2.12: Prerequisite `#7640` and resolving Gap `#19` (first `P1` blocker)

**Turns:** `T2.362`–`T2.369` (`2026-12-18`–`2026-12-19`) | **Commits:**
`mvokstkl..uvrksvry`

> **T2.365:** I'm assuming `#7640` will be landed before the parts of the memory
> safety design that use unformed state, and that the proposals we are writing
> will update it to add integration with the safety mechanisms we are developing
> in this workspace. Perhaps we should add `#7640` as a dependency at an
> appropriate place in the `proposal_roadmap.md` to make this clearer?

> **T2.366:** "`Core.CppCompat.Const(T)` is not a member of `type`" does not
> seem viable, and is inconsistent with the invariants we've established with
> proposals such as "types are values of type `type`". I think that rules out
> option B. Could you explain option A in more detail for me?

> **T2.368:** That is a lot for one change. Can you split it up and add another
> change for the pre-existing issue?

**Summary:** Audited pending PR `#7640` directly and added it as a Layer 0
external prerequisite for `P7` and `P12` in
[proposal_roadmap.md](../proposal_roadmap.md) (`mvokstkl`). Resolved Gap `#19`
(`P1`'s sole blocking gap), adopting Option A (`Core.CppCompat.Const(T)` stays
an ordinary `type`, with non-always-`const` `VoidBase*` widening gated on
structural `Core.CppCompat.NonConst`) and keeping built-in flow-checked implicit
`Core.MaybeUnformed(T) -> T` (noting `#7640`'s explicit `as T` delta). Four
fresh-context adversarial review passes hardened escaping mutable
`ref T -> ref Core.MaybeUnformed(T)`, `move_from` / unformed-write invalidation
(closing wrapper and non-`owned` private-field holes), all four `VoidBase*`
target states, checked-generic `Core.UnformedInit`/`Core.Move` gating, and
closed-world roadmap boundaries. Split the 11-file fix into six layered commits
(`pmnmktml..uvrksvry`) on request and verified that a subagent-reported broken
anchor at `initialization.md:35` was a false positive.

## Phase 2.13: PR `#7640` adoption, `#5389` `Core.ExtReturn`, and cross-agent review protocol

**Turns:** `T2.370`–`T2.395` (`2026-12-19`) | **Commits:** `rxymsuqx..vpxluwwp`

> **T2.370:** In the future, a checkpoint can be committed without waiting for
> me.

> **T2.376:** We should assume that we will have the facilities of proposal
> `#5389` to support category-preserving conversions.

> **T2.381:** I agree there is an issue. Let me explain why I am interested in
> including effects in extended types and then we can come up with a good
> solution. Right now extended types support products, so we can have a return
> returning multiple items and they can have different categories. To handle
> error conditions, it would also be useful to be able to return a sum of
> extended types, with different alternatives for success and failure cases,
> with different payloads. There are other cases as well, such as associative
> container operations that do something different if the key argument is
> already present in the container. My expectation is that the effects of a call
> will also depend on which return alternative is used. This would fall out
> naturally if effects were part of the extended type. Somewhere in the open
> discussion notes (not very recent) we decided on a layering of the different
> kinds of effects on a function, including return effects, safety effects, and
> others, see
> [2025-09-11 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#bookmark=id.78o44njrscot)
> and
> [2025-09-10 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.s17tjb1gmgrw).
> An approach that might work would be to have an "Extended Return" of some sort
> that could just be an ordinary extended type, but supports alternatives and
> effects as well. What do you think?

> **T2.391:** Do you still have `[internal paste]` in your context? I think we
> should expand it to include more context. When communicating with another
> agent, our aim should be to minimize the number of round trips, not be brief.
> That agent likely only has context about `#7640`, and can't be assumed to know
> anything about the safety design. Explanations should include the thinking
> that leads to the conclusions, rationales, and examples that show the issues.
> Be particularly careful about using terminology that is not grounded in the
> context that will be available to them. Example: "Defining-library sealing". I
> think it would also be worth including a "what works well for the safety story
> section"

**Summary:** Updated [workflows.md](../workflows.md) with pre-propagation
rule-sketch attacks, heading anchors over brittle line numbers, layered gap
stacks, direct side-note checks, and direct checkpoint commits (`rxymsuqx`).
Audited pending PR `#7640` (`f09dc314`) and adopted its compatible unformed
state machinery (3-state local tracking + static-only `_uninitialized_`, six
`unsafe interface`s, `Core.AssignUnformedWith` / sealed
`Core.AssignToUnformedWith` / `Core.AssignDefaultOrUnformedWith`, `Core.Storage`
`OnceCell`, and modifier order) in five layered commits (`xqpwopyv..sxkxlymo`).
Added `#5389` extended-type dependencies (`xvozkwur`), then reflected on placing
safety effects inside `Core.ExtType` and separated function call outcomes into a
follow-on `Core.ExtReturn` layer (`szottmpm`, keeping `#5389` scoped to
`Core.ExtType` and adding `ExtRet` ahead of `P16` in `tpmuwloo`). Moved shallow
versus deep `[[may_overlap]]` out of [soundness_gaps.md](../soundness_gaps.md)
to an open question (`vpxluwwp`). Expanded the `#7640` feedback paste to a full
self-contained cross-agent handoff, caught generic-vs-concrete `=` divergence on
`#7640`'s own `Tag` example, and codified cross-agent communication and external
rationale scrutiny rules by way of `/learn`.

## Phase 2.14: Gap `#67` Items 1 and 2, no type filtering, and post-`P6` variance deferral

**Turns:** `T2.396`–`T2.427` (`2026-12-19`–`2026-12-22`) | **Commits:**
`lrunnzux..norsqlsn`

> **T2.403:** I think having `^default` be mutable when all parameters are
> mutable is something we should consider. In general, my expectation is that
> developers are going to want to mutate parameters in the function body
> declared with `ref` without `const`.

> **T2.406:** I'm good with 2a and option P1 for 2b. Please bring the jj
> workspace up to date with all the decisions made so far. In general going
> forward, when staging edits in an undescribed jj change, jj describe it with a
> short description (<72 characters, ideally just a few words). Update skills to
> reflect this, not specific to the safety design workspace.

> **T2.412:** I don't want to filter by matching type. I think there is a[n]
> question about that where we are currently saying that we are not relying on
> the type of place sets to do things like infer they are disjoint. I'm
> concerned that with adapters, sum types, C++ unions, C++ casts, unsafe code
> and so forth will not be reliable enough -- I want to limit how violations of
> assumptions about the behavior of unsafe code escalates into undefined
> behavior. Is the type filtering strictly necessary?

> **T2.417:** I talked with Chandler and he agrees we don't want to filter using
> types at this time. Let's go with 1C with no type filtering. Please record the
> rationale I gave and reflect on the safety design and soundness gaps to see if
> the "the automatic labeling of C++ functions to match the default for Carbon
> functions as much as possible. The C++ rule needs to be broadly permissive of
> different implementations that are still `const` correct" principle clears
> anything else up.

> **T2.424:** Since I think this question will be controversial, and there will
> also be some decisions about the syntax, I think this belongs in its own
> separate optional proposal, after P6.

**Summary:** Fixed two local unformed-state nits (`lrunnzux`) and tightened
workflow/rule instructions (`poryssyr`, plus `jj_review.md` short descriptions
on staged `@` changes). Worked through Gap `#67` Items 1–2: adopted Option B2
(`^default` becomes `mutable` when all contributing parameters are `mutable`,
excluding value parameters per Blocker 3A in `norsqlsn`), Option P1 for omitted
`maybe_const` class parameters (`^_1 maybe_const <= ^default`), and opened Gap
`#78` for `.any` const/shared unions (`swnpyvwk`). Settled on no type-based
place-set filtering and qualifier-only Option 1C for `.any` / `^default`
narrowing alongside the C++ automatic-labeling principle (`pyktvlzl`), then
simplified Gaps `#1`, `#2`, `#3`, `#4`, `#40`, `#56`, and `#78` under that rule
and reaffirmed "shared XOR mutable" for C++ (`xwxqnnyv`). Reaffirmed invariance
for non-pointer parameterized classes through `P1`–`P6` and deferred opt-in
by-value class place-set variance (`implicit_from`) to a separate optional
proposal after `P6` (`rutlurry`).

## Phase 2.15: Terse `=>` returns, design-doc authoring standard, and PR `#7640` (`eade577b`) sync

**Turns:** `T2.428`–`T2.453` (`2026-12-23`) | **Commits:** `wnxsxtkm..mqyrqoty`

> **T2.429:** `#5389` defers answering this question for the same reason. Please
> add to the safety design that `=>` determines the extended type of the return
> from the extended type of the expression after the `=>`, including both the
> category and place set, resolving the issue deferred from both `#5434` and
> `#5389`.

> **T2.432:** The design docs in `/docs/design/safety/` should describe the
> final state, and not refer to proposals (except in the references section).
> And in this case, I don't think `#5434` or `#5389` are relevant since they
> didn't change anything about `=>`.

> **T2.434:** Can you look back at my original instructions for writing those
> document[s], reflect, and then suggest process improvements?

> **T2.439:** Before we do that, there is an update on `#7640`, and an analysis
> of it at `[local review analysis]`

> **T2.444:** For 2.7.5, I'm fine with `#7640` deferring the question of how to
> determine which are hardened, but that means the safety design needs to answer
> that question using its flow-sensitive analysis. Do we have a good answer we
> can include that meets the requirements? For the unsafe modifier order
> question, I don't have an opinion, and would accept a decision made in another
> proposal as long as it isn't flawed in some way.

> **T2.451:** I'm fine with recommending 2A, though it would be good to include
> your analysis about 2B. So let's recommend 1A with that motivation.

**Summary:** Specified terse `=>` return extended-type and place-set inference
(named functions and lambdas, public-only place sets, ephemeral decay, and
flow-sensitive captures; `wnxsxtkm`). Codified the standalone final-state
design-doc authoring standard and Workflow 1 gates (`usyyrtrx`) and ran a
repository-wide cleanup removing inline proposal/PR references (`pytpttry`),
marking `#8336` pending and replacing toolchain-internal terms (`ulozxxku`), and
tightening dense post-Batch-4 prose (`ostnkzwz`). Reviewed PR `#7640`'s major
update (`eade577b`) and aligned the safety design in six single-topic commits:
`Core.DefaultOrUnformed` (`ResultT: Destroy`) and `final match_first`
`Core.AssignWithPrimitive` forwarding (`vlrslvxp`); strict compile-time
rejection and permissive `_maybe unformed_` rules + `README.md` fail-stop
principle (`ytlyuzus`); safe-adapter custom-`Destroy` underlying-place guard
(`xotxmtxy`); flow-sensitive initialization hardening sites using
`reaching_unformed(q)` with zero signature effects (`rumsnztm`); Choices 1A
(tracked-only pre-flow unformed-assignment lookup with associated-`Core.Effect`
motivation), 2A (syntactic type-structure negative `Self` ban), and 3A (dropping
the tautological all-`MaybeUnformed` `UnformedInvalid` check) (`kkkqzoyp`); and
fresh-context consistency, test-case, readability, and roadmap fixes
(`mqyrqoty`). Published the complete self-contained follow-up review for `#7640`
(`eade577b`) to `[internal paste]`.

## Phase 2.16: Design 2c, inline-code rules, `Core` interfaces split, and `#8344` `place` in signatures

**Turns:** `T2.454`–`T2.484`, `T2.488`–`T2.489` (`2026-12-23`–`2026-12-24`) |
**Commits:** `wzkrulxt..nxnzrkqv`

> **T2.463:** Please update the text of the leads issue to use "mutable",
> "always-const", "const-preserving" as the mutability states without
> `` ` ``...`` ` ``. Those states are in the model, only use `` ` ``...`` ` ``
> when specifically talking about text appearing in source code. Please update
> skills to reflect this, and update docs locally.

> **T2.470:** Put that on hold for a moment. In your analysis of `#7640`, was
> there anything about updating files outside of `docs/design/safety/`? I'm
> wondering how we should track such changes. For example, I think we will want
> to update the definitions of a number of standard `Core` interfaces, such as
> for operators, to use associated effects or `Core.ExtReturn`. We may want a
> proposal for making safety updates to standard `Core` interfaces separate from
> the proposal describing standard classes in `library_examples.md`.

> **T2.475:** We are leaning toward design 2. We are describing it as follows:
> implicitly introduced place parameters use a default of mutable, adding `[^A]`
> introduces deduction of "constness" from the caller, consistent with
> `[`...`]` being used for deduction.

> **T2.482:** Decided on 2c.

> **T2.484:** 1. fold fixes back into the previous commits, grouping by topic
> not the order the changes were discovered.

> **T2.488:** Two reasons we might consider using the `place` introducer in
> function signatures:
>
> -   To clarify when a place is being introduced, for example in a higher order
>     function clarifying whether the place parameter is part of a parameter's
>     function type or external and part of the whole signature.
> -   For better recovery from mistakes, `^A` will normally be followed by
>     `ref`, except when the function has an explicit place parameter.

**Summary:** Landed settled Gap `#67`/`#68`/`#78` updates and split `P12` into
`P12a`/`P12b` (`wzkrulxt..xqwlsvmr`), codified the model-state / inline-code
backtick and prose-ellipsis rule across rules and safety docs
(`yvzlltvu..qzrwqpul`), and extracted standard `Core` interfaces into a
dedicated `P21a` proposal tracking non-safety `/docs/design/` updates
(`suyrzlsk..rwqvoquk`). Worked through pointer-parameter mutability with
Chandler and adopted Design 2c (uniform type-expression rules on explicitly
declared `[^A]`, classes, and `impl` headers; omitted-default mirroring on
implicitly introduced `fn` `^A`), resolving Gap `#28` and Blocker 3B(a) and
superseding the draft leads issue (`rtwxnnym..nxnzrkqv`, with adversarial
hardenings for immutable-borrow downgrades, signature-only non-writable
positions, and order-independent `_const-bound_`/`_const-eq_` deduction folded
back by topic). Drafted the `place`-in-signatures extension for leads issue
`#8344` (posted by the human).

## Phase 2.17: PR `#7640` (`8e68d6dc`) sync, `Core.MaybeUnformed` `^Elt`, workflow speedup, and doc reorganization

**Turns:** `T2.483`, `T2.485`–`T2.487`, `T2.490`–`T2.497` (`2026-12-24`) |
**Commits:** `ywsuytko..ztrmtzmu`

> **T2.486:** Things have gotten slow again. Can you reflect on if there is
> anything we can do to address that?

> **T2.493:**
>
> -   1. Decision: Make `Core.CppCompat.Const(T)` non-idempotent (matching
>     `Core.MaybeUnformed(T)`) for now since that is the simpler option, but
>     record the non-deducible type function option as a future option.
> -   2. Split `soundness_gaps.md` by topic with a resolved archive, as long as
>     that would help reduce the context AIs need to consume.
> -   3. Make the move, following all of your recommendations.

**Summary:** Audited PR `#7640`'s non-idempotent `Core.MaybeUnformed(T)` update
(`8e68d6dc`) against `core/prelude/` and `toolchain/check/`, posted a
self-contained cross-agent review to `[internal paste]` (relayed to `#7640`),
and synced local safety docs (`ywsuytko`). Fresh-context auditing caught a
cross-function and checked-generic null-dereference hole on wrapped/nested
`Core.MaybeUnformed(U)`, resolved by adopting Option A (`may_overlap owned ^Elt
of T;` on `Core.MaybeUnformed(T)`, uniform with `Core.Optional` and
`Core.Storage`); a follow-up focused verifier then caught and closed three
Option A bugs (`ref T -> ref Core.MaybeUnformed(T)` `^Elt` mapping narrowing
`AssignUnformedWith`/`AssignToUnformedWith` to
`invalidate(^self.Elt.owned.any)`, `invalidate(^m.Elt)`-driven demotion of
tracked _definitely initialized_ `Core.MaybeUnformed(U)`, and Test 20's
`BadNoInvalidateIniter` witness; `ztrmtzmu`). Reflected on session latency and
codified `./scripts/jj_prek.sh --files`, pre-propagation sketch checks on PR
syncs, and capped follow-up audits (`rzqknols`); fixed `ObserverList` mutability
and a dropped `.mutable` projection (`oultzmqn`); switched
`Core.CppCompat.Const(T)` to non-idempotent with the non-deducible type-function
future option (`wlnrxzxl`); moved `core_interfaces.md` to
[core_interfaces.md](../core_interfaces.md) as a non-landing staging doc with
`Core.DynamicDestroy` moved into [inheritance.md](../../inheritance.md)
(`nyowmlpk`); and split [soundness_gaps.md](../soundness_gaps.md) from 5,728
lines into a 114-line index plus seven topic/archive files under `gaps/`
(`oqyulzxs`). (Follow-up commit `tynnqyun` right after the `ryzyztpy`
checkpoint codified focused verification, session scoping, and lockstep sync in
[README.md](../README.md) and [workflows.md](../workflows.md).)
