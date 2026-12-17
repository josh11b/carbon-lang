# Safety: Inheritance and dynamic polymorphism

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

<!-- toc -->

## Table of contents

-   [Overview](#overview)
-   [The type-erasure problem](#the-type-erasure-problem)
-   [Base-class place-set parameters](#base-class-place-set-parameters)
    -   [`unsafe extend base`](#unsafe-extend-base)
-   [Virtual method safety effects](#virtual-method-safety-effects)
-   [`dyn` interfaces and dynamic casts](#dyn-interfaces-and-dynamic-casts)
-   [Alternatives considered](#alternatives-considered)
-   [References](#references)

<!-- tocstop -->

## Overview

Every unowned pointer reachable inside an object must point into a place set
that the object's type names. Converting to a base class or a `dyn` type
replaces the concrete type with a more general one, so the base class or `dyn`
type must itself carry place-set parameters covering every external place set a
derived or implementing type can point to. Maintaining this uniform
[type-erasure](type_erasure.md) invariant keeps return place-set tracking,
separate-compilation invalidation, and cross-thread send checking sound without
inspecting derived classes, while derived classes without external pointers can
still extend unparameterized base classes with no extra annotations. This
document specifies how [base classes](/docs/design/classes.md#inheritance)
declare those parameters, how
[virtual methods](/docs/design/classes.md#virtual-methods) declare
[safety effects](safety_effects.md) that bound every override, and how `unsafe
extend base` supports base classes that cannot be parameterized (such as C++
base classes).

## The type-erasure problem

Upcasting a pointer or `Core.Box` from a derived class to a base class hides the
derived class's fields from callers. If a derived class holds an unowned pointer
whose place set the base class does not track, the object can escape its
referent's scope and cause a use-after-free:

```carbon
abstract class BaseTask {
  protected fn Make() -> partial Self { return {}; }
  virtual fn destroy(ref self) {}
  abstract fn Go(self);
}

class Context {
  var tasks: Core.Buf(Core.Box(BaseTask));
  var count: i32;
}

fn EnqueueBadTask(ref context: Context) invalidate(^context.tasks.Elts) {
  class BadTask {
    extend base: BaseTask;
    var count_ptr: const ^context.count i32*;
    override fn Go(self) { Core.Print(*self.count_ptr); }
  }
  var task: Core.Box(BaseTask) =
      Core.Box(BadTask).Make(
          {.base = BaseTask.Make(), .count_ptr = &context.count});
  context.tasks.PushBack(~task);
}

fn Trouble() {
  var task: Core.Optional(Core.Box(BaseTask)) = .None;
  if (true) {
    var context: Context = {
        .tasks = Core.Buf(Core.Box(BaseTask)).Make(),
        .count = 1};
    EnqueueBadTask(ref context);
    task = .Some(context.tasks.PopBack());
  }  // `context` ends here, invalidating `^context.count`.
  if let .Some(ref t: auto) = task {
    // Use-after-free when calling `BadTask.Go`.
    t->Go();
  }
}
```

Once `BadTask` converts to `BaseTask`, callers see only `BaseTask`, so the
derived-to-base relationship is the only point where the compiler can prevent an
untracked capture. Parameterizing `BaseTask` with a place-set parameter
(analogous to Rust's
[`PhantomData`](https://doc.rust-lang.org/nomicon/phantom-data.html)) lets the
consumer of `BaseTask` declare which external places derived tasks may capture,
so the compiler rejects the escape:

```carbon
abstract class BaseTask(^A) {
  protected fn Make() -> partial Self { return {}; }
  virtual fn destroy(ref self) {}
  abstract fn Go(self);
}

class Context {
  // Declared before `tasks` so `^count` (class-scope shorthand for
  // `^self.count`) is in scope and destroyed after `tasks`.
  var count: i32;
  var tasks: Core.Buf(Core.Box(BaseTask(^count)));
}

fn EnqueueTask(ref context: Context) invalidate(^context.tasks.Elts) {
  class CountTask {
    // ✅ Safe: `BaseTask(^context.count)` covers `count_ptr`.
    extend base: BaseTask(^context.count);
    var count_ptr: const ^context.count i32*;
    override fn Go(self) { Core.Print(*self.count_ptr); }
  }
  var task: Core.Box(BaseTask(^context.count)) =
      Core.Box(CountTask).Make(
          {.base = BaseTask(^context.count).Make(),
           .count_ptr = &context.count});
  context.tasks.PushBack(~task);
}

fn Trouble() {
  // Cannot name `^context.count` outside the inner block.
  var task: Core.Optional(Core.Box(BaseTask(^none))) = .None;
  if (true) {
    var context: Context = {.count = 1, .tasks = .Make()};
    EnqueueTask(ref context);
    // ❌ Error: cannot convert `Core.Box(BaseTask(^context.count))` to
    // `Core.Box(BaseTask(^none))`.
    task = .Some(context.tasks.PopBack());
  }
}
```

Note that `Context` declares `count` before `tasks` so `^count`
([class-scope shorthand](places.md#class-scope-member-shorthand) for
`^self.count`) is in scope and `tasks` is destroyed before `count` under
reverse-order destruction.

## Base-class place-set parameters

A derived class with external place sets can safely extend a base class `B` only
when `B`'s place-set arguments cover every external place referenced by the
derived class -- both the derived class's own place-set parameters and any
enclosing places captured directly by a local derived class (like `CountTask`
above). A derived class with no external place sets can safely extend an
unparameterized base class.

```carbon
base class Unparameterized {}

class BadDerived(^X, ^Y, ^Z) {
  // ❌ Error: `Unparameterized` does not cover `^X`, `^Y`, and `^Z`.
  extend base: Unparameterized;
}

base class B(^W) {
  virtual fn F(ref self) unknown;
}

class D(^X, ^Y, ^Z) {
  // ✅ Safe: `B` covers all external place sets of `D`.
  extend base: B(^(X, Y, Z));
  // Allowed: override has fewer effects than `B.F`'s `unknown`.
  override fn F(ref self);
}
```

> **Open questions:**
>
> 1.  How should `const`, `maybe_const`, `mutable`, and `shared` qualifiers on
>     `B(^W)` constrain derived fields and `override` methods (for example,
>     preventing a derived override from mutating through a mutable `^X i32*`
>     field when `^W` is `const` or immutably borrowed, and checking `const`,
>     `shared`, and `unsafe owned` compatibility directly at `extend base:`
>     rather than only in overrides so a derived class holding non-`shared` `^X`
>     cannot extend `Base(shared ^W)` and cross threads)?
> 2.  How should `^b.owned`, `^b.fields`, and `^b.any` on a base class cover
>     derived classes' owned members and fields (matching private
>     [owned place sets](ownership.md#declaring-owning-place-sets)), and how
>     does virtual destruction cover derived destruction invalidations?
> 3.  What are the exact rules for place-set widening (`^X <= ^W`) on
>     derived-to-base conversions (`D* -> B*`, `Core.Box(D) -> Core.Box(B)`)?

### `unsafe extend base`

When a derived class with external place sets must extend a base class that
cannot be parameterized -- particularly an imported C++ base class, allowing
incremental C++ migration without rewriting the C++ hierarchy -- we provide an
`unsafe` escape hatch:

```carbon
// Imported unparameterized C++ base class:
class D(^X, ^Y, ^Z) {
  unsafe extend base: Cpp.Base;
}
```

> **Open question:** Should `unsafe` be required at derived-to-base upcasts from
> `D` to `Cpp.Base`, at construction of `D`, or on `extend base` plus upcasts
> (note that requiring `unsafe` on `extend base` alone lets a safe caller in
> another file construct `D(^local)`, implicitly upcast it to `Cpp.Base`, and
> return `Core.Box(Cpp.Base)` past `local`'s scope with no auditable `unsafe` at
> the upcast site), and how does this differ between permissive and strict mode
> for C++ base classes (see
> [permissive mode](cpp_interop.md#permissive-mode))?

## Virtual method safety effects

A caller of a virtual method sees only the base class's declaration, so that
declaration must list every effect an override can have. An `override` may
declare a narrower effect list (for example, `D.F` above has no effects, which
is narrower than `B.F`'s
[`unknown`](safety_effects.md#the-unknown-effect) effect). When derived effects
cannot be bounded, the base declaration uses `unknown`. Even with `unknown`,
invalidation remains bounded by `const` capabilities and ownership
(`invalidate(^any.mutable.owned)`), so callers preserve precision by passing
`const` data or non-owning view types. Interface methods called from checked
generics follow the same rule (see
[interface and implementation matching](safety_effects.md#interface-and-implementation-matching)).

> **Open question:** What are the exact override checking rules for virtual
> method parameter place sets, return place sets, and mutability?

## `dyn` interfaces and dynamic casts

Carbon's `dyn` interface feature is not yet designed, but we expect `dyn`
interfaces to follow the same rule as base classes: a `dyn` type takes a
place-set parameter covering the union of external place sets of any concrete
type converted to it, analogous to Rust's
[`dyn Trait + 'a`](https://doc.rust-lang.org/reference/types/trait-object.html)
(for example, placeholder `Core.Buf(Core.Box(dyn Task(^count)))` in `Context`
above).

To narrow a place set across a dynamic downcast from a base class or `dyn`
interface to a concrete type `T`, Carbon uses the
[`^(A.(as T))`](places.md#type-compatibility-and-aas-t) subset operator, which
selects the places in `^A` that have type `T` or can be dynamically cast to `T`
(including base-to-derived conversions and casts from `dyn Task` to a concrete
type implementing `Task`).

> **Open questions:** What concrete syntax should `dyn` place-set parameters
> use? How should `dyn` interact with interface
> [associated place-set constants](places.md#associated-place-set-constants)?
> What are the exact checking rules for `^(A.(as T))` dynamic downcasts?

## Alternatives considered

TODO: Add links to alternatives considered.

## References

-   Proposal
    [#8118: Memory safety intro](https://github.com/carbon-language/carbon-lang/pull/8118)
-   [Rust Reference: Trait objects](https://doc.rust-lang.org/reference/types/trait-object.html)
-   [The Rustonomicon: PhantomData](https://doc.rust-lang.org/nomicon/phantom-data.html)
