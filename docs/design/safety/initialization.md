# Safety: Initialization safety

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [TODO](#todo)
-   [Overview](#overview)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## TODO

This is a skeletal design, added to support [the safety overview](README.md) and
the other safety design documents that link here. It should not be treated as
accepted by the core team; rather, it is a placeholder until we expand this
topic in detail.

## Overview

[Initialization safety](terminology.md#initialization-safety) prevents programs
from reading uninitialized or moved-from memory using a hybrid of compile-time
and run-time enforcement (summarized in
[the safety overview](README.md#initialization-safety)). At compile time, Carbon
tracks local initialization state flow-sensitively and marks initialization
changes with [safety effects](safety_effects.md) on function signatures. At run
time, Carbon supports automatic initialization and an opt-in
[unformed state](/docs/design/README.md#unformed-state) for types that permit
uninitialized or moved-from objects.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#257: Initialization of memory and variables](https://github.com/carbon-language/carbon-lang/pull/257)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
