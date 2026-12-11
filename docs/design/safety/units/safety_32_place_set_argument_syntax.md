# Safety Unit No. 32: place set argument syntax

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

[Safety unit \#31](https://docs.google.com/document/u/0/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit)
proposed a semantic model for mutability, but only a placeholder syntax.

&nbsp;

[Safety Unit \#24](https://docs.google.com/document/d/1sAMSF7rC9XqX2HtoieswvVygjcyzTcVmc4Bsg4XUtuU/edit?tab=t.0)
proposed a `|`...`|` syntax for specifying place sets. This syntax visually
separates the place set arguments and parameters in a way that has been good for
exposition, and allows them to be optional. However, this approach has so far
not gained favor from leads.

&nbsp;

Place set and modifier (such as `const`) syntax has been discussed in open
discussion recently, including considering a number of alternatives:

-   [2026-01-07](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.7q4mbviescdu)
-   [2026-01-08](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.xq8k1d4m1jyk)
-   [2026-01-12](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.vk6mryk88drq)
-   [2026-01-20](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z)
-   [2026-01-29](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1)

## **Grammar syntax**

-   "`keyword`" or symbol ("`*`") in a code font means that lexical token
-   "\[foo\]" means "foo" is optional
-   "\<description\>" (like "\<expression\>") means a token or sequence of
    tokens that together match the description.

## **Proposal**

### **`const` West**

We propose adopting these rules:

-   Pointer types, `ref`, and `val` are all preceded by an optional place set
    -   A pointer is written: \[`const`\] \[`^`\<expression\>\]
        \[\<pointed-to type expression\>\] `*`
    -   A `ref` extended type is written:
        \[`const`\] \[`^`\<expression\>\] `ref` \<id\>`:` \<type expression\>
        (or `->` \[`const`\] \[`^`\<expression\>\] `ref` \<type expression\> in
        returns)
    -   See restrictions in the
        ["place set expression" section](#place-set-expression).
-   The place set for a `val` return is implicitly `const`, and should not have
    an explicit `const` modifier, so it is written: `->` \[`^`\<expression\>\]
    `val` \<type expression\>

&nbsp;

Examples:

```carbon
x: const ^A i32*
x: ^B (const ^A i32*)*
x: const ^A*
const ^A ref x: i32
ref x: const ^A i32*
^B ref x: const ^A i32*
-> const ^B ref const ^A i32*
-> ^B val C
```

&nbsp;

Advantages:

-   It separates the safety annotations from other aspects of the type.
-   Concise: Uses minimal additional punctuation to identify the safety
    annotation.
-   "`const ref`" matches how people verbally say "const reference."
-   The type part largely looks like a C++ type.
-   If the place set parameters are left off, it looks like C++ code in the
    "`const` West" style.

&nbsp;

```carbon
x: const i32*
x: (const i32*)*
const ref x: i32
ref x: const i32*
-> const ref const i32*
```

&nbsp;

Observation (from
[2026-01-20 discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.t0arjrn0n81z)):
Since we are writing the place set safety annotation adjacent to a type
expression, the tokens in the safety annotation need to be lexically
distinguished.

&nbsp;

**QUESTION:** Possibly we won't require a space before the `^`?

&nbsp;

```carbon
x: const^A i32*
x: ^B (const^A i32*)*
const^A ref x: i32
ref x: const^A i32*
^B ref x: const^A i32*
-> const^B ref const^A i32*
```

&nbsp;

**QUESTION:** Do we allow a place set to be written on a value binding? For now,
I'm assuming not.

&nbsp;

### **Place set expression**

The expression to the left of a `*` in a pointer type is a _place set
expression_. It is made up of three optional components. In order, these
components are:

-   `const` modifier
-   An expression starting with a `^`
-   A type expression

&nbsp;

The rules for which components may or must be specified depend on context. Most
commonly, at least one component must be present, and must follow these rules:

-   If not in a context with a default place set, the second component (starting
    with a `^`) is required.
    -   The default place set when declaring locals within a function body is
        the "determined by flow sensitive analysis" value from
        [safety unit 30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0).
    -   The default place set in a function signature is `^default` for
        parameters and `^default.any` for returns _(superseding an earlier
        separate `^const_default` for `const`; see
        [safety unit 33](safety_33_place_set_parameter_declarations.md),
        [safety unit 33b](safety_33b_place_sets_in_returns.md), and
        [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#single-default-eliminating-mutable_default))_.
    -   Otherwise, such as declaring the types of fields in a class, there is
        no default.
-   If the place set expression is expected to have a type, and the second
    component is omitted, then the last component (type expression) is required.
    If the second component is an untyped place set (such as `^A`), per
    [safety unit 33](safety_33_place_set_parameter_declarations.md#introduced-place-set-parameters)
    it behaves like a typed place set of type `Core.CppCompat.VoidBase` (except
    that `VoidBase` cannot be used to deduce a type parameter), so `^A*` and
    `const ^A*` are valid pointers to `Core.CppCompat.VoidBase` (see
    [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#untyped-place-sets-as-voidbase-in-pointer-types)).

&nbsp;

So:

-   `i32` and `const i32` are valid typed place set expressions in a context
    with a default place set;
-   `^A` and `const ^A` are valid typed place set expressions (using `^A`'s
    associated type, or `Core.CppCompat.VoidBase` if `^A` is untyped, though
    `VoidBase` cannot deduce a type parameter);
-   `^A i32` and `const ^A i32` are valid typed place set expressions even if
    `^A` is untyped or there is no default place set in the current context;
-   `const` by itself is a valid untyped place set expression in a context where
    there is a default place set.

&nbsp;

In the specific case of before a category keyword in an extended type, such as
before `ref` in an extended parameter or return type, only the first two
components are allowed (no type expression), and no components are required. For
`val` returns, `const` is omitted per the rule above (see open question in
[safety unit 33b](safety_33b_place_sets_in_returns.md#value-returns)).

&nbsp;

Note: this concept came from
[discussion on 2026-01-29](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1).

### **Type compatibility**

When a place set with a type is used together with a type expression, the result
is a place set whose associated type is the value of the type expression, if
valid. It is valid if they are the same type, or there is a sequence of
conversions between the two types, one of:

-   adapter conversions,
-   derived-to-base and adapter conversions, or
-   base-to-derived and adapter conversions.

&nbsp;

Otherwise it is an error if the types are unrelated or are two different derived
types of a common base.

&nbsp;

This applies both when using a type expression after a `^` expression, as in
`^A i32`, and when an extended type, such as a `ref` extended type, has a `^`
expression, as in `^A ref x: i32`.

### **One namespace**

-   The names used in place set expressions are in the same namespace as other
    names in the current scope.
-   Introducing a new place set `^A` also introduces a notional `A` that
    represents a reference to a prototypical object in `^A`.
-   The `^` symbol is a prefix operator with an ordinary expression argument.
    -   In such an argument, some special member names are allowed, like
        `.any`. We accomplish this by allowing `.any` for all name paths
        during parsing, and rejecting those outside of a `^` expression in the
        check step.

### **Union**

`^(A, B)` is the union of `^A` and `^B`.

-   The `(A, B)` is an ordinary tuple expression, whose members are the notional
    `A` and `B` that correspond to places in `^A` and `^B`.
-   If `^A` and `^B` have the same type, then so does their union.
-   If either is `const`, then so is their union (`mutable` union `maybe_const`
    is `maybe_const`).
-   Per [safety unit 52](safety_52_rc_ref-counted_ownership.md), `^unsafe`
    cannot be unioned with any place set except `^unsafe` (see
    [decisions/ownership.md](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets)).

## **Future work**

### **Replace bit flip operator**

If `^` is being used for place set expressions, it can't also be used for binary
negation. We likely will want to use some other symbol for that and bit xor.
_(Pending
[proposal #8133: Tripled bitwise operators](https://github.com/carbon-language/carbon-lang/pull/8133);
see
[2026-11-12](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.8iwpeulxc8hd)
and
[2026-12-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.t2n1oeayebcy)
open discussions.)_

### **Implicit and explicit place set declarations**

We have been using `^A: maybe_const`, `^B: mutable T`, `may_overlap(^C, ^D)`
as an explicit binding syntax for introducing new place sets, but

-   We likely want something shorter, for example `^A` instead of
    `^A: maybe_const`.
-   We are considering allowing place sets to be used without first introducing
    them with a declaration.
-   We need a way to declare relationships between place sets with names
    introduced explicitly and those created automatically with the names of
    parameters.

&nbsp;

Note: Addressed in
[Safety Unit No. 33: place set parameter declarations](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0)
and [safety unit 34](safety_34_place_set_shortcuts.md).

&nbsp;

&nbsp;
