# Safety Unit No. 33: place set parameter declarations

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

[Safety unit \#32](https://docs.google.com/document/u/0/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit)
proposed a syntax for specifying place set arguments. We would like to resolve
questions about how place set parameters are written. _(Return rules were split
into [safety unit 33b](safety_33b_place_sets_in_returns.md); shortcuts such as
implicit introduction, bare `^ `, and `^any` in parameters are added in
[safety unit 34](safety_34_place_set_shortcuts.md).)_

&nbsp;

Place set declaration syntax was discussed in open discussion on
[2026-01-29](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.6jfwdp24l4a1),
[2026-02-02](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.wpmfcwjutvne),
[2026-02-03](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.adg134w8kduj),
and
[2026-02-04](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.gly3hpj8zb4o).

## **Problem and goals**

Migration and interop use cases both motivate defaults that maximize allowed
aliasing:

-   For migration from unsafe (Carbon or C++) code to safe code, you will get
    diagnostics from the function's definition specifying what aliasing is not
    safely permitted. By adding just those constraints we end up with the widest
    contract that the definition can accept. We don't want to have an
    artificially narrow contract due to defaults.
-   For interoperating with C++, we want to allow any call from Carbon to C++
    code that C++ callers would allow.

&nbsp;

```c
// C++
void F(int*, int*);
F(p, p); ✅
```

&nbsp;

```carbon
// Carbon
fn F(_: i32*, _: i32*);
F(p, p); ✅
```

&nbsp;

This opens the door to a Carbon syntax that gives a similar interpretation to
function signatures as C++. This gives the easiest path for migrating from C++,
and gives consistent rules for interpreting Carbon and C++ declarations.
_(Note: for calling C++ in strict mode,
[safety unit 44](safety_44_calling_cpp.md#parameter-aliasing) later adopted a
"shared XOR mutable" heuristic for reference parameters — ignored in permissive
mode — and unannotated C++ `int*` translates to `Core.Optional(i32*)` per
proposal #6357; see
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c).)_

&nbsp;

The one difference from C++ is that we want to support
[const-preserving](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.doe0n8af8b2z)
functions. Since we expect to
[use `const` in the return to mean "always const,"](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.h5xw2nozmns5)
this means the rules for functions returning non-const references are going to
diverge between Carbon and C++.

&nbsp;

The other issue we'd like to address is that the suggestions up to this point
have complicated defaults, involving `^default` containing `^mutable_default`,
see
[safety unit 31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?pli=1&tab=t.0#heading=h.58bzdmcfh493).
This allows us to have the expected behavior when mixing `const` and mutable
parameters. For example, we want to accept this code:

```carbon
fn DefaultsWithMixedConst(const ref x: i32, ref y: i32);

fn Caller1(^B const, ^C mutable,
           const ^B ref z: i32, ^C ref w: i32) {
  DefaultsWithMixedConst(ref z, ref w);
}
```

And we can accomplish that by having `const ref x` use `^default` which is
deduced to be `^B` ∪ `^C` \== `^(B, C)`, but `ref y` use `^mutable_default` that
is deduced to be `^C`.

&nbsp;

This is the same behavior we want when using explicit place set annotations, as
in:

```carbon
fn ExplicitDeduced[^A](const ^A ref x: i32, ^A ref y: i32);

fn Caller2(^B const, ^C mutable,
           const ^B ref z: i32, ^C ref w: i32) {
  ExplicitDeduced(ref z, ref w);
}
```

We want the same behavior of accepting this call since this call should still be
safe and sound given the restrictions we are imposing on `ExplicitDeduced` to
only allow mutation through `y` and not `x`. However, solutions that make `const
^A` be a superset of `^A` (like `^default` is a superset of `^mutable_default`)
seem too surprising and complicated.

## **Grammar syntax**

-   "`keyword`" or symbol ("`*`") in a code font means that lexical token
-   "\[foo\]" means "foo" is optional
-   "foo \| bar" means either "foo" or "bar" but not both
-   "\<description\>" (like "\<expression\>") means a token or sequence of
    tokens that together match the description.
-   "..." means unspecified tokens that are being ignored for the current
    purpose

## **Definitions**

\[ADDED 2026-02-26\]

For clarity, I'm going to use these definitions from
[Carbon Language \- Memory safety effects](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#heading=h.xo8uxl1bpxd6)
going forward:

-   an _external_ place set is a parameter to its type
    -   A place set parameter allows the object to reference objects at places
        contained by the argument, but otherwise the objects are independent.
-   a _field_ place set is the place of the subobject storing a field of a type
    -   Fields have shared fate with their containing object, and so are
        invalidated at the same time
-   an _owned_ place set is a place that can be invalidated by a mutation to the
    object (see safety units
    [9](https://docs.google.com/document/d/1ECKK-IGeyTQReEHXQSC-lrO1mTp700vzG-y8KXP_6sw/edit?tab=t.0)
    and
    [17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0),
    and future work in
    [39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0))
    -   Generally speaking mutations to objects won't invalidate the fields of
        that object, but could invalidate allocated memory that this object is
        responsible for deallocating (or reallocating). A sum type owns its
        alternatives, since a `T*` pointing to the contents of an
        `Optional(T)` is invalidated by setting the optional to `None`.

We use `^x.fields` to mean the place set of all fields of `x`, and `^x.owned` to
mean all the place sets owned by `x` _(refined in
[safety unit 39](safety_39_ownership.md) to include places owned by `^x.fields`
and allow overlap with `^x` and `^x.fields`; see
[decisions/ownership.md](../decisions/ownership.md#including-private-owned-place-sets-in-aowned))_.
(We might eventually define `^x.external` to be the union of all external place
sets, but this document doesn't use that, since they generally have their own
names, though see `erased_external` in
[place sets in returns](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.4s2zugz1e33l).)

```carbon
// ^A is external
class Ptr(^A of T: type) {
  var p: ^A T*;
}

class IntPair {
  // `a` and `b` are fields of `IntPair`
  var a: i32;
  var b: i32;
}
var pair: IntPair = {.a = 1, .b = 2};
// ^pair.a and ^pair.b are field place sets
// ^pair.fields = ^pair.(a, b)

var o: Optional(i32) = 3;
var p: ^o.owned i32* = o.GetPtr();
```

&nbsp;

## **Proposal**

### **Introduced place set parameters**

Place set parameters are either "explicit" when declared in parens `(`...`)` or
"deduced" when declared in square brackets `[`...`]` like other compile-time
parameters to types. These parameters are declared using one of the following
forms:

-   `^`\<id\> \[`const` \| `mutable`\]
    -   This declares `^`\<id\> to be an untyped place set parameter
    -   An untyped place set parameter is similar to a typed place set
        parameter with type `Core.CppCompat.VoidBase`, the base class of all
        object types, except that type can't be used to deduce a type
        parameter (see
        [decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#untyped-place-sets-as-voidbase-in-pointer-types)).
-   `^`\<id\> \[`const` \| `mutable`\] `of` \<type expression\>
    -   This declares `^`\<id\> to have the specified type.
-   `^`\<id1\> \[`const` \| `mutable`\] `of` \<id2\>`:`
    \<type constraint expression\>
    -   This declares `^`\<id1\> to have the symbolic type \<id2\>, which must
        satisfy the specified type constraint.
    -   **QUESTION:** We might forbid this last form and instead write it
        using the second form and a deduced type parameter, as in:
        &nbsp;`[`\<id2\>`:` \<type constraint expression\>`]` ... \[`const`
        \| `mutable`\] `^`\<id1\> `of` \<id2\>
        -   This is a more general form, allowing `^`\<id1\> to have a type
            that is described by a more complicated type expression than
            "\<id2\>", such as "`buf(`\<id2\>`)`".

&nbsp;

_(Superseded by [safety unit 47](safety_47_separate_compilation.md) and
[proposal #8118](../README.md#compile-time-enforcement): place-set parameters
are erased before lowering rather than checked-generic compile-time parameters,
so explicit function place-set parameters no longer take the `generic` keyword;
see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization).
The obsolete `generic` keywords have been removed from the examples below.)_
Introduced place set parameters default to being "maybe\_const" unless marked
`const` or `mutable`.

&nbsp;

In summary:

| Declaration | Mutability of `^A` | Mutation allowed in function body |
| :---- | :---- | :---- |
| `^A const` | const | No |
| `^A` | maybe\_const | No |
| `^A mutable` | mutable | Yes |

&nbsp;

The result of this introduction is `^A` is an _abstract_ place set. The idea is
that it introduces an abstract `A` that references a notional arbitrary element
of `^A`. This is a placeholder name, since we likely want something that doesn't
cause confusion with abstract classes. This naming was
[discussed on 2026-02-18](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.ve4fx5rzox4a).

&nbsp;

**QUESTION:** Perhaps we should put these in a different order? I originally had
\[`const` \| `mutable`\] before `^`\<id\>, but changed it to distinguish it from
casting to const using "`const ^`\<id\>". We could also use "`^`\<id\> \[`of`
\<type expression\>\] \[`const` \| `mutable`\]" order.

#### **Terminology questions**

**QUESTIONS:** There are a lot of things we are going to need names for:

-   an untyped place set
-   a typed place set
    -   a place set with a specified type
    -   a place set with a type deduced from the argument
-   the place part of the place set described by a `^` expression
-   the mutability aspect of a place set

### **Explicit place set parameters**

Here are some examples of using
[the "introduced place set parameters" syntax of the previous section](#introduced-place-set-parameters)
in the explicit parameter list:

```carbon
// "maybe_const" parameter with deduced type:
// Alternative:
//   class Slice[T: type](^Elt of T) {
class Slice(^Elt of T: type) {
  // `^Elt` has associated type `T`, so this could also
  // be written: var ptr: ^Elt*;
  var ptr: ^Elt T*;
  var size: i32;
}

// "mutable" parameter with deduced type:
class RingQueue(mutable ^Elt of T: type) {
  var storage: Slice(^Elt);
  var start: i32;
  var end: i32;

  // Writes to `self.storage`. Allowed since `^Elt` is mutable.
  fn Enqueue(ref self, x: T) -> bool;
}

// "const" parameter with a specified type:
// This is the "string view type" that backs the `str` keyword.
class Str(const ^Elt of char) {
  // `^Elt` has associated type `char`, so this could also be
  // written: var ptr: ^Elt*;
  var ptr: ^Elt char*;
  var size: i64;
}

// "const" parameter with deduced type:
class View(const ^Elt of T: type);
```

&nbsp;

Packaging the type together with the places that a pointer can point to has a
number of advantages:

-   It is common to want to specify all of those aspects, for example to
    describe a pointer.
-   It makes it more convenient to omit aspects of the argument without the
    ambiguity created by omitting an argument entirely.
-   This packaging reduces confusion when there are multiple independent aspects
    a type should be parameterized by. So if there are two types to specify, and
    each has a corresponding place, it is clearer if the type is specified
    together with the corresponding place rather than various ways of
    interleaving them (particularly if the places are optional and therefore
    would most naturally appear at the end). This is similar to how a C++
    `std::span` packages together a pointer and a size to make it clear that the
    size corresponds to a particular pointer.

### **Arguments to explicit place set parameters**

Arguments to these parameters are optional in calling contexts where there is a
default place set unless the argument needs to supply a type or the parameter is
followed by required parameters.

-   `^`\<id\> \[`const` \| `mutable`\]
    -   Explicit parameters of this form are optional in calling contexts
        where there is a default place set, if followed only by optional
        parameters.
-   `^`\<id\> \[`const` \| `mutable`\] `of` \<type expression\>
    -   This parameter is optional in calling contexts where there is a
        default place set if that type is concrete, or if the value of all
        symbolic components of that type expression can be deduced from
        earlier arguments. In this case, the argument can be an untyped `^A`.
        Otherwise the argument is required and must include a typed `^A`
        and/or an explicit type expression like `i32`.
-   `^`\<id1\> \[`const` \| `mutable`\] `of` \<id2\>`:`
    \<type constraint expression\>
    -   Arguments to this form of parameter declaration are not optional, due
        to the need to deduce the type \<id2\>, and must include a typed `^A`
        and/or an explicit type expression like `i32`.

&nbsp;

The `^` expression is optional in the argument
[place set expression](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.f0q58hd8yg8m)
if the argument is in a context with defaults even if the argument is required
to specify a type. In the context of a function signature, the defaults are
described in the
"[place set in the types of parameters](#place-set-in-the-types-of-parameters)"
section. In the context of a local in the body of a function definition, the
default will be a flow-sensitive place set (see
[safety unit 29](https://docs.google.com/document/u/0/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit)).

&nbsp;

If the argument is omitted or consists only of a type, the argument defaults to
being mutable unless the parameter is marked `const`. In function pointer
parameters (`p: [const] [^A] T*`), mutability mirrors `ref` parameters by way of
`^*p <= ^A` (so `p: ^A T*` makes `^*p` mutable and `p: const ^A T*` makes `^*p`
`maybe_const`, preserving the caller's mutability when returned as `-> ^A T*`;
see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#packaging-type-with-place-set-parameters-and-pointer-parameter-mutability)).
For other explicit type arguments (such as inside `class Slice(^A of T)`), an
argument including `const` is always const, and otherwise the mutability of the
argument matches the named place set expression.

&nbsp;

| Declaration | Mutability of default argument |
| :---- | :---- |
| `^A const` | const |
| `^A` | mutable |
| `^A mutable` | mutable |

&nbsp;

Example:

```carbon
// Explicit ^ expression, so not dependent on a default being
// defined in this context. `T` is deduced to be `i32`, and
// `^Elt` is deduced to be `const ^A.(as i32)`.
Slice(const ^A i32)

// Equivalent to `Slice(<default> i32)` and so requires a default
// to be defined. `T` is deduced to be `i32`. `^Elt` is mutable
// for the caller.
Slice(i32)

// Equivalent to `Slice(const <default> i32)` and so requires
// a default to be defined. `T` is deduced to be `i32`. `^Elt`
// is const.
Slice(const i32)

// ❌ Invalid since there is no way to deduce `T`:
// ❌ Slice()

// Equivalent to `Str(<default>)` and so requires a default
// to be defined. From the definition of the `^Elt` parameter of
// `Str`, this becomes `const <default>.(as char)`.
Str()
```

&nbsp;

**QUESTION:** Do we have a story for omitting the parens for `str` when using a
default argument? Otherwise, it would be written `str()` to get the default, and
`str(^A)` otherwise.

&nbsp;

Observation: `str` is a keyword, so it can have special syntax that makes the
parens optional. For example, `str` could map to `Core.Str()`. Or `str` attaches
place sets in a different way, such as we do with pointers, so `^A str` maps to
`Core.Str(^A)` (or something, since this doesn't seem so nice).

&nbsp;

**QUESTION:** Do we have some way to say "use the default flow-sensitive value"
for a place set argument when there is no other information to specify and there
is a later argument that will be written explicitly? Perhaps `^default`?
Expectation is this is not going to be a common concern requiring a lot of
additional machinery. However, for class types with many place set parameters
where the class is specifying the type not the caller, we may want to support a
struct pattern parameter syntax that would allow choosing which to specify
explicitly using names. We would need a syntax that supports only specifying a
subset of them, similar to keyword parameters. See
[\#syntax on 2026-01-26](https://discord.com/channels/655572317891461132/709488742942900284/1465520173707690188)
and
[the struct patterns design](https://docs.carbon-lang.dev/docs/design/pattern_matching.html#struct-patterns).

```carbon
// Convenience syntax for a struct of place sets?
// Or: class ManyPointers(^{A const of char, B mutable of f32, C of i32})?
class ManyPointers({^A const of char, ^B mutable of f32, ^C of i32}) {
  var s: str(^A);
  var p1: ^B f32*;
  var p2: ^C i32*;
}

// Omitted place sets get flow-sensitive default.
// Alternatives: could write this `{^.B = ^x}` or `^{.B = x}`?
var p: ManyPointers({.^B = ^x}) = ...;
```

### **Place set parameters to extended parameter types**

#### **`ref` parameters**

\[Update 2026-02-18\]&nbsp;

Given a name introduced using a `ref` binding such as `ref x: C`, the expression
`^x` refers to the place set backing the expression `x`. This place set will
always contain at most one object, and have the same type `C` as the expression
`x`.

&nbsp;

```carbon
fn F(ref x: C);

var p: ^A C* = ...;
// ^x ⊆ ^A with |^x| == 1 even if |^A| > 1.
F(ref *p);
```

&nbsp;

The `ref` can be preceded by `const`, an `^` expression, or both, with the
following meaning:

-   `const` before `ref` makes `^x` maybe\_const. The `const` remains as a
    modifier on `^x`.
-   `^A` before `ref` makes `^x` ⊆ `^A`. Otherwise `^x` ⊆ `^default`.
    -   If `^A` is before `ref` and `^A` is const, then `^x` is const. This
        takes priority over `^x` being maybe\_const from the previous rule.
-   If `^x` was not made const or maybe\_const by the above rules, then `^x` is
    mutable.

&nbsp;

Examples:

```carbon
fn F1(ref x: C);
// ^x ⊆ ^default, ^x mutable
// fn F1[^x mutable](^x ref x: C) [[^x <= ^default]];

fn F2(const ref x: C);
// ^x ⊆ ^default, ^x maybe_const
// fn F2[^x](const ^x ref x: C) [[^x <= ^default]];

fn F3(^A, ^A ref x: C);
// ^x ⊆ ^A, ^x mutable
// fn F3[^x mutable](^A, ^x ref x: C) [[^x <= ^A]];

fn F4(^A, const ^A ref x: C);
// ^x ⊆ ^A, ^x maybe_const
// fn F4[^x](^A, const ^x ref x: C) [[^x <= ^A]];

fn F5(^A const, ^A ref x: C);
// ^x ⊆ ^A, ^x const
// fn F5[^x const](^A const, ^x ref x: C) [[^x <= ^A]];

fn F6(^A const, const ^A ref x: C);
// ^x ⊆ ^A, ^x const
// fn F6[^x const](^A const, const ^x ref x: C) [[^x <= ^A]];
// F5 and F6 are equivalent, the const on `^A ref` is redundant.

fn F7(^A mutable, ^A ref x: C);
// ^x ⊆ ^A, ^x mutable
// fn F7[^x mutable](^A mutable, ^x ref x: C) [[^x <= ^A]];

fn F8(^A mutable, const ^A ref x: C);
// ^x ⊆ ^A, ^x maybe_const
// fn F8[^x](^A mutable, const ^x ref x: C) [[^x <= ^A]];
// ^A pointers are mutable, but mutation through `x` is not.
// ❌ let p: ^A* = &x;
```

&nbsp;

The `^x` for a name `x` may not be used in a deducible position in the
parameters, to enforce the simpler model that `^x` only ever refers to the
argument matched by the `x` parameter.

#### **`val` parameters**

Assuming we go with the
[decision from safety unit 32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#bookmark=id.f5rr8suf2wrc)
not to support an explicit place set syntax on value parameters, then we have
the following logic:

-   Every value parameter with a type not known to use a copying representation
    has a place set named after the parameter. So `x` in `fn F(x: C,` ...`)` has
    place set `^x`.
-   That place set has to be const for the duration of the function `F`, since
    `x` is an immutable borrow of `^x`.
-   The caller must therefore ensure that `F` can't mutate `^x`, which it does
    by rejecting any call with any overlapping mutable `^y` in an argument to
    `F`.
-   Since strict Carbon does not (generally in strict Carbon code) allow
    capturing an address pointing into `^x` from `x`, only value returns will be
    able to reference `^x`.
-   A const place set may overlap with a value's place set.

&nbsp;

From this we derive this policy: \[Updated 03-24-2026\]

-   The place sets of value parameters (such as `^x`) are included in
    `^default`. Those members are marked as being associated with values and so
    are excluded from reference returns and other return place sets that require
    addresses.
-   This supports the principle of assuming maximum aliasing by default. By
    default, values `may_overlap` other non-mutable place set parameters in
    `^default`.
-   The place sets of value parameters are disjoint from mutable place set
    parameters, though external (including erased external) place sets of the
    value parameters need not be. Bare `^` may be written on a `val` parameter
    (for example, `^ f: FT`) to require deep non-overlap (`^f.any`, including
    `^f.erased_external`); see
    [Disjoint or may overlap](#disjoint-or-may-overlap) and
    [decisions/alias_tracking.md](../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations).

&nbsp;

Applying this to an example:

```carbon
fn F(x: C, ref y: C, const ref z: C);
```

-   `^x` could overlap `^z` and `^y` could overlap `^z`, but `^x` is disjoint
    from `^y`.
-   `^x` is added to `^default`.

#### **`var` parameters**

\[Added 2026-02-20\]

The storage for a `var` parameter is a fresh allocation and so won't overlap
other parameters. That allocation will be released by the callee and so will be
invalidated before the caller receives the returns. As a result, the returns
will not reference that allocation. What can be returned are references to
external place sets, and owned objects whose ownership is transferred out of the
`var` inside the function body or by the return (see ownership transfer in
[safety unit 39](safety_39_ownership.md) and
[decisions/safety_effects.md](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move)).
So we apply the following policy for a `var x: C` declaration:

-   No explicit place set syntax on `var` parameters, same as value parameters.
-   The storage associated with a `var` parameter matches the name of the
    parameter, so `^x` for `var x:`....

\[Updated 03-25-2026\]

-   `^x` will be included in `^default`.
-   The specific place `^x` won't exist for the return, but `^x.erased_external`
    will.
-   Ownership may be transferred from `^x.owned` to the return or another
    parameter as part of the safety effects on the function, see
    [safety unit 39](https://docs.google.com/document/u/0/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit).
-   `^x` is disjoint from all other place sets associated with parameters.

&nbsp;

&nbsp;

This was
[discussed on 2026-02-19](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0).

#### **Terminology**

\[Added 2026-02-20\]

For all three categories of binding `ref x: C`, `x: C`, or `var x: C`, there is
a corresponding place set `^x`. This place set contains the single referenced
object at the time of the call:

-   For `ref x: C`, this is the object that `x` is a reference to.
-   For `x: C`, this is the object borrowed by the value acquisition, if any.
-   For `var x: C`, this is the object created to store `x`.

In all of these cases, and the similar cases of locals declared using `let` or
`var`, `^x` is an "object place set." An object place set is `^`\<expression\>
where that expression conceptually evaluates to a single runtime object (or a
value that borrows from a single runtime object). \[Update 2026-03-10:\] Because
it refers to a single object, it is possible to use it as the argument to an
`[[init(^x)]]` effect.

&nbsp;

This is in contrast to an "abstract place set" which involves names that were
introduced to act as abstract representatives of place sets, and can't be
evaluated directly.

&nbsp;

This naming was
[discussed on 2026-02-18](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.ve4fx5rzox4a).

&nbsp;

### **Place set in the types of parameters**

A place set argument to a type used in a parameter is either variant or
invariant, see
[safety unit 30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0#heading=h.s6vh9uu7fgj)
which explains why a place set may be invariant. For now, I propose saying only
pointer types have variant place set parameters, and only when it would be legal
to perform an implicit cast on their type.

&nbsp;

Examples:

```carbon
// ^A in a variant position
fn F(..., p: ^A i32*, ...);

// ^A in an invariant position
fn F(..., ref p: ^A i32*, ...);

// ^A in an invariant position
fn F(..., p: (^A i32*)*, ...);

// ^A in a variant position
fn F(..., const ref p: ^A i32*, ...);

// ^A in a variant position
fn F(..., p: const (^A i32*)*, ...);

// ^A in an invariant position
fn F(..., x: C(^A), ...);
```

&nbsp;

**Future work:** Support variance in place set type parameters other than
pointer types, including the opposite variance.

&nbsp;

A `const` place set parameter can't be passed as an argument to a type parameter
with a `mutable` constraint:

```carbon
// ✅ maybe_const -> const
fn G1(^A, x: View(^A u8));
// ✅ maybe_const -> maybe_const
fn G2(^A, x: Slice(^A u8));
// ✅ maybe_const -> mutable
// In this case, the actual argument type of `x` in the caller
// must have a mutable place set argument.
fn G3(^A, x: RingQueue(^A u8));

// ✅ const -> const
fn G4(^A const, x: View(^A u8));
// ✅ const -> maybe_const
fn G5(^A const, x: Slice(^A u8));
// ❌ const -> mutable
// ❌ fn G6(^A const, x: RingQueue(^A u8));

// ✅ mutable -> const
fn G7(^A mutable, x: View(^A u8));
// ✅ mutable -> maybe_const
fn G8(^A mutable, x: Slice(^A u8));
// ✅ mutable -> mutable
fn G9(^A mutable, x: RingQueue(^A u8));
```

&nbsp;

For a place set parameter in a variant position of a type parameter, the
parameter can be broader than the argument. There are two cases: an explicit `^`
expression (as in `^A` in the previous examples) or using the default, which
will be `^default`. In both cases, the parameter is required to contain the
place set from the argument's type.

&nbsp;

Examples:

```carbon
var q: ^B i32*;

fn VariantExplicit(..., p: ^A i32*, ...);
// ^B ⊆ ^A
VariantExplicit(..., q, ...);

fn VariantDefault(..., p: i32*, ...);
// ^B ⊆ ^default
VariantDefault(..., q, ...);
```

&nbsp;

For a place set parameter in an invariant position, again we have the explicit
and default cases. With an explicit `^` expression, the parameter will equal the
argument. When the `^` expression is omitted, it is as if a new place set
parameter that is contained within `^default` is declared. That new place set
parameter is set equal to the argument.

&nbsp;

Examples:

```carbon
var q: ^B i32*;

fn InvariantExplicit(..., ref p: ^A i32*, ...);
// ^B == ^A
InvariantExplicit(..., ref q, ...);

// Equivalent to:
//   fn InvariantDefault[^*p](..., ref p: ^*p i32*, ...) [[^*p <= ^default]];
// For pointers we give the new place set parameter a name like `^*p`.
fn InvariantDefault(..., ref p: i32*, ...);
// ^B == ^*p ⊆ ^default
InvariantDefault(..., ref q, ...);

// Equivalent to:
//   fn InvariantTypeParameter[^_1](..., ref s: Slice(^_1 i32), ...)
//       [[^_1 <= ^default]];
fn InvariantTypeParameter(..., ref s: Slice(i32), ...);
var r: Slice(^B i32) = .Make(q);
// ^B == ^_1 ⊆ ^default
InvariantTypeParameter(..., ref r, ...);
```

&nbsp;

**Note:** it would be reasonable to unify the two cases by introducing a place
set `^_1` / `^*p` that is a subset of `^default` whenever the `^` expression
part is omitted, not just in the invariant case. I don't think this changes the
semantics. And in general, we will want to be able to use `^*p` in place set
expressions when there is a pointer parameter named `p`. For example, we might
use it as the argument to an `[[init(^*p)]]` effect.

### **Deduced place set parameters**

A deduced place set parameter (as in `fn F[^A,` ...`](`...`)`) is determined
from the equality and subset constraints from the previous sections.

&nbsp;

If there are any equality constraints, then that determines the argument value
of the deduced place set parameter directly. Then the remaining constraints are
checked against it, producing an error diagnostic if those constraints are not
satisfied.

```carbon
var x: i32 = 0;
var y: i32 = 1;
var p: ^x i32* = &x;

fn F1[^A](ref invariant: ^A i32*, variant: ^A i32*);
// ❌ F1(ref p, &y);
// Conflicting constraints:
//   invariant => ^x == ^A
//   variant => ^y ⊆ ^A
// ❌ ^y ⊈ ^x

F1(ref p, &x);
// ✅ Satisfies constraints
//   invariant => ^x == ^A
//   variant => ^x ⊆ ^A
// Consistent!

fn F2[^A](ref invariant1: ^A i32*, ref invariant2: ^A i32*);
var q: ^y i32* = &y;
// ❌ F2(ref p, ref q);
// Conflicting constraints:
//   invariant1 => ^x == ^A
//   invariant2 => ^y == ^A
// ❌ ^x != ^y

F2(ref p, ref p);
// ✅ Satisfies constraints
//   invariant1 => ^x == ^A
//   invariant2 => ^x == ^A
// Consistent!

```

&nbsp;

If there are no equality constraints, then we want the deduced parameter to be
the minimum place set that satisfies the containment constraints. It is
therefore determined to be the union of all the place sets it is required to
contain.

```carbon
var x: i32 = 0;
var y: i32 = 1;

fn F3[^A](p: ^A i32*, q: ^A i32*);
// ^x ⊆ ^A and ^y ⊆ ^A => ^A = ^x ∪ ^y = ^(x, y)
F3(&x, &y);
```

&nbsp;

If any `^` expression is omitted in the parameter list, then that implies a
constraint on the `^default` place set, which is deduced as if it was declared
maybe\_const, as in `[^default]` (but `default` is a reserved keyword and only
the compiler can declare `^default`).

```carbon
var x: i32 = 0;
var y: i32 = 1;

fn F4(p: i32*, q: i32*);
// ^x ⊆ ^default and ^y ⊆ ^default => ^default = ^x ∪ ^y = ^(x, y)
F4(&x, &y);
```

&nbsp;

We must forbid using the union of more than one deduced place set in a parameter
(though it is okay in a return). Otherwise we create an ambiguity in deduction:

```carbon
var x: i32 = 0;
fn F5[^A, ^B](p: ^(A, B) i32*) -> (^A i32*, ^B i32*);
// Is ^x in ^A or ^B? Both?
F5(&x);
```

We can create a variety of situations where there are multiple ways to deduce.
Some of those deductions might be considered more minimal than others, but we
would rather forbid this situation entirely than have the compiler solve a hard
problem to resolve the ambiguity.

&nbsp;

**Question:** Do we want to allow unions with deduced place sets at all in
parameters? We could allow the union of one deduced place set with an
[explicit place set parameter](#explicit-place-set-parameters).

```carbon
fn F6[^A](^B, p: ^(A, B) i32*);

var x: i32 = 0;
var y: i32 = 1;
let p: ^(x, y) i32* = &x;
F6(^x, p);
// ^B = ^x, so the minimal ^A is ^y
```

The policy of deducing the minimal set for place set parameters would determine
the behavior to be the set difference of the places in the argument minus those
places in the explicit parameters. We likely want to forbid this as unnecessary
complexity until we have a use case.

### **Disjoint or may overlap**

By default, `^A` and `^B` will be assumed to overlap if one is contained within
the other, or both are contained in a place set `^C` (including `^default`). The
main exception is that values are disjoint from mutable place sets but overlap
all the non-mutable places in `^default`, as noted in
[value parameters](#val-parameters). Distinct place-set parameters and bare
`^` require **deep** non-overlap (`^A.any` disjoint from `^B.any`, covering
fields, `owned`, and `erased_external` place sets while excluding separately
named external place sets; see
[2025-11-24](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.ebos4sja4bqe)
and
[decisions/alias_tracking.md](../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations)).

We allow annotations to override these defaults:

-   `[[may_overlap(^A, ^B)]]` means `^A` and `^B` may overlap
-   `[[disjoint(^A, ^B)]]` means `^A` and `^B` are disjoint **exactly
    (shallowly)**; write `[[disjoint(^A.any, ^B.any)]]` for deep non-overlap
    (see
    [decisions/alias_tracking.md](../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations))
-   `[[^A <= ^B]]` means `^A` is contained within `^B` (`^A` ⊆ `^B`). This means
    `^A` may overlap `^B` (if non-empty) and any `^C` disjoint from `^B` is
    also disjoint from `^A`. Note that this constraint affects deduction when
    `^B` is a [deduced parameter](#deduced-place-set-parameters).

This is outside of what was described as the role for the safety annotations in
`[[`...`]]` by
[safety unit 25](https://docs.google.com/document/u/0/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit),
since these are facts about or constraints on the inputs to the function, and
not a result of the function or an additional constraint on the function's
behavior (as we want for
[assignment](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0#heading=h.yfvjx5fqy440)).
However, the syntax we've chosen introduces some place sets without declarations
to which we can attach these constraints. This makes putting these annotations
anywhere but after the parameters difficult, and we generally want these safety
annotations at the end to reduce distraction from the main content of the
signature.

&nbsp;

**Question/Future work**: Do we also want to support `[[^A == ^B]]`? Allowing a
constraint of the form `^A.B.C == ^X.Y.Z` seems like it would add a lot of
complexity to the compiler. The main use case I have for this annotation is to
give a short name for a longer expression, like `[[^A == ^(B.C, E, F.G)]]`.

&nbsp;
