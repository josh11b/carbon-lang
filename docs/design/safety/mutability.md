# Safety: Mutability, const, and value acquisition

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

Carbon distinguishes `const` (a capability restricting mutation through a
pointer or reference) from immutability (the guarantee that an object does not
change while borrowed as a value). When a program performs
[value acquisition](/docs/design/values.md#value-acquisition) on an object
without copying, Carbon creates an immutable borrow with copy-depth immutability
and rejects writes through any potentially overlapping place until the borrow
ends (summarized in
[the safety overview](README.md#protecting-immutable-borrows-from-mutation)).

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
