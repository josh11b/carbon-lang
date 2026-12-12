# Safety: Rust interoperability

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

Carbon relies on interoperability with Rust to reuse Rust's safe cross-platform
library ecosystem without duplicating it, as set out in
[Safe library ecosystem](README.md#safe-library-ecosystem). Carbon maps Rust's
exclusive mutable references, shared references, ownership transfer, and
thread-safety traits onto Carbon's [compile-time mechanisms](mechanisms.md).

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#5914: Updating Carbon's safety strategy](https://github.com/carbon-language/carbon-lang/pull/5914)
-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
