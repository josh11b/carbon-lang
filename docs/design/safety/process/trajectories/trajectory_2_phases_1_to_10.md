# Trajectory 2 (Phases 2.1 to 2.10): Evolving units, living design docs, and process (`2026-12-01` to `2026-12-18`)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Phase 2.1: Syncing proposals, leads issues, and creating `decisions/`](#phase-21-syncing-proposals-leads-issues-and-creating-decisions)
-   [Phase 2.2: Reverse-scanning units and tightening agent rules](#phase-22-reverse-scanning-units-and-tightening-agent-rules)
-   [Phase 2.3: Incorporating open discussions and async Google Doc Q&A](#phase-23-incorporating-open-discussions-and-async-google-doc-qa)
-   [Phase 2.4: Writing the living design docs in four batches](#phase-24-writing-the-living-design-docs-in-four-batches)
-   [Phase 2.5: Deep soundness audits, `test_cases.md`, and acyclicity](#phase-25-deep-soundness-audits-test_casesmd-and-acyclicity)
-   [Phase 2.6: Prototype-compiler feedback, thread outreach, and prior-decisions audit](#phase-26-prototype-compiler-feedback-thread-outreach-and-prior-decisions-audit)
-   [Phase 2.7: Separating agent analysis in `decisions/`](#phase-27-separating-agent-analysis-in-decisions)
-   [Phase 2.8: Establishing `process/`, constitution, and workflows](#phase-28-establishing-process-constitution-and-workflows)
-   [Phase 2.9: Incorporating `danakj` feedback and prototype-compiler r4 updates](#phase-29-incorporating-danakj-feedback-and-prototype-compiler-r4-updates)
-   [Phase 2.10: Designing and adversarially refining the proposal dependency DAG](#phase-210-designing-and-adversarially-refining-the-proposal-dependency-dag)

<!-- tocstop -->

Historical archive of Trajectory 2 Phases 2.1–2.10 split from
[trajectories.md](../trajectories.md).

## Phase 2.1: Syncing proposals, leads issues, and creating `decisions/`

**Turns:** `T2.001`–`T2.028` (`2026-12-01`–`2026-12-02`) | **Commits:**
`rqsowsnw..ytxstsrs`

> **T2.018:** My goal is to produce proposals to land the safety design that we
> developed over the course of the safety units. The proposals will have two
> main components: design docs describing the final design and alternatives
> considered describing the decisions that led to that design. Going forward,
> when updating the safety units to make them match the final design, I want to
> also record the alternatives that we considered, any benefits and downsides we
> saw for each option, and any rationale that factored into our decisions. Where
> should we record those decision information packets so that they are easily
> and accurately found when writing the proposals?

> **T2.021:** For emphasis since it is important: the decisions directory is for
> recording and documenting our decision making process, including only what we
> considered. It does _not_ include _any_ _new_ justifications for those
> decisions. You are _not_ to invent any rationale.

> **T2.024:** As a general policy, if the current jj workspace is completely
> empty (no diffs, no description, no merge of multiple branches), I'd prefer
> you to make proposed changes in that workspace so I can review them using
> `jj diff` instead of asking for confirmation first, as long as those proposed
> changes address a single thing (so I can review a single proposed change at a
> time) and there are not alternatives under consideration that alter what
> changes would be made (though I'm fine including changes if the alternatives
> are just to include a subset of those changes). Please update the skill files
> to reflect this policy.

**Summary:** Resolved `README.md` rebase conflicts after `#8118` landed,
downloaded the NDC TechTown 2026 slides into `presentation/`, updated 44 files
for accepted proposals (including `#7254` "extended type" terminology), created
local snapshots of 8 closed leads issues in `issues/` (later removed in
Phase 2.8), established `docs/design/safety/decisions/` organized by topic with
the strict no-invented-rationale rule, created user rule `jj_review.md`, and
propagated `#8118` across units and `decisions/` while preserving
model-independent context from Models 1–2 (`T2.023`).

## Phase 2.2: Reverse-scanning units and tightening agent rules

**Turns:** `T2.029`–`T2.060` (`2026-12-02`–`2026-12-04`) | **Commits:**
`wvlsuroz..xosnmkzk`

> **T2.029:** Starting from the last safety unit, scan backwards until you find
> a safety unit whose decisions need to be reflected in earlier safety units.
> Implement the changes for one safety unit in the `@` workspace.

> **T2.045:** Minor edit
> `docs/design/safety/units/safety_34_place_set_shortcuts.md:635` should be
> undone. That changes the meaning (incorrectly) and changes that big shouldn't
> be considered minor edits.

> **T2.049:** `/learn` Restrict "minor edits" / "small fixes" to unambiguous
> mechanical fixes (typos, spelling, grammar, punctuation, formatting, lint)
> that cannot alter meaning. Never bundle semantic comment rewrites, code logic
> or signature changes, effect changes, or FIXME removals into minor edits;
> leave them in the main change or list them separately for review.

> **T2.054:** Is there an option where we only leave the chosen option in the
> units and move all the alternatives considered into the decisions directory?
> Perhaps this is something we should do more broadly

**Summary:** Propagated decisions backward from Units 53 and 52 into earlier
units, fixed `prek` issues across 47 files, and refined both `jj_review.md`
(after `"Next step?"` failed to trigger staging in `T2.038`–`T2.041`) and
`personality.md` (by way of `/learn` banning semantic changes in minor edits).
Drafted the `#7063` effect-syntax resolution and ran a sweep moving decided
alternatives out of units into `decisions/` (`xosnmkzk`, 15 files, `-692`
lines).

## Phase 2.3: Incorporating open discussions and async Google Doc Q&A

**Turns:** `T2.061`–`T2.218` (`2026-12-04`–`2026-12-12`) | **Commits:**
`yktkyklz..rnsmnyvl`

> **T2.061:** Next let's incorporate the open discussion. Please look through it
> for: decisions or [consensus] that should be reflected in the units or open
> leads issues (example: which option to select for the generic effect syntax in
> safety unit 53), and alternatives and rationale for decisions already in the
> units. Again, in cases when a decision is made, the goal is to leave only the
> final result in the units, moving the alternatives to the decisions/
> subdirectory.

> **T2.086:** I agree with not supporting unshareable places. I think we are not
> going to prevent unstructured sharing of things shared with structured
> concurrency. In a recent open discussion, we have instead talked about how we
> can recognize the unstructured sharing [by way of] a safety effect even when
> it happens within structured sharing by propagating that safety effect through
> the structured sharing.

> **T2.168:** I think the reasoning is wrong for including the `disjoint` or
> `may_overlap` before `owned`. Both the forward declaration and the definition
> will appear in the class definition, so the compiler can see the information
> from the definition of the owned place set in any uses of the class. The
> reason for the marking is that the definition will involve private
> implementation details and is not part of the class' contract, but the
> existence, type, and [disjoint status] information in the forward declaration
> are part of the class' public API.

> **T2.217:** Please do an analysis of 19-24 and see if you can resolve any
> questions. danakj is the expert on these topics so I will be otherwise leaving
> those items open. Propose an update to this workspace and a query to forward
> to danakj.

**Summary:** Audited two years of Carbon Open Discussion minutes and worked
through 27 decision items and 14 cross-source discrepancies commit by commit:
added `tab=` parameters to Google Doc links so monthly tab additions do not
break anchors (`T2.065`), created Units 54 (Rust interop) and 55 (globals),
kept raw-storage `Core.Buf` while adding `Matrix`/`RingBuffer` examples, removed
`[[...]]` around safety effects (`qtvtspsm`), accepted memory leaks as safe
(`mtqwpxqr`), adopted `^A.B.any.(as C).M` loop fixed points (`kzzzwwtk`),
confirmed instance-associated place-set constants (`wqlwxopy`), filled out
`safety_36` inheritance (`ouxkrqms`), backfilled all 10 `decisions/` topic files
(`qmxpwtmz`), and collaborated asynchronously with `danakj` through
Gemini-attributed comments and suggested edits on Units 43 and 52. A second
`/learn` pass (`T2.125`) added a pre-reply check to `jj_review.md`.

## Phase 2.4: Writing the living design docs in four batches

**Turns:** `T2.219`–`T2.243` (`2026-12-12`–`2026-12-13`) | **Commits:**
`otpzltsx..tvwvywxm`

> **T2.220:** I would like to do two steps before working on the proposals.
> First is to decide on the topics and titles for the design docs describing the
> design. Second is to create the content for each doc in the
> `docs/design/safety` directory (minus some things that will be added with the
> proposals like the alternatives considered). Once we have that, we will
> consider how to land that design through a collection of proposals.

> **T2.223:** 1. Standalone: Do not link to units, decisions, google docs. 2.
> match other design documents 3. create placeholder stubs 4. It is particularly
> important to match the style, wording, voice, and conciseness of other design
> docs in `docs/design/`. Make sure to read them as a first step. You can use
> the wording and text from the original Google docs in order to align voice. We
> use a "bottom-line up first" (BLUF) approach with a high-level
> summary/introduction followed by a more detailed explanation, and then any
> supplementary points. Individual detail sections can include open questions,
> but future work (if any) is normally saved for a section near the end,
> followed by alternatives considered (which will just be a TODO) and references
> (which should only include accepted proposals, and will otherwise be filled in
> later when we create proposals). Do a comprehensive, adversarial multi-model
> (Pro Next + Fable 5.2 Max) review swarm -- focus especially hard on style,
> wording, voice, and matching the expectations of Carbon design docs. Re-read
> `writing-clearly-and-concisely` before every writing task, including chat
> posts (Strunk's rules: active voice, positive form, concrete language, omit
> needless words). Source: [internal writing-clearly-and-concisely skill]

> **T2.228:** For batch 2, apply the same process as batch 1 with adversarial
> review and a strong emphasis on matching the style wording, voice, and
> conciseness. Incorporate lessons learned in the first batch. However, I think
> it make sense to use a slightly different structure for this batch of
> documents. Start each document with an introduction that identifies and
> briefly describes the elements used to implement that safety category. Next
> walk through an example or sequence of [minimal] examples that demonstrate the
> basic & common cases to show how those elements appear and work together to
> achieve the desired safety property. Then follow with the detailed explanation
> of those elements, and the rest as before. Do you think that will work well?

> **T2.239:** Let's accept the duplication of having those examples in both
> places. The example doc should have complete versions, whereas other docs
> should elide everything except what is relevant to the point being made.
> Proceed to batch 3, incorporating all lessons learned from the previous
> batches.

> **T2.240:** I will need to deal with those soundness gaps, keep them on the to
> do list. For now, record them in detail in a new file in
> `docs/design/safety/`.

**Summary:** Reorganized the 39 safety units into standalone living design docs
across four batches, each reviewed by paired multi-model adversarial swarms and
followed by a lessons-learned check:

-   **Batch 1 (`otpzltsx..zrqwxqpw`):** 11 mechanism docs, then split
    [erasure.md](../../erasure.md) and [type_erasure.md](../../type_erasure.md)
    and added rationale (`kursoqrk`).
-   **Batch 2 (`ontslkkt..mytkswol`):** 4 safety-category docs using
    `Overview -> Walkthrough -> Detailed rules`; adversarial review uncovered
    three `Core.Rc`/`Core.Arc` use-after-free bugs, driving the adoption of
    `invalidate(^Q.any)` and untyped `^A.erased_external` (`trlzoulv`).
-   **Batch 3 (`kwlzorrk`, `qlkwpqoy`):** [cpp_interop.md](../../cpp_interop.md)
    and [rust_interop.md](../../rust_interop.md); seeded `soundness_gaps.md`
    with the first 13 design-level soundness gaps.
-   **Batch 4 (`tvwvywxm`):** Created
    [library_examples.md](../../library_examples.md) with complete
    standard-library declarations and tightened elided snippets in Batch 1–3
    docs.

## Phase 2.5: Deep soundness audits, `test_cases.md`, and acyclicity

**Turns:** `T2.244`–`T2.263` (`2026-12-13`) | **Commits:** `mysqvxwm..oumukztu`

> **T2.249:** Previously we made a change to increase the scope of an
> invalidation to include _`.any` to address a soundness bug. Could you find
> that (I'm pretty sure it was recorded in `decisions/`) and write the example
> that demonstrates that problem plus an explanation to a new document
> `docs/design/safety/test_cases.md`. I want that file to collect representative
> test cases motivating design changes and soundness fixes.

> **T2.260:** For #2, one option that we should consider is allowing types to
> opt into being noleak. This would restrict where they could be used to cases
> where we can guarantee they won't be leaked. I suspect we will need this to
> support linear types, which are useful for compiler-enforcement of program
> invariants. Can you look for prominent references to Rust's efforts to
> evaluate this approach to include as background?

> **T2.261:** For #3, my thoughts are that we should say: for multi-level
> pointers, only the outermost pointer can omit its place set to use a
> compiler-provided flow-sensitive place set instead. For pointers using a
> flow-sensitive place set that have their address taken, this means fixing the
> flow-sensitive place set for as long as the pointer holding the address is
> live.

**Summary:** Ran cross-document consistency and deep conflict sweeps
(`mysqvxwm`, `wrxplwvs`, `kqqlwzrn`), growing `soundness_gaps.md` to 67 entries
with solution-readiness ratings. Created [test_cases.md](../../test_cases.md)
starting from `invalidate(^Q.any)` and salvaged uncovered examples from
`units/`. Unified acyclicity across forward-declared, flow-sensitive,
`move`/`mix`, and unowned `abstract` paths (`uumvwzrx`, `msqqruln`), and
recorded `noleak` and outermost flow-sensitive pointer options (`uxnoklnt`,
`oumukztu`).

## Phase 2.6: Prototype-compiler feedback, thread outreach, and prior-decisions audit

**Turns:** `T2.264`–`T2.289` (`2026-12-14`–`2026-12-15`) | **Commits:**
`zkqzpzyz..xvzkvwnv`

> **T2.264:** Please read through and analyze [internal prototype-feedback doc].
> Stage changes to address issues in the appendix in `@`.

> **T2.272:** Option B, with an open question about possibly using a different
> keyword than `any` to avoid collisions or go with option C. Carbon has so far
> chosen to avoid treating some terms as keywords only in some contexts;
> inconsistent treatment of a word leads to surprises and complexity.

> **T2.274:** I'm a bit uncomfortable with the design referencing specific
> implementation details of the toolchain, like "canonical constant IDs". This
> design description should support alternative toolchain implementations and
> developers of source code written in Carbon shouldn't need to understand the
> implementation strategy to understand the language rules. Can you find another
> way to express these rules?

> **T2.285:** I don't want to look at this now. Abandon this change. I'd like to
> go through the contradictions and inconsistencies in the docs, not other
> soundness questions.

**Summary:** Processed prototype-compiler feedback item by item, verifying
against `toolchain/lex/` and `toolchain/parse/`: restricted `^` grammar and
`^p->q` (`puutlsoz`), global projection keywords (`vlmwskls`), language-level
type equality (`xkozwswn`), and restricting `^A.mutable` to effects
(`zvlloykw`). Paused to collect unasked threading and data-race questions as
suggested edits on Unit 56 and eight other Google Docs (then pruned
non-data-race comments in `T2.281`–`T2.283`). Refocused on direct
contradictions, fixing symmetric `^any`/bare `^` overlap (`yvkuzlwn`) and five
already-decided doc-drift items (`xvzkvwnv`).

## Phase 2.7: Separating agent analysis in `decisions/`

**Turns:** `T2.290`–`T2.292` (`2026-12-15`) | **Commits:** `wsyutlyq..opuvkrpm`

> **T2.291:** Let's update the `decisions/README.md` to include separate
> sections for considerations brought up by agent analysis, so that we can
> record that perspective while still being able to produce the rationale that
> humans considered.

**Summary:** Audited design changes since `mtqwpxqr` against `decisions/`,
backfilled missing human decisions (`wsyutlyq`), expanded
[decisions/README.md](../../decisions/README.md) with `### Agent analysis` and
`open (agent analysis)` promotion rules (`tkmrvooq`), and added 27
`### Agent analysis` sections across eight decision files while separating
previously blended agent considerations from human rationale (`opuvkrpm`).

## Phase 2.8: Establishing `process/`, constitution, and workflows

**Turns:** `T2.293`–`T2.304` (`2026-12-16`) | **Commits:** `szkqzlls`

> **T2.293:** Putting aside the current in-flight tasks at the moment, I'd like
> to discuss my goals and the process to achieve them. There are two goals: a
> good (sound, expressive, ergonomic, and so on) memory safety design that
> matches our vision (mostly articulated in the safety units), and a collection
> of proposals to land that design in Carbon. ... Questions: is this approach
> good? how could this approach be improved, particularly so that agents can
> understand the context enough to make progress in the correct direction and be
> able to adversarially check that they are going in the right direction? Once
> those questions are answered, I would like to record whatever context would
> help agents succeed at the individual steps achieving high quality toward my
> goals as independently as possible as documents in the `safety/` directory or
> a subdirectory.

> **T2.298:** Is rule 9 in the constitution about acyclicity necessary for
> soundness or are there other attractive options consistent with Carbon's
> vision?

> **T2.300:** I think we do need to be able to express and enforce the safety
> contract of reentrant mutexes in safe code. I believe the human-authored
> decisions were to say that would not be done with effects (and the greater
> expressivity and code flexibility that provides), but the constitution is
> saying something stronger about not being in the type system at all

> **T2.301:** For Workflow 4 in `process/workflows.md`, leave creation of
> proposal PRs and running the `new_proposal.py` script to me. For these
> proposals in particular, whose purpose is specifically adding to the design,
> I'm hoping the "proposal" and "details" will be kept short, using `#8118` as
> an approximate upper bound.

**Summary:** Created `docs/design/safety/process/` ([README.md](../README.md),
[vision_and_invariants.md](../vision_and_invariants.md),
[workflows.md](../workflows.md)), moved
[soundness_gaps.md](../soundness_gaps.md) into `process/`, kept
[test_cases.md](../../test_cases.md) at the safety root for a final proposal,
froze [units/](../../units/index.md), deleted the unused 8-file `issues/`
directory, and added a branch-only pointer in [AGENTS.md](/AGENTS.md). A
fresh-context adversarial review caught 15 defects before commit, followed by
human refinements demoting acyclicity from the permanent invariants, clarifying
that locking reentrant mutexes does not use safety effects at all, and keeping
`new_proposal.py` human-run with short `## Proposal`/`## Details` sections.

## Phase 2.9: Incorporating `danakj` feedback and prototype-compiler r4 updates

**Turns:** `T2.305`–`T2.307` (`2026-12-16` to `2026-12-17`) | **Commits:**
`klprvqlo..uvrksplo`

> **T2.307:** Can we commit the outstanding pending to `jj` changes? I don't
> want to make any decisions right now, since I'd prefer to move on to working
> on the DAG of proposals.

**Summary:** Digested `danakj`'s Google Doc responses on Units 44 and 56
alongside prototype-compiler r4 feedback; landed uncontested `place-expr`
grammar, qualifier, and type-equality fixes (`klprvqlo`), updated
[soundness_gaps.md](../soundness_gaps.md) and Case 10 in
[test_cases.md](../../test_cases.md) while replying to `danakj` (`pzzsnrwy`),
and recorded the remaining r4 compiler-spec gaps and open-question notes
(`uvrksplo`) before starting proposal DAG design.

## Phase 2.10: Designing and adversarially refining the proposal dependency DAG

**Turns:** `T2.308`–`T2.321` (`2026-12-17`) | **Commits:** `xouzwnrt..qouoyqvn`

> **T2.309:** Reflect on how that went. Are the proposals coherent? Is the size
> range too restrictive? I'm concerned that the titles have a lot of phrases. Is
> there anything we should be thinking about how to make this go better?

> **T2.317:** How is the coherence now? Should we be even more flexible about
> the proposal sizes? Do an adversarial review, since I'd like this partitioning
> to be as good as we can make it, since that will help later steps a lot.

> **T2.318:** Beyond telling me what the options are, it would be helpful to
> understand why I would choose one over the other.

> **T2.319:** Part of the intent of `#8118` was to provide the introduction and
> context for later proposals, so go with 1A. I think smaller, focused,
> incremental proposals are good so 2A and 3A. For 4a and 4b let's go with
> whatever is simplest for now, which I think is to fix the clear problems but
> go with generally fewer proposals, and explicitly mark that we need to
> re-evaluate before starting on layers 3 and 4. At that point we will have a
> clearer picture of the best way to split things up. 4c: Test cases can be a
> plain PR.

**Summary:** Built [proposal_roadmap.md](../proposal_roadmap.md) with 100%
coverage of all 22 landing-target docs (377 headings), 117 real `decisions/`
packets (plus 7 stubs and 28 `### Agent analysis` provenance flags), and 77
active soundness gaps across three major iterations, each audited by
fresh-context adversarial reviewers and programmatic parity checks. Progressed
from an initial 28-node slice to a 21-node pass (tiering the 43 retroactive-risk
gaps by execution gate, adding a phased execution sequence, and promoting
misnested `###` headings in
[decisions/initialization.md](../../decisions/initialization.md) in `xouzwnrt`),
then to the locked-in 22-proposal DAG (`P0`–`P21`) plus plain non-proposal PR (`TC`
for [test_cases.md](../../test_cases.md)) in `qouoyqvn`: switching
[README.md](../README.md) and [workflows.md](../workflows.md) to decision-count
primary sizing (1–5 substantive new decisions, no 250-line floor), dissolving
the premature `P1` meta-doc bundle so `#8118` serves as the intro, re-cutting
Layer 1 cleanly (`P1`–`P6`), moving forward-declared (`P8`) and infinite regular
(`P9`) place sets after ownership (`P7`) to take Gap `#53` off the Layer 2
critical path, and marking Layers 3–4 coarse for re-evaluation before drafting.
