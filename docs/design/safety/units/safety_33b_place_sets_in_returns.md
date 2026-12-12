# Safety Unit No. 33b: place sets in returns

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

This safety unit covers the place sets in the returns of functions. Parameter
place-set declarations are covered in
[safety unit 33](safety_33_place_set_parameter_declarations.md), and C++ return
translation heuristics are in
[safety unit 44](safety_44_calling_cpp.md#returns).

## **Problem and goals**

We need to define ways to specify the place sets in returns, in addition to
defaults. The defaults are particularly important in C++ since we don't
currently have a way to override those defaults. We also want the defaults to
generally match between C++ and permissive Carbon.

&nbsp;

The one difference from C++ is that we want to support
[const-preserving](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.doe0n8af8b2z)
functions. Since we expect to
[use `const` in the return to mean "always const,"](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.h5xw2nozmns5)
this means the rules for functions returning non-const references are going to
diverge between Carbon and C++.

## **Proposal**

To connect the place sets in the return to the place sets named in the
parameters (or, as future work, globals), we will use a place set expression
that specifies which place set parameters could be referenced, and how. In this
example:

```carbon
interface I { ... }
// `F` could return references to its parameters in a number of ways, `^?`
// is a placeholder for what we select.
fn F[^A, T: I](ref s: Core.Slice(^A i32), t: T, b: Core.Box(T)) -> ^? ref i32;
```

`^s` is a
[place](safety_42_place_terminology.md),
representing the whole object, but we could also use `^b.owned` for places
[owned](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv)
by `b` (`^b.Elt`), or `^s.fields` for the union of the fields of `s`. We exclude
the
[external](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv)
place set of `s`, since that gets its own named place set, in this case `^A`.

### **^x.erased\_external**

However, when a type is symbolic, it might be instantiated with a type that has
external place sets that have no explicit name in the signature. And methods on
that type may have returns that reference those external place sets, which might
then in turn get returned by `F`. To be able to express those places, we
introduce _placeholder_ syntax: `^t.erased_external` is the union of the
external (meaning type parameter) place sets of the places in `t` that can't be
referenced directly as an input since they are erased by generics.
`erased_external` can be appended to any place set expression that contains
places whose root type is symbolic (that is, the name of a symbolic binding
like `T: I`, not a concrete type or a type with a symbolic parameter like
`buf(T)`), as well as any untyped place set `^A`. This includes `^t` in the
example, `^b.Elt`, `^b.owned`, and untyped place sets such as `Core.Rc`'s `^Q`.
When `^A` is untyped, `^A.erased_external` includes all external place sets of
places in `^A`, which ensures `invalidate(^Q.any)` on `Core.Rc` and `Core.Arc`
covers external owners mutated by `T`'s destructor (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)
and
[decisions/ownership.md](../decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany)).
Unlike other external place sets, `erased_external` is included in `^t.any`.

### **^x.any**

This gives a definition of `^x.any` as the union of:

-   `^x`
-   `^x.fields.any`
-   `^x.owned.any`
-   `^x.erased_external.any`

**Future work:** support inheritance, see
[safety unit 36](https://docs.google.com/document/u/0/d/1iIdFpb_B9K9_uyB61PBvbYN-0OU9L06hiVGs3ESRTLs/edit).

&nbsp;

Including `erased_external` allows `^x.any` to include places derived from `x`,
even those that can't be named directly due to generic erasure. This is needed
for being able to check generic code, such as:

```carbon
// Rust: https://rust.godbolt.org/z/de58hYexT

interface I {
  let ^B of i32;
  fn Get(self) -> ^self.B i32*;
}
fn F[T: I](x: T) -> ^x.any i32* {
  // Return type of x.Get() of ^x.(I.B) i32* converts
  // to `^x.any i32*`. `^x.any` includes `^x.erased_external`,
  // which could be needed as the example below shows.
  return x.Get();
}
// in Rust: fn f<'a, T>(x: T) -> &'a i32 where T: 'a
// means: All lifetime parameters of T must outlive 'a.

impl Slice(^A of i32) as I {
  where ^B = ^A;
  fn Get(self) -> ^self.B i32* { return self.ptr; }
}

let s: Slice(^A i32) = ...;
// `s.(I.Get)()` returns a pointer that points into `^A`.
// In `F`, ^x.any includes ^x.erased_external = ^A.
let t: i32* = F(s);
// t points into ^A.
```

&nbsp;

Note that for this to work (type checking passes and is sound) we will need to
require that the associated place set of `I` (namely `^B`) is contained within
its `^self.any` (or arguments to the interface itself, per
[safety unit 35](safety_35_place_set_associated_constants.md)) for all
implementations; see
[safety unit 35: place set associated constants](https://docs.google.com/document/d/1MDeYpubGoyJC0UyK4Dtbuop-iaB5JxDBmgpo1frivAc/edit?tab=t.0).

### **`^default.any` is the default return in Carbon**

`^default.any` is the uniform default return place set across strict Carbon,
permissive Carbon, and C++ (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#default-return-place-set-defaultany-versus-narrow-and-mode-specific-defaults)).

&nbsp;

`^default` includes only "unnamed" place sets — places that are not explicitly
marked as contained in a named place set. Parameters start included in the
return, and once a place set is given an explicit name it is labeled wherever it
is used (or [`^any`](#any) is written to include all parameter place sets in the
return).

### **Type parameters and `ref` returns**

The place set of a `ref` return or a place set parameter to a type in the
return excludes the place sets of value and `var` parameters:

-   values don't have addresses, and so they may only be used with
    [value returns](#value-returns)
-   `var` places are destroyed at the end of the function, and so are not in any
    return place set (though `^x` is included in `^default` for parameters per
    [safety unit 33](safety_33_place_set_parameter_declarations.md))

&nbsp;

In both cases, the default return of `^default.any` could reference the external
place sets of those arguments, including those that are erased by generics, as
in the example at
[the beginning of this section](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.4s2zugz1e33l).
For `var` returns, there is also the possibility of transferring ownership from
the argument to the return (see [safety unit 39](safety_39_ownership.md) and
[decisions/safety_effects.md](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move)).

#### **Example**

In this example:

```carbon
fn F[^A](^A ref x: C, const ^A ref y: C,
         ref z: C, const ref w: C, v: C)
  -> (^A ref C, const ^A ref C, ref i32, const ref i32);
```

-   We first run the
    [deduction rules](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.e4spnwla3ypw)
    to determine that:
    -   `^A` \= `^x` ∪ `^y` \= `^(x, y)`
    -   `^default` \= `^z` ∪ `^w` ∪ `^v` \= `^(z, w, v)`
-   The `^A ref` return references `^(x, y)`.
-   The `const ^A ref` return references `const ^(x, y)`.
-   The `ref` return references `^((z, w).any, v.erased_external.any)`.
-   The `const ref` return references
    `const ^((z, w).any, v.erased_external.any)`.

&nbsp;

**QUESTION:** I don't think there is a difference between pointers and other
types, or variant and invariant cases. Am I wrong?

### **Always const and preserve const**

For those cases where the return has a `const` modifier or includes a place set
that is
[marked `const` in its introduction](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.2sk6lizmmvy),
the result is always const. Without the `const` modifier or a const place set,
the mutability of the result is determined by the mutability of the place sets
in the caller, so the behavior preserves the caller's const. Note that a mutable
place set in the signature is always mutable in the caller as well, but a
maybe\_const place set in the signature can have different mutability in the
caller. Always const and preserving const behavior is discussed in
[safety unit 31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.gr5ntuur38o1).
To always return a mutable reference from a mutable parameter in a
mixed-mutability signature, name that parameter's place set directly in the
return (as in `F9` below, or `-> ^self.any ref ...`; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)).

&nbsp;

For example:

```carbon
var i: i32 = 0;
let const ref c: i32 = i;

// ^A is const and so return is const.
fn F1[^A const](^A ref x: i32) -> ^A ref i32;
// ✅
let const ref r1: i32 = F1(ref i);
// ❌ let ref invalid1: i32 = F1(ref i);

// Return is marked const and so is const.
fn F2(ref x: i32) -> const ref i32;
fn F3(const ref x: i32) -> const ref i32;
// ✅ ✅
let const ref r2: i32 = F2(ref i);
let const ref r3: i32 = F3(ref i);
// ✅ F2 takes a mutable ref, but F3 can be passed const
let const ref r4: i32 = F3(ref c);
// ❌ let ref invalid2: i32 = F2(ref i);
// ❌ let ref invalid3: i32 = F3(ref i);
// ❌ let ref invalid4: i32 = F3(ref c);

// Mutable argument and mutable return.
fn F5(ref x: i32) -> ref i32;
let ref r5: i32 = F5(ref i);
// Can't pass a `const ref` argument.
// ❌ let ref invalid5: i32 = F5(ref c);
// Same behavior as F5.
fn F5a[^A](^A ref x: i32) -> ^A ref i32;
fn F5b[^A mutable](^A ref x: i32) -> ^A ref i32;

// F6 can't modify `x`, but return is mutable if argument is.
fn F6(const ref x: i32) -> ref i32;
// ✅ mutable argument -> mutable return
let ref r6: i32 = F6(ref i);
// ✅ const argument -> const return
let const ref r7: i32 = F6(ref c);
// ❌ let ref invalid7: i32 = F6(ref c);

// Same behavior as F6 above.
fn F6a[^A](const ^A ref x: i32) -> ^A ref i32;

// `y` must always be mutable, result is mutable if `x` is.
fn F8(const ref x: i32, ref y: i32) -> ref i32;
// ✅ mutable x -> mutable return
let ref r8: i32 = F8(ref i, ref i);
// Can't pass a `const ref` as second argument.
// ❌ let ref invalid8: i32 = F8(ref c, ref c);
// ✅ const x -> const return
let const ref r9: i32 = F8(ref c, ref i);
// ❌ let ref invalid9: i32 = F8(ref c, ref i);

// To always return a mutable reference from `y` instead of const-preserving
// over `^(x, y)`, name `^y` in the return:
fn F9(const ref x: i32, ref y: i32) -> ^y ref i32;
// ✅ mutable return even with const `x`
let ref r10: i32 = F9(ref c, ref i);
```

&nbsp;

### **Value returns**

For `val` returns, in contrast to
[`ref` returns](#type-parameters-and-ref-returns), we don't exclude values from
the default of `^default.any`. The place sets associated with `var` parameters
are still excluded.

&nbsp;

The place sets in a `val` return are immutably borrowed for the lifetime of the
returned value, see
[safety unit 31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?pli=1&tab=t.0#heading=h.am9v0up2kerg).

&nbsp;

Putting `const` on a `val` return is meaningless. **Question:** should it be
invalid? _(Note: [safety unit 32](safety_32_place_set_argument_syntax.md)
states `val` returns should not have an explicit `const` modifier; recorded as
open in
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules).)_

&nbsp;

```carbon
base class C;
// ^default = ^(x, y, z)
// ^y may overlap ^z
// ^x disjoint from ^z
// Return immutably borrows ^(x, y, z).any
fn ValReturn(ref x: C, const ref y: C, z: C) -> val C;
```

&nbsp;

Value returns were
[discussed on 2026-02-10](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?pli=1&tab=t.rqzlfn8r9nep#heading=h.b1zq5ir8exkn).

### **Question: new place set names in return?**

We may want to be able to name the place sets for parts of the return, in order
to reference them from safety effects.
[Safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9)
introduces `^return` in order to express functions transferring ownership from
parameters to the returned initializing expression. However, it is unclear how
this would work if the return has multiple extended types. Perhaps `^return.0`
or `^return.x`?

&nbsp;

An alternative would be to allow a deduced place set that only appears in the
return. Presumably they would be deduced to contain the place the return object
is constructed in. It might be useful to allow them to participate in deduction
using the `<=` overlap note from
[safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.xlnfnf2qo5z5).

### **Existential return place sets**

Carbon will support existential return place sets so functions such as a
`split_at_mut` equivalent can return multiple views or pointers whose place sets
are mutually disjoint while each is contained in an input place set — allowing
callers to treat the returned halves as non-overlapping while still invalidating
both when the parent place set is invalidated, without seeing the callee
definition (see
[2025-11-21](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.gpnogridy9gd),
placeholder sketch
`fn Split(in: Buf(T)) -> (Span(T, ^in.Elts?1), Span(T, ^in.Elts?2))`). This is
distinct from implicitly inventing an unconstrained place set only in a return
(`fn F() -> ^A i32*`), which remains illegal per
[safety unit 34](safety_34_place_set_shortcuts.md).

**Open questions:** Concrete syntax for existential return place sets, and
whether they are also needed for returning pointers to private globals from an
`impl` file beyond `^eternal` and public place-set aliases (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#existential-return-place-sets-for-disjoint-subsets)).

### **^eternal**

The `^eternal` place set would contain only forever immutable objects that will
never be mutated or invalidated. This includes the objects backing global `let`
values, read only memory like string literals, and maybe some immutable leaked
things. Since places in `^eternal` are never going to be invalidated, it is
pretty harmless to include it in a returned const place set.

### **^any**

An `^any` in a return position would include places derived from any of the
input place sets. If the input place sets are `^x`, `^y`, `^z`, then `^any`
should include the union `^(x, y,` ...`).any` — following the same
[return exclusion rules](#type-parameters-and-ref-returns) for `ref` returns:
per the
[2026-02-23 memory safety syntax discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.oj25mux4jt2e),
`-> ^any ref` excludes the value place `^x` of a `val` parameter `x` (while
still including places referenced by `x` such as `^x.erased_external.any`, and
allowing `^any` to overlap `^x` when another `ref` parameter overlaps `^x`;
`val` returns still include `^x`, and unsafe code that returns a reference to a
`val` parameter must write something explicit such as `^(any, x)` or
`^unsafe_any` — see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#erased_external-recursive-any-and-return-mutability-rules)).
We could potentially include some
globals to really lean into the name "any;" for example it would be fine to
include `^eternal` in `const ^any`.

&nbsp;

`^any` is useful in returns because:

-   We have use cases for `^any` in parameters, see
    [safety unit 34](safety_34_place_set_shortcuts.md#any-means-a-possibly-overlapping-place-set-in-parameters).
-   This gives a path to include place sets from parameters that are excluded
    from `^default` due to being given a name, for example to control the
    aliasing between parameters.
