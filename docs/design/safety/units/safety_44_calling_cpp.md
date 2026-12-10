# Safety Unit No. 44: calling C++

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

Note: Gemini helped summarize the discussion notes to author this document.

## **Background**

We have had a number of discussions about how we will heuristically determine
the safety annotations for a C++ function called from Carbon, and when we think
the result is sufficiently conservative to allow calling from strict Carbon
without an unsafe marking:

-   [2026-03-03](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb)
-   [2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe)
-   2026-03-12
    [a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3)
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo)
-   [\#safety Discord discussion starting on 2026-03-13](https://discord.com/channels/655572317891461132/708431848715452476/1482182671047065802)
-   [2026-03-16](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f)
-   [2026-03-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.qfh4u2nj12x6)
-   [2026-03-23](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.2h2cnpxizeba)
-   2026-03-24
    [a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.oi9xrxykij96)
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru)

## **Proposal**

Given a C++ function, how do we call it from Carbon? The idea is that we
translate the C++ function signature into a Carbon one, with heuristics to
determine the safety annotations on the result. This determines the semantics of
calling the function from a Carbon perspective. There are a number of different
aspects of this translation, covered in the following sections.

### **Translating C++ types into Carbon**

Every type in the C++ signature will be translated into a corresponding Carbon
type. We already have some of these defined for vocabulary types: C++'s
`std::string_view` is replaced by Carbon's `str` (`Core.Str`). If no
corresponding Carbon type exists, one will be synthesized by the compiler:

-   First, the compiler recursively looks up Carbon types for all fields.
    -   This will eventually terminate, since we have Carbon translations of
        all primitive types.
-   Once this is done, if any of the fields have external place-set parameters,
    then a single place-set parameter is added to the translated Carbon type of
    the containing class. All fields with external place-set parameters use that
    as the argument.
-   A type can have a pointer but no place-set parameters if the pointer is
    owning (for example, `std::string` or `std::unique_ptr`).

&nbsp;

The `this` pointer implicitly passed to C++ methods is translated to a `ref
self` parameter. This means it is treated like a reference, not a pointer, for
purposes of [determining whether the signature is safe](#safe-c-signatures).

&nbsp;

Examples:

-   This C++ class:

```c
class C {
 public:
  std::vector<int> v;
  std::string s;
  std::unique_ptr<int> u;
};
```

  is translated into this Carbon class:

```carbon
class Cpp.C {
  var v: Cpp.std.vector(i32);
  var s: Cpp.std.string;
  var u: Cpp.std.unique_ptr(i32);
}
```

Since all the fields are owning types, no place-set parameter is needed on the
Carbon type.

&nbsp;

-   This C++ class:

```c
class D {
 public:
  int* p;
  int* q;
  const int* r;
};
```

  is translated into this Carbon class:

```carbon
class Cpp.D(^A of i32) {
  var p: Core.Optional(^A i32*);
  var q: Core.Optional(^A i32*);
  var r: Core.Optional(const ^A i32*);
}
```

Since `D` has non-owning pointers, the Carbon type has a place-set parameter,
and it is used for all the place-set arguments of the fields. Since all the
fields happen to be pointers to the same type `i32`, the place set `^A` also has
that type. Per proposal #6357, unannotated C++ `T*` and `const T*` translate to
nullable `Core.Optional(T*)` and `Core.Optional(const T*)` in Carbon, while
pointers annotated `_Nonnull` translate directly to non-null `T*` and
`const T*`.

&nbsp;

Reference types are translated into `ref` extended types in Carbon, with the
exception that `const` reference parameters may be translated into value
parameters, according to
[safety unit 38](https://docs.google.com/document/u/0/d/19NO1pBXB8VUFb6kO08qssE6RkuW84SzLU8WjWT91mEg/edit)
(see
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters)).
\[UPDATE 2026-03-30\] **QUESTION:** Alternatively we could say that functions
returning a const reference may be assumed to return a const reference into one
of the const ref parameters, and so they should not be transformed into `val`
parameters?

&nbsp;

**QUESTION:** What about rvalue reference (`&&`) parameters? \[UPDATE
2026-03-29\] ~~Do those become `var` parameters?~~ Do they become reference
(`ref`) parameters with a `[[move_from]]` effect? _(Per the
[2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
Carbon will need non-destructive move in addition to destructive move for C++
interop: well-known types such as `std::unique_ptr` can be given Carbon
semantics, while the long tail of C++ types retains C++ non-destructive move
semantics until migrated to Carbon; see
[decisions/initialization.md](../decisions/initialization.md#non-destructive-move-alongside-destructive-move-for-c-interop).)_

#### **Future work: developer-defined translations of C++ types**

We will need some mechanism for developers to define how their C++ types are
translated into Carbon types. This is needed so they may be given Carbon safety
annotations, including defining which pointer members are owning, and which need
an external place-set parameter added to the type. We already have the `adapt`
mechanism for defining a compatible Carbon type. However, that is only
applicable when we can determine the arguments to the Carbon type from the
arguments to the C++ type. We need another mechanism to support the case where
the Carbon type has additional external place-set parameters due to containing
non-owning pointers. For this, we will need an `unsafe adapt`. For example:

&nbsp;

```carbon
class Str(^A of char) {
  // `unsafe` required here since `Cpp.std.string_view`
  // doesn't use ^A parameter to `Str`.
  unsafe adapt Cpp.std.string_view(^A);
}
```

(Note: this uses `Str` and `std::string_view` only to illustrate `unsafe adapt`
with an external place-set parameter; per proposal #6177, `std::string_view`
maps directly to `Core.Str` as an ABI-level alias.)

&nbsp;

Once the Carbon adapter type is defined, we will also need some mechanism to
mark it as how to translate the adapted C++ type. The main concern here is how
to do this coherently.

&nbsp;

This was discussed on
[2026-02-02](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.mfbayrpy9oib),
[2026-03-23](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.2h2cnpxizeba),
and
[2026-03-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.oi9xrxykij96).

&nbsp;

This type translation is also needed for reasons beyond safety. We will need the
ability to define idiomatic Carbon APIs for C++ types before those types have
been migrated to Carbon, along with `impl`s of Carbon interfaces.

&nbsp;

\[UPDATE 2026-04-01\]

For C++ types with public fields, we may want a syntax for attaching place sets
to the types of those fields. For example, perhaps this C++ class:

```c
class C {
 public:
  int x;
  int y;
  int* p1;
  int* p2;
};
```

would be wrapped with a Carbon type using a `{`...`}` block at the end of an
`adapt` declaration:

```carbon
class CWrapped(^A of i32) {
  unsafe adapt Cpp.C {
    var p1: Core.Optional(^(x,y) i32*);
    var p2: Core.Optional(^A i32*);
  }
}
```

Note that since we are specifying place sets, this requires `unsafe` before
`adapt`.

### **Parameter aliasing**

As a heuristic, we will use the "shared XOR mutable" rule from Rust:

-   `const&` parameters overlapping is fine.
-   mutable reference parameters must be disjoint from each other and from
    `const` parameters.

&nbsp;

For example, this C++ code:

```c
auto F(const C& a, const C& b, C& x, C& y) -> void;
```

is translated to:

```carbon
fn Cpp.F(a: Cpp.C, b: Cpp.C, ^ ref x: Cpp.C, ^ ref y: Cpp.C);
```

_(Unannotated `const&` parameters in functions not returning `const&` or
`const*` map to Carbon value parameters per
[safety unit 38](safety_38_cpp_const_params.md); see
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters).)_

(The `^` to mean disjoint is from
[safety unit 34](https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0#heading=h.8jbw7w11h3q).)

&nbsp;

We do want to allow some aliasing, since aliasing is common enough in C++, and
we don't want to introduce too many obstacles to using C++ functions from
Carbon. However the specific rules here are just a guess about what won't
violate the expectations of C++ code. Note that these aliasing restrictions are
ignored in permissive mode.

### **Returns**

We generally want the behavior of C++ returns to match the defaults for Carbon
returns. Since C++ signatures will not have place set markings, the behavior of
`^default` will be the same as
[`^any`](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.r0ncm2z1m97a):

&nbsp;

```c
// C++, const reference return can reference any argument.
auto F1(const C& a, C& b, C* p) -> const C&;
// -> Carbon
fn Cpp.F1(const ref a: Cpp.C, ref b: Cpp.C, p: Core.Optional(Cpp.C*))
    -> const ref Cpp.C;
// which is equivalent to (with ^d playing the role of ^default, and
// ^d.any including ^d.fields, ^d.owned, and ^d.erased_external):
fn Cpp.F1[^d](const ^d ref a: Cpp.C, ^d ref b: Cpp.C,
             p: Core.Optional(^d Cpp.C*)) -> const ^d.any ref Cpp.C;
// where ^d is deduced to be ^(a, b, *p) (with `^*p` meaning the target place
// set of the pointer inside `p`, or `^none` if null).

// C++, const pointer return works the same as a const reference.
auto F2(const C& a, C& b, C* p) -> const C*;
// -> Carbon
fn Cpp.F2(const ref a: Cpp.C, ref b: Cpp.C, p: Core.Optional(Cpp.C*))
    -> Core.Optional(const Cpp.C*);
// which is equivalent to:
fn Cpp.F2[^d](const ^d ref a: Cpp.C, ^d ref b: Cpp.C,
             p: Core.Optional(^d Cpp.C*))
    -> Core.Optional(const ^d.any Cpp.C*);
// where ^d is deduced to be ^(a, b, *p).
```

_(Whether functions returning `const&` or `const*`, like `F1` and `F2`, should
keep unannotated `const&` parameters as `const ref` instead of value parameters
remains an open question in [safety unit 38](safety_38_cpp_const_params.md) and
above; see
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#mapping-c-const-reference-parameters).)_

&nbsp;

However, since C++ (non-const lvalue) reference (`T&`) and pointer (`T*`)
returns are mutable rather than const-preserving, we want to exclude const
parameters from their assumed aliasing.

&nbsp;

```c
// C++, non-const reference return can reference mutable arguments.
auto F3(const C& a, C& b, C* p) -> C&;
// -> Carbon
fn Cpp.F3(a: Cpp.C, ref b: Cpp.C, p: Core.Optional(Cpp.C*))
    -> ^(b, *p).any ref Cpp.C;

// C++, non-const pointer works the same as a non-const reference
auto F4(const C& a, C& b, C* p) -> C*;
// -> Carbon
fn Cpp.F4(a: Cpp.C, ref b: Cpp.C, p: Core.Optional(Cpp.C*))
    -> Core.Optional(^(b, *p).any Cpp.C*);
```

&nbsp;

Note that this is a heuristic, but expectation is `mutable` and `const_cast<T>`
won't be used in public C++ APIs to reference a const parameter in a mutable
return. Per the
[2026-03-24 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru),
C++ mutable reference returns are also heuristically assumed not to be `shared`
across threads (producing a non-`shared` `ref` return; see
[decisions/cpp_interop_and_permissive_mode.md](../decisions/cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c)).

&nbsp;

**Observation:** This rule may be at times overly conservative. For example, if
you look up using a string key into a C++ `std::unordered_map`, the result
outlives the string passed in. If you pass in a temporary string argument,
having the return alias all the parameters by default will mean the return is
prematurely invalidated when the temporary is destroyed. When this is a problem,
developers will either need to define a Carbon wrapper with a more precise
safety contract, or use permissive Carbon when calling those APIs.

&nbsp;

**Future work**: returns might also reference C++ globals. If we want to
represent that, we can add `^Cpp.any` into the place sets of the return (the
[2026-02-19 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)
noted invalidating an unknown global can simply invalidate all globals, without
needing finer precision or separate roots for unowned objects).

&nbsp;

**QUESTION:** What should be the story for rvalue reference (`&&`) returns?

&nbsp;

**Future work:** Are there ways to annotate C++ code to get different behavior?

&nbsp;

**QUESTION:** For C++ returns, we might want to be very permissive and (falsely)
assume no overlap with anything. In particular, C++ returns could reference C++
globals and are otherwise unconstrained. We might want to say that the most
important thing is to not reject uses of an API that would be allowed from C++.

### **Safety effects**

C++ calls are given the `[[unknown]]` effect (see
[safety unit 40](https://docs.google.com/document/d/1wkOJaUyp19iMywKdbhCRjTvEe7s2RqDLZ2k--81OeMQ/edit?tab=t.0#heading=h.1xttxcmjxzq2))
by the Carbon compiler. We want deallocation and destruction of Carbon arguments
by C++ to be limited to what is permitted by
[the ownership model in safety unit 39](https://docs.google.com/document/u/0/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit).
By using the `[[unknown]]` effect, we make the fewest assumptions beyond that
requirement, conservatively invalidating owned members of objects captured by
C++.

### **Capturing**

-   Const reference parameters are assumed not to be captured; C++ code doing
    this would already be inherently bug-prone or dangerous since it could bind
    to a temporary.
-   In principle, if an address may have been captured, any later C++ call may
    invalidate it. However, it is
    [future work to model captures in globals](#capture-to-global-effect), so
    for now we are only going to model captures into other parameters or the
    function's return.
-   Capture into returns only happens for returns with external place-set
    parameters.

&nbsp;

#### **Capturing determines future invalidations example**

Consider a C++ class that can capture a mutable reference to an object that owns
memory.

```c
class X {
  std::vector<int>* v_ptr;
 public:
  // Could cause `*v_ptr` to reallocate to increase
  // its capacity, or call `v_ptr->clear()`.
  auto DoThing() -> void;
};
```

&nbsp;

This C++ class `X` is automatically translated into Carbon class `Cpp.X(^A of
Cpp.std.vector(i32))`. The `^A` parameter tracks what the `v_ptr` unowned
pointer member can point to.

&nbsp;

Now consider some Carbon code that interacts with an object of that class:

```carbon
var v: Cpp.std.vector(i32);

// `x` captures v's address using `&v` or `ref v`
var x: Cpp.X() = Cpp.CreateX(ref v);
// x's ^A parameter is left as the flow-sensitive
// default. It includes `^v` based on the parameters
// to `Cpp.CreateX`.

v.push_back(1);
v.push_back(2);

// Fine: we've just added to `v`, so it is non-empty.
var i_ptr: i32* = &v[0];
// `i_ptr` also has a flow-sensitive place set. Here
// it is set to `^v.Elts` which is the same as
// `^v.owned`.

// Valid to use `i_ptr`.
F(*i_ptr);

// Call to `Cpp.X(^A).DoThing`, with `self` equal to
// `x` with type `Cpp.X(^A)`. Since `^A` includes `^v`
// with `^v` mutable, the `[[unknown]]` effect from
// being a C++ function invalidates pointers to
// `^v.owned`, such as `i_ptr`.
x.DoThing();

// Invalid to use `i_ptr` after invalidation.
F(*i_ptr);
```

&nbsp;

The Carbon version of the C++ type `Cpp.X` has a place-set parameter, which is
determined to include `^v` by the translated signature of `Cpp.CreateX` into
Carbon, representing that it may have captured the address of `v`. When
`x.DoThing()` is called, anything owned by something `x` has captured is
invalidated.

### **Safe C++ signatures**

If any of the translated Carbon types of the parameters of the C++ function have
a place-set parameter, the function is considered unsafe, and requires an
`unsafe` marker when calling. This is a heuristic to avoid C++ functions that
capture an address and store it in a global or some other unmodelled location.

&nbsp;

Otherwise, we consider the signature safe and allow it to be called from strict
Carbon without an unsafe marker. We in general want to allow C++ functions to be
called from Carbon unless there is something clearly concerning in their
signature, to avoid developers having to write a lot of boilerplate trivial
Carbon wrappers for C++ functions that won't be seen as adding value. On the
other hand, if the synthesized Carbon type has a place set parameter, that means
there is something to decide and safety annotations to express that aren't
present in the C++ version when we require a Carbon wrapper.

&nbsp;

Note that we do allow reference parameters, even though they do introduce a
place set parameter, because we think the
[parameter aliasing heuristics](#parameter-aliasing) are sufficiently
conservative. We consider pointer parameters to be less safe than references (as
discussed on
[2026-03-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru))
since:

-   references are not nullable
-   references are not expected to be freed or otherwise invalidated by the
    callee
-   references are less likely to be captured into a global.

We treat the `this` pointer of methods like a reference, not just because it is
translated to a `ref self` parameter, because even though `delete this;` does
occur in C++ code, it is rare enough that we think the ergonomic benefits of
this heuristic outweigh the safety cost.

### **Reverse interop**

\[UPDATE 2026-04-01\]

C++ code is not going to carry the
[additional place set arguments for types with unowning pointers](#translating-c-types-into-carbon).
As a result, when C++ code calls Carbon code, it will be with unknown place
sets. We will assume that those place sets satisfy the constraints of the Carbon
function being called. However, there will be no concrete argument values for
those place set parameters to instantiate the Carbon function with. The only
information present in the C++ code is whether those place sets are `const`. We
need to still be able to generate code for those Carbon functions for the C++
code to call — handled by erasing safety information before lowering per
[proposal #8118](../README.md#compile-time-enforcement).

## **Future work**

### **Capture-to-global effect**

To fully safely model a C++ function that captures the address from some
parameter and stores it in a global variable, we would need to invalidate all
pointers to anything owned by what was captured anytime a C++ function was
called. This can't currently be represented in Carbon's type system, so it would
have to be represented as a capturing effect, and possibly an "invalidating
captures" effect. It is unclear how we would determine which C++ functions would
have these effects, but it might be useful to support these effects in order to
allow Carbon wrappers to correctly model the C++ functions they call.

&nbsp;

A possible implementation of this would be a `[[captures(^A, ^Cpp.my_global)]]`
effect where `^A` is a set of addresses that may be captured, and
`^Cpp.my_global` is a global name that is associated with the capture. All
subsequent `[[invalidate(^Cpp.my_global)]]` or `[[invalidate(^Cpp.any)]]`
effects would trigger an `[[invalidate(^A.any)]]`.

### **C functions invalidate pointer parameters**

[2026-03-24](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru)
suggested the idea that C functions invalidate pointer parameters, and C++
functions don't. For this to be allowed by
[Carbon's ownership model from safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0),
callers will have to call with an owning type that is giving up ownership as
part of that call.
