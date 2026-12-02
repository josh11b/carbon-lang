# Temporal memory safety (2025 summit)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Outline**

-   Goals
-   Lifetimes
    -   motivating examples
-   Shared mutation
    -   motivating examples
-   Data structures and shared ownership
    -   motivating examples

## **Goals**

We definitely want:

&nbsp;

-   Compile-time enforcement
-   Ability to represent Rust's pointer and reference types:
    -   reference to a mutable object, exclusive
    -   reference to an immutable object, that may be shared, including across
        threads
    -   unsafe
-   Ability to guarantee that objects that are currently being referenced by a
    value acquisition (for types using a reference value representation) are not
    mutated.
-   Ability for multiple references to data to still mutate said data.
    -   Outcome: Ability to represent common C++ code structures and usage
        patterns which have multiple (aliased) references to the same data
        through which mutation occurs.
    -   Possible approaches:
        -   Interior mutability through shared references (Rust approach)
        -   Shared-mutable references: Safety achieved by requiring all
            references to be only accessed through a single thread. (Ante
            approach)
        -   [Dealing with aliasing in C++](https://docs.google.com/document/d/1RNyrVz93aaMckJZUNQVKmz4LBniEZazHsjfz9JvEs94/edit?resourcekey=0-1VA6gUhnR7ghxHLO19M67A&tab=t.0),
            specifically:
            -   Relaxing aliasing within a function, without any
                annotations (implicit shared mutable references inside a
                function)
            -   Annotating aliasing relationships between mutable
                references in function signatures.
            -   But does not introduce aliasing in returned mutable
                pointers or data structures.
-   Works with Carbon's existing generic system, including features like
    templates and specialization.

&nbsp;

We would like:

&nbsp;

Most importantly:

-   To support thread safety, potentially at the cost of those users getting
    thread safety having to deal with additional complexity.
    -   Alternative: no shared & immutable pointer, giving up Rust interop.
        Expect this not to be viable since we need to model immutability
        anyway for value acquisitions with reference value representations.
-   Self-referential pointers
-   The compile-time enforcement to be of the "definition checking" rather than
    "template" variety.
-   Limit additional instantiations due to adding new generic parameters for
    lifetime and aliasing.
-   Aliasing model is a superset of Tree Borrows
    -   We know Tree Borrows considers things invalid which Carbon will allow.
        We want to avoid Carbon considering things invalid that Tree Borrows
        would allow. As long as safe Carbon aliasing is a superset of the Rust
        restrictions on unsafe/foreign code, interop is more straightforward.

Lower priority:

-   To limit the total number of pointer types. Josh found
    [Pony's 6 pointer types](https://tutorial.ponylang.io/reference-capabilities/reference-capabilities.html#the-list-of-reference-capabilities)
    to be a barrier.
-   Back edges
    -   Examples: parent pointers in a tree, doubly linked or circularly
        linked lists

### **Non-goals**

These are out of scope for this document:

-   Spatial safety
-   Types that can't leak
-   Pinning
-   Linear types (for example for tracking resources)

## **Lifetimes**

### **Motivating examples (lifetimes)**

Prerequisites from Core:

```carbon
// A heap allocated T object. Like std::unique_ptr, but constructed
// from `T` not `T*`.
//
// It uses a non-copying value representation.
class Core.Box(T: type) { ... }


// A heap allocated resizable buffer of `T`s. Like std::vector but
// with an inline small-buffer optimization, so it is not trivially
// relocatable.
//
// It uses a non-copying value representation.
class Core.Buf(T: type) { ... }


// A heap allocated resizable buffer of `T`s. Like std::vector that
// has a stable pointer under relocation and is trivially relocatable.
//
// It uses a non-copying value representation.
class Core.RelBuf(T: type) { ... }
```

&nbsp;

#### **Returning pointers (motivation)**

Desirable to diagnose these errors at compile time

&nbsp;

Returning pointers directly.

```carbon
fn ReturnDangling() -> i32* {
  var i: i32 = 1;
  // BAD! Returns a pointer to a stack object, which is destroyed.
  return &i;
}

fn ReturnSneakierOkay(b: Core.Box(i32)) -> const i32 * {
  // Okay. Returns a pointer from inside the `b` value which outlives this function.
  return &*b;
}

fn ReturnSneakierDangling(var b: Core.Box(i32)) -> const i32 * {
  // BAD! Returns a pointer from inside the `b` object, which is destroyed.
  return &*b;
}
```

&nbsp;

Returned pointers can be part of a class, in which case the pointer is part of a
class defn.

```carbon
class C {
  var i: const i32 *;
}

fn ReturnSmuggledOk(b: Core.Box(i32)) -> C {
  // Okay. Returns a pointer from inside the `b` value which outlives this function.
  return {.i = &*b};
}

fn ReturnSmuggledDangling(var b: Core.Box(i32)) -> C {
  // BAD! Returns a pointer from inside the `b` object, which is destroyed.
  return {.i = &*b};
}

fn F() {
  var b: Core.Box(i32) = Core.Box(i32).Make(5);
  var c1: C = ReturnSmuggledOk(b);
  // Okay
  Carbon.Print(*c1.i);

  // Have to move `b`
  var c2: C = ReturnSmuggledDangling(~b);
  // BAD: Use after free
  Carbon.Print(*c2.i);
}
```

&nbsp;

Returned pointers can be part of an aggregate type (like a tuple), where the
pointers are still written directly in the return type.

```carbon
fn SwapPointers(a: const i32 *, b: const i32 *) ->
    (const i32 *, const i32 *) {
  // Okay. The pointers have been swapped but that's fine.
  return (b, a);
}

fn Zero() -> i32 { return 0; }

fn SwappedBad(long: const i32 *) -> const i32 * {
  // Bad! We're returning a pointer to a temporary.
  return SwapPointers(long, &Zero()).0;
}

fn SwappedGood(long: const i32 *) -> const i32 * {
  // Okay, we're returning `long`.
  return SwapPointers(long, &Zero()).1;
}
```

&nbsp;

&nbsp;

#### **Self-reference to field (motivation)**

A class may want to safely hold a pointer to another field.

&nbsp;

```carbon
class PacketValidation {
  class Packet {
    var header: array(i32, 64);
    var category: i16;
    var flags: i16;
    var body: array(i32, 256);
  }

  var packet: Packet;
  // A non-owning pointer to somewhere in `self.packet.header` or `self.packet.body`.
  var first_invalid: Optional(i32 *);
}
```

&nbsp;

#### **Self-reference into pointed-to thing (motivation)**

A class may want to safely hold a non-owning pointer into its owned heap data.

&nbsp;

```carbon
class DataAndCursor {
  // Some non-trivial data structure. A graph or linked list would also do.
  var data: Core.RelBuf(Core.RelBuf(Core.RelBuf(Core.RelBuf(i32))));
  // A non-owning pointer into `data`, rather than storing four indices to track
  // the position.
  var cursor: i32 *;
}
```

&nbsp;

#### **Preserving multiple lifetimes in a return (motivation)**

A class may group together multiple non-owning pointers with different
lifetimes.

&nbsp;

```carbon
class Scope {
  var id: i32;
}

class Context {
  // For the GoodWork example, Scopes are owned by the Context.
  fn GetExistingParentScope(ref self) -> ref Scope;
  fn GetExistingGlobalScope(ref self) -> ref Scope;
  private var scopes: Core.Buf(Scope);

  fn UseParent(self) -> bool;

  // For other examples, Context creates new Scopes.
  fn MakeNewParentScope(self) -> Scope;
  fn MakeNewGlobalScope(self) -> Scope;
}

class Work {
  // These pointers may alias. Work must not outlive either of them, but the Context
  // may live longer than Scope (or the other way around).
  var context: Context*;
  var scope: const Scope*;

  fn Go(self);
}

// The `scope` pointees can be reachable from `context` (so the pointers alias
// `context`).
//
// The returned struct contains aliasing pointers with independent lifetimes.
fn MakeWork(
    ref context: Context,
    ref parent: const Scope,
    ref global: const Scope) -> Work {
  if (context.UseParent()) {
    return { .context = &context, .scope = &parent };
  } else {
    return { .context = &context, .scope = &global };
  }
}

fn GoodWork(ref context: Context) -> Work {
  // Returns a value of a Scope object inside `context`.
  let ref parent: const Scope = context.GetExistingParentScope();
  let ref global: const Scope = context.GetExistingGlobalScope();
  // `work` contains aliasing `scope` and `context` pointers.
  // Both `context` and `scope` have a lifetime related to the incoming `context` and
  // can outlive any locals in this function.
  // Note `parent` and `global` alias with `context` here.
  let work: Work = MakeWork(ref context, ref parent, ref global);
  // Okay.
  return work;
}

fn BadWork(ref context: Context) -> Work {
  // Initializes a new Scope object.
  var parent: Scope = context.MakeNewParentScope();
  var global: Scope = context.MakeNewGlobalScope();
  // While the `context` in `work` can outlive our local scopes, the `scope` pointer
  // can not.
  let work: Work = MakeWork(ref context, ref parent, ref global);
  // BAD! The return contains the `scope` pointer outliving `parent` and `global`.
  return work;
}

class PendingWork {
  var context: Context*;
  var scope_id: i32;

  // Takes Work with two pointers, but only keeps the first one, allowing
  // PendingWork to outlive `scope`.
  fn FromWork(work: Work) -> PendingWork {
    return { .context = work.context, .scope_id = work.scope->id };
  }
}

fn CarefulWork(ref context: Context) -> PendingWork {
  // Initializes a new Scope object.
  var parent: Scope = context.MakeNewParentScope();
  var global: Scope = context.MakeNewGlobalScope();
  // While the `context` can outlive our local scopes, a `scope` pointer derived from
  // our local variables can not.
  let work: Work = MakeWork(ref context, ref parent, ref global);
  // Okay. Only holds the `context` pointer from `work`. Can outlive `parent`
  // and `global`.
  return PendingWork.FromWork(work);
}
```

&nbsp;

#### **Generic types with non-owning pointers inside (motivation)**

The QueueTask code wants to receive a generic task but it wants to be able to
(safely) keep it around beyond the execution of its function body.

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

// The `task` must contain no unowned pointers, or pointers to things that
// will live indefinitely.
fn QueueTask[T: Task](ref context: Context, var task: T) {
  // Keep the `task` around for later. If it has non-owning pointers inside, how will
  // we know if they are valid when it's later used? How do we know if it has non-owning
  // pointer inside?
  context.global_tasks.PushBack(Core.Box.Make(~task));
}

fn BadTask(ref context: Context) {
  var local_count: i32 = 1;
  class Bad {
    var count: const i32*;
    impl as Task { ... }
  }
  QueueTask(ref context, {.count = &local_count} as Bad);
  // BAD! context is now holding a dangling pointer to `count`.

  QueueTask(ref context, {.count = &context.count} as Bad);
  // BAD! the pointer to context can outlive the context itself.
}

fn GoodTask(ref context: Context) {
  class Good {
    var count: i32;
    impl as Task { ... }
  }
  QueueTask(ref context, {.count = 1} as Good);
  // Okay.
}

// The `task` must contain no unowned pointers, or pointers to things that
// will live at least as long as `context`.
fn QueueTaskIn[T: Task](ref context: Context, var task: T) {
  // These tasks are only kept around while `context` is alive.
  context.local_tasks.PushBack(Core.Box.Make(~task));
}

var global: const i32 = 1;

fn StaticTask(ref context: Context) {
  class NotBad {
    var count: const i32*;
    impl as Task { ... }
  }
  // Okay this time. There's a pointer but lives forever.
  QueueTask(ref context, {.count = &global} as NotBad);

  // Also okay. Global variables will outlive context.
  QueueTaskIn(ref context, {.count = &global} as NotBad);

  // Also okay. A pointer derived from context will live as long as context.
  QueueTaskIn(ref context, {.count = &context.count} as NotBad);
}
```

&nbsp;

#### **Generics and specialization with pointers (motivation)**

Specifics and specializations of an impl may create different behaviour wrt
holding/returning pointers, even including introducing dangling pointers.

&nbsp;

```carbon
// E contains a pointer iff `T` does.
class E(T: type) {
  // This may be, or contain, a pointer.
  var e: T;
}

// Sometimes returns a pointer.
fn ReturnGeneric[T: type](var t: T) -> E(T) {
  return {.e = ~t};
}
```

&nbsp;

```carbon

interface Factory(T: type) {
  let Result: type;
  fn Make(self, ref f: T) -> Result;
}


impl E(i32*) as Factory(i32) where .Result = i32* {
  fn Make(self, ref _: i32) -> i32* { return self.e; }
}

fn F1(e1: E(i32*)) -> i32* {
  var i1: i32 = 1;
  let r1: i32* = e1.Make(ref i1);
  // Okay. Returning an input pointer.
  return r1;
}


class Ptr(T: type) {
  var p: T*;
}

final impl forall [T: type] Ptr(T) as Factory(i32)
                                      where .Result = T* {
  fn Make(self, ref _: i32) -> T* { return self.p; }
}

fn F2[T: type](p2: Ptr(T)) -> T* {
  var i2: i32 = 2;
  let r2: T* = p2.Make(ref i2);
  // Okay. Returning an input pointer.
  return r2;
}

// Note, not `E(i32*)` as above!
impl E(i32) as Factory(i32) where .Result = i32* {
  fn Make(self, ref p: i32) -> i32* { return &p; }
}

fn F3(e3: E(i32)) -> i32* {
  var i3: i32 = 3;
  let r3: i32* = e3.Make(ref i3);
  // BAD! Returning the address of the local `i3`.
  return r3;
}


fn F4[T: type](e4: E(T)) -> E(T).impl(Factory(i32).Result) {
  var i4: i32 = 4;
  let r4: E(T).impl(Factory(i32).Result) = e4.Make(ref i4);
  // BAD for definition checking, it can be bad!
  // Goal is to reject because we didn't prove this to be safe.
  // Returns the address of the local `i4` if `T == i32` but not if `T == i32*`.
  return r4;
}
```

&nbsp;

### **Inspiration & Background (lifetimes)**

Rust

-   [https\://learning-rust.github.io/docs/ownership/](https://learning-rust.github.io/docs/ownership/)
-   [https\://learning-rust.github.io/docs/borrowing/](https://learning-rust.github.io/docs/borrowing/)
-   [https\://learning-rust.github.io/docs/lifetimes/](https://learning-rust.github.io/docs/lifetimes/)
-   Polonius, the future Rust borrow checker:
    [https\://www\.youtube.com/watch?v=\_agDeiWek8w](https://www.youtube.com/watch?v=_agDeiWek8w)
    -   Potential for self-referential lifetimes (refs into other fields) in a
        class.
    -   Based on live borrow sets instead of mapping lifetimes to source
        ranges.
    -   If you prefer text:
        [https\://smallcultfollowing.com/babysteps/blog/2023/09/22/polonius-part-1/](https://smallcultfollowing.com/babysteps/blog/2023/09/22/polonius-part-1/)
-   Specialization unsoundness:
    -   [https\://hackmd.io/GMAa81XCTFuzpW2lhUzI-g](https://hackmd.io/GMAa81XCTFuzpW2lhUzI-g)
    -   [https\://aturon.github.io/blog/2017/07/08/lifetime-dispatch/](https://aturon.github.io/blog/2017/07/08/lifetime-dispatch/)

&nbsp;

## **Shared mutation**

### **Motivating examples (shared mutation)**

Common definitions

```carbon
interface Iterate {
  // Returns `None` if container is empty, otherwise
  // returns a cursor identifying the first element.
  fn Start(self) -> Optional(i32);

  // Return `None` if `cursor` was the last element,
  // otherwise returns a cursor identifying the next
  // element.
  fn Next(self, cursor: i32) -> Optional(i32);

  // Returns a reference to the element identified by
  // `cursor`.
  fn Ref(ref self, cursor: i32) -> ref i32;

  // Returns the value of the element identified by
  // `cursor`.
  fn Val(self, cursor: i32) -> val i32;

  // Number of elements in container.
  fn Size(self) -> i32;
}

class Vec {
  // May reallocate, invalidating references to elements.
  fn PushBack(ref self, x: i32);

  // Invalidates cursors.
  fn Clear(ref self);

  extend impl as Iterate {
    fn Start(self) -> Optional(i32) {
      return if (self.len > 0) then 0 else None;
    }

    fn Next(self, var cursor: i32) -> Optional(i32) {
      ++cursor;
      return if cursor < self.len then cursor else None;
    }

    fn Ref(ref self, cursor: i32) -> ref i32 {
      Assert(cursor >= 0);
      Assert(cursor < self.len);
      return self.buf[cursor];
    }

    fn Val(self, cursor: i32) -> val i32 {
      Assert(cursor >= 0);
      Assert(cursor < self.len);
      return self.buf[cursor];
    }
  }

  private var buf: Core.Buf(i32);
  private var len: i32;
  private var capacity: i32;
}

fn Make() -> Vec;
```

&nbsp;

#### **Use after free (motivation)**

Desirable to diagnose this as an error at compile time

```carbon
fn UseAfterFree() {
  var v: Vec = Make();
  if let cursor: i32 = v.Start() {
    let ref first: i32 = v.Ref(cursor);
    v.PushBack(11);
    // BAD!
    first += 1;
  }
}

class C {
  var v: Vec;
}

fn UseAfterFree() {
  var c: C = { .v = Make() };
  if let cursor: i32 = c.v.Start() {
    let ref first: i32 = c.v.Ref(cursor);
    c = { .v = Make() };
    // BAD!
    first += 1;
  }
}
```

&nbsp;

#### **Bubble sort (motivation)**

Desirable to allow this code

```carbon
// Helper for `BubbleSort`, next.
// Swaps elements of `v` starting with `right_cursor` with
// `left_ref` to make `left_ref` the smallest.
//
// `left_ref` is a reference into (is reachable from/aliases with) `v`.
fn Bubble[T: Iterate]
    (ref v: T, ref left_ref: i32, var right_cursor: i32) {
  while (true) {
    // `right_ref` aliases with `v` and potentially `left_ref`.
    let ref right_ref: i32 = v.Ref(right_cursor);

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
fn BubbleSort[T: Iterate](ref v: T) {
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

#### **Find (motivation)**

Desirable to allow this code

```carbon
fn Find[T: Iterate](v: T, element: i32) -> Optional(i32);

fn CallFind[T: Iterate](ref v: T, ref element: i32) {
  // Okay.
  Find(v, element);
}
```

&nbsp;

#### **SetToAverage (motivation)**

Calls to `SetToAverage` should only be allowed if arguments don't alias.

```carbon

fn SetToAverage[T: Iterate](v: T, ref result: i32);

fn CallSetToAverageError[T: Iterate](ref v: T) {
  if let start: i32 = v.Start() {
    // BAD!
    SetToAverage(v, ref v.Ref(start));
  }
}

fn CallGeneric[T: Iterate](ref v: T, ref result: i32) {
  // Unknown if bad?
  SetToAverage(v, ref result);
}

fn AllowedCallToSetToAverage() {
  var v: auto = Make();
  var avg: i32 = 0;
  // Okay.
  SetToAverage(v, ref avg);
}
```

&nbsp;

### **Inspiration & Background (shared mutation)**

Ante

-   [https\://antelang.org/docs/language/\#borrowing](https://antelang.org/docs/language/#borrowing)
-   [https\://antelang.org/docs/language/\#shared-mutability](https://antelang.org/docs/language/#shared-mutability)
-   [https\://antelang.org/blog/safe\_shared\_mutability/](https://antelang.org/blog/safe_shared_mutability/)
-   Tree borrows: Rust’s proposed aliasing model
    -   Overview:
        [https\://www\.ralfj.de/blog/2023/06/02/tree-borrows.html](https://www.ralfj.de/blog/2023/06/02/tree-borrows.html)
    -   Detailed:
        [https\://perso.crans.org/vanille/treebor/](https://perso.crans.org/vanille/treebor/)
    -   Conference paper:
        [https\://pldi25.sigplan.org/details/pldi-2025-papers/42/Tree-Borrows](https://pldi25.sigplan.org/details/pldi-2025-papers/42/Tree-Borrows)

### **Proposed safety model (shared mutation)**

#### **Pointer types**

We have 4 placeholder modifiers that can be applied to (non-owning) pointers or
references:

-   `exclusive`: like Rust, exclusive and allows mutation, including mutation
    that changes the shape of the object (for example, operations that would be
    considered to invalidate iterators on a container). In particular,
    destruction or relocation requires exclusive access.
-   `immutable`: like Rust, reference to an immutable object, that may be
    shared, including across threads (but is shallow immutable)
-   `unsafe`: allowed to do anything
-   `shared`: allows aliasing, mutation, but is not
    [send/sync](https://doc.rust-lang.org/nomicon/send-and-sync.html) and so
    can't be shared across threads (appropriated from Ante, addition to Carbon
    compared to Rust). Can't be used to perform operations that are problematic
    if there are other references, such as those that would invalidate a
    container's iterators.

&nbsp;

A value binding internally holds an `immutable` reference if the type has a
reference value representation. It is assumed to have all the same restrictions
if the value representation for the type is not known.

&nbsp;

Note: we might merge const and immutable later, but we are going to consider
that as a later step.

&nbsp;

In addition to the lifetime information that all pointers and references have,
`shared` pointers and references need to specify whether they reference anything
that (potentially) overlaps another `shared` pointer/reference. So `shared`
pointers are additionally parameterized by a _place set_.

#### **PlaceSet**

A `PlaceSet` is a non-empty set of `var`s or their data members. Each element is
identified by the name part of a `var` binding, followed by an optional sequence
of member names (each naming a data member of the type of the previous).

&nbsp;

Only shared pointers and references have `PlaceSet`.

##### Bindings

-   A `var` binding creates a new `PlaceSet`, with itself as its only element.
-   A `ref` or non-copying `val` binding is associated with the `PlaceSet` of
    its scrutinee.

##### Returns

-   An initializing return has the `PlaceSet` of the `var` that it initializes.
    Inside the body of the function this is the `var` of the `returned var`.
-   A `ref` or non-copying `val` return has the union of the `PlaceSet` of the
    parameters it borrows from (originally written using `bound` parameters from
    proposal #5434, which were removed in proposal #8110 so lifetime
    relationships are expressed via place sets instead).
    -   This is part of why the `PlaceSet` is a set.
    -   Specifying `PlaceSet` explicitly in the return will be discussed as
        part of
        [Data structures and shared ownership](#data-structures-and-shared-ownership).
-   A return type with multiple lifetime bounds inside would require naming
    which parameter or place set each one can alias in the return type
    signature.

##### Classes

-   A class has an implicit `PlaceSet` parameter that gives the `PlaceSet` of
    the `var` it is stored in.
-   A `var` field of a class has its own `PlaceSet` that has the class'
    `PlaceSet` as a parent/prefix.

&nbsp;

Example:

```carbon
// Has implicit `PlaceSet` parameter, call it `A` (associated with `self`).
class C {
  // The `PlaceSet` for `d` is `A.d` which means {`a.d` forall `a` in A}.
  var d: D;
  // The `PlaceSet` for `e` is `A.e` which means {`a.e` forall `a` in A}.
  var e: E;
}

var c: C = ...;
```

&nbsp;

-   Something borrowing from `c` aliases a borrow of `c.d` or `c.e`.
-   Something borrowing from `c.d` does not alias a borrow of `c.e`.

&nbsp;

Following a shared pointer member of a class gives something with the `PlaceSet`
of the pointer, and is independent of the `PlaceSet` of the containing class.

##### Covering and implicit conversions {#covering-and-implicit-conversions}

Assigning a shared pointer to another, you can gain more aliasing in the
resulting view of the pointee, but you can not reduce aliasing. Stated another
way: you can assign shared pointers when the aliasing of the right hand side is
in some sense a subset of the memory of the left side.

-   `PlaceSet` `A` _covers_ `PlaceSet B` if for every element of `b` in `B`,
    there is an element `a` of `A` that is a prefix of (or equal to) `b`.
-   The `PlaceSet` of a class covers all of its data members.
-   This example is allowed if `PlaceSet` `A` covers `PlaceSet B`, due to an
    implicit conversion defined for `shared` pointers and references:&nbsp;

```carbon
let q: T shared(B) * = ...;
let p: T shared(A) * = q;
```

-   This defines how `PlaceSet` interacts with variance.

##### Overlap, disjoint, and borrowing {#overlap,-disjoint,-and-borrowing}

-   Two `PlaceSet`s `A` and `B` _overlap_ if there exists some element `a` of
    `A` and `b` of `B` where `a` is a prefix of `b` or `b` is a prefix of `a`
    (or they are the same).
-   Otherwise `A` and `B` are _disjoint_.
-   An `exclusive` pointer or reference may be reborrowed as a `shared` pointer
    or reference.
    -   The `exclusive` binding is the `PlaceSet` of the result.
    -   While there is a `shared` borrow of an `exclusive` binding, you can
        continue to make new `shared` borrows of it.
    -   The `exclusive` binding may then not be used until all `shared`
        reborrows are done, which is to say none of the live `shared`
        references and pointers overlap the `exclusive` binding.
        -   Can't interleave shared and exclusive access, just like you
            can't interleave exclusive and immutable access.
-   A `shared` pointer or reference may be reborrowed as an `immutable` pointer
    or reference.
    -   This is particularly common and important since this is what allows a
        `shared` reference to be passed to a value binding.
    -   Converting to immutable violates its contract if other shared mutable
        references are used to mutate while the immutable reference is live.
        -   Thread safety of immutable references can’t be upheld if there
            are also shared mutable references in use on other threads.
    -   All `shared` pointers or references in scope that overlap are borrowed
        at the same time, and may not be used until the `immutable` borrow is
        no longer live.
        -   Additional `immutable` borrows may be created during that time,
            the `shared` bindings may only be used after all of them are no
            longer live, including `immutable` borrows returned from a
            function that is derived from an input `shared` borrow.
        -   Can't interleave shared and immutable access, just like you
            can't interleave shared and exclusive or exclusive and immutable
            access.
        -   Receiving a returned `immutable` pointer from a function also
            reborrows any shared pointer parameter it aliases. So anything
            that aliases can't be used until the return value is no longer
            live.

```carbon
fn F(ref shared r: R) -> ref immutable Q;

fn G(ref shared r: R) {
  let p: R shared * = &r;
  // `q` borrows from `r`
  let ref immutable q: Q = F(ref r);
  // Can't use `r` or `p` here (except to reborrow as immutable).
  q.Use();
  // `r` and `p` may be used again.
}
```

-   This means that `shared` arguments to functions must be disjoint from any
    non-copying value parameters, since the immutable borrow for the value
    acquisition means that anything overlapping can't be used.
-   Example:
    [https\://carbon.godbolt.org/z/d98z5Eqhr](https://carbon.godbolt.org/z/d98z5Eqhr)

##### Aliasing constraints

Functions will need the ability to restrict the relationship between the
`PlaceSet` of their different parameters.

&nbsp;

-   By default, parameters are unconstrained, and so each pair of parameters may
    have [overlapping](#overlap,-disjoint,-and-borrowing) `PlaceSet`.
    -   Expectation is that the compiler can give a diagnostic if constraints
        are needed by the body of the function definition.
-   To support calling a function that has both value and shared
    reference/pointer parameters, we will want some way to say a parameter (or
    set of parameters?) is [disjoint](#overlap,-disjoint,-and-borrowing) from
    another parameter's (or set of parameters') `PlaceSet`.
    -   Placeholder syntax:
        `fn F(x: .., y: ...) require disjoint(x, y) -> ...`
-   We may also want to have a way to specify that one parameter's `PlaceSet`
    [covers](#covering-and-implicit-conversions) another's, to support
    assignments between them, or as part of saying one parameter overlaps two
    others that do not overlap.

## **Data structures and shared ownership**

### **Motivating examples (data structures)**

#### **Data structure for bubble sort (motivation)**

Desirable to allow this code.

```carbon
class BubbleParams(T: Iterate) {
  var v: T*;
  // `left_ref` is a reference into (pointee is reachable from/aliases with) `v`.
  var left_ref: i32*;
  var right_cursor: i32;
}

// Helper for `BubbleSort`, next.
// Swaps elements of `v` starting with `right_cursor` with
// `left_ref` to make `left_ref` the smallest.
fn Bubble[T: Iterate](var params: BubbleParams(T)) {
  // `left_ref` aliases `params.v` (and `params.left_ref`)
  let ref shared left_ref: i32 = *params.left_ref;
  while (true) {
    // `right_ref` aliases with `params` (both `.v` and `.left_ref`).
    let ref right_ref: i32 = params.v->Ref(params.right_cursor);

    if (right_ref < left_ref) {
      var temp: i32 = left_ref;
      left_ref = right_ref;
      right_ref = temp;
    }
    params.right_cursor = params.v->Next(params.right_cursor)
        else break;
  }
}

// Puts the smallest element in the first position, then
// puts the smallest element in what remains in the second,
// and so on.
fn BubbleSort[T: Iterate](ref v: T) {
  var left_cursor: i32 = v.Start() else return;
  while (true) {
    let ref left_ref: i32 = v.Ref(left_cursor);
    if let right_cursor: i32 = v.Next(left_cursor) {
      Bubble({.v = &v, .left_ref = &left_ref,
              .right_cursor = right_cursor});
    }
    left_cursor = v.Next(left_cursor) else return;
  }
}
```

&nbsp;

#### **Shared ownership using reference counting (motivation)**

Shared ownership of an object allows aliasing in long-lived heap objects that
are accessed in call stacks wholly unrelated to where they were created and
where static aliasing information is unavailable from the code structure.

&nbsp;

```carbon
// Shared ref-counted ownership of T.
class Rc(T: type) {
  fn Make(t: T) -> Self;

  // These use ref self to make it clear that there is no copy.

  fn Clone(ref self: const Self) -> Self;
  fn Get(ref self: const Self) -> T;
  // Mutable access common in C++ (std::shared_ptr, scoped_refptr, etc).
  fn GetMut(ref self: const Self) -> ref T;

  private var data: {.t: T, .refs: i32}*;
}

class C {
  value_rep = const ref;
  var i: i32;
}

fn F(c: C, var p: Rc(C)) -> i32 {
  var copy: i32 = c.i;
  // Should not affect `c`
  ++p.GetMut().i;
  // `c` is an immutable value, so this should always be even.
  return copy + c.i;
}

class HoldsRc {
  var p1: Rc(C);
  var p2: Rc(C);
}

fn CallsF(ref h: HoldsRc) -> i32 {
  // Only okay if `p1` and `p2` are not clones.
  return F(h.p1.Get(), h.p2);
}

fn Trouble() {
  var p: Rc(C) = Rc(C).Make({.i = 1});
  var h: HoldsRc = {.p1 = p.Clone(), .p2 = p.Clone()};
  // BAD: mutates memory that should be immutable since it
  // is being referenced by a value.
  CallsF(ref h);
}
```

#### **Pointer cycles (motivation)**

Data structures may desire back-edges. Doubly-linked lists are another common
example. But these pointers are no longer to the same self object.

&nbsp;

```carbon
class Node {
  // Non-owning pointer to the parent that has an owning pointer to `self`.
  //
  // The parent will outlive `self` as long as the pointer value stays correct,
  // but it could point to an incorrect node, for example if the child was moved
  // to a different point in the tree.
  var parent: Optional(Node *);
  var left_child: Optional(Core.Box(Node));
  var right_child: Optional(Core.Box(Node));
}
```

&nbsp;
