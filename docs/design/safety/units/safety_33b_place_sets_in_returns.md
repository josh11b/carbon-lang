# Safety Unit No. 33b: place sets in returns

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

This safety unit covers the place sets in the returns of functions. It was split
out of
[safety unit 33](https://docs.google.com/document/u/0/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit),
which covers parameters.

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

\[UPDATED 2026-03-06\]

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

`^s` is an
[object place set](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.9ybga4jq1jxg),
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
`buf(T)`). This includes `^t` in the example, but also `^b.Elt` or `^b.owned`.
Unlike other external place sets, `erased_external` is included in `^t.any`.

&nbsp;

**QUESTION** \[2026-03-10\]: Should `^A.erased_external` include all external
place sets if `^A` is untyped?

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
  fn Get(self) -> ^B i32*;
}
fn F[T: I](x: T) -> ^x.any i32* {
  // Return type of x.Get() of ^T.impl(I.B) i32* converts
  // to `^x.any i32*`. `^x.any` includes `^x.erased_external`,
  // which could be needed as the example below shows.
  return x.Get();
}
// in Rust: fn f<'a, T>(x: T) -> &'a i32 where T: 'a
// means: All lifetime parameters of T must outlive 'a.

impl Slice(^A of i32) as I {
  where ^B = ^A;
  fn Get(self) -> ^B i32* { return self.ptr; }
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

\[UPDATED 2026-03-26\]

There was considerable discussion about what the default return should be for
Carbon, and if it should be different for permissive and strict mode. We
preferred having them be the same, so that the meaning of functions was more
consistent, and
[less context sensitive](https://github.com/carbon-language/carbon-lang/blob/trunk/docs/project/principles/low_context_sensitivity.md).
We wanted a
[broad default](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.4z2n2fypvktw)
for a few reasons:

-   It was more often usable in signatures, allowing us to omit the
    specifications in more circumstances. The alternative was more verbose than
    we liked.
-   Broad defaults correspond closer to the meaning C++ programmers have come to
    expect since the return of a C++ function can generally broadly reference
    parameters.
-   If a broad default is acceptable to callers, it can give additional freedom
    to evolve the implementation of the callee without having to update callers.
    This somewhat mitigates the problem with broad defaults, that they encourage
    broader contracts than the implementation requires, potentially requiring
    updates to the contract based on usage rather than feedback from the
    compiler that the contract is too narrow when authoring the definition.

&nbsp;

We have defined `^default` to include only "unnamed" place sets, that is places
that are not explicitly marked as being contained in an abstract place set. The
idea is that parameters start included in the return, but when you give an
explicit name to a place set, the expectation is to label all the positions in
the signature where it is used. If this isn't the desired behavior,
[`^any`](#any) is a terse way to get everything in the return.

&nbsp;

Discussed
[2026-03-03](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb),
[2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe),
2026-03-12
[a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.zg007dlz4pq1)
[b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3)
[c](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo).

### **Type parameters and `ref` returns**

\[UPDATED 2026-03-26\]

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
```

&nbsp;

### **Value returns**

\[UPDATED 2026-03-26\]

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
// ^default = ^(x, y, z) (`^val` was removed on 2026-03-26)
// ^y may overlap ^z
// ^x disjoint from ^z
// Return immutably borrows ^(x, y, z).any
fn ValReturn(ref x: C, const ref y: C, z: C) -> val C;
```

&nbsp;

Value returns were
[discussed on 2026-02-10](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?pli=1&tab=t.rqzlfn8r9nep#heading=h.b1zq5ir8exkn).

### **Question: new place set names in return?**

\[UPDATED 2026-03-26\]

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

### **C++ returns**

This has been moved to
[safety unit 44](https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0),
dedicated to calling C++ functions.

### **^eternal**

\[UPDATED 2026-03-09\]

The `^eternal` place set would contain only forever immutable objects that will
never be mutated or invalidated. This includes the objects backing global `let`
values, read only memory like string literals, and maybe some immutable leaked
things. Since places in `^eternal` are never going to be invalidated, it is
pretty harmless to include it in a returned const place set. `^eternal` would
have been a plausible default for strict Carbon in the
[narrow defaults option](#option-narrow-defaults).

### **^any**

\[UPDATED 2026-03-13\]

An `^any` in a return position would include places derived from any of the
input place sets. If the input place sets are `^x`, `^y`, `^z`, then `^any`
should include the union `^(x, y,` ...`).any`. We could potentially include some
globals to really lean into the name "any;" for example it would be fine to
include `^eternal` in `const ^any`. `^any` was an alternative default
considered, a particularly broad choice for
[the broad defaults option](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.4z2n2fypvktw),
which would have been relatively easy to explain, but didn't match the principle
that if you mark a place set explicitly, you should mark all places where it
could be used, and so should not be included in the default.

&nbsp;

\[UPDATED 2026-03-26\]

This is both because:

-   We have use cases for `^any` in parameters, see
    [safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.ynlktizbt11x).
-   This gives a path to include place sets from parameters that are excluded
    from `^default` due to being given a name, for example to control the
    aliasing between parameters.

## **Alternatives considered**

\[UPDATED 2026-03-31\]

We considered different possibilities for the default place set in returns in
discussions on
[2026-03-03](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb),
[2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe),
and 2026-03-12
([a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.zg007dlz4pq1),
[b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3),
[c](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo)),
[\#safety starting on 2026-03-13](https://discord.com/channels/655572317891461132/708431848715452476/1482182671047065802),
[2026-03-16](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f).

### **Option: narrow defaults**

One category of alternatives we considered was to have returns by default
narrowly reference parameters. With narrow defaults, we would generally allow
sequences of C++ calls that are allowed in C++, because there wouldn't be any
assumed aliasing causing invalidations. Instead of a broad guess as to what the
C++ return might reference, we would take the stance that the aliasing
information is not known and so not modelled at all. Note that even the broad
default that we decided on may not model everything the return could reference
(for example, globals), so even that broad default could be misleading.

&nbsp;

With narrow defaults we would relax checking of the aliasing of _returns in
callee definitions_ in permissive mode, dual to broad defaults where instead the
checking of _callers_ is relaxed in permissive. This carries how we are not able
to check definitions of C++ functions into permissive mode. We would have the
choice of whether to mark calls to these functions from strict Carbon as unsafe
in the source code.

&nbsp;

The two big benefits of this approach are:

-   We can give errors indicating how the signature of a function needs to be
    expanded from checking the function's definition. This will create a natural
    path to giving functions the strongest contract they can support. Giving
    each function its strongest contract, starting from the leaves of the call
    tree, is a greedy algorithm that is most likely to get the code to checked
    memory safety, in the fewest steps.
    -   We decided that the broad default we chose would have the benefit of
        sometimes being good enough that it didn't need to be overridden at
        all. We also thought our desired target was not the strongest
        contract, but a broader contract that would allow some freedom to
        evolve the implementation.
-   It gives a clear strategy for incrementally migrating code to safety.
    Modifying a function in permissive Carbon to mark more of the return
    aliasing immediately improves the checking of its callers. And once the
    function and the functions it calls are updated, the compiler can say that
    it is ready to be moved to strict Carbon to prevent backsliding.
    -   This was not a complete story, though, due to some checking being
        disabled in permissive mode regardless.

&nbsp;

The most noticeable downside of the narrow approach is more function annotation
is required in strict Carbon, due to the default being rarely, if ever, usable.
This means our strictly checked code is less ergonomic, which is in conflict
with our goal to get all code to strict Carbon.

&nbsp;

We instead chose a broad default used consistently in C++, permissive, and
strict Carbon _(except C++ non-const reference and pointer returns exclude
`const` parameters; see above and
[safety unit 44](safety_44_calling_cpp.md#returns))_.

&nbsp;

One benefit of broad defaults is they are more likely to be usable without being
overridden. This can be because they are a good approximation of the actual
contract for a subset of functions, or because callers happen not to need the
strongest contract in practice. The ergonomic benefits of reduced verbosity in a
number of
[examples in safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.v0m49tz0l8ag),
particularly
[the lifetime elision examples from The Rustonomicon](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.xqymghaafs3c),
were a compelling deciding factor. Having broader returns than is strictly
required was also seen as having a benefit, giving some additional freedom to
evolve the implementation of a function without changing its callers. We
believed it would also match the intuition many get from C++ that returns are
broadly allowed to reference parameters.

&nbsp;

The concern with broad defaults is it will mean that Carbon callers of C++ code
will assume that the returns alias the parameters, which will cause spurious
invalidations of the return. For example, if a temporary is passed to the
function, the returns will be invalidated once that temporary is destroyed,
whether or not the temporary was referenced by the return. This will lead to
code that works in C++ being rejected when moved to Carbon. The workaround for
this is to allow the code for callers in permissive Carbon mode.

&nbsp;

Another concern with broad defaults is that the problems caused by broad
defaults are failures in callers, and are not detected in the checking of the
definition of the callee. This is something we have accepted as necessary since
our goal is not the strictest contract from the definition, but something in
between what the callers and callees require. The hope is that the extra steps
from discovering that a broad return doesn't work from some callers will be
offset by the cases where the broad default doesn't need to be overridden at
all.

### **Option: `^permissive` is the default for C++ and in permissive Carbon**

In a discussion on
[2026-03-12](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3),
we had the idea that by having the default for returns be different in
permissive and strict Carbon, we could plan to perform the incremental adoption
of safety annotations in strict mode instead of permissive mode. The default for
permissive mode would be `^permissive`, which you could opt into using in strict
mode by writing `^permissive` explicitly, for example when first moving the code
from permissive mode. You would replace `^permissive` with the actual contract
in strict mode, and since it was strict mode, that contract would be enforced.

&nbsp;

`^permissive` on a return would have different interpretations when calling the
function and inside the function's definition. `^permissive` would allow broad
aliasing when returning but would be considered to have narrow aliasing for
callers, and so would generally disable checking.

&nbsp;

The most reliable way to ensure that the migration from permissive to strict was
done correctly would be to have no default or a very narrow default in strict
mode. This would lead to verbose contracts in strict mode, which we did not
like. However, having the defaults for permissive Carbon and C++ be
significantly different from strict Carbon would most likely lead to confusion
for code readers. They would have to be aware of the mode context to understand
the meaning of the code. Furthermore, we were a little concerned that
`^permissive` was quite unsafe to use, and would lead to compromising the safety
checking of strict callers without ever marking something "unsafe."

### **Option: C++ and permissive Carbon would default to unsafe place sets**

This option is simple: an `^unsafe` default would be the `void*` of place sets:
any conversion to or from it would be unsafe, but allowed in permissive Carbon
and C++ without being marked. Conversions adding or removing `^unsafe` would
require `unsafe as` in strict Carbon. An `^unsafe` place set has unknown
contents, reflecting that we aren't attempting to model it. The problem is this
would require too much `unsafe` in strict Carbon, when calling C++ or permissive
Carbon. This would end up being boilerplate and would distract from the
situations that would actually merit greater scrutiny.

### **Option: ^volatile default in permissive and C++**

\[UPDATED 2026-03-09\]

A `^volatile` place set would attempt to model what we could safely assume about
a C++ return in the absence of bugs in the C++ code. Specifically, a `^volatile`
pointer may be safely used immediately after a C++ function returns, until some
operation that could possibly invalidate it. Dereferencing the pointer after any
C++ call or any operation that invalidates any place set would be unsafe (though
possibly allowed in permissive mode). Something like this was suggested in a
[discussion on 2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe).

### **Option: ^self\_or\_solo default in permissive and C++**

\[UPDATED 2026-03-09\]

We could match
[the rules for Rust](https://doc.rust-lang.org/nomicon/lifetime-elision.html),
where the default is that returns are derived either from the lifetime of `self`
(if present), or the single input lifetime parameter if there is only one. Rust
has no default if there are multiple input lifetime parameters and none of them
are for `self`. `^self_or_solo.any` might be a compromise for strict Carbon in
the [narrow defaults option](#option-narrow-defaults). By being somewhat
narrow, we retain most of the benefit of compiler enforcement on the transition.
But it is still a default that would be used by functions in strict mode, and
not infrequently since this was chosen by Rust based on their experience with
real code. There is the additional benefit of matching Rust. The downside of
this approach is that it would be something of a semantic discontinuity from
functions in C++.

&nbsp;
