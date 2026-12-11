# Safety Unit No. 47: separate compilation

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal**

Per [proposal #8118](../README.md#compile-time-enforcement), compile-time safety
information — including place-set (`^A`) parameters — is **erased before
lowering** to preserve separate compilation, ABI compatibility, and interop with
unsafe code including C++, and code generation does not assume non-local
aliasing or exclusivity invariants (see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).
As a result, the values of place-set parameters are treated as unknown at
lowering time.

&nbsp;

Only static type information is used in `impl` selection. Per the
[2026-09-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.r29egi92kq6u),
Carbon will **initially not allow overloading on place-set properties** (such as
`shared`), because that information may be unavailable due to flow sensitivity
or when called from C++ (see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).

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
specialized on whether a particular place set is `const`? _(See
[proposal #8118](../README.md#compile-time-enforcement) and
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).)_
