# Safety Unit No. 40: catalog

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and problem**

[Safety unit 19](https://docs.google.com/document/u/0/d/1_RemG4UWRir9K5CchAzBtLfJxHdbBo0D3L80mBNqYzY/edit)
cataloged the effects and place set expressions in the safety design up to that
point, but a lot has changed since then.

## **Place set expressions**

Given

```carbon
fn F(^A ref x: C(^A), p: i32*);
```

-   `^x`: is an _object_ place set, referring to the unique place that was
    passed in to `F` as the `x` argument. See
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.9ybga4jq1jxg).
-   `^A`: is an _abstract_ place set that contains `^x` and the argument to `C`.
    See safety units
    [32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.n1ulgf1y6nlc)
    and 33
    ([a](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.2sk6lizmmvy),
    [b](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.9ybga4jq1jxg)).
-   `^*p`: is the place `p` points to upon entering the function. See safety
    unit
    [30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?pli=1&tab=t.0#heading=h.vyly0fd3q30w)
    and
    [33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.y6303hwbwzrx).
-   `^(x, *p)`: is the union of `^x` and `^*p`. See
    [safety unit 32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.1mynaoopt4o).

&nbsp;

Conversions and subsets

-   `^A.(as T)`: The subset of places in `^A` that have type `T`, along with
    those places that could be dynamically cast to `T` (including base \-\>
    derived conversions, and `dyn Impl` to type implementing `Impl`, see
    [Safety Unit No. 11: type erasure](https://docs.google.com/document/d/1nuNDjDOWhSAsSZ4aWOOYNwwjvDNjG573-1lJ-q0bj8Y/edit?tab=t.0)).
    The result has places of only type `T`.
-   `^A.mutable`: The subset of places in `^A` that are mutable; see
    [safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9).
-   `const ^A`: `^A` converted to `const`, removing write permissions; see
    safety units
    [31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.h5xw2nozmns5)
    and
    [32](https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0#heading=h.f0q58hd8yg8m).

&nbsp;

Members

-   `^A.B`: assuming `^A` is declared as having places of type `T`, the `T.B`
    members of places in place set `^A`.
-   `^A.fields`: places of all fields, transitively, of the places in `^A`.
    These share fate with `^A`. See
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv).
-   `^A.owned`: all places owned by places in `^A` or `^A.fields` (see safety
    units
    [33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv),
    [39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9)).
    This may or may not overlap `^A` and `^A.fields`.
-   `^A.erased_external`:
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.twhilwkuv2j1)
-   `^A.any`:
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.sd3p8tjlroqh);
    the union of:
    -   `^A`
    -   `^A.fields.any`
    -   `^A.owned.any`
    -   `^A.erased_external.any`

&nbsp;

In parameters

-   `^` (in parameters only): means a new disjoint place set; see
    [safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.8jbw7w11h3q)
-   `^any`: means a place set that may overlap other parameter place sets; see
    [safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.ynlktizbt11x)
-   `unsafe owned ^A` (on class parameters): allows a class to treat a parameter
    place set as owned (for example, invalidating it on destruction) without
    invalidating fields typed with that place set; see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).

&nbsp;

In returns \[updated 03-26-2026 removing ^var, ^val, ^permissive, updating
^default\]

-   `^default`: contains the place sets for
    [`ref` parameters](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.q0eaxdeu8dk)
    and
    [external place set type parameters](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.y6303hwbwzrx)
    that were not explicitly placed in an abstract place set, along with all
    `var` and `val` parameters.
    -   Note that `var` parameters cease existing before the return completes,
        but that their `erased_external` and `owned` members can affect the
        output.
    -   Note that the place sets for `val` parameters are immutable and have
        no addresses, so are skipped when used for non-`val` returns, but
        their `erased_external` members will not have the same restrictions.
-   `^any`: means the union of `^X.any` for all the place sets `^X` from the
    parameters; see
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.r0ncm2z1m97a).

&nbsp;

In safety effects:

-   `^return`: Place set of the extended return type; see
    [safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9).

&nbsp;

In general

-   `^none`: the place set with no places. For example,
    `var p: Optional(i32*) = .None;` has `^*p = ^none`.
-   `abstract ^A;` / `abstract ^A`: an initially empty abstract place set
    declared in a scope (or required as a parameter modifier). Non-`abstract`
    place sets cannot convert to `abstract`, and the union of an `abstract`
    place set with any non-`abstract` place set is non-`abstract`; see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#shared-ownership-with-abstract-and-unsafe-owned-place-set-parameters).
-   `^unsafe`: an unsafe place set that is never invalidated, can convert to any
    other place set with `unsafe as`, and cannot be unioned with any place set
    except `^unsafe`; see
    [safety unit 52](safety_52_rc_ref-counted_ownership.md) and
    [decisions/ownership.md](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets).

&nbsp;

Maybe, undecided: \[updated 03-26-2026 removing ^ref\]

-   `^A.external`: union of all external place sets for all types of all places
    in `^A`; see
    [safety unit 33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.qqatpk1z2rvv).
-   `^eternal`: from
    [safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.msr6ez4qn2jh),
    analogous to Rust's `'static`.

## **Types**

-   `MaybeUnformed(T)`: represents a `T` value that has an unformed state and
    may or may not be initialized; see
    [safety unit 26](https://docs.google.com/document/u/0/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit)

## **Effects**

Question: probably a lot of these should be renamed. Suggestions welcome, but
we'll probably get more serious about it once we have a complete set.

&nbsp;

These are modifiers on the return of a function.

&nbsp;

Initialization related, from
[safety unit 26](https://docs.google.com/document/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit?tab=t.0#heading=h.yufyo6myhb5q):

-   `[[init(^A)]]`: the function will definitely initialize all of the places in
    `^A`.
-   `[[move_from(^A)]]`: the function may move from a place in `^A`. QUESTION:
    Rename to `make_unformed` (or `unformed`)?

Invalidation related, from
[safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0):

-   `[[invalidate(^A)]]`: Invalidates pointers to places in `^A`.
-   `[[mix(^A)]]`: Ownership transfer between places in `^A`.
-   `[[move(^A, ^B)]]`: Ownership transfer from `^A.X` to `^B.X` for all owned
    members `X`.

Composition

-   `[[X, Y]]`: the effects of both `[[X]]` and `[[Y]]`.
-   `[[unknown]]`: Broad effects for marking interface methods that shouldn't
    restrict their implementations. Mentioned in safety units
    [14](https://docs.google.com/document/d/1vBgR-1hPExxj5QkqTPBRKIHg6WAY1gH-kfJlx1eGX1g/edit?tab=t.0#heading=h.9saphngcyt3a)
    and
    [39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0).
    Includes:
    -   `[[invalidate(^any)]]` which is equivalent to
        `[[invalidate(^any.mutable.owned)]]`.
    -   possibly also `move_from` of any mutable places of type
        `MaybeUnformed(T)`.

Effect parameters and associated effects, from
[safety unit 53](safety_53_higher-order_functions.md) (concrete syntax still
open; see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#syntax-for-generic-and-restricted-effect-parameters)):

-   `Core.Effect`: type of effect values, used for deduced effect parameters on
    higher-order functions (deduced from `Core.Call`'s extended return type;
    see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#effect-propagation-for-higher-order-functions-effect-parameters-versus-apply_effect))
    and optionally as associated constants on interfaces in place of broad
    `unknown` / `invalidate(^any)` effects (see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#associated-effects-on-interfaces-and-generic-move-invalidation)).
-   Generic (place-parameterized) effect parameters (such as `E(^x)`, with
    `E(^none)` for unnamable locals): support callbacks with free `ref` place
    parameters (see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#generic-place-parameterized-effect-parameters-versus-concrete-place-call-constraints)).
-   Excluded effects on effect parameter types (for example,
    `Core.Effect - invalidate(...)`): restrict callback effects so repeated
    calls do not invalidate `^f.any` or active borrows/spans during body
    checking.
-   Applying an effect parameter (placeholder `effect(E)` or `with_effect(E)`):
    attaches a deduced effect parameter to a `call` constraint or function
    signature.

## **Other safety annotations**

Overlap related, from safety units 30
([may\_overlap](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?pli=1&tab=t.0#heading=h.5m13dst7hf71),
[disjoint](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?pli=1&tab=t.0#heading=h.nbi7t2dpfqsu))
and
[33](https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0#heading=h.xlnfnf2qo5z5):

-   `[[may_overlap(^A, ^B)]]` means `^A` and `^B` may overlap
-   `[[disjoint(^A, ^B)]]` means `^A` and `^B` are disjoint
-   `[[^A <= ^B]]` means `^A` is contained within `^B` (`^A` ⊆ `^B`)

These are modifications to the types of the named place sets, and are not
effects in the same sense as the other annotations that we put in `[[`...`]]`.
In particular, these are not specific to the return and so can't depend on
things like whether an error is generated. We may want to use a different syntax
for them, like putting them in a `where` clause attached to the function instead
of a parameter. Maybe: `fn F(`...`) where ^A <= ^B ->`...?

&nbsp;

Allowing operations on objects with invalidated pointers, from
[safety unit 30](https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0#heading=h.yfvjx5fqy440)
(placeholder names):

-   `[[overwrites(^self, ^A)]]`: this function overwrites all pointers in
    `^self` that point to `^A`, and does not read those pointers beforehand. As
    a result, this function may be called as long as only `^A` has been
    invalidated. After this function is called, the `^self` is valid again.
    -   Alternatively, `self` could be marked as an "`out`" parameter, if we
        had such a thing.
-   `[[ignores(^A)]]`: does not read any pointers pointing to `^A`, and so may
    be called on objects with `^A` pointers even after an `^A` invalidation

Example: Pointer type `^A T*` has an assignment with `[[overwrites(^self, ^A)]]`
and a destructor with `[[ignores(^A)]]`.

&nbsp;

Unclear if this should be an annotation on the type, or a safety effect.
\[UPDATE 2026-04-11\] The type annotation option might look like a
`MaybeInvalid(T)` type that only supports assignment to a valid value, which
would have an effect like `[[init]]` except for about validity rather than
initialization and unformed state. The benefit of the `[[overwrites]]` approach
is that it better supports a type that has only had one pointer invalidated.

&nbsp;
