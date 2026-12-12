# Safety Unit No. 36: inheritance

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal**

Inheritance and `dyn` interfaces follow the same type-erasure invariant as
erased generics (required by
[safety unit 33b](safety_33b_place_sets_in_returns.md), invalidation, and
cross-thread send checking; see
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#place-set-parameters-on-base-classes-and-dyn-interfaces)):
all external/non-owned pointers reachable inside an object must be covered by
the union of the class's external place-set parameters.

### **Base-class place-set parameters**

A derived class with external place sets may safely extend a base class `B` only
if `B`'s place-set arguments cover all external places referenced by the derived
class — both the derived class's own place-set parameters and any enclosing
places captured directly by a local derived class (such as `BadTask` extending
`BaseTask(^context.count)` in [safety unit 11](safety_11_type_erasure.md)). A
derived class with no external place sets can safely extend an unparameterized
`base class B {}`.

Extending an unparameterized base class with external place sets is forbidden in
safe code:

```carbon
base class B {}

class D(^X, ^Y, ^Z) {
  // ❌ Invalid: `B` doesn't include `^X`, `^Y`, and `^Z`.
  extend base: B;
}
```

&nbsp;

For cases where the base class cannot be parameterized (particularly extending
C++ base classes in Carbon), an `unsafe` escape hatch is available:

```carbon
base class B {}

class D(^X, ^Y, ^Z) {
  // Allowed, but unsafe (exact placement of `unsafe` on conversions is open).
  unsafe extend base: B;
}
```

&nbsp;

For safe inheritance, parameterize the base class so its place-set parameters
encompass those of derived classes:

```carbon
base class B(^W) {
  virtual fn F(ref self) unknown;
}

class D(^X, ^Y, ^Z) {
  // Allowed and safe since `B` covers all external place sets of `D`.
  extend base: B(^(X, Y, Z));
  override fn F(ref self);
}
```

### **Virtual method safety effects**

Virtual methods on a base class must declare safety effects encompassing all
derived `override` implementations — using `unknown` when unbounded — matching
interface methods for erased generics (see
[safety unit 39](safety_39_ownership.md) and
[safety unit 40](safety_40_catalog.md)).

### **`dyn` interfaces**

The same erasure invariant applies to `dyn` \<interface\>, as in the `dyn Task`
example in [safety unit 11](safety_11_type_erasure.md): `dyn` takes a place-set
parameter encompassing the union of external place sets of any concrete type
converted to that `dyn` type (analogous to
[Rust's `dyn Trait + 'a`](https://doc.rust-lang.org/reference/types/trait-object.html)).

## **Open questions**

1.  **Mutability and `shared` qualifiers on base place-set parameters:** How
    `const`, `maybe_const`, `mutable`, and `shared` on `B(^W)` constrain derived
    fields and `override` methods (for example, preventing a derived override
    from mutating through a derived `mutable ^X*` field under a `const` or
    immutably borrowed `^W`, and ensuring `shared ^W` enforces `shared` on
    derived external pointers).
2.  **`^b.any`, `^b.owned`, `^b.fields`, and virtual `Destroy`:** How
    `^b.owned`, `^b.fields`, and `^b.any` on a base class cover derived classes'
    owned members and fields (matching private owned fields under separate
    compilation; see [safety unit 33b](safety_33b_place_sets_in_returns.md)),
    and how virtual `Destroy` covers derived destruction invalidations.
3.  **Where `unsafe` is required for `unsafe extend base: B`:** Whether `unsafe`
    is required only on `unsafe extend base: B;`, on every derived-to-base
    conversion (`D` to `B`), or both, and how this interacts with C++ base
    classes in permissive versus strict mode.
4.  **Variance, override subtyping, and dynamic downcasts:** Exact rules for
    place-set widening (`^X <= ^W`) on derived-to-base conversions (`D* -> B*`,
    `Box(D) -> Box(B)`), virtual method override checking for parameter/return
    place sets and mutability, and `^A.(as D)` dynamic downcasts.
5.  **`dyn` \<interface\> syntax and associated place-set constants:** Concrete
    syntax for `dyn` place-set parameters (pending Carbon's general `dyn`
    design) and how `dyn` interacts with interface associated place-set
    constants ([safety unit 35](safety_35_place_set_associated_constants.md)).
