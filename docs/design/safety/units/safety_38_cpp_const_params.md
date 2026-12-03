# Safety Unit No. 38: C++ const& params

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

Carbon has both values and `const` references that represent data that shouldn't
be changed. C++ has `const&` parameters that can bind to temporaries. Should a
`const&` parameter be exposed as a value parameter or `const ref` to Carbon
code?

&nbsp;

C++ has an extension that allows marking parameters as `[[lifetimebound]]`,
which is supported by Clang and we intend to support in C++ code compiled with
the Carbon toolchain.

## **Proposal**

This was discussed in
[\#safety in Discord](https://discord.com/channels/655572317891461132/708431848715452476/1478484198686724116),
with
[this conclusion](https://discord.com/channels/655572317891461132/708431848715452476/1478863530294775898):

&nbsp;

-   As the type of a function parameter, a C++ const reference maps to a Carbon
    value parameter if not declared `[[lifetimebound]]` and maps to a Carbon
    const reference (with a place set that overlaps that of the return value) if
    declared `[[lifetimebound]]`.
-   A Carbon function argument that is a value expression is mapped to a C++
    rvalue expression when performing overload resolution to select the callee.

&nbsp;

My expectation is that C++ functions returning `const&` will be translated into
functions returning a `const ref`.

&nbsp;

\[UPDATE: 2026-04-27\]

**QUESTION:** Perhaps all functions returning `const&` should treat `const&`
parameters as `const ref`? _(See also
[safety unit 44](safety_44_calling_cpp.md#returns), which raises the same open
question for `const&` and `const*` returns, and
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters).)_
