# Safety Unit No. 20: examples from summit

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Examples**

These examples come from [Carbon Language - Temporal memory safety (2025 summit)](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0), annotated with the effects and aliasing annotations from [Safety Unit No. 19: effect catalog](https://docs.google.com/document/d/1_RemG4UWRir9K5CchAzBtLfJxHdbBo0D3L80mBNqYzY/edit?tab=t.0).

### **Returning pointers**

Desirable to diagnose these errors at compile time

&nbsp;

Returning pointers directly.

```carbon
fn ReturnDangling() -> i32* {
  var i: i32 = 1;
  // BAD! Returns a pointer to a stack object, which is destroyed.
  return &i;
  // Error: returned pointer to `^i` invalidated by `[[free(^i)]]` effect
  // from `i` going out of scope.
}

fn ReturnSneakierDangling(var b: Core.Box(i32)) -> const i32 ^b.Elt * {
  // BAD! Returns a pointer from inside the `b` object, which is destroyed.
  return &*b;
  // Error: returned pointer to `^b.Elt` invalidated by `[[free(^b.owned)]]`
  // effect from `b` going out of scope.
}
```

&nbsp;

Returned pointers can be part of a class, in which case the pointer is part of a class defn.

```carbon
class C {
  var i: const i32*;
}

fn ReturnSmuggledOk(b: Core.Box(i32)) -> C [[^returned.*i = ^b.Elt]] {
  // Okay. Returns a pointer from inside the `b` value which outlives this function.
  return {.i = &*b};
}

fn ReturnSmuggledDangling(var b: Core.Box(i32)) -> C(^b.Elt)
     [[^returned.*i = ^b.Elt]] {
  // BAD! Returns a pointer from inside the `b` object, which is destroyed.
  return {.i = &*b};
  // Error: returned pointer to `^b.Elt` invalidated by `[[free(^b.owned)]]`
  // effect from `b` going out of scope.
}

fn F() {
  var b: Core.Box(i32) = Core.Box(i32).Make(5);
  var c1: C = ReturnSmuggledOk(b);
  // Okay
  Carbon.Print(*c1.i);

  // Have to move `b`
  var c2: C = ReturnSmuggledDangling(~b);
  // BAD: Use after free, free effect not marked on `ReturnSmuggledDangling`.
  Carbon.Print(*c2.i);
}
```

&nbsp;

Returned pointers can be part of an aggregate type (like a tuple), where the pointers are still written directly in the return type.

```carbon
fn SwapPointers(a: const i32 *, b: const i32 *) ->
    (const i32 ^*b *, const i32 ^*a *);

fn Zero() -> i32 { return 0; }

fn SwappedBad(long: const i32 *) -> const i32 * {
  // Bad! We're returning a pointer to a temporary.
  return SwapPointers(long, &Zero()).0;
  // Error: can't return pointer to temporary returned by `Zero()`,
  // since invalidated by free effect at end of statement
}
```

&nbsp;

### **Preserving multiple lifetimes in a return**

```carbon
fn BadWork(ref context: Context) -> Work {
  // Initializes a new Scope object.
  var parent: Scope = context->MakeNewParentScope();
  var global: Scope = context->MakeNewGlobalScope();
  // While the `context` in `work` can outlive our local scopes, the `scope` pointer
  // can not.
  let work: Work = MakeWork(ref context, ref parent, ref global);
  // ^*work.context = ^context, ^*work.scope = ^parent + ^global
  // BAD! The return contains the `scope` pointer outliving `parent` and `global`.
  return work;
  // Error, returning reference to `^parent + ^global` invalidated by
  // `parent` and `global` going out of scope.
}

fn CarefulWork(ref context: Context) -> PendingWork
    [[^returned.*context = ^context]] {
  // Initializes a new Scope object.
  var parent: Scope = context->MakeNewParentScope();
  var global: Scope = context->MakeNewGlobalScope();
  // While the `context` can outlive our local scopes, a `scope` pointer derived from
  // our local variables can not.
  let work: Work = MakeWork(ref context, ref parent, ref global);
  // Okay. Only holds the `context` pointer from `work`. Can outlive `parent`
  // and `global`.
  return PendingWork.FromWork(work);
}
```

&nbsp;

### **Generic types with non-owning pointers inside**

The QueueTask code wants to receive a generic task but it wants to be able to (safely) keep it around beyond the execution of its function body.

&nbsp;

```carbon
interface Task { ... }

class Context {
  // These tasks may be moved out of the Context and outlive it.
  var global_tasks: Core.Buf(Core.Box(dyn Task));
  // These tasks do not outlive the Context.
  var local_tasks: Core.Buf(Core.Box(dyn Task));

  var count: i32;
}

// Effects include `context.global_tasks` capturing anything `task` has captured.
fn QueueTask[T:! Task](ref context: Context, var task: T)
      // move effect: task is moved into, preserving paths
    [[^out.context.global_tasks.Elts.Elt <- task,
      write(^context.global_tasks),
      free(^context.global_tasks.Elts)]] {
  // Note: `context.global_tasks` may be reallocated, leading to a free effect.
  context.global_tasks.PushBack(Core.Box(dyn Task).Make(~task));
}

fn BadTask(ref context: Context)
    [[^out.context.global_tasks.Elts.Elt.any += ^context.count,
      free(^context.global_tasks.Elts)]] {
  var local_count: i32 = 1;
  class Bad {
    var count: const i32*;
    impl as Task { ... }
  }
  QueueTask(context, {.count = &local_count} as Bad);
  // BAD! context is now holding a dangling pointer to `count`.
  // Error: Adds pointer to local to ^context.global_tasks.Elts.Elt
  //   which outlives this function.

  QueueTask(context, {.count = &context.count} as Bad);
  // BAD! the pointer to context can outlive the context itself.
  // The effect here is
  // [[^out.context.global_tasks.Elts.Elt.(as Bad).*count += ^context.count]]
  // but `Bad` is a local type, so `.(as Bad).*count` is summarized as `.any`
  // in the effects of this function.
}

fn GoodTask(ref context: Context)
    [[free(^context.global_tasks.Elts)]] {
  class Good {
    var count: i32;
    impl as Task { ... }
  }
  QueueTask(context, {.count = 1} as Good);
  // Okay.
}

// Effects include `context.local_tasks` capturing anything `task` has captured.
fn QueueTaskIn[T:! Task](ref context: Context, var task: T)
    [[^out.context.local_tasks.Elts.Elt <- task,
      write(^context.local_tasks),
      free(^context.local_tasks.Elts)]] {
  context.local_tasks.PushBack(Core.Box.Make(~task));
}

// TODO: Resolve with safety unit #7.
var global: const i32 = 1;

fn StaticTask(ref context: Context) {
  class NotBad {
    var count: const i32*;
    impl as Task { ... }
  }
  // Okay this time. There's a pointer but lives forever.
  QueueTask(context, {.count = &global} as NotBad);

  // Also okay. Global variables will outlive context.
  QueueTaskIn(context, {.count = &global} as NotBad);

  // Also okay. A pointer derived from context will live as long as context.
  QueueTaskIn(context, {.count = &context.count} as NotBad);
}
```

&nbsp;

### **Use after free**

Desirable to diagnose this as an error at compile time

```carbon
fn UseAfterFree() {
  var v: Vec = Make();
  if let cursor: i32 = v.Start() {
    let ref first = v.Ref(cursor);
    // ^first = ^v.Elts
    v.PushBack(11);
    // Has effect: [[free(^v.Elts)]], invalidates `first`.
    // BAD!
    first += 1;
    // Error: Use of `first` after possible invalidation from `v.PushBack(11);`.
  }
}

class C {
  var v: Buf(i32);
}

fn UseAfterFree() {
  var c: C = { v = Make() };
  if let cursor: i32 = c.v.Start() {
    let ref first = c.v.Ref(cursor);
    // ^first = ^c.v.Elts
    c = { .v = Make() };
    // Has effect: [[free(^c.owned)]], invalidates `first`.
    // BAD!
    first += 1;
    // Error: Use of `first` after possible invalidation from `c = { .v = Make() };`.
  }
}
```

&nbsp;

### **Bubble sort**

Desirable to allow this code

```carbon
// Helper for `BubbleSort`, next.
// Swaps elements of `v` starting with `right_cursor` with
// `left_ref` to make `left_ref` the smallest.
//
// `left_ref` is a reference into (is reachable from/aliases with) `v`.
fn Bubble[T:! Iterate]
    (ref v: T, ref left_ref: i32, var right_cursor: i32) {
  while (true) {
    // `right_ref` aliases with `v` and potentially `left_ref`.
    let ref right_ref: v.Ref(right_cursor);

    if (right_ref < left_ref) {
      var temp: i32 = left_ref;
      left_ref = right_ref;
      right_ref = temp;
    }
    right_cursor = v.Next(right_cursor) else break;
  }    
}

// Puts the smallest element in the first position, then
// puts the smallest element in what remains in the second,
// and so on.
fn BubbleSort[T:! Iterate](ref v: T) {
  var left_cursor: i32 = v.Start() else return;
  while (true) {
    let ref left_ref: i32 = v.Ref(left_cursor);
    if let right_cursor: i32 = v.Next(left_cursor) {
      Bubble(ref v, ref left_ref, right_cursor);
    }
    left_cursor = v.Next(left_cursor) else return;
  }
}
```

&nbsp;

### **SetToAverage**

Calls to `SetToAverage` should only be allowed if arguments don't alias.

```carbon
fn SetToAverage[T:! Iterate](v: T, ref result: i32) [[write(^result)]];

fn CallSetToAverageError[T:! Iterate](ref v: T) {
  if let start: i32 = v.Start() {
    // BAD!
    SetToAverage(v, ref v.Ref(start));
    // Error: `SetToAverage` may write to its `result` parameter, which may
    // overlap `v` while it is immutable due to being used as the `v` value
    // parameter of `SetToAverage`.
  }
}

fn CallGeneric[T:! Iterate](ref v: T, ref result: i32) {
  // Bad since no requirement that `v` and `result` don't overlap.
  SetToAverage(v, ref result);
  // Error: `SetToAverage` may write to its `result` parameter, which may
  // overlap `v` while it is immutable due to being used as the `v` value
  // parameter of `SetToAverage`.
}

fn AllowedCallToSetToAverage() {
  var v: auto = Make();
  var avg: i32 = 0;
  // Okay.
  SetToAverage(v, ref avg);
}
```

&nbsp;

### **Data structure for bubble sort**

Desirable to allow this code.

```carbon
class BubbleParams(T:! Iterate) {
  var v: T*;
  // `left_ref` is a reference into (pointee is reachable from/aliases with) `v`.
  var left_ref: i32*;
  var right_cursor: i32;
}

// Helper for `BubbleSort`.
// Swaps elements of `v` starting with `right_cursor` with
// `left_ref` to make `left_ref` the smallest.
fn Bubble[T:! Iterate](params: BubbleParams(T)) {
  // `left_ref` aliases `params.v` (and `params.left_ref`)
  let ref left_ref: i32 = *params.left_ref;
  while (true) {
    // `right_ref` aliases with `params` (both `.v` and `.left_ref`).
    let ref right_ref: params.v->Ref(params.right_cursor);

    if (right_ref < left_ref) {
      var temp: i32 = left_ref;
      left_ref = right_ref;
      right_ref = temp;
    }
    params.right_cursor = v.Next(params.right_cursor)
        else break;
  }
}
```

&nbsp;

### **Shared ownership using reference counting**

**SHARED OWNERSHIP HAS ITS OWN SAFETY UNIT:** [Safety Unit No. 52: Rc (Ref-counted ownership)](https://docs.google.com/document/d/1hei7srfGmDU9Em0-MZjgwvMPGfFOa41Cx-BdmCNPAJA/edit?tab=t.0)

&nbsp;

Usage:

```carbon
class C {
  value_rep = const ref;
  var i: i32;
}

fn F(c: C, var p: Rc(C)) -> i32 [[write(^p.Elt)]] {
  var copy: i32 = c.i;
  // Should not affect `c`
  ++p.Get().i;
  // `c` is an immutable value, so this should always be even.
  return copy + c.i;
}

class HoldsRc {
  var p1: Rc(C);
  var p2: Rc(C);
}

fn CallsF(h: HoldsRc) -> i32 {
  // Only okay if `p1` and `p2` are not clones. The compiler assumes
  // they may overlap since their (default) place set parameters
  // overlap (and in fact are the same).
  return F(h.p1.Get(), h.p2);
  // Error: `F` may write through its `p` parameter, which may overlap
  // `h.p1.Get()` while it is immutable due to being used as the `c`
  // value parameter of `F`.
}

fn Trouble() {
  var p: Rc(C) = Rc(C).Make({.i = 1});
  var h: HoldsRc = {.p1 = p.Clone(), .p2 = p.Clone()};
  // BAD: mutates memory that should be immutable since it
  // is being referenced by a value.
  CallsF(h);
}
```

&nbsp;

**NOTE:** Shared ownership is different from the single ownership model of [Safety Unit No. 17: Box -\> owned](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0):

* The place set is not owned by the instance, and so doesn't have the disjointness properties  
  * Maybe it could be owned by the global place set?  
* Copying, and therefore the immutability of value bindings, is shallow.

&nbsp;

|  | owners | disjoint | copy | immutable |
| :---- | ----- | ----- | ----- | ----- |
| **unowned** | \-- | no | shallow | shallow |
| **single owner** | exactly 1 | yes | deep if allowed | deep |
| **shared owner** | \>= 1 | no\* | shallow | shallow\*\* |
| **mutex** | exactly 1 | yes | no | shallow |

&nbsp;

* Disjoint: associated with an owning place set that is disjoint from all other owning place sets  
  * \* We may parameterize shared owners like RC with an owning place set, see the question in the example above.  
* \*\* We could possibly make an immutable shared owner deep from a C++ const reference perspective, where mutation through the shared reference could be forbidden even though we might observe mutation through other references.
