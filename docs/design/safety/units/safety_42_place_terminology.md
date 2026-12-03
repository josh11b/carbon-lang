# Safety Unit No. 42: place terminology

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

The alias set terminology was a placeholder name used in the original proposed
safety model from the July 2025 summit, see
[the "AliasSet" section](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0#heading=h.fx2xh7rltgx9).
We have held off picking a final name until we settled their semantics. We are
now at that point.

&nbsp;

[Safety Unit No. 33: alias set parameter declarations](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0)
distinguishes alias set names from bindings and introduced the "object alias
set" terminology to describe them, as opposed to "abstract alias sets."

&nbsp;

We have also previously noted that the term "alias set" can be confusing with
the `alias` declaration that is sometimes used to define them.

## **Proposal**

We replace "alias sets" with "places" and "place sets," where a "place" refers
specifically to an object alias set.

&nbsp;

For example, in this variable declaration:

```carbon
var p: ^A i32*;
```

-   `^p` is a _place_: it represents a single address with a type and some other
    state like whether it is initialized, writable, and so on.
    -   Generally speaking, a binding will have a place, and the field of a
        place is a place.
    -   Places can overlap other places if they overlap in memory. For
        example, objects overlap their subobjects.
-   `^A` is a _place set_: it represents the set of possible places `p` is
    allowed to point to.
    -   `^A` has a type if all the places in the set have the same type, is
        writable if all of its places are known to be writable, and so on for
        other properties.
    -   Types are parameterized by place sets, specifically _place set
        parameters_. **QUESTION**: perhaps we should shorten that to "place
        parameters" or "places parameters"?
    -   Owning types have owning place sets.
    -   Appending things like `.fields` or `.any` to a place or place set will
        result in a place set.
    -   Expressions like `^default` or `^any` are place sets _(originally
        `^var`, removed 2026-03-26; see
        [safety unit 40](safety_40_catalog.md))_.
-   `^` is the _places of_ operator: it takes an expression and gives the place
    that expression references, or the place set of places possibly referenced.
    The allowed expressions after a `^` are expanded to include things like
    `^default` and `^x.any`.

&nbsp;

Note that a place may generally be used wherever a place set is expected. This
gives the place set known to contain the single place.

## **Alternative**

[\#naming on Discord](https://discord.com/channels/655572317891461132/963846118964350976/1484974247917916350)
suggested "place group" instead of "place set" in order to avoid the repeated
"s" sound. This avoids the problem of "place set" sounding like "play set".
_(Not adopted:
[proposal #8118](../README.md#compile-time-enforcement) uses "place set";
recorded in
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#terminology-place-set-versus-place-group).)_

&nbsp;
