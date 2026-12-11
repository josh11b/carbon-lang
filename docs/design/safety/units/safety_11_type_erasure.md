# Safety Unit No. 11: type erasure

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE]
> **Status (motivating problem and goals):** Inheritance and base-class
> place-set parameters are specified in
> [safety unit 36](safety_36_inheritance.md), and `^A.(as T)` dynamic-cast
> subset notation is cataloged in [safety unit 40](safety_40_catalog.md).
> Recorded alternatives from this unit live in
> [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#tracking-captures-across-type-erasure-basetaska-versus-derived-effects).

## **Example**

This example is modified from the "Generic types with non-owning pointers inside
(motivation)" example from
[Carbon Language - Temporal memory safety (2025 summit)](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0#heading=h.484giniadv4).
This version uses an abstract base class instead of `dyn`, though the issues are
the same. Otherwise it is stripped down to just the problematic construction,
and the `Trouble` function is added to demonstrate why this is a problem.

&nbsp;

```carbon
abstract class BaseTask {
  abstract fn Go(self);
}

class Context {
  var tasks: Core.Buf(Core.Box(BaseTask));
  var count: i32;
}

// Effects include invalidating existing references to `^context.tasks.any`.
fn EnqueueBadTask(ref context: Context) {

  class BadTask {
    extend base: BaseTask;
    var count_ptr: const i32*;
    override fn Go(self) {
      Core.Print(*self.count_ptr);
    }
  }

  // Allocate a `BadTask` and convert it to its base class.
  var task: Core.Box(BaseTask) =
      Core.Box(BadTask).Make({.count_ptr = &context.count});
  // Enqueue task
  context.tasks.PushBack(~task);
}

fn Trouble() {
  var task: Optional(Core.Box(BaseTask)) = .None;
  if (true) {
    var context: Context = {.count = 1};
    // Adds a `BadTask` to `context.tasks` that has a pointer
    // to `context.count`.
    EnqueueBadTask(ref context);
    // `task` now points to the `BadTask` with a pointer to
    // `context.count`.
    task = context.tasks.PopBack();
    // `context` goes out of scope, invalidating references to
    // `context.count`.
  }
  Assert(task != .None);
  // Calls `BadTask.Go`.
  // BAD: Use of `context.count` after free!
  task->Go();
}
```

&nbsp;

How do we prevent this? The only point at which the trouble appears to be
preventable is to disallow the cast from `BadTask` to `BaseTask`. What
derived-to-base conversions can we allow without limiting expressiveness too
much? Is there some way we could allow the conversion and still detect problems
later, possibly by annotating the `BaseTask` in some way?

### **Base-class place-set parameter**

Including referenced data as a place-set parameter on the base class (analogous
to Rust's [phantom data](https://doc.rust-lang.org/nomicon/phantom-data.html))
delegates which external places derived classes may capture to a parameter
controlled by the consumer of the base class (see
[safety unit 36](safety_36_inheritance.md)):

```carbon
abstract class BaseTask(^A) {
  abstract fn Go(self);
}

class Context {
  var count: i32;
  var tasks: Core.Buf(Core.Box(BaseTask(^count)));
}

// Effects include invalidating existing references to `^context.tasks.any`.
fn EnqueueBadTask(ref context: Context) {

  class BadTask {
    extend base: BaseTask(^context.count);
    var count_ptr: const ^context.count i32*;
    override fn Go(self) {
      Core.Print(*self.count_ptr);
    }
  }

  // Allocate a `BadTask` and convert it to its base class.
  // ALLOWED: since only referencing things explicitly
  // mentioned by base class.
  var task: Core.Box(BaseTask(^context.count)) =
      Core.Box(BadTask).Make({.count_ptr = &context.count});
  // Enqueue task
  context.tasks.PushBack(~task);
}

fn Trouble() {
  // Can't name `^context.count` here.
  var task: Optional(Core.Box(BaseTask(^none))) = .None;
  if (true) {
    var context: Context = {.count = 1};
    // Adds a `BadTask` to `context.tasks` that has a pointer
    // to `context.count`.
    EnqueueBadTask(ref context);
    // `task` now points to the `BadTask` with a pointer to
    // `context.count`.
    // ERROR: Can't convert a BaseTask(^context.count) to a
    // BaseTask(^none).
    task = context.tasks.PopBack();
    // `context` goes out of scope, invalidating references to
    // `context.count`.
  }
  Assert(task != .None);
  // Calls `BadTask.Go`.
  // BAD: Use of `context.count` after free!
  task->Go();
}
```

## **Related type erasure and generics**

-   **Dynamic casts (`^A.(as T)`):** To refer to the subset of places in `^A`
    that have type `T` or could be dynamically cast to `T` (including
    base-to-derived conversions and `dyn` interface casts), Carbon uses
    `^A.(as T)` (see [safety unit 40](safety_40_catalog.md)).
-   **`dyn` interfaces:** The same capture-tracking problem arises for
    `Core.Buf(Core.Box(dyn Task))` (like a
    [Rust trait object](https://doc.rust-lang.org/reference/types/trait-object.html)),
    with `dyn Task` playing the role of `BaseTask` (see
    [safety unit 36](safety_36_inheritance.md)).
-   **Compile-time generic erasure:** Non-generic users of generic types like
    `Core.Box` and `Core.Buf` should act the same as if the generic code were
    monomorphized with the specific argument type, preserving which specific
    pointers in the contained type can reference which places.
