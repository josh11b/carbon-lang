# Safety Unit No. 47: separate compilation

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal**

> [!NOTE]
> [Proposal #8118](../README.md#compile-time-enforcement) establishes that
> compile-time safety information is **erased before lowering** to preserve
> separate compilation, ABI compatibility, and C++ interop, and code generation
> does not assume non-local aliasing or exclusivity invariants
> ([p008118](/proposals/p008118-memory-safety-intro.md)). The superseded
> `checked-generic` exploration (contextual defaults for explicit `[]` and type
> place-set parameters, `disjoint` versus `may_overlap` specialization, and
> `forall` introduction in `impl`s) was moved to
> [decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).
> Whether to allow specializing a function on whether a place set is `const`
> remains an **open question** (below).

In order to support separate compilation, ABI compatibility, and interop with
unsafe code including C++, place set (`^A`) parameters are erased before
lowering (`runtime`). As a result, the values of those parameters are treated as
unknown at lowering time.

&nbsp;

The value of a runtime place set parameter is erased, so only its static type
information would be used in `impl` selection. Per the
[2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u),
Carbon will **initially not allow overloading on place-set properties** (such as
`shared`), because that information may be unavailable due to flow sensitivity
or when called from C++. _(The superseded discussion of non-erased `disjoint`
specialization, coherence, lints, and `forall`-in-`impl` defaults was moved to
[decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).)_

&nbsp;

This approach has some additional benefits:

-   It supports the reverse interop case, where C++ has no place set argument to
    supply, an issue raised in
    [safety unit 44: calling C++](https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0#heading=h.lczzvgaxqsn8).
-   It reduces proliferation of specifics, reducing overhead when compiling.
-   It matches the model of Rust which always erases its lifetime parameters.

&nbsp;

Because external place-set parameters remain part of a class's static type (for
example, `class D(^A of C)` holding `private var t: ^A C*;`), invalidation
checking still works under separate compilation without seeing private fields or
`.impl` bodies: invalidating `^c.Elt` invalidates existing objects of type
`D(^c.Elt)` at that moment in time without persisting or poisoning the type
([2026-04-21 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.vaovg883ycdl);
see
[decisions/safety_effects.md](../decisions/safety_effects.md#assignment-overwrite-contracts-and-operations-on-invalidated-pointers)).

&nbsp;

**Open question**: do we want to support a way to say a function is only
specialized on whether a particular place set is `const`? _(Left open after
[proposal #8118](../README.md#compile-time-enforcement); see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).)_

&nbsp;

This was
[discussed on 2026-04-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.xibahqq1ut3).
