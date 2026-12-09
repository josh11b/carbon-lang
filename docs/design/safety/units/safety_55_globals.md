# Safety Unit No. 55: globals

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

_Draft Model 3 unit collecting memory- and thread-safety design decisions and
open questions for global variables._

## Dynamic initialization before threads start

Per the
[2026-09-01 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges),
dynamic initialization of Carbon globals **must happen before the first thread
is spawned** and cannot be deferred to the beginning of `Run()` (because C++
global initializers can already start threads, such as a thread library's
watchdog thread).

-   **Open direction:** Support some dynamic initialization (since globals are
    rarely fully constant — for example, computing the address difference
    between two globals, and ideally allocating memory) by restricting the
    effects permitted in Carbon global initializers so they cannot start threads
    or call arbitrary C++ code, while allowing `constexpr` functions and using
    effects to distinguish memory allocation from thread creation.

_(For rejected options and rationale, see
[decisions/threads.md](../decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts);
see also
[Safety Unit No. 43: unstructured threads pt 2](safety_43_unstructured_threads_pt_2.md)
and
[Safety Unit No. 26: initialized and unformed state](safety_26_initialized_and_unformed_state.md).)_

## Forward-declared place sets and destruction order

Per the
[2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
forward-declared place sets (from
[Safety Unit No. 46](safety_46_place_set_members_of_types.md)) are sound with
globals under reverse-order destruction: if a global pointer references a
forward-declared place defined later, destroying the later global invalidates
its place set, making any subsequent use of the pointer (in a destructor or
otherwise) a compile-time error:

```carbon
var a: C;
// Placeholder forward declaration from 2026-05-26 notes.
forward-declare ^b: C;

var p: ^(a, b) C* = &a;

// When `b` is destroyed, `^b` is invalidated; any later use of `p` is an error.
var b: C;
```

**Open question (`2026-05-26`):** Whether globals are destroyed at all (which
affects global pointers and their invalidation). See
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets).
