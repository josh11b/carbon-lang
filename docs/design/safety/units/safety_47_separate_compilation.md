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
> ([p008118](/proposals/p008118-memory-safety-intro.md)). The earlier option
> below of defaulting explicit `[]` and type place-set parameters to
> `checked-generic` (enabling `disjoint` versus `may_overlap` specialization)
> was not chosen (recorded in
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).
> Whether to allow specializing a function on whether a place set is `const`
> remains an **open question** (below).

In order to support separate compilation, ABI compatibility, and interop with
unsafe code including C++, place set (`^A`) parameters are erased before
lowering (`runtime`). As a result, the values of those parameters are treated as
unknown at lowering time.

&nbsp;

_(Superseded `checked-generic` exploration retained for context:)_ The details
of how this is specified follow the syntax for specifying whether
something is generic, which was raised in
[leads issue \#6932](https://github.com/carbon-language/carbon-lang/issues/6932)
and resolved by proposal #7254 using contextual defaults: parameters default to
checked-generic for compile-time entities (such as parameterized types) and
deduced `[]` function parameters, and to `runtime` for explicit `()` function
parameters, with redundant keywords disallowed. Thus explicit `[]` deduced
place-set parameters default to checked-generic rather than `runtime` (requiring
an explicit `runtime` modifier if erased), whereas in
[discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.xibahqq1ut3),
we liked the idea that
[implicitly introduced place sets](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.u2oc7yjsqyij)
in a function signature would default to `runtime`.

&nbsp;

\[UPDATE: 2026-04-02\] Under proposal #7254, parameters to types default to
checked-generic, and so would be included in the specific and their argument
value would be an input into specialization. We are comfortable with place
parameters to types defaulting to being generic instead of erased/runtime for a
couple of reasons:

-   Reduced separate compilation concerns, since type definitions are typically
    in the same file as their declarations (though Carbon permits forward
    declarations in `.api` files with definitions in `.impl` files).
-   We expect harder transition from runtime \-\> generic, than generic \-\>
    runtime; so seems sensible to try this approach out first and change if it
    is found not to have value and/or introduces too much overhead

FIXME: Concern with this approach described in
[\#safety on 2026-04-03](https://discord.com/channels/655572317891461132/708431848715452476/1489655171066888284).

&nbsp;

The value of a runtime place set parameter is erased, so only its static type
information would be used in `impl` selection. This is not fully coherent; there
will be cases where a `may_overlap` impl will be used instead of a `disjoint`
specialization, even though the arguments are in fact disjoint and so another
call will use the specialization. \[UPDATE: 2026-04-02\] This will be a
potential loss of an optimization, but the `may_overlap` path should at least be
valid, even when there is an alternative, since `may_overlap` means "maybe
overlapping, maybe not" and is used in cases which dynamically do not overlap,
but the type system did not prove.

&nbsp;

\[UPDATE: 2026-04-02\] We could potentially identify cases where a disjoint or
`const` specialization is available but not being used because the place
parameter values were erased due to being runtime, and offer a lint suggestion
to make the place parameter generic in that case.

&nbsp;

This approach has some additional benefits:

-   It supports the reverse interop case, where C++ has no place set argument to
    supply, an issue raised in
    [safety unit 44: calling C++](https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0#heading=h.lczzvgaxqsn8).
-   It reduces proliferation of specifics, reducing overhead when compiling.
-   It matches the model of Rust which always erases its lifetime parameters.

&nbsp;

\[UPDATE: 2026-04-02\] Note: This resolves a question about whether place
parameters (like `^A`) are introduced with `forall` in an `impl` from
[safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0):
being included in the `forall` would be for the generic case, but we encourage
developers to use an implicit introduction of place parameters that makes them
runtime.

&nbsp;

**Open question**: do we want to support a way to say a function is only
specialized on whether a particular place set is `const`? _(Left open after
[proposal #8118](../README.md#compile-time-enforcement); see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).)_

&nbsp;

This was
[discussed on 2026-04-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.xibahqq1ut3).
