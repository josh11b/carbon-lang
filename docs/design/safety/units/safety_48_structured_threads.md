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

&nbsp;
