# Safety: Temporal safety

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

[Temporal safety](terminology.md#temporal-safety) prevents use-after-free bugs
at compile time (summarized in
[the safety overview](README.md#temporal-safety)). Carbon combines
[places and place sets](places.md), [alias tracking](alias_tracking.md),
[ownership](ownership.md), [safety effects](safety_effects.md), and
[flow sensitivity](flow_sensitivity.md) to track which pointers may refer to an
allocation, invalidate those pointers on deallocation, reallocation, or
relocation of an enclosing object, and diagnose any later use of an invalidated
pointer.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
