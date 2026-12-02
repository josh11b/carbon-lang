# Memory safety effects

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

This is a conversion of
https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0
to Markdown.

## **Problem**

FIXME: What problem are you trying to solve? How important is that problem? Who
is impacted by it?

## **Background**

-   Group Borrowing: Zero-Cost Memory Safety with Fewer Restrictions
    [https\://verdagon.dev/blog/group-borrowing](https://verdagon.dev/blog/group-borrowing)
-   An alternative model for "lifetimes" in Mojo:
    [https\://gist.github.com/nmsmith/cdaa94aa74e8e0611221e65db8e41f7b](https://gist.github.com/nmsmith/cdaa94aa74e8e0611221e65db8e41f7b)
-   [https\://github.com/google/crubit/blob/main/docs/design/lifetimes\_static\_analysis.md](https://github.com/google/crubit/blob/main/docs/design/lifetimes_static_analysis.md)
-   Type-capability safety model proposed in Carbon 2025 summit:
    [Carbon Language - Temporal memory safety (2025 summit)](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0)

&nbsp;

Rules from
[Verdagon blog post about group borrows](https://verdagon.dev/blog/group-borrowing)

if an object (even indirectly) owns something that could be independently
destroyed, it must be in a child group

-   includes variants and things pointed to When you might have used a reference
    to mutate an object, don't invalidate any other references to the object's
    group, but do invalidate any references to child groups.

## **Proposal**

### **Place**

A _place_ is memory address with an object of a particular type `T`. For
purposes of this section, `T` is not an aggregate.

-   Need to accommodate some different types:
    -   Need to be able to support accessing that object through another type
        that is an adapter of `T`.
    -   Dynamically the memory address could hold a type that extends `T`.
    -   We can statically convert to a type that is a base of `T`.
-   Dynamically at a given point it is either:
    -   **formed**
    -   **unformed**: though this is only allowed if `T` has an unformed state
        that supports destruction and initializing. In some sense this is
        saying that the memory could hold the `MaybeUnformed(T)` type
    -   **freed**
-   Statically at a given point, it is one of these states:
    -   **AlwaysFormed**: {formed}
    -   **MaybeUnformed**: {formed, unformed}
    -   **Invalid**: not considered a valid state
    -   **ErrorReported**: not considered a valid state
-   Operations:
    -   mutate or not
    -   can given a compile-time error if the value is MaybeUnformed or
        Invalid and the operation requires it to be AlwaysFormed (like a read
        or write)
        -   the state becomes ErrorReported
    -   any (non-trivial) operation on an Invalid state triggers a
        compile-time error and makes the state ErrorReported
    -   can
        -   "init" (initialize) to make a valid state formed,
        -   "move\_from" to make a valid state unformed,
        -   "free" to make a valid state Invalid.
            -   Destructive moves would “free” the origin place.
        -   All of these are considered mutations.
    -   for types `T` that implement `IsUnformed`, can do a dynamic test on a
        MaybeUnformed object, running first branch of code if formed, second
        if unformed
    -   Examples:
        -   read: gives an error if input is not AlwaysFormed
        -   write: like read, but also mutates
-   There are a (relatively small) finite number of possible "net effects" by
    the different ways of combining operations, as determined by:
    -   For MaybeUnformed inputs, what the result is on formed input and on
        unformed inputs
    -   For AlwaysFormed inputs, what the result is on formed input
    -   Where the result includes both whether it mutates and the final state
    -   For operations with ErrorReported for any input, the result is always
        ErrorReported
        -   Otherwise if any input is Invalid, the result is always Invalid
            or ErrorReported
-   The result is a set of "net effects" that is closed under the different ways
    that operations may be composed such as sequence, merging across branches,
    and loops
    -   One such is "Maybe(operation)", which gives the result of "if (\_\_\_)
        { operation }"
    -   Expect to be able to compute the net effect of a function body
        relatively efficiently, along with errors
        -   Every basic block can be merged into a single operation, state
            can then flow from the parameter types through the data flow
            between basic blocks until a fixed point is reached. Since there
            are not many possible states at any given point, convergence
            should be quick.
-   These net effects are conservative, but hopefully predictable. No attempt is
    made to understand more complicated control flow, such as where two branches
    have the same condition.

### **Alias sets**

TODO: Terminology has unfortunate overlap with the `alias` keyword, which is
sometimes used with alias sets, but is an unrelated feature.

-   An _alias set_ is a compile-time collection of places, representing a
    conservative (superset) approximation of a dynamic (runtime) set of places,
    for example those places a pointer might point to.
    -   It may optionally have a type, in which cases all those places will
        have that same type.
    -   However, we may access those same places with different types, due to
        inheritance or adapters.
    -   Adding a type to an untyped alias set, implicitly restricting to the
        subset of those places that are compatible with having that type, is
        safe. We won't statically a priori know what part of the alias set are
        objects with that type, but as long as Carbon pointers are type safe,
        we will never access an object with an incorrect type. So restricting
        to the cases where the pointer has the same type as the alias set
        allows us to consider only objects with the correct type.
-   In our current placeholder syntax, the names of alias sets start with `^`.
    The namespace of alias sets is a superset of the default namespace (so names
    from the default namespace may be found when looking up a name after a `^`,
    but some names only exist after a `^`).
    -   If reference `r` of type `T` contains `^A` as a linked member alias
        set, then we will refer to `^r.A` not `^r.^A`.
-   If the alias set is not known to only contain a single place, since a given
    operation X will only affect one of the places on the set, the effect of
    that operation on the alias set will be Maybe(X). This is a big loss in
    precision, so it is quite valuable to be able to identify when alias sets
    have a single element and track additional refined alias sets with single
    elements.
-   For example, we can automatically say that a pointer `p` passed into a
    function has an associated alias set describing just the element `p` points
    to when the function was entered, which is contained within the alias set
    associated with the pointer type of `p`.
-   It is beneficial to delay applying the operations on the single elements
    with a containing alias set as long as you can. Better to first combine all
    the operations on the individual element.
    -   This improves precision: if a singleton place within is "moved\_from"
        and then "init" the net effect is "write"; using "write" instead of
        "moved\_from" and "init" means not being overly conservative and
        assuming something could be unformed
    -   Ideally, we would only touch the state of a containing alias set if it
        is operated on outside of those operations known to operate on a
        contained single element alias set.
    -   If not operated on, can compute the state of a containing alias set by
        the combined operations that have been performed on overlapping alias
        sets since the last operation on the containing alias set

### **Aggregate types**

-   Aggregate types will have alias sets for objects of those types, but also
    alias sets for their fields. The alias sets for the fields do not overlap
    each other, but they all overlap the aggregate.
-   Aggregate types have similar concerns with respect to operations as alias
    sets, but with a known finite set of fields that can be tracked
    independently.
    -   Best to track operations on fields individually until some operation
        operates on the aggregate as a whole
-   If fields are pointers or variants (maybe also interior mutable types like
    Cell or Mutex?), there will be additional alias sets to describe those
    objects that may be freed separately.

### **Placeholder function declaration syntax**

Parameters without specified alias sets default to "may alias." This reflects
the expectation of unannotated code from C++. This also encourages broader
applicability of the function, trusting that the compiler can identify cases
where disjoint alias sets are needed.

-   `fn F(p: i32*)`: &nbsp;`p` is a pointer to a singleton alias set `^*p`,
    which represents the place `p` points to upon entering the function. `^*p`
    is a subset of the alias set `^default`.
-   `fn F(var p: i32*)`: &nbsp;`p` is a pointer to a singleton alias set `^*p`,
    which represents the place `p` points to upon entering the function, but can
    be reassigned to anything in the alias set `^default`, which is a super set
    of `^*p`.
-   `fn F(ref r: i32)`: &nbsp;`r` is a reference to a singleton alias set `^r`,
    which is a subset of the alias set `^default`.
-   `fn F(v: C)`: &nbsp;`^v` is a singleton alias set referencing the storage of
    `v` when the type `C` has a const reference/pointer value representation.
-   `fn F(p: i32**)`: &nbsp;`p` is a pointer to a singleton alias set `^*p`,
    which represents the place `p` points to upon entering the function. `*p` is
    a pointer to a singleton alias set `^**p`, which represents the place `*p`
    points to upon entering the function. `^*p` and `^**p` are subsets of the
    alias set `^default`. Generalized:

```
fn Id(p: i32****) -> i32 ^****p * ^***p * ^**p * ^*p * {
  return p;
}
```

&nbsp;

In all of these cases, `^*p`, `^**p`, and `^r` may overlap any other alias sets
that overlap `^default`. `^default` is a temporary alias set that only exists
for the function's declaration and only encompasses the parameters that use it.
If no parameters use `^default`, it is an error to reference it.

&nbsp;

**Concern:** There is a syntax problem here having something between the type
and the `*`, as well as having a space before the `*` even though it is a
postfix operator.

&nbsp;

Note: It is tempting to make the place that `p` points to in `F(p: i32*)` be
called `^p` instead of `^*p`, but this has some downsides:

-   It isn't consistent with other types. For example, if the function is
    changed to a generic `fn F[T:! type](p: T)`, then `^p` would mean the
    location of `p`, not where it points.
-   If the parameter's category is `var` or `ref`, as in `fn F(ref p: i32 *)`,
    then using `^p` for the destination of the pointer doesn't leave a good name
    for the place where `p` itself is stored.
-   `^*p` more accurately describes the expression with the place `p` points to
    than `^p`.

&nbsp;

non-aliasing parameters

-   `fn F(p: i32 ^ *)` and `fn F(var p: i32 ^ *)`: &nbsp;`p` is a pointer to a
    singleton alias set `^*p`, which represents the place `p` points to upon
    entering the function. `^*p` does not overlap any other alias set.
-   `fn F(p: i32 ^ * ^ *)`: &nbsp;`p` is a pointer to a singleton alias set
    `^*p`, which represents the place `p` points to upon entering the function.
    `*p` is a pointer to a singleton alias set `^**p`, which represents the
    place `*p` points to upon entering the function. `^*p` and `^**p` do not
    overlap each other, nor other alias sets.
-   `fn F(ref ^ r: i32)`: &nbsp;`r` is a reference to a singleton alias set
    `^r`, which does not overlap any other alias set.

&nbsp;

explicit alias sets

-   `fn F[^a](p: i32 ^a *)` and `fn F[^a](var p: i32 ^a *)`: &nbsp;`p` is a
    pointer to a singleton alias set `^*p`, which represents the place `p`
    points to upon entering the function. `^*p` is a subset of the alias set
    `^a`, and may overlap other members of `^a`. `^a` is assumed to be disjoint
    from other alias sets from the signature, including `^default`.
-   `fn F[^a](ref ^a r: i32)`: &nbsp;`r` is a reference to a singleton alias set
    `^r`. `^r` is a subset of the alias set `^a`, and may overlap other members
    of `^a`.

&nbsp;

returned alias sets

-   `fn F() -> {.x: i32, .y: i32 ^returned.x * }` &nbsp;`^returned` represents
    the place the initializing expression of the return is initializing.

```
fn F() -> {.x: i32, .y: i32 ^returned.x *} {
  returned var v: {.x: i32, .y: i32 ^returned.x *};
  v.x = 1;
  v.y = &v.x;
  return var;
}
```

&nbsp;

-   `fn F[^new]() -> i32 ^new *` and
    `fn F[^new: i32]() -> i32 ^new *`
    &nbsp;`^new` represents a fresh allocation that doesn't alias anything else.
-   `fn F() -> i32 ^ *` &nbsp;Like the previous example, except the alias set is
    not named. Every `T ^ *` in the return will get its own disjoint alias set.

&nbsp;

Note that `^x` can mean different things depending on `x` and the context:

-   if `x` is the name of an earlier binding (including `self`), it references
    an alias set associated with that binding
-   if `x` is a keyword, like `default` or `returned`, it can reference a
    compiler-created alias set (or be invalid)
-   if `x` is the name of an alias set introduced in the implicit parameter
    list, it uses that
    -   and a later use of `^x` will reference that alias set

&nbsp;

aliasing

-   `fn F[^a](p: i32 ^a *, q: i32 ^a *)`: &nbsp;`*p` may be the same place as
    `*q`, that is `p` is allowed to be equal to `q`.
-   `fn F[^a](p: i32 ^a *, ref q: C(^a))` and
    `fn F(p: i32 *, ref q: C(^*p))`:
    &nbsp;`p` may be captured/stored in `q`
-   `fn F[^a](p: i32 ^a *) -> i32 ^a *`,
    `fn F(p: i32 ^ *) -> i32 ^*p *`, and
    `fn F(p: i32 *) -> i32 ^*p *`:
    &nbsp;`p` may be returned
-   `fn F[^a](p: i32 ^a *, q: i32 ^a *) -> i32 ^a *` and
    `fn F(p: i32 *, q: i32 *) -> i32 ^*p+^*q *`:
    &nbsp;`p` or `q` may be returned

&nbsp;

safety effects, formed inputs

-   `fn F[^a](p: i32 ^a *)`,
    `fn F(p: i32 ^ *)`, and
    `fn F(p: i32 *)`:
    &nbsp;`*p` may be read
-   `fn F[^a](p: i32 ^a *) [[write(^a)]]`:
-   `fn F[^a](p: i32 ^a *) [[write(^*p)]]`, `fn F(p: i32 ^ *) [[write(^*p)]]`,
    and `fn F(p: i32 *) [[write(^*p)]]`: &nbsp;the place(s) in `^*p` / `^a`,
    meaning just `*p`, may be read and/or mutated
-   `fn F[^a](p: i32 ^a *, q: i32 ^a *) [[write(^a)]]`, and
    `fn F(p: i32 *, q: i32 *) [[write(^*p + ^*q)]]`: &nbsp;any place in `^a` ,
    or equivalently `^*p + ^*q`, may be read or mutated QUESTION: should we
    allow you to use a `,` instead of `+`, as in:
    `fn F(p: i32*, q: i32*) [[write(^*p, ^*q)]]`? &nbsp;It seems equivalent to
    `[[write(^*p + ^*q)]]`.&nbsp;
-   `fn F[^a](p: i32 ^a *) [[move_from(^*p)]]`,
    `fn F(p: i32 ^ *) [[move_from(^*p)]]`, and
    `fn F(p: i32 *) [[move_from(^*p)]]`: &nbsp;the place in `^*p` may be
    unformed after the call to `F`, and may also have been mutated
-   `fn F(p: i32*, q: i32*) [[write(^*p), move_from(^*q)]]`:
    &nbsp;the place in `^*p` may be read or mutated, `^*q` may be unformed

&nbsp;

safety effects, unformed inputs

-   `fn F[^a](p: MaybeUnformed(i32) ^a *) [[init(^*p)]]`,
    `fn F(p: MaybeUnformed(i32) ^ *) [[init(^*p)]]`, and
    `fn F(p: MaybeUnformed(i32) *) [[init(^*p)]]`:
    &nbsp;the place in `^*p` is initialized by `F`.
-   `fn F[^a](p: MaybeUnformed(i32) ^a *) [[obscure(^*p)]]`,
    `fn F(p: MaybeUnformed(i32) ^ *) [[obscure(^*p)]]`, and
    `fn F(p: MaybeUnformed(i32) *) [[obscure(^*p)]]`: &nbsp;the place in `^*p`
    may have been written, and may are may not be formed
-   likely others, but this should get us started

&nbsp;

safety effects, others

-   `fn F[^a](p: i32 ^a *) [[free(^*p)]]`, `fn F(p: i32 ^ *) [[free(^*p)]]`,
    `fn F(p: i32 *) [[free(^*p)]]`,
    `fn F[^a](p: MaybeUnformed(i32) ^a *) [[free(^*p)]]`,
    `fn F(p: MaybeUnformed(i32) ^ *) [[free(^*p)]]`, and
    `fn F(p: MaybeUnformed(i32) *) [[free(^*p)]]`: &nbsp;some part of `^*p` may
    have been freed/deallocated and all references to that place must be
    invalidated
    -   An invalidated pointer may not be safely dereferenced nor deallocated
        (again). Since read effects are not marked on functions, it is
        generally unsafe to call functions with an invalidated pointer.
        However, unsafe operations may bypass these restrictions; for example,
        the developer may be able to know that some place was not
        freed/deallocated dynamically, perhaps due to reference counting or
        more knowledge about the aliasing than the compiler has.
-   QUESTION: Do we want to distinguish between `free` and `revoke` which just
    has the pointer invalidation, but allows new pointers to be derived into
    that alias set and used. For example, `Buf` might `revoke` its elements on
    reallocation.

&nbsp;

generic safety effects

-   `fn F[E:! Core.Effect, FN:! call[val]() [[with(E)]]](f: FN) [[with(E)]]`:
    &nbsp;`f` argument is a callable value that produces unspecified effect `E`
    when called. The function `F` also produces the effect `E` (presumably since
    it does `f()`).

&nbsp;

NOTE: if desired, the introducer in the `[[`...`]]` such as `write`,
`move_from`, `init`, or `free`, could be a contextual keyword instead of
reserved everywhere.

&nbsp;

disjoint union form: TODO: something like

`either -> T [[`\_\_`]] or -> Error [[`\_\_`]] always [[`\_\_`]]`

or what was discussed in
[\#typesystem](https://discord.com/channels/655572317891461132/708431657849585705/1416204000289886332):

```
enum class StatusOr(T:! type) {
  case Ok extend T;
  case Error extend Status;
}
fn CanFail(...) either -> StatusOr(T).Ok or -> StatusOr(T).Error;
```

or later in that discussion:

```
fn CanFail(...) -> StatusOr(T) either .Ok [[init(x)]] or .Error;
```

&nbsp;

**See also
[Safety Unit No. 16](https://docs.google.com/document/d/1VLvtb-kUT0sPzJGmlPQcK_1DQB5eP9uvTwuC20AgJEc/edit?tab=t.0),**
which presents a model for disjoint unions that would similarly support these
case-dependent effects.

&nbsp;

Nesting in return forms

-   a return category effect (`var T`, `val T`, `ref T`) may be nested within
-   a paren or struct form, which may be nested within
-   a safety effect, which maybe nested within
-   a disjoint union form

### **Placeholder type syntax**

Choices:

-   (simplest) one name for all linked alias sets (`.linked`, `.items`,
    `.any`?), no field alias sets (`^self` is used instead)
-   public linked alias sets are named, no constituent alias sets
-   (most expressive) public child and member alias sets are named

Going to explore the most expressive option, with the understanding that we will
in the future evaluate the other choices once we better understand the
expressivity that would be given up.

&nbsp;

types have different kinds of alias sets:

-   `^self`: the alias set that `self` inhabits
-   **external** alias sets: these are described by an alias set parameter. For
    example, they can be pointers to a logically distinct object, typically
    owned externally.
-   **field** alias sets: these describe the alias sets of subobjects (like
    fields, but also including base subobjects) and other cases that share fate
    with `^self`.
    -   These overlap `^self`.
    -   They are invalidated when `^self` is invalidated.
    -   They are not otherwise invalidated (using `[[free(`...`)]]` or
        `[[revoke(...)]]`).
    -   Their members may not be deallocated.
-   **linked** alias sets: these are alias sets controlled by `self`, but may
    have different lifetimes. For example: the elements of a `buf` may be
    reallocated, the contents of a box can stay valid even when the box is
    moved, the alternatives of a disjoint union/variant may go away when
    switching to a different alternative, elements of a linked list may be
    deallocated/freed or transferred by splicing into another list. These
    correspond to "child groups" in the Verdagon blog post
    ([see background](#background)).
    -   These do not overlap `^self`.
    -   They are invalidated independently of `^self`.
    -   [QUESTION](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?disco=AAABrV0V_SU):
        The contents of a box can stay valid even when the box is moved, but
        we don't currently have a good way to update the type of the pointers
        to use the linked alias set of the destination box. Options:
        -   We could introduce a `[[move(^source.A, ^dest.A)]]` effect, and
            update the pointers using a
            [flow-sensitive alias set argument](#flow-sensitive-typing) when
            that alias set has a single member that is moved. This is pretty
            limited though.
        -   We could say linked alias sets `^self.A` are automatically
            `free`d when `^self` is. This would reduce ceremony when
            specifying those effects. Moves would invalidate all references
            to the linked alias sets, and in fact they can't be
            re-established since the alias set, and therefore the type, has
            changed.
-   **member** alias sets: the union of the external, field, and linked alias
    sets.
-   **local** alias sets: Defined in a local scope. FIXME
-   **global** alias sets: These are alias sets defined in a global scope
    (possibly within some namespace) and are accessible from functions without
    having to declare them as part of the parameter list.
    -   By default, no overlap with other non-member alias sets.
    -   Useful for identifying distinct islands, with potential shared
        ownership within an island, but no aliasing across islands.

&nbsp;

They appear as follows:

-   `^self.any`: all immediate member alias sets, and any transitive member
    alias sets of those. QUESTION: would a different name be better? `.all`?
    `.*`?

```
interface AssignWith(T:! type) {
  fn Op[ref self: Self](rhs: T)
      [[write(^self, ^self.any), revoke(^self.any)]];
}
```

&nbsp;

-   public field:

```
class C {
  // Field alias set is `^self.x`
  var x: i32;
  // Field alias set is `^self.y`
  var y: i32;
}

var c: C = {.x = 1, .y = 2};
var p: i32 ^c.x * = &c.x;
var q: i32 ^c.y * = &c.y;
// ❌ q = p;
// ❌ p = q;
```

&nbsp;

-   linked:
    -   definitely need the ability to `free` a linked alias set along with
        all its transitive members, to implement things like `RemoveN` from a
        singly linked list.
    -   may also want the ability to do a shallow `free` of a linked alias
        set, but hard to distinguish what behavior this should have on private
        members alias sets
    -   QUESTION: Should these start with an uppercase letter since they are
        compile-time, or lowercase to be consistent with other alias sets
        using public fields or prior bindings in the signature?

```
package Core;

class Buf(T:! type) {
  // `var` means there is a distinct `^Elts` per instance,
  // so these are `^self.Elts` not `Buf(T).^Elts`.
  // May write `var ^Elts;` to get an untyped alias set.
  var ^Elts: T;

  // No current shortcut to use the type associated with
  // the alias set `^Elts` instead of repeating it here.
  fn Get[ref self: Self](index: i32) -> ref ^self.Elts T;

  // Invalidates references to elements, such as those
  // returned by `Get`.
  fn PushBack[ref self: Self](item: T)
      [[write(^self), revoke(^self.Elts)]];

  // A destructive move of `self` will definitely invalidate
  // references to `^self`. It doesn't need to invalidate
  // references to `^self.Elts`, since this implementation
  // doesn't inline small buffers.

  // - No current shortcut to use the type associated with
  //   the alias set `^Elts` instead of repeating it here.
  //
  // - With this syntax, we might want to check that the
  //   representation of `T` is compatible with the
  //   representation of the type associated with ^Elts.
  //
  // - QUESTION: Should this be `^self.Elts` (introducing a
  //    `self`with the `var`) or just `^Elts (maybe we think
  //   the `^self.` is redundant)? Should be consistent with
  //   whatever we choose for default initialization of
  //   fields from other fields.
  //   class C {
  //     var i: i32;
  //     var j: i32 = i + 1;  // OR ...= self.i + 1;
  //   }
  private var p: T ^Elts *;
  private var size: i32;
  private var capacity: i32;
}

fn UseInvalid() {
  var b: Buf(i32);
  b.PushBack(1);
  var p: i32* = &b.Get(0);
  // invalidates p
  b.PushBack(2);
  // ❌ var x: i32 = *p;
}
```

&nbsp;

-   public logical name for a set of private (field or linked) alias sets, also
    old names of alias sets provided for compatibility for evolution: see
    "abstract fields"
    [https\://smallcultfollowing.com/babysteps/blog/2025/02/25/view-types-redux/\#abstract-fields](https://smallcultfollowing.com/babysteps/blog/2025/02/25/view-types-redux/#abstract-fields).
    In carbon, this is accomplished through a public `alias`.

```
class C {
  private var x: i32;
  private var y: i32;
  alias ^Member = ^x + ^y;
  // Allowed to return `&self.x` or `&self.y`.
  fn GetPointer[ref self: Self]() -> i32 ^self.Member *;
}
```

&nbsp;

-   external:

```
package Core;

// `^Elts: T` gives a typed alias set parameter,
// `^Elts` gives an untyped alias set parameter.
// Capitalization of these parameters should match
// linked alias set members, see earlier question.
class Slice(T:! type, ^Elts: T) {
  private var start: T ^Elts *;
  private var len: i32;
}

fn MakeSlice[T:! type](ref b: Buf(T)) -> Slice(T, ^b.Elts) {
  return {.start = b.p, .len = b.size};
}
```

&nbsp;Note that an external alias set argument can change when something of that
type is passed into a function\! They can't be part of the data representation.
FIXME: How this occurs. FIXME: Definitely needs to happen for pointers at least.
FIXME: What rules do we need to make it safe?

&nbsp;

-   field stores pointer to member of alias set type parameter: written as a
    safety effect annotation on the type declaration:

```
class D {
  var x: Core.Buf(i32);
  var y: Core.Buf(i32);
}

class C(^A: D) [[stores_ref_to(^A.x.Elts)]] {
  // Using the direct parameters to `C` is always fine.
  var p: D ^A *;

  // The `[[stores_ref_to(...)]]` annotation on the class declaration
  // allows ^A.x.Elts to be mentioned in the type of a field here.
  var e: i32 ^A.x.Elts *;

  // Other linked alias sets are forbidden. The linked qualification
  // here is because there are operations that invalidate `f` without
  // invaliding `p`.
  var f: i32 ^A.y.Elts *;

  fn Make(p: D*) -> C(^*p) {
    return {.p = p, .e = &p->x[0], .f = &p->y[0]};
  }
}
```

-   Allows an invalidation of an element of `.x` to be recognized as needing to
    invalidate `self` as well.
-   Question: may also need `[[stores_ref_to(`...`)]]` if storing a pointer to a
    member of a linked alias set.

&nbsp;

-   local alias sets:

```
fn F() -> i32 ^ * {
  // Local alias set
  var ^A: i32;
  var p: i32 ^A * = Allocator.AllocateCopy(2 as i32);

  // Local alias set is distinct from other alias sets
  // in the caller, so can be returned as a "fresh
  // allocation"
  return p;
}
```

&nbsp;

-   global alias sets: FIXME

```
var ^A;
```

&nbsp;

accessing fields and elements of alias sets

-   If an alias set `^a` has a type `T`, then it has members corresponding to
    the fields of the type. For example, if `m` is a public field of `T`, then
    `^a.m` is the alias set of {`x.m` for all `x` in `^a`}, with type equal to
    the type of the field `m`.
-   Similarly, any linked alias set defined as a named member of type `T` may
    also be identified using the member access syntax (`.`). For example, in
    [the `Buf(T)` example](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.8jb97adcxd2l),
    `Buf(T)` has a linked alias set `^Elts` as a member, which is referenced in
    [the `MakeSlice` example](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.owevg8dcg3st).
    If `^B` is a linked alias set member of type `T`, then `^a.B` gives the set
    of `^B` associated with all places in `^a`.

### **Flow-sensitive typing**

Pointers and ref bindings in function bodies don't generally specify their alias
set. Instead, a minimal set is determined by the compiler, and may vary at
different points in the code.

&nbsp;

Example:

```
fn F() {
  var i: i32 = 1;
  // Type of `p` is CURRENTLY `i32 ^i *`
  var p: i32* = &i;
  var j: i32 = 2;
  // Type of `p` CHANGES TO `i32 ^j *`
  p = &j;

  // Less precise alternative: `p` is always `i32 ^i + ^j *`.

  *p = 3;

  // Does this make just `j` unformed? or both `i` and `j` unformed?
  // Prefer just `j` unformed.
  var k: i32 = ~*p;

  // Does this initialize `j`? or Maybe(initialize) both `i` and `j`?
  // Prefer just `j` initialized.
  *p = 4;
}
```

&nbsp;

Maybe you can explicitly ask to use the compiler-determined flow-sensitive alias
set using `^auto`? Or does that just give you the alias set of the initializer
and you should write something like `^dyn` to get flow sensitivity?

&nbsp;

Where control flow paths merge, get the union of the alias sets of the inputs,
and a conservative merging of their state.

&nbsp;

```
fn Success() {
  var i: i32 = 1;
  var j: i32 = 2;

  // Type of `p` at this point is `i32 ^i *` and ^i always formed.
  var p: i32 = &i;

  while (i < 10) {
    // Control flow from before loop and previous loop join here.
    // So `p` has the merge of "(type `i32 ^i *`, always formed)"
    // with "(type `i32 ^j *`, always formed)" -- result is
    // "(type `i32 ^i + ^j *`, always formed)".

    // Allowed
    Use(*p);

    // Type of `p` at this point is `i32 ^j *` and `^j` is always
    // formed.
    p = &j;

    ++i;
  }
}

fn PointerToLocalFromPreviousIteration() {
  var i: i32 = 1;
  // Type of `p` at this point is `i32 ^i *` and ^i always formed.
  var p: i32* = &i;
  while (i < 10) {
    // Control flow from before loop and previous loop join here.
    // So `p` has the merge of "(type `i32 ^i *`, always formed)"
    // with "invalid" -- result is "invalid."

    var j: i32 = i;

    // ERROR: use of invalidated pointer
    Use(*p);

    // Type of `p` at this point is `i32 ^j *` and `^j` is always
    // formed.
    p = &j;

    // Allowed
    Use(*p);

    ++i;

    // `[[free(^j)]]` effect here invalidates `p`.
  }
}

fn PointerToMaybeUnformed() {
  var i: i32 = 1;
  var j: i32;

  // Type of `p` at this point is `i32 ^i *` and ^i always formed.
  var p: i32 = &i;

  while (i < 10) {
    // Control flow from before loop and previous loop join here.
    // So `p` has the merge of "(type `i32 ^i *`, always formed)"
    // with "(type `i32 ^j *`, unformed)" -- result is
    // "(type `i32 ^i + ^j *`, maybe unformed)".

    // Error, use of maybe unformed object.
    Use(*p);

    // Type of `p` at this point is `i32 ^j *` and `^j` is unformed.
    p = &j;

    ++i;
  }
}
```

#### **Alternative: mutable alias sets**

Another approach would be to say that some alias sets are mutable, in the sense
of having different values as different points in the program. In this approach,
a pointer actually has two alias sets:

-   One is in the type of the pointer, which describes the union of the places
    this pointer can point to over the course of its existence. This is
    generally fixed (possible exception is variance at function boundaries).
-   The other is the current set of places this pointer is statically computed
    as possibly pointing to, and will vary from statement to statement.

&nbsp;

The idea is that we should be able to make a `unique_ptr` as flow sensitive as a
regular pointer, to the point that it can be precise about what is to be
deallocated at the end of its lifetime, and allow it to track that across moving
between instances. The way this occurs is that its alias set member takes on
flow-sensitive values, determined from function effects that say how they are
affected by the function call. When a `UniquePtr` value is moved into another
variable, the alias set parameter is moved too.

&nbsp;

```
class UniquePtr(T:! type) {
  var ^A: T;
  private var p: Optional(T ^A *);

  fn HasValue[self: Self]() -> bool;

  fn Get[self: Self]() -> T ^self.A *;

  fn destroy[self: Self]() [[free(^self.A)]] {
    if .Some(let p2: T ^self.A *) = self.p {
      Allocator.Release(p2);
    }
  }

  // FIXME: Need `^*p` disjoint from `^A`. Is that implied by the effects?
  fn Reset[ref self: Self](p: T *)
      // After this call, the original `^self.A`
      // is deallocated, and `^self.A` is replaced
      // with `^*p`.
      [[free(^self.A), assign(^self.A, ^*p)]] {
    if .Some(let p2: T ^self.A *) = self.p {
      Allocator.Release(p2);
    }
    self.p = p;
  }

  fn Release[ref self: Self]()
      // Returns a pointer with `^self.A` as it
      // was when the function was called.
      -> Optional(T ^self.A *)
      // After this call, `^self.A` is empty.
      [[write(^self), clear(^self.A)]] {
    returned var saved_p: auto = ~self.p;
    self.p.Clear();
    return var;
  }

  // Called like `dest.MoveFrom(~src);`.
  fn MoveFrom[ref self: Self](var src: Self)
      [[free(^self.A), assign(^self.A, ^src.A)]] {
    if .Some(let p2: T ^self.A *) = self.p {
      Allocator.Release(p2);
    }
    self.p = src.Release();
  }
}
```

&nbsp;

However, when used in a data structure, what is instead needed is an external
alias set that specifies a single set that is a superset of `^self.A` as it
varies, specified explicitly. When used in the body of a function, this
parameter could generally be inferred to be the union of `^self.A` across all
the points of its lifetime. Two possible approaches:

&nbsp;

-   There are two separate named alias sets: a fixed external one with the union
    of all places ever referenced, and a changing linked one that specifies the
    subset that can be referenced at this point.

```
class UniquePtr(T:! type, ^Union: T) {
  var ^FlowSensitive < Union;
  ...
```

&nbsp;

-   There is a single named external alias set, but the compiler tracks both
    aspects under that one name. An argument may optionally be supplied when
    forming the type, and if so that means the fixed union of places that are
    ever referenced. The subset that can be referenced at this point is always
    flow sensitive. References to the name in effects always mean the
    flow-sensitive part. On a function boundary, the callee's value for the
    argument is the caller's flow sensitive part unioned with any changes that
    are indicated by the function's effects, assuming those are allowed by the
    caller's union alias set. The details seem tricky here, but it also seems
    like a more promising approach to me.

&nbsp;

```
class UniquePtr(T:! type, ^A: T) {
  private var p: Optional(T ^A *);

  fn HasValue[self: Self]() -> bool;

  // QUESTION: Does the returned pointer type use ^A.current or ^A.union?
  fn Get[self: Self]() -> T ^A *;

  // frees current ^A
  fn destroy[self: Self]() [[free(^A)]] {
    if .Some(let p2: T ^A *) = self.p {
      Allocator.Release(p2);
    }
  }

  // Requires `^A.union` contains `^*p` (adding ^*p if
  // ^A.union is being determined automatically).
  // FIXME: Need `^*p` disjoint from `^A.current`.
  fn Reset[ref self: Self](p: T *)
      // After this call, the original `^A.current`
      // is deallocated, and `^A.current` is replaced
      // with `^*p`.
      [[free(^A), assign(^A, ^*p)]] {
    if .Some(let p2: T ^A *) = self.p {
      Allocator.Release(p2);
    }
    self.p = p;
  }

  fn Release[ref self: Self]()
      // Uses `^A.current` as it
      // was when the function was called.
      -> Optional(T ^A *)
      // After this call, `^A.current` is empty.
      [[write(^self), clear(^A)]] {
    returned var saved_p: auto = ~self.p;
    self.p.Clear();
    return var;
  }

  // Called like `dest.MoveFrom(~src);`.
  // Uses ^A.current and ^B.current.
  // Requires ^A.union contains ^B.current (adding ^B.current if
  // ^A.union is being determined automatically).
  fn MoveFrom[ref self: Self](var src: UniquePtr(T, ^B))
      [[free(^A), assign(^A, ^B)]] {
    if .Some(let p2: T ^A *) = self.p {
      Allocator.Release(p2);
    }
    self.p = src.Release();
  }
}
```

&nbsp;

Observations:

-   `^A` is no longer under `^self`.
-   This assumes we always want to be minimizing alias sets. This may not be the
    case if the alias set is used in a position with different variance.
-   We have some new effects:
    -   `assign(^A, ^B)`: set `^A` after the call to the value held by `^B`
        when the call was initiated (when `^B` is `^*p` that means the single
        place `p` is pointing to when the function is called).
    -   `clear(^A)`: `^A` is set to empty after the call.
    -   (More would likely be needed)

### **Narrowing effects constraints on interfaces**

FIXME: Types passed to this function are expected to have narrower effects than
would otherwise be specified by the interface. For example, assignment to
objects with the argument type does not invalidate as much as the interface
would by default.

### **Safety rules**

-   The net effects of the operations performed in the body of a function,
    including the effects of any calls, must be reflected in the annotation of
    the function's declaration.
    -   In the case of a disjoint union form return, effects may be on an
        alternative instead of the whole return if that effect only occurs on
        the code paths that return that alternative.
        -   These "predicated effects" are useful for modelling effects that
            only happen on the success path or only on the failure path. For
            example, if you follow the pattern in
            [Reserve First](https://matklad.github.io/2025/08/16/reserve-first.html),
            then invalidation of existing pointers only occurs in the
            success path.
    -   The net effects on a place are reflected on any overlapping place, as
        described in [the alias sets section](#alias-sets).
-   Operations on places must not produce errors, as described in
    [the place section](#place).
-   There must not be any writes to an object that is bound to a value with a
    non-copying value representation. In this example:

```
fn F(v: C, p: D*, q: E*) [[write(^*p)]]
```

The caller of `F` must prove that `^*p` does not overlap `^v`. Note that since
there are no writes through `q`, unlike `p`, the caller isn't required to prove
that `^*q` and `^v` are disjoint.

-   **QUESTION**: Does this mean we can do without `const` on types? Would mean
    a significant translation between C++ and Carbon code.
    -   This may be a substitute for `const` on parameters, not as clearly for
        `const` on returns. Example: `StringPiece` wants to return
        `const char *`, to constrain what the caller can do, not anything
        about the effects of `StringPiece` methods themselves.
-   The place of any local `var` (including `var` parameters) going out of scope
    is invalidated as if calling a function with a `[[free(`...`)]]` effect.
    -   Combined with the next rule, this implies that no earlier
        `[[free(`...`)]]` effect can apply to them.
-   There must be no use of a pointer to a place that has been invalidated by a
    `[[free(`...`)]]` or `[[revoke(`...`)]]` effect.
    -   Note: moving from a place does not invalidate pointers to that place.
        Those pointers may continue to be used as long as the place is
        reinitialized before any operations like read or write that require
        the place to be formed. If we didn't want this, we could potentially
        merge the `free` and `moved_from` effects.
    -   The difference between `free` and `revoke` is whether places in the
        alias set can be accessed later after rederiving a reference into
        it.&nbsp;
-   A returned new disjoint alias set, such as from `fn F() -> T ^ *`, merges
    with the first alias set it is assigned to in that code path.
    -   Merging two new disjoint alias sets gives another single new disjoint
        alias set.
    -   The result of merging won't be a singleton.
    -   After merging, that pointer is only usable with alias sets that
        overlap the merged alias set.
-   A function implementing an API must have narrower effects than the API:
    -   An `impl` of an interface must have narrower effects on methods than
        the corresponding interface methods.
    -   An `override` of a method in a derived class must have narrower
        effects than the declared effects of the overridden method in the base
        class.
    -   But removing an "init" effect is not narrowing, though\! (On the other
        hand, "move\_from" on the API can be removed or changed to "init" on
        the implementation.)
-   If moving from an object with linked alias sets
    (`class`...`{ var ^A;`...`}`), the objects in that linked alias may be
    transferred to the corresponding linked alias set of the destination.

&nbsp;

QUESTION: Can we prevent effects on private members of a class from spreading
virally?

-   A method on a class needs to include effects on private members. For
    example, the caller could be another private method that needs to observe
    those effects.
-   Any alias sets in the return type of a public method should be considered
    public, and should give a public name for those alias sets so that callers
    can write the return type (mentioned in examples below).
-   What about a private method calling a public method of another class that
    calls a public method of the first class?
    -   Can make a public alias set to aggregate the alias sets of the private
        members. There is a trade off between precision and leaking
        implementation.

&nbsp;

&nbsp;

#### **Thread safety**

-   Can move a pointer to an object to another thread if you invalidate all
    references to it and its member alias sets with a `[[free(^*p + ^*p.any)]]`
    effect. This is analogous to being able to in Rust send an exclusive
    reference to another thread.

&nbsp;

```
class ThreadSafeWorkQueue(Work: type) {
  // Invalidate any pointers to incoming work.
  fn EnqueueWork[ref self: Self](p: Work*)
      [[free(^*p + ^*p.any), write(^self)]];

  // Work removed from the queue has no other references,
  // and can be considered a fresh allocation.
  fn DequeueWork[ref self: Self]() -> Optional(Work ^ *)
      [[write(^self)]];
}
```

&nbsp;

-   TODO: Don't have borrowing to support other thread patterns like structured
    concurrency.
-   Globals: The system as stated makes it straightforward to track writes to
    globals and globally accessible state (as identified by
    [global alias sets](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.c2ii9hd3dfkt)).
-   Atomics and mutex: FIXME

### **Standard interfaces and vocabulary types**

-   `interface AssignWith(T)`:
    [here](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.c6xsbq8yst3y)
-   FIXME: move, destruction
-   `Core.Allocator`:

```
package Core;

class Allocator {
  // These functions return `T ^ *` since they are returning
  // a fresh allocation that doesn't overlap other alias sets.

  fn AllocateCopy[T:! Core.Copy](x: T) -> T ^ *;

  // `AllocateFn` is going to call its `f` parameter in order
  // to initialize the memory it allocates. When it does, it
  // will trigger all of `f`'s effects.
  fn AllocateFn
      [T:! type, E:! Core.Effect,
       FN:! call[val]() -> T [[with(E)]]]
      (f: FN) -> T ^ * [[with(E)]];

  // More general form version:
  fn AllocateFn
      [T:! type, E:! Core.Effect,
       FN:! call() -> T [[with(E)]]]
      (f:? FN) -> T ^ * [[with(E)]];

  // Can't be passed a pointer to a field, since those can't
  // have the `free` effect applied to them.
  fn Release(p: T*) [[free(^*p)]];
}

// Example:
fn AllocateWithMove(var x: Buf(i32)) -> Buf(i32) ^ * {
  return Allocator.AllocateFn(fn => ~x);
}
```

&nbsp;

-   `class Core.Box(T)`:

```
package Core;

class Box(T:! type) {
  // Newly made alias set means not exact same shared fate as `self`.
  // `var` since this is for a particular `self`.
  var ^Elt: T;

  fn Make(x: T) -> Self {
    // Merges the fresh allocation returned by the allocator with
    // `^Elt`.
    return {.p = Allocator.AllocateCopy(x)};
  }

  // Supports deref (returning a reference to *p).

  // Could support copy if `T` is copyable, but would involve an
  // allocation.

  // Non-copy value representation. Could use const pointer/ref
  // representation, but better would be to use a custom representation
  // that is a copy of `self.p` (which is a copy of the data of the Box,
  // but without allocating a new a copy of the data it holds), or maybe
  // better yet use `*p` with `T`'s value representation.

  // Destructive move of the box invalidates references
  // to the box, but not references to what it holds.

  // Swap *does* invalidate references to the contents of the box.
  // FIXME: explain

  // Note: Callers can't deallocate `&self.Get()` since that would mean
  // `self`'s destructor would double-free.
  fn Get[self: Self]() -> ref ^self.Elt T {
    return *p;
  }

  // destruction deallocates `*p`
  fn destroy[ref self: Self]() [[free(^self.Elt)]] {
    Allocator.Release(self.p);
  }

  private var p: T ^self.Elt *;
}
```

&nbsp;

-   `class Core.Buf(T)`:
    [here](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.8jb97adcxd2l)
-   `class Core.Slice(T, ^a)`:
    [here](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.owevg8dcg3st)

&nbsp;

#### **Shared ownership**

-   `class Core.RC(T, ^a)`:

&nbsp;

```
// FIXME: Define this extension.
// Question: Should it be `let` or `var`? Using
// `var` to be consistent with linked alias sets.
var ^DefaultRCAliasSet;

class RC(T:! type, ^A = ^DefaultRCAliasSet) {
  alias S = {.count: i32, .data: T};

  // FIXME: Define this extension to give a type
  // to an alias set. Gives subset of places that
  // could have that type.
  alias ^B = ^(A as S);

  private var p: S ^B *;

  fn Make(x: T) -> Self {
    // Merges the fresh allocation returned by the
    // allocator with `^B`.
    return {.p = Allocator.AllocateCopy(
                     {.count = 1, .data = x})};
  }

  // Note: Callers can't deallocate `&self.Get()`
  // since that has a field alias set.
  fn Get[self: Self]() -> ref ^B.data T {
    return self.p->data;
  }

  fn Clone[self: Self]() -> Self
      [[write(^B.count)]] {
    self.p->count += 1;
    return {.p = self.p};
  }

  // FIXME: Need some unsafe way of saying that we
  // don't invalidate other `RC` objects, just
  // other references, such as returned by `Get`.
  fn destroy[ref self: Self]() [[free(^B)]] {
    self.p->count -= 1;
    if (self.p->count == 0) {
      Allocator.Release(self.p);
    }
  }
}
```

&nbsp;

Note the use of a
[global alias set](https://docs.google.com/document/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit?tab=t.0#bookmark=id.c2ii9hd3dfkt)
as the default for the external alias set parameter. This allows the RC's to be
shared across threads, which suggests that it will need to use atomics and/or
other synchronization, potentially for both the count and the data.

#### **Transfer of ownership**

-   `Core.MoveFromAliasSet`: This takes a pointer with an alias set, and returns
    the same pointer with a "freshly allocated" alias set. Afterward, the result
    may be assigned to a pointer with any other alias set, which is useful for
    transferring ownership of a pointer to another object.

```
package Core;

// This may be unsafe, but it is sound because there
// are no other pointers to *p used after this call.

fn MoveFromAliasSet(p: T*) -> T ^ * [[free(^*p, ^*p.linked)]] {
  return p;
}
```

&nbsp;

&nbsp;

## **Examples**

Going through the examples from
[Carbon Language - Temporal memory safety (2025 summit)](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0):

&nbsp;

```
fn ReturnDangling[^new]() -> i32 ^new * {
  var i: i32 = 1;
  // Sets `^new` to `^i`.
  return &i;
  // ERROR: return value `&i` is invalidated by
  // `[[free(^i)]]` effect triggered when `^i`
  // goes out of scope.
}

fn ReturnSneakierOkay(b: Core.Box(i32))
    -> const i32 ^b.Elt * {
  // Okay. Returns a pointer from inside the `b` value
  // which outlives this function.
  return &*b;
}


fn ReturnSneakierDangling(var b: Core.Box(i32))
    -> const i32 ^b.Elt * {
  return &*b;
  // ERROR: ^b and ^b.Elt are invalidated by
  // `[[free(^b, ^b.Elt)]]` effect triggered by
  // `Core.Box`'s destructor when `b` goes out of
  // scope.
}
```

&nbsp;

&nbsp;

```
class Scope {
  var id: i32;
}

class Context {
  private var scopes: Core.Buf(Scope);
  // Expose linked alias set from private field publicly.
  alias ^ScopesGroup = ^scopes.Elts;

  // For the GoodWork example, Scopes are owned by the Context.
  // Good that `ScopesGroup` is public for this, since callers
  // will be able to get address to get a pointer with `ScopesGroup`
  // in its type.
  // Generally: alias sets mentioned in returns of public functions
  // should be public.
  fn GetExistingParentScope[ref self: Self]() -> ref ^self.ScopesGroup Scope;
  fn GetExistingGlobalScope[ref self: Self]() -> ref ^self.ScopesGroup Scope;

  // Maybe should be `write(^self)` since `scopes` is private.
  // Leaving as `write(^self.scopes)` since this function may
  // also be called by something with private access and cares
  // about knowing the more specific information. Expectation
  // is this is not leaking private details to the caller, except
  // what code is safe, what pointers are invalidated.
  fn DeleteScopes[ref self: Self]()
      [[write(^self.scopes), free(^self.ScopesGroup)]];

  fn UseParent[self: Self]() -> bool;

  // For other examples, Context creates new Scopes.
  fn MakeNewParentScope[self: Self]() -> Scope;
  fn MakeNewGlobalScope[self: Self]() -> Scope;
}

class Work(^A) {
  // These pointers may alias. Work must not outlive either of them, but the Context
  // may live longer than Scope (or the other way around).
  var context: Context ^A *;
  var scope: const Scope ^A *;

  fn Go[self: Self]() [[write(^*self.context), ...]];
}

// The `scope` pointees can be reachable from `context` (so the pointers alias
// `context`).
//
// The returned struct contains aliasing pointers with independent lifetimes.
fn MakeWork(
    ref context: Context,
    ref parent: const Scope,
    ref global: const Scope)
    // Could also be -> Work(^default) {
    -> Work(^context + ^parent + ^global) {
  if (context.UseParent()) {
    return { .context: &context, .scope: &parent };
  } else {
    return { .context: &context, .scope: &global };
  }
}

fn DeleteBadWork(ref context: Context)
    -> Work(^context + ^context.ScopesGroup) {
  // Returns a value of a Scope object inside `context`.

  // implicitly let ref ^context.ScopesGroup parent: ...
  let ref parent: const Scope = context.GetExistingParentScope();
  let ref global: const Scope = context.GetExistingGlobalScope();
  // `work` contains aliasing `scope` and `context` pointers.
  // Both `context` and `scope` have a lifetime related to the incoming `context` and
  // can outlive any locals in this function.
  // Note `parent` and `global` alias with `context` here.
  let work: auto = MakeWork(ref context, ref parent, ref global);
  // let work: Work(^context + ^context.ScopesGroup)
  //     = MakeWork(ref context, ref parent, ref global);
  // Maybe we want `Work(^auto)`?
  // Different from `Work(^inferred)` where it could change in a flow-
  // sensitive way through the course of the body.

  // Invalidates `parent` and `global`, which invalidates `work.scope`.
  context.DeleteScopes();
  // BAD! The return contains the `scope` pointer which is invalidated.
  // Error: use of invalidated object / alias set.
  return work;
}

// Won't be legal no matter what we put in for the `???`.
fn LocalBadWork(ref context: Context) -> Work(^context + ???) {
  // Initializes a new Scope object.
  var parent: Scope = context->MakeNewParentScope();
  var global: Scope = context->MakeNewGlobalScope();
  // While the `context` in `work` can outlive our local scopes, the `scope` pointer
  // can not.
  let work: Work(^context + ^parent + ^global)
      = MakeWork(ref context, ref parent, ref global);
  // BAD! The return contains the `scope` pointer outliving `parent` and `global`.
  return work;
  // `parent` and `global` go out of scope, triggering a
  // `free` effect, invalidating `work`.
}
```

&nbsp;

Different errors from mismatching alias sets.

```
class DoubleBoxBadDestroy(T:! type) {
  var ^EltP: T;
  var ^EltQ: T;

  private var p: T ^EltP *;
  private var q: T ^EltQ *;

  fn Get[self: Self]() -> ref ^self.EltP T {
    return *p;
  }

  // This does not invalidate references to the return of `Get`
  // even though it should.
  fn destroy[ref self: Self]() [[free(^self.EltQ)]] {
    // Generates effect `[[free(^self.EltP)]]` which
    // doesn't match effect on `destroy`.
    Allocator.Release(self.p);
  }
}

class DoubleBoxBadGet(T:! type) {
  var ^EltP: T;
  var ^EltQ: T;

  private var p: T ^EltP *;
  private var q: T ^EltQ *;

  fn Get[self: Self]() -> ref ^self.EltP T {
    // Type mismatch `*q` has alias set `^self.EltQ`
    // which is not included in returned alias set.
    return *q;
  }

  // This does not invalidate references to the return of `Get`
  // even though it should.
  fn destroy[ref self: Self]() [[free(^self.EltQ)]] {
    Allocator.Release(self.q);
  }
}
```

&nbsp;

Allocation example:

```
// Also allowed:
// fn MakeFoo() -> Foo ^ * {
// fn MakeFoo[^new]() -> Foo ^new * {
fn MakeFoo[^new: Foo]() -> Foo ^new * {
  // ^*p is set to a new disjoint alias set.
  var p: Foo* = Allocator.AllocateCopy({} as Foo);
  p->x = ...;
  p->y = ...;
  // ^new is set to ^*p
  return p;
}

```

&nbsp;

Can mix external and linked alias sets:

```
class C(^Q) {
  var ^P;
  alias ^R = ^P + ^Q;
  fn ... -> i32 ^self.R *;
}

class D(^Q) {
  var ^P;
  fn ... -> i32 ^self.P + ^Q *;
}
```

&nbsp;

Safely wrap an unsafe function

```
// FIXME: how do we mark functions as unsafe?
// Meaning here is there are unstated effects.
fn U(p: i32*, i: i32) [[unsafe]];

// These functions describe the particular effects
// you get for specific `i` argument values.

fn SafeWrapper1(p: i32*) [[write(^*p)]] {
  U(p, 1);
}

fn SafeWrapper2(p: i32*) [[free(^*p)]] {
  U(p, 2);
}
```

&nbsp;

```
class C1 {
  var x: i32;
}

fn F1(ref c1: C1) [[write(^c1.x)]] {
  c1.x = 1;
}

class C2(^A: i32) {
  var p: i32 ^A *;
}

// Note: `*cp.2` is not an alias for `^A`, we only introduce the
// name `^*p` for a parameter `p: T*`.
fn F2[^A](c2: C2(^A)) [[write(^A)]] {
  *c2.p = 1;
}

fn G2[^A](c2: C2(^A), p2: i32 ^A *) [[write(^c2.p)]] {
  c2.p = p2;
}

class C3 {
  var ^A: i32;
  var p: i32* ^A *;
}

fn F3(c3: C2) [[write(^c3.A)]] {
  *c2.p = 1;
}
```

&nbsp;

&nbsp;

&nbsp;

```
fn G(ref ^ x: i32, ref ^ y: i32) {
  //...
}

// Without another parameter, this is equivalent to:
// fn F(ref x: Buf(i32), ref y: i32) {
fn F[^S](ref ^S x: Buf(i32), ref ^S y: i32) {
  // Don't know that x[0], which is in `^x.Elts`, is dijoint from `y` in `^S`.
  // Forbidden
  G(x[0], y);
}

var x: Buf(i32);
// Allowed
F(x, x[0]);

// the ^ here on ref ^ y means y needs to be disjoint from
// `^x` and `^x.any`.
fn F2(ref x: Buf(i32), ref ^ y: i32) {
  // Allowed
  G(x[0], y);
}

```

&nbsp;

Globals

```
var x: i32 = 0;


fn F() [[write(^x)]] {
  x = 1;
}
```

&nbsp;

&nbsp;

### **Transfer of ownership**

`std::unique_ptr` equivalent with a `reset`:

```
// Try 1, with ^A parameter
class UniquePtr(T:! type, ^A: T) {
  var p: Optional(T ^A *);

  fn destroy[self: Self]() [[free(^A)]] {
    if .Some(let p2: T ^A *) = self.p {
      Allocator.Release(p2);
    }
  }

  fn ResetAndRelease[ref self: Self](p: T ^A *)
     -> Optional(T ^A *) {
    returned var saved_p: auto = self.p;
    self.p = p;
    return var;
  }

  fn Release[ref self: Self]()
      -> Optional(T ^A *) {
    returned var saved_p: auto = ~self.p;
    self.p = .None;
    return var;
  }

  fn Reset[ref self: Self](p: T ^A *) [[free(^A)]] {
    if .Some(let p2: T ^A *) = self.p {
      Allocator.Release(p2);
    }
    self.p = p;
  }

  // PROBLEM: if we have two `UniquePtr(T)`, could pass
  // ownership of an object between them, but the first one
  // that is destroyed invalidates the other.
  fn ResetFixed[ref self: Self](p: T ^A *) {
    Assert(not self.p.HasValue());
    self.p = p;
  }
}

// Try 2, with linked ^A
class UniquePtr(T:! type) {
  var ^A: T;
  var p: Optional(T ^A *);

  fn destroy[self: Self]() [[free(^self.A)]] {
    if .Some(let p2: T ^self.A *) = self.p {
      Allocator.Release(p2);
    }
  }

  fn ResetAndRelease[ref self: Self](p: T ^self.A *)
     -> Optional(T ^self.A *) {
    returned var saved_p: auto = self.p;
    self.p = p;
    return var;
  }

  fn Release[ref self: Self]()
      -> Optional(T ^self.A *) {
    returned var saved_p: auto = ~self.p;
    self.p = .None;
    return var;
  }

  // PROBLEM: Invalidated itself, along with everything using ^A.
  fn Reset[ref self: Self](p: T ^self.A *) [[free(^self.A)]] {
    if .Some(let p2: T ^A *) = self.p {
      Allocator.Release(p2);
    }
    // PROBLEM: `p` invalidated by the above Allocator.Release.
    self.p = p;
  }

  fn ResetFixed[ref self: Self](p: T ^self.A *) {
    Assert(not self.p.HasValue());
    self.p = p;
  }

  // This takes ownership of `p`.
  //
  // Note: Guaranteed by the effect, the pointee must not be released by the
  // caller. This implies `p` can not be owned by a `UniquePtr`. The caller
  // must not hold any other pointers to `*p`.
  fn ResetUsefulFixed[ref self: Self](p: T*) [[free(^self.A + ^*p)]] {
    if .Some(let p2: T ^A *) = self.p2 {
      DebugAssert(p != p2);
      Allocator.Release(p2);
    }
    // This needs to assign a pointer to one alias set into a pointer to
    // another alias set.
    //
    // Note: The caller has no other pointers to `*p`, as given by the free
    // effect on the return, so we can assign the pointee to a new linked alias
    // set.
    self.p = Core.MoveFromAliasSet(p);
  }
}

```

&nbsp;

OBSERVATION: `Core.MoveFromAliasSet` works by taking a `free` effect on the
parameter. With that effect, we gain the ability to treat it as a freshly
allocated pointer. We could similarly perform other operations that would
require exclusive access, like send it to another thread in a work queue.

## **Rationale**

FIXME: How does this proposal effectively advance Carbon's goals? Rather than
re-stating the full motivation, this should connect that motivation back to
Carbon's stated goals and principles. This may evolve during review. Use links
to appropriate goals and/or principles.

## **Alternatives considered**

FIXME: summit Rust-like type capability model with aliasing pointers in addition
to exclusive and shared pointers.

### **Built-in `^new` for returning new allocations instead of implicit alias sets**

Perhaps we would use a built-in `^new` to refer to newly allocated memory that
doesn't alias anything else?

```
class Allocator {
  // ^new acts like an empty alias set, so that pointer can
  // be converted to any other T*.
  fn AllocateCopy[T:! Core.Copy](x: T) -> T ^new *;

  fn Release(p: T*) [[free(^*p)]];
}

// Okay, but worrisome
fn MakeFoo() -> Foo ^new * {
  var p: Foo* = Allocator.AllocateCopy({} as Foo);
  p->x = ...;
  p->y = ...;
  return p;
}

// Concern: Do these two pointers alias each other?
fn Make2Foo() -> (Foo ^new *, Foo ^new *) {
  var p: Foo* = Allocator.AllocateCopy({} as Foo);
  var q: Foo* = Allocator.AllocateCopy({} as Foo);
  p->x = ...;
  p->y = ...;
  if (...) {
    return (p, q);
  } else {
    return (q, p);
  }
}
```

Problem: no control over when two `^new` are aliasing. Either they are all
aliasing or never aliasing.

&nbsp;

Better: implicit alias set parameters. These represent an alias set in the
caller that is being initialized to a new alias set that is disjoint from all
other alias sets. It is considered a singleton only in the case that a single
returned pointer uses it.

```
class Allocator {
  fn AllocateCopy[T:! Core.Copy, ^new](x: T) -> T ^new *;
  fn Release(p: T*) [[free(^*p)]];
}

fn MakeFoo[^new]() -> Foo ^new * {
  var p: Foo* = Allocator.AllocateCopy({} as Foo);
  p->x = ...;
  p->y = ...;
  return p;
}

// `^new1` and `^new2` are new alias sets that are disjoint from
// all other alias sets.
fn Make2Foo[^new1, ^new2]()
    -> (Foo ^new1 *, Foo ^new2 *) {
  // `^*p` is a new alias set that is disjoint from all other
  // alias sets
  var p: Foo* = Allocator.AllocateCopy({} as Foo);
  // `^*q` is a new alias set that is disjoint from all other
  // alias sets
  var q: Foo* = Allocator.AllocateCopy({} as Foo);

  if (...) {
    // Uses ^new1 = ^*p and ^new2 = ^*q
    return (p, q);
  } else {
    // Uses ^new1 = ^*q and ^new2 = ^*p
    return (q, p);
  }
}
```

NOTE: The difference here from the examples returning a pointer to a local is
that there is no invalidation from a `free` effect from the local going out of
scope.

&nbsp;

Nothing is preventing us from leaking these allocations. We _are_ preventing use
after free.

&nbsp;

Observation: could return `T*` from `Allocator.Allocate`, using the default
alias set of `^default`, which is empty in the case where no parameter uses
`^default`. In that case, we could say `^default` refers to a new place that is
disjoint from everything. Better to express this as `T ^ *` since that matches
the meaning of "pointer that doesn't alias anything else," and doesn't depend on
no parameters using `^default`. Doesn't let you `return (p, p)` though, for
which we need this implicit alias set feature.

&nbsp;
