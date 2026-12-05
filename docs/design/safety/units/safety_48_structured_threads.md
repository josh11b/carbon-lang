# Safety Unit No. 48: structured threads

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and goals**

There are at least 3 interesting multi-thread models to consider:

-   Unstructured: Creating a thread that runs independently until termination.
    Core primitive of thread construction. This is discussed by
    [Safety unit 43](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?pli=1).
-   Structured: Creating a thread that runs within a fixed lexical scope from
    the origin thread. Enables
    [fork-join](https://en.wikipedia.org/wiki/Fork%E2%80%93join_model)
    parallelism, structured concurrency (like
    [Cilk](https://www.opencilk.org/doc/tutorials/introduction-to-cilk-programming/)).
-   Channels: A thread exists a priori, and channels are used to communicate
    with the thread to control work and hear about state changes. Enables task
    queues, thread pools, message passing.

&nbsp;

This document discusses structured threads, or structured concurrency. We
discuss “pointers” throughout, but everything we say about them also applies to
refs.

### **Reading material**

-   Cilk programming language
    [https\://www\.opencilk.org/doc/tutorials/introduction-to-cilk-programming/](https://www.opencilk.org/doc/tutorials/introduction-to-cilk-programming/)
-   Vorpus blog
    [https\://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/](https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/)
-   Rust challenges
    [https\://without.boats/blog/changing-the-rules-of-rust/\#leak](https://without.boats/blog/changing-the-rules-of-rust/#leak)
-   Discord discussion `thread` and `pool` blocks, propagation of `shared`
    effects:
    [https\://discord.com/channels/655572317891461132/708431848715452476/1501620770156052682](https://discord.com/channels/655572317891461132/708431848715452476/1501620770156052682)

&nbsp;

Adjacent stuff: structured concurrency for coroutines

-   [https\://tmandry.gitlab.io/blog/posts/2023-03-01-scoped-tasks/](https://tmandry.gitlab.io/blog/posts/2023-03-01-scoped-tasks/)
-   [https\://without.boats/blog/the-scoped-task-trilemma/](https://without.boats/blog/the-scoped-task-trilemma/)

## **Scoped sharing and unstructured sharing effects**

Per the
[2026-12-04 Ending safety effects discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
structured concurrency does **not** introduce unshareable places and does
**not** prevent unstructured sharing of places shared within structured
concurrency:

-   **Lifetime-scoped sharing in the type system:** Scoped thread objects track
    conservatively which threads may hold shared references (rather than using a
    reference count), so joining one thread ends sharing only for places not
    still shared to another surviving thread, and repeated or destructor joins
    remain idempotent.
-   **Unstructured sharing propagated as a safety effect:** Unstructured sharing
    (such as leaking a thread, where sharing becomes permanent and no longer
    tied to a live scoped thread object) is recognized by way of a safety effect
    (see
    [safety unit 43](safety_43_unstructured_threads_pt_2.md#propagating-sharing-effects-and-threadlocal)).
    Even when unstructured sharing happens within structured sharing, that
    safety effect **propagates out through the structured sharing** so the
    enclosing scope knows the place remains permanently `shared`.

_(For rejected alternatives — including unshareable place types, forbidding
sharing effects inside structured blocks, and reference-counted sharing — see
[decisions/threads.md](../decisions/threads.md#scoped-sharing-and-unstructured-sharing-effects).
Exact type-system design for scoped threads remains open.)_

&nbsp;
