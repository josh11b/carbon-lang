# Safety Unit No. 42: place terminology

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Terminology**

Carbon uses "places" and "place sets" (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#terminology-place-set-versus-place-group)).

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
    -   Expressions like `^default` or `^any` are place sets (see
        [safety unit 40](safety_40_catalog.md)).
-   `^` is the _places of_ operator: it takes an expression and gives the place
    that expression references, or the place set of places possibly referenced.
    The allowed expressions after a `^` are expanded to include things like
    `^default` and `^x.any`.

&nbsp;

Note that a place may generally be used wherever a place set is expected. This
gives the place set known to contain the single place.
