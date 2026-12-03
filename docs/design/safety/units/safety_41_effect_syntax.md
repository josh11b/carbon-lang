# Safety Unit No. 41: effect syntax

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

We have been using C++ attribute syntax to describe the effects as part of a
function signature. This has a few downsides:

-   It can make effects easy to confuse with C++ attributes.
-   It can make effects appear as if they are modifiers on the return type.
-   It makes effects difficult for line wrapping/code formatting. By making the
    first line of the function signature longer, it will frequently cause
    wrapping.
-   With multiple effects, we end up with a long single line of statements
    within an attribute-like syntax.

&nbsp;

This document proposes a new syntax that is hopefully nicer.

&nbsp;

See unit
[Safety Unit No. 40: catalog](https://docs.google.com/document/d/1wkOJaUyp19iMywKdbhCRjTvEe7s2RqDLZ2k--81OeMQ/edit?tab=t.0#heading=h.7hwbrvenqhof)
for examples of the current syntax.

## **Proposal**

We propose to provide a footer at the end of a function declaration where
effects are written. The footer is separated from the rest of the declaration by
a keyword. Effects are written as a comma-separated list after the keyword.

### **Rationale**

It is important for effects to go at the end of a declaration because they refer
to names that are created inside the declaration, such as parameter names. And
effects do not introduce names of their own, so they can be the last part of the
function declaration.

&nbsp;

By splitting them from the rest of the function declaration, we allow code
formatting to group effects onto separate lines from the rest of the
declaration. This improves readability in a few ways:

-   Reduces clutter on the type signature, if that’s all you’re trying to read,
    which will be the common case.
-   Allows scanning to find the return type more quickly.
-   Allows finding the effects, or knowing if a function has effects, more
    quickly. No hunting for or overlooking something at the end of a line.

&nbsp;

By having a separator between effects and the rest of the function declaration,
we don’t require extra syntax on/around each effect, so they no longer need to
look like C++ attributes.

&nbsp;

By splitting effects from the type signature, code diffs to the type signature
do not also move around the effects, and vice-versa. This can improve the code
review experience.

&nbsp;

By not using attribute syntax, we leave open space for bringing along C++
attributes, whether we want/plan to do that in the future or not.

#### **Syntax**

The `<effect>` will be an effect keyword, such as `invalidate(^a)` or `unknown`.
The effect keywords need only be reserved within the space of the effect section
of a function signature.

&nbsp;

We also have place set overlap notes about the place sets in the parameters that
are part of a function signature, such as `^a <= ^b` or `disjoint(^a, ^b)`.
These change how the place sets in parameters are understood, but do not name an
effect on the caller of the function.

&nbsp;

Option 1: Group overlap notes together with effects.

-   Advantage: Less syntax.
-   Disadvantage: Muddies meaning. Either the introducer keyword needs to be
    more vague, or the overlap notes will be named by it as-if they are effects
    when they are different.

&nbsp;

Option 2: Introduce another keyword for overlap notes.

-   Advantage: Clear difference in meaning from effects.
-   Disadvantage: More syntax.

&nbsp;

Option 3: Place overlap notes in a different position, such as after the
parameters but before the `-> <return>`.

-   Advantage: Overlap notes only apply to parameters, they do not change the
    return type or extended return type nor what the function does upon return
    to the caller.
-   Advantage: Don’t need to disambiguate parsing from the return. The `)`
    without a `->` next clearly indicates we’re parsing an overlap note.
-   Disadvantage: The type signature is a longer line to break up/wrap.
-   Disadvantage: More syntax.

#### **Basic syntax**

Option 1:

```carbon
fn F(ref c: C) -> ref C
<keyword>
    <effect>,
    <effect>,
    <overlap note> {
  var v: ...
}

// Shorter
fn F(ref c: C) -> ref C
<keyword> <effect>, <effect>, <overlap note> {
  var v: ...
}
```

&nbsp;

Option 2:

```carbon
fn F(ref c: C) -> ref C
<keyword>
    <overlap note>
<keyword>
    <effect>,
    <effect> {
  var v: ...
}

// Shorter
fn F(ref c: C) -> ref C
<keyword> <overlap note>
<keyword> <effect>, <effect> {
  var v: ...
}
```

&nbsp;

Option 3:

```carbon
fn F(ref c: C) <keyword> <overlap note> -> ref C
<keyword>
    <effect>,
    <effect> {
  var v: ...
}

// Shorter
fn F(ref c: C) <keyword> <overlap note> -> ref C
<keyword> <effect>, <effect> {
  var v: ...
}
```

##### Indent options

With a long type signature:

```carbon
fn FunctionWithLongName(
    ref a: ALongTypeName, ref b: BLongTypeName,
    ref c: CLongTypeName, ref d: DLongTypeName)
    -> ref CLongTypeName
<keyword>
    <effect>,
    <effect> {
  var v: ...
}

// Shorter
fn FunctionWithLongName(
    ref a: ALongTypeName, ref b: BLongTypeName,
    ref c: CLongTypeName, ref d: DLongTypeName)
    -> ref CLongTypeName
<keyword> <effect>, <effect> {
  var v: ...
}
```

&nbsp;

The formatting above matches
[`where` in Rust](https://doc.rust-lang.org/std/keyword.where.html), by putting
the keyword at the start of the line. This maximizes the space before line
wrapping.

&nbsp;

But there are other options, such as:

```carbon
fn F(ref c: C) -> ref C
    <keyword>
<effect>,
<effect> {
  var v: ...
}

fn F(ref c: C) -> ref C
    <keyword>
      <effect>,
      <effect> {
  var v: ...
}

// Shorter
fn F(ref c: C) -> ref C
    <keyword> <effect>, <effect> {
  var v: ...
}
```

&nbsp;

Note that clang-format indents by 4 after a function’s open paren. So an indent
of 4 would match other parts of the type signature.

#### **Keyword**

Some possible keywords for the effect list: ~~`where`~~, `effect`, `effects`,
`results`, ~~`after`~~, ~~`then`~~, `which`, ~~`post`~~, ~~`with`~~
_(Note: [safety_53](safety_53_higher-order_functions.md#syntax-proposals) also
considers `effect` for applying an effect parameter `effect(E)` or naming a
parameterized effect type `effect(^y)`; see
[decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters).)_

&nbsp;

For Option 2, some possible keywords for the place set overlap notes:
~~`with`~~, ~~`where`~~, `for`, `when`, `need`\[`s`\]

For Option 3, some possible keywords for the place set overlap notes:
~~`with`~~, `where`, `for`, `when`, `need`\[`s`\]

An example of each:

##### Option 1

```carbon
fn F(ref c: C, ref d: D) -> ref C
effect
    invalidate(^c),
    move(^d, ^c),
    ^c <= ^d {
  var v: ...
}
```

&nbsp;

```carbon
fn F(ref c: C, ref d: D) -> ref C
effects
    invalidate(^c),
    move(^d, ^c),
    ^c <= ^d {
  var v: ...
}
```

&nbsp;

```carbon
fn F(ref c: C, ref d: D) -> ref C
results
    invalidate(^c),
    move(^d, ^c),
    ^c <= ^d {
  var v: ...
}
```

&nbsp;

```carbon
fn F(ref c: C, ref d: D) -> ref C
which
    invalidate(^c),
    move(^d, ^c),
    ^c <= ^d {
  var v: ...
}
```

##### Option 2

```carbon
fn F(ref c: C, ref d: D) -> ref C
with ^c <= ^d
after
    invalidate(^c),
    move(^d, ^c) {
  var v: ...
}
```

##### Option 3

```carbon
fn F(ref c: C, ref d: D) with ^c <= ^d -> ref C
after
    invalidate(^c),
    move(^d, ^c) {
  var v: ...
}
```

&nbsp;

```carbon
fn F(ref c: C, ref d: D) where ^c <= ^d -> ref C
after
    invalidate(^c),
    move(^d, ^c) {
  var v: ...
}
```

&nbsp;
