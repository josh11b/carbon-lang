# Safety: Data-race safety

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

[Data-race safety](terminology.md#data-race-safety) builds on
[Clang's thread-safety annotations](https://clang.llvm.org/docs/ThreadSafetyAnalysis.html)
(`-Wthread-safety`) to enforce data-race freedom at compile time without trying
to prevent deadlocks (summarized in
[the safety overview](README.md#data-race-safety)). Carbon tracks `shared`
places across threads, pairs each mutex with a place set of `guarded` variables,
requires holding the guarding lock before accessing guarded data, and uses
[safety effects](safety_effects.md) to record sharing and lock-state changes
across calls.

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
