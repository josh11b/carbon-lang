# Safety Unit No. 11: type erasure

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Example**

This example is modified from the "Generic types with non-owning pointers inside
(motivation)" example from
[Carbon Language - Temporal memory safety (2025 summit)](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0#heading=h.484giniadv4).
This version uses an abstract base class instead of `dyn`, though the issues are
the same. Otherwise it is stripped down to just the problematic construction,
and the `Trouble` function is added to demonstrate why this is a problem.&nbsp;

&nbsp;

```carbon
abstract class BaseTask {
  abstract fn Go[self: Self]();
}

class Context {
  var tasks: Core.Buf(Core.Box(BaseTask));
  var count: i32;
}

// Effects include writing to `context.tasks`, and invalidating
// existing references to `^context.tasks.any`. None of them
// are relevant to the problem.
fn EnqueueBadTask(ref context: Context) [[...]] {

  class BadTask {
    extend base: BaseTask;
    var count_ptr: const i32*;
    fn Go[self: Self]() {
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

### **Option: phantom data**

Perhaps the referenced data should be included as a place set parameter in the
base class? This would allow the decision about which of the above two options
to be delegated to a parameter that the consumer of the type can set.

&nbsp;

(The term "phantom data" refers to a zero-sized type used to indicate
requirements in Rust, see
[https\://doc.rust-lang.org/nomicon/phantom-data.html](https://doc.rust-lang.org/nomicon/phantom-data.html).)

&nbsp;

```carbon
abstract class BaseTask(^A) {
  abstract fn Go[self: Self]();
  // Syntax TBD
  phantom(var ^A*);
}

class Context {
  var count: i32;
  var tasks: Core.Buf(Core.Box(BaseTask(^count)));
}

// Effects include writing to `context.tasks`, and invalidating
// existing references to `^context.tasks.any`. None of them
// are relevant to the problem.
fn EnqueueBadTask(ref context: Context) [[...]] {

  class BadTask {
    extend base: BaseTask(^context.count);
    var count_ptr: const i32*;
    fn Go[self: Self]() {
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

## **Observation & conclusion (2025-10-23)**

The primary issue is that in the process of going from `BadTask` to `BaseTask`,
we are losing the place set that was tracking the capture of `context.count`. If
we had that place set:

-   That place set could be updated by effects, tracking the capture in a
    flow-sensitive way.
-   The place set could have a constraint, allowing us to express type
    capabilities.

In some situations we will want one, and other situations the other.

&nbsp;

Furthermore, full fidelity precision of alias tracking through the
derived-to-base conversion followed by the opposite base-to-derived conversion
(such as happens implicitly in an overridden virtual function call) requires
recording that the pointer was captured specifically by the `count_ptr` field of
`BadTask`.

&nbsp;

This makes it clear that the most specific name for that place set is "the place
set of the `count_ptr` field after doint a base-to-derived conversion to
`BadTask`" which we might write `^*`...`.(as BadTask).count_ptr`. If that is too
specific to have a dedicated syntax, or because the developer doesn't want to
represent the effect with that much detail and precision, we could also have a
syntax for "in some field of some derived class" (maybe written `^`...`.derived`
or something), which would be included in `^`...`.any`.

&nbsp;

More generally, we need to apply similar treatment to other situations where
types are erased. For example, in
[the original example](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0#heading=h.484giniadv4),
instead of a `BaseTask` base class, there is a `Task` interface that the
`BadTask` type implements, and tasks are stored in `Core.Buf(Core.Box(dyn
Task))` (like a
[Rust trait object](https://doc.rust-lang.org/reference/types/trait-object.html),
something we plan to eventually include in Carbon). The same issues arise, with
`dyn Task` playing the role of `BaseTask`.

&nbsp;

The static/compile-time version of this issue is the erasing that happens in
generics. We see this in how we want the capture information to be preserved by
types like `Core.Box` and `Core.Buf`. In this case, we particularly want the
non-generic users of these types to act the same as if the generic code was
monomorphized with the specific argument type, including preserving which
specific pointers in the contained type could reference which places.

&nbsp;

```carbon
abstract class BaseTask {
  abstract fn Go[self: Self]();
}

class Context {
  var tasks: Core.Buf(Core.Box(BaseTask));
  var count: i32;
}

// Effects include writing to `context.tasks`, and invalidating
// existing references to `^context.tasks.Elts`. *IN ADDITION*,
// there is an effect that a reference to `context.count` is
// captured in a task added to `context.tasks`.
fn EnqueueBadTask(ref context: Context)
    [[write(^context.tasks), revoke(^context.tasks.Elts),
      ^context.tasks.Elts.Elt.derived += ^context.count]] {

  class BadTask {
    extend base: BaseTask;
    var count_ptr: const i32*;
    fn Go[self: Self]() {
      Core.Print(*self.count_ptr);
    }
  }

  // Allocate a `BadTask` and convert it to its base class.
  // Has effect: [[^*task.Elt.(as BadTask).count_ptr = ^context.count]]
  var task: Core.Box(BaseTask) =
      Core.Box(BadTask).Make({.count_ptr = &context.count});
  // Enqueue task
  // Has effects: [[write(^context.tasks), revoke(^context.tasks.Elts)]]
  // Plus it *moves* the captures from `task` into `^context.tasks.Elts`.
  context.tasks.PushBack(~task);
}

fn Trouble() {
  var task: Optional(Core.Box(BaseTask)) = .None;
  if (true) {
    var context: Context = {.count = 1};
    // Adds a `BadTask` to `context.tasks` that has a pointer
    // to `context.count`.
    EnqueueBadTask(ref context);
    // [[^context.tasks.Elts.Elt.derived = ^context.count]]

    // `task` now points to the `BadTask` with a pointer to
    // `context.count`.
    task = context.tasks.PopBack();
    // [[^task.Elt.derived = ^context.count]]

    // `context` goes out of scope, invalidating references to
    // `context.count`.
  }

  Assert(task != .None);
  // Calls `BadTask.Go`.
  // BAD: Use of `context.count` after free!
  // ERROR: `task` may reference `context.count` which is no
  // longer in scope and is used here.
  task->Go();

  // ERROR: `task` may reference `context.count` which is no
  // longer in scope, and its destructor is being executed here.
}
```
