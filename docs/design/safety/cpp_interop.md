# Safety: C++ interoperability and permissive mode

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

Carbon defines rules for calling between safe Carbon code and unsafe C++ code as
part of
[C and C++ interoperability](/docs/design/interoperability/README.md), alongside
[permissive mode](README.md#safety-modes) to support incremental migration from
C++. [Erasure](erasure.md) of safety annotations before lowering preserves ABI
compatibility, while default [safety effects](safety_effects.md) and aliasing
heuristics govern how imported C++ declarations interact with Carbon's
compile-time checks.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#5914: Updating Carbon's safety strategy](https://github.com/carbon-language/carbon-lang/pull/5914)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
