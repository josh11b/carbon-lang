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
    -   proposed safety model
    -   working through examples
-   Shared mutation
    -   motivating examples
    -   proposed safety model
    -   working through examples
-   Data structures and shared ownership
    -   motivating examples
    -   proposed safety model
    -   working through examples
-   Remaining problems, questions, and open issues
    -   to be expanded as we go along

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
    value binding (for types using a reference value representation) are not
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
        anyway for value bindings with reference value representations.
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

```rust
// A heap allocated T object. Like std::unique_ptr, but constructed
// from `T` not `T*`.
//
// It uses a non-copying value representation.
class Core.Box(T:! type) { ... }


// A heap allocated resizable buffer of `T`s. Like std::vector but
// with an inline small-buffer optimization, so it is not trivially
// relocatable.
//
// It uses a non-copying value representation.
class Core.Buf(T:! type) { ... }


// A heap allocated resizable buffer of `T`s. Like std::vector that
// has a stable pointer under relocation and is trivially relocatable.
//
// It uses a non-copying value representation.
class Core.RelBuf(T:! type) { ... }
```

&nbsp;

#### **Returning pointers (motivation)**

Desirable to diagnose these errors at compile time

&nbsp;

Returning pointers directly.

```rust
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

```rust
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

fn F() {  var b: Core.Box(i32) = Core.Box(i32).Make(5);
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

```rust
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

```rust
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

```rust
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

```rust
class Scope {
  var id: i32;
}

class Context {
  // For the GoodWork example, Scopes are owned by the Context.
  fn GetExistingParentScope[ref self: Self]() -> ref Scope;
  fn GetExistingGlobalScope[ref self: Self]() -> ref Scope;
  private var scopes: Core.Buf(Scope);

  fn UseParent[self: Self]() -> bool;

  // For other examples, Context creates new Scopes.
  fn MakeNewParentScope[self: Self]() -> Scope;
  fn MakeNewGlobalScope[self: Self]() -> Scope;
}

class Work {
  // These pointers may alias. Work must not outlive either of them, but the Context
  // may live longer than Scope (or the other way around).
  var context: Context*;
  var scope: const Scope*;

  fn Go[self: Self]();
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
    return { .context: &context, .scope: &parent };
  } else {
    return { .context: &context, .scope: &global };
  }}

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
  var parent: Scope = context->MakeNewParentScope();
  var global: Scope = context->MakeNewGlobalScope();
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
    return { .context = work.context, .scope_id = work.scope.id };
  }
}

fn CarefulWork(ref context: Context) -> PendingWork {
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

#### **Generic types with non-owning pointers inside (motivation)**

The QueueTask code wants to receive a generic task but it wants to be able to
(safely) keep it around beyond the execution of its function body.

&nbsp;

```rust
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
fn QueueTask[T:! Task](ref context: Context, var task: T) {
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
  QueueTask(context, {.count = &local_count} as Bad);
  // BAD! context is now holding a dangling pointer to `count`.

  QueueTask(context, {.count = &context.count} as Bad);
  // BAD! the pointer to context can outlive the context itself.
}

fn GoodTask(ref context: Context) {  class Good {
    var count: i32;
    impl as Task { ... }
  }
  QueueTask(context, {.count = 1} as Good);
  // Okay.
}

// The `task` must contain no unowned pointers, or pointers to things that
// will live at least as long as `context`.
fn QueueTaskIn[T:! Task](ref context: Context, var task: T) {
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
  QueueTask(context, {.count = &global} as NotBad);

  // Also okay. Global variables will outlive context.
  QueueTaskIn(context, {.count = &global} as NotBad);

  // Also okay. A pointer derived from context will live as long as context.
  QueueTaskIn(context, {.count = &context.count} as NotBad);
}
```

&nbsp;

#### **Generics and specialization with pointers (motivation)**

Specifics and specializations of an impl may create different behaviour wrt
holding/returning pointers, even including introducing dangling pointers.

&nbsp;

```rust
// E contains a pointer iff `T` does.
class E(T:! type) {
  // This may be, or contain, a pointer.
  var e: T;
}

// Sometimes returns a pointer.
fn ReturnGeneric[T:! type](var t: T) -> E(T) {
  return {.e: ~t};
}
```

&nbsp;

```rust

interface Factory(T:! type) {
  let Result:! type;
  fn Make[self: Self](ref f: T) -> Result;
}


impl E(i32*) as Factory(i32) where .Result = i32* {
  fn Make[self: Self](ref _: i32) -> i32* { return self.e; }
}

fn F1(e1: E(i32*)) -> i32* {
  var i1: i32 = 1;
  let r1: i32* = e1.Make(ref i1);
  // Okay. Returning an input pointer.
  return r1;}


class Ptr(T:! type) {
  var p: T*;
}

final impl forall [T:! type] Ptr(T) as Factory(i32)
                                       where .Result = T* {
  fn Make[self: Self](ref _: i32) -> T* { return self.p; }
}

fn F2[T:! type](p2: Ptr(T)) -> T* {
  var i2: i32 = 2;
  let r2: T* = p2.Make(ref i2);
  // Okay. Returning an input pointer.
  return r2;}

// Note, not `E(i32*)` as above!
impl E(i32) as Factory(i32) where .Result = i32* {
  fn Make[self: Self](ref p: i32) -> i32* { return &p; }
}

fn F3(e3: E(i32)) -> i32* {
  var i3: i32 = 3;
  let r3: i32* = e3.Make(ref i3);
  // BAD! Returning the address of the local `i3`.
  return r3;}


fn F4[T:! type](e4: E(T)) -> E(T).(Factory(i32).Result) {
  var i4: i32 = 4;
  let r4: E(T).(Factory(i32).Result) = e4.Make(ref i4);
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

### **Proposed safety model (lifetimes)**

References have a set of loans, representing what they are borrowing from, like
Rust, referred to as their "lifetime," which we think of as a generic parameter
on reference and pointer types. Most important is the relationship between what
the return value can reference from the arguments, which is currently expressed
using `bound`.

&nbsp;

-   A lifetime `bound` modifies a `ref` binding or a pointer `type`.
    -   A `type` (like a `class`, a `struct` or a `tuple`) can have multiple
        pointers inside; they may have different lifetimes and may need to be
        distinguished later.
-   A lifetime `bound` can specify a lifetime from inside a type, instead of
    referring to the whole type.
    -   A class parameter with many pointer fields but only one field from the
        class is represented in the return type.
-   A lifetime bound in a `class` may be `self`, or possibly a specific field in
    `self`.
    -   This makes the class no-longer trivially relocatable.
    -   Is it _movable at all_ or effectively
        [`Pin`](https://doc.rust-lang.org/stable/std/pin/struct.Pin.html)’d?
-   A lifetime `bound` can modify a generic facet type.
    -   All constructions of a facet value with that facet type must satisfy
        the lifetime `bound`.
-   A lifetime bound can be `static` which is the longest possible lifetime.
-   A specialization can _remove_ a lifetime `bound` from a type or function
    signature, but can not add one.
-   A `bound` on an associated constant must refer to a name from the `Self`
    type unless the `interface` itself introduces a `bound` name.
-   A generic type without a `bound` applied externally may or may not have a
    lifetime `bound` (a pointer) within it, and its presence is unobservable in
    generic code that does not have a specialization to specify. If there is an
    external `bound` applied, then the generic type will not match types which
    can not satisfy the lifetime `bound`.
-   The `bound(self)` lifetime bound is implicitly introduced in the definition
    of a class.
-   The `bound(static)` lifetime bound is always present and can be referred to
    anywhere a bound refers to a name.

&nbsp;

Bound positioning:

-   A `bound` can **introduce** a name when placed:
    -   In a class name signature (in a class defn or in a class name ref)
    -   In an interface name signature (in an interface defn or in an
        interface name ref)
    -   On a parameter `ref` or value binding
        -   If the name is omitted, it gets the name of the parameter.
    -   On a class name or pointer in a parameter type
        -   If the name is omitted or written as `_`, it gets a unique
            unwritable name.
    -   On a class name or pointer in an impl `Self` type.
-   Other rules:
    -   A `bound` that re-introduces an existing name just shares the same
        lifetime bound as the existing one, as if unioned together, such as
        two parameters that share the same lifetime `bound`.
    -   The names `self` and `static` can not be introduced as names.

&nbsp;

-   A `bound` must **refer to** some name when placed:
    -   In an associated constant definition
    -   In an associated constant rewrite value type
    -   On a `ref` or value return type
    -   On a pointer in a return type
-   Other rules:
    -   A `bound` in a “refer to” position is inferred if the expression is a
        `ref` binding, is a pointer `type`, or a `type` with one or more
        pointers within.
    -   If a `bound` is placed (or inferred) on/in return type **without a
        name**, it is the shortest lifetime (the union) of all lifetimes in
        the function’s parameters (as if they all used the same name).
        -   Potential alternate rule: If there’s more than one lifetime in
            the parameters, and no lifetime associated with self, any
            lifetime `bound` in/on the return type must be explicitly named.
            If there’s a `self`, any return lifetime will be inferred as
            that. If there’s only one `bound` lifetime in the parameters,
            any return lifetime will be inferred as that.

&nbsp;

&nbsp;

&nbsp;

Some questions:

&nbsp;

Is it sufficient to just apply `bound` to the outermost ref/pointer type in the
case of a `ref T*` or `T***` etc? The `bound` would need to be the shortest of
all lifetime bounds that appear in the pointer chain.

&nbsp;

### **Working through examples (lifetimes)**

#### **Returning pointers (worked)**

Desirable to diagnose these errors at compile time

&nbsp;

```rust
fn ReturnDangling() -> i32* {
  var i: i32 = 1;
  // ❌ Error: returned pointer has a lifetime which is inexpressible to the caller.
  return &i;
}


fn ReturnSneakierOkay(bound b: Core.Box(i32)) -> const i32 * {
  // Okay. Returns a pointer from inside the `b` value which outlives this function.
  return &*b;
}

fn ReturnSneakierDangling(var b: Core.Box(i32)) -> const i32 * {
  // ❌ Error: returned pointer has a lifetime which is inexpressible to the caller.
  return &*b;
}
```

&nbsp;

Returned pointers can be part of a class, in which case the pointer is part of a
class defn.

```rust
class bound(p) C {
  var count: bound(p) const i32 *;
}

// Maybe we can infer the single bound parameter maps to `C.bound(p)`, as we know
// about the param. But it may be better to say it in the return type (like the ref
// or * says something in a pointer return).
fn ReturnSmuggledOk(bound b: Core.Box(i32)) -> bound(b) C {
  // Okay. Returns a pointer from inside the `b` value which outlives this function.
  return {.count = &*b};
}

// ❌ Error: There is no bound that can be specified on the `C` return type.
// The returned pointer has a lifetime which is inexpressible to the caller
// so the caller can not possibly bound its use correctly (in this case it'd
// be dangling immediately).
fn ReturnSmuggledDangling(var b: Core.Box(i32)) -> bound(??) C {
  // HERE
  return {.count = &*b};
}
```

&nbsp;

Returned pointers can be part of an aggregate type (like a tuple), where the
pointers are still written directly in the return type.

```rust
// The caller needs to know that the lifetimes of the returned pointers are
// exchanged; otherwise they would need to be merged and it would lose the
// ability to keep a returned pointer around as long as it is actually valid.
fn SwapPointers(bound a: const i32 *, bound b: const i32 *) ->
    (bound(b) const i32 *, bound(a) const i32 *) {
  return (b, a);
}

fn Zero() -> i32 { return 0; }

fn SwappedBad(bound long: const i32 *) -> const i32 * {
  // ❌ Error: The lifetime of .0 is the lifetime of the temporary 0, returning a
  // pointer to it would require extending its lifetime to the same as that of `long`.
  var zero: i32 = Zero();
  return SwapPointers(long, &zero).0;
}

// Optional: Write the `bound` on the return type even though there's one `bound` input?
fn SwappedGood(bound long: const i32 *) -> bound(long) const i32 * {
  // Okay, we're returning `long`, the returned lifetime matches.
  return SwapPointers(long, &Zero()).1;
}
```

&nbsp;

#### **Self-reference to field (worked)** {#self-reference-to-field-(worked)}

A class may want to safely hold a pointer to another field.

&nbsp;

```rust
class PacketValidation {
  class Packet {
    var header: array(i32, 64);
    var category: i16;
    var flags: i16;
    var body: array(i32, 256);
  }

  var packet: Packet;
  // A non-owning pointer to somewhere in `self.packet.header` or `self.packet.body`.
  //
  // Optionally, we could say `bound(.packet)` to express what field it refers to?
  var first_invalid: Optional(bound(self) i32 *);
}
```

&nbsp;

Such a class **can not** be trivially relocated.

&nbsp;

#### **Self-reference into pointed-to thing (worked)**

A class may want to safely hold a non-owning pointer into its owned heap data.

&nbsp;

```rust
class DataAndCursor {
  // Some non-trivial data structure. A graph or linked list would also do.
  var data: Core.RelBuf(Core.RelBuf(Core.RelBuf(Core.RelBuf(i32))));
  // A non-owning pointer into `data`, rather than storing four indices to track
  // the position.
  //
  // Optionally, we could say `bound(.data)` to express what field can reach it? That
  // maybe helpful for splitting borrows of separate fields in a class: knowing you
  // can't mutate `.data` without affecting `.cursor`, but you can mutate other fields.
  var cursor: bound(self) i32 *;
}
```

&nbsp;

This class **can** be trivially relocated (since `RelBuf` can be, and it points
_through_ `RelBuf` to a stable address), but it’s hard-to-impossible for the
compiler to be sure about it. And if there was another `i32` field, it’s hard to
know the pointer never points there, unless the bound annotation restricts it
somehow.

&nbsp;

#### **Preserving multiple lifetimes in a return (worked)**

A class may group together multiple non-owning pointers with different
lifetimes. If multiple lifetimes within a returned type are collapsed together
it reduces expressivity.

&nbsp;

```rust

class Scope {
  var id: i32;
}

class Context {
  // For the GoodWork example, Scopes are owned by the Context.
  fn GetExistingParentScope[bound ref self: Self]() -> ref const Scope;
  fn GetExistingGlobalScope[bound ref self: Self]() -> ref const Scope;
  private var scopes: Core.Buf(Scope);

  fn UseParent[self: Self]() -> bool;

  // For other examples, Context creates new Scopes.
  fn MakeNewParentScope[self: Self]() -> Scope;
  fn MakeNewGlobalScope[self: Self]() -> Scope;
}

// The Context and Scope pointers have independent lifetimes. `Work` itself can not
// outlive either pointer. It's possible to put a pointer with a longer lifetime in
// either field, and pull it back out, without its lifetime being shortened to the
// lifetime of the other pointer.
class bound(c, s) Work {
  // But why not put the bound on the var? Why is it on the type? We can simply
  // combine these fields into a nested type on a single var, like a tuple
  // (Context*, Scope*) or a class. Then how would it be expressed on the var
  // binding?
  var context: bound(c) Context *;
  var scope: bound(s) const Scope*;

  fn Go[self: Self]();
}

// The `scope` pointees can be reachable from `context` (so the pointers alias
// `context`).
//
// The returned struct contains aliasing pointers with independent lifetimes. The
// two Scope pointers share the same lifetime bound as they get collapsed to one
// lifetime in the output struct, but are kept independent from the Context pointer.
fn MakeWork(
    // Implicitly named bound(my_c).
    bound ref my_c: Context,
    // Explicitly named bound, so it can be repeated.
    bound(my_s) ref parent: const Scope,
    bound(my_s) ref global: const Scope) -> bound(my_c, my_s) Work {
  if (context.UseParent()) {
    return { .context: &my_c, .scope: &parent };
  } else {
    return { .context: &my_c, .scope: &global };
  }}

// The returned Work structure has a Scope pointer that came from Context, so it
// can share a lifetime bound with the Context pointer (and outlive this function body).
fn GoodWork(bound ref my_c: Context) -> bound(my_c, my_c) Work {
  // Returns a value of a Scope object inside (aliased with) `my_c` with
  // implied lifetime 'c.
  let ref parent: const Scope = my_c.GetExistingParentScope();
  let ref global: const Scope = my_c.GetExistingGlobalScope();
  // `work` contains aliasing `scope` and `context` pointers.
  // Both `my_c` and `scope` have a lifetime related to the incoming `context` and
  // can outlive any locals in this function.
  // Note `parent` and `global` have a lifetime derived from `context` here.
  let work: Work = MakeWork(ref my_c, ref parent, ref global);
  // Okay.
  return work;
}

// The returned Work structure has Scope pointer which has a separate (shorter) lifetime
// than context, as the pointee is a local variable. But the only lifetime bound we can
// name in the return signature is `context`, which requires a longer lifetime than a
// local variable can provide, which will lead to an error in the body.
fn BadWork(bound ref my_c: Context) -> bound(my_c, my_c) Work {
  // Initializes a new Scope object.
  var parent: Scope = my_c.MakeNewParentScope();
  var global: Scope = my_c.MakeNewGlobalScope();
  // While the `my_c` can outlive our local scopes, the `scope` pointer can not.
  //
  // The bounds on a local variable `Work` can all be implicit. They would determined
  // by the compiler to be: `bound(my_c, {bound(&parent), bound(&global)})`
  let work: Work = MakeWork(ref my_c, ref parent, ref global);
  // ❌ Error: The return contains the `scope` pointer which will outlive `parent`
  // and `global`. To return `scope` would require extending the lifetime to be
  // the same as `my_c` but lifetimes can not grow larger.
  return work;
}

// This class has only a single pointer, unlike `Work`, so it only needs to track a
// single lifetime bound.
class bound(my_c) PendingWork {
  var context: bound(my_c) Context *;
  var scope_id: i32;

  // Takes Work which two pointers with independent lifetimes, but only keeps the first
  // pointer. The returned PendingWork structure only needs to pass along the one
  // lifetime bound, allowing it to live safely beyond the bound of the Scope pointer.
  //
  // This can't be expressed with a single lifetime `bound`. We need to either invent
  // local names for, or refer to the names of, the lifetimes in Work. Local names work
  // better for aggregates, which don't have a type name to refer through.
  fn FromWork(bound work: bound(my_c, _) Work) -> bound(my_c) PendingWork {
    return { .context = work.context, .scope_id = work.scope.id };
  }
}

// The return only contains pointers with a lifetime related to the input Context
// (since it only contains a Context pointer). That allows PendingWork to outlive this
// function body.
fn CarefulWork(bound ref shared context: Context) -> PendingWork {
  // Initializes a new Scope object.
  var parent: Scope = context.MakeNewParentScope();
  var global: Scope = context.MakeNewGlobalScope();
  // While the `context` can outlive our local scopes, the `scope` pointer can not.
  let work: Work = MakeWork(ref context, ref parent, ref global);
  // Okay. Only holds the `context` pointer from `work`. The `FromWork` function takes
  // a Scope pointer as input but does not include it in the output, so the resulting
  // output can outlive `parent` and `global`.
  return PendingWork.FromWork(work);
}
```

&nbsp;

#### **Generic types with non-owning pointers inside (worked)**

The QueueTask code wants to receive a generic task but it wants to be able to
(safely) keep it around beyond the execution of its function body.

&nbsp;

```rust
interface bound(p) Task { ... }

class Context {
  // These tasks may be moved out of the Context and outlive it.
  var global_tasks: Core.Buf(Core.Box(dyn bound(static) Task));
  // These tasks can not outlive the Context (or have ownership disconnected from
  // the Context). They are like (and may contain) self-referential pointers.
  //
  // As the Task is generic, can we ever limit its bound to specific fields like
  // bound(.count)? Could that possibly be enforced?
  var local_tasks: Core.Buf(Core.Box(dyn bound(self) Task));

  // Given the `bound(self)` above, this class is not trivially relocatable, as it
  // could invalidate pointers, such as a pointer to `.count`.

  var count: i32;
}

// The `task` must contain no unowned pointers, or pointers to things that
// will live indefinitely.
fn QueueTask[T:! bound(static) Task](ref context: Context, var task: T) {
  // Keep the `task` around for later. If it has non-owning pointers inside, how will
  // we know if they are valid when it's later used? How do we know if it has non-owning
  // pointer inside?
  context.global_tasks.PushBack(Core.Box.Make(~task));
}

fn BadTask(ref context: Context) {
  var local_count: i32 = 1;
  class bound(c) Bad {
    var count: bound(c) const i32*;
    impl as Task() { ... }
  }
  // ❌ Error: Bad has a non-static lifetime, can't be expended to `static` which is
  // required by QueueTask.
  QueueTask(context, {.count = &local_count} as Bad);

  // ❌ Error: Bad has a non-static lifetime, can't be expended to `static` which is
  // required by QueueTask.
  QueueTask(context, {.count = &context.count} as Bad);
}

fn GoodTask(ref context: Context) {  class Good {
    var count: i32;
    impl as Task() { ... }
  }
  // Okay. GoodTask has no non-static lifetime within it.
  QueueTask(context, {.count = 1} as Good);
}

// The `task` must contain no unowned pointers, or pointers to things that
// will live at least as long as `context`.
fn QueueTaskIn[T:! bound(Lcontext) Task](ref(Lcontext) context: Context, var task: T) {
  // These tasks are only kept around while `context` is alive.
  context.local_tasks.PushBack(Core.Box.Make(~task));
}

var global: const i32 = 1;

fn StaticTask(ref context: Context) {
  class NotBad {
    var count: bound(static) const i32*;
    impl as Task() { ... }
  }
  // Okay this time. There's a pointer but it's lifetime is at least as
  // long as the required `bound(Lcontext)`.
  QueueTask(context, {.count = &global} as NotBad);

  // Also okay. Global variables will outlive context.
  QueueTaskIn(context, {.count = &global} as NotBad);

  class bound(s) SelfNotBad {
    var count: bound(s) const i32*;
    impl as Task() { ... }
  }
  // Also okay. A pointer derived from context will live as long as context.
  QueueTaskIn(context,
              {.count = &context.count}
                  as bound(context) SelfNotBad);
}
```

&nbsp;

#### **Generics and specialization with pointers (worked)**

Specifics and specializations of an impl may create different behaviour wrt
holding/returning pointers, even including introducing dangling pointers.

&nbsp;

```rust
// E contains a pointer iff `T` does.
class E(T:! type) {
  var e: T;
}

// Sometimes returns a pointer. Don't require `bound` without any pointer being
// used in the return.
fn ReturnGeneric[T:! type](var t: T) -> E(T) {
  return {.e: ~t};
}
```

&nbsp;

```rust

interface bound(p) Factory(T:! type) {
  let Result:! bound(p) type;
  // Allowing a specialization to _add_ bound seems bad, but it can remove bound in
  // its impl.
  //
  // The `.Result` type has no `bound` in it, so the `bound` on `f` is ignored.
  fn Make[self: Self](bound ref f: T) -> Result;
}

impl E(bound(p) i32*) as Factory(i32)
  where .Result = bound(p) i32*
{
  fn Make[self: Self](ref _: i32) -> bound(p) i32* { return self.e; }
}

fn F1(e1: E(bound i32*)) -> i32* {
  var i1: i32 = 1;
  let r1: i32* = e1.Make(ref i1);
  // Okay. Returning an input pointer.
  return r1;}


class bound(p) Ptr(T:! type) {
  var p: bound(p) T*;
}

final impl forall [T:! type] bound(pt) Ptr(T) as Factory(i32)
  where .Result = bound(pt) T*
{
  fn Make[self: Self](ref _: i32) -> bound(pt) T* { return self.p; }
}

fn F2[T:! type](p2: bound(p) Ptr(T)) -> bound(p) T* {
  var i2: i32 = 2;
  let r2: T* = p2.Make(ref i2);
  // Okay. Returning an input pointer.
  return r2;}


impl E(i32) as Factory(i32)
  // ❌ Error: The interface didn't specify a lifetime bound name for .Result, so
  // the lifetime bound has no name to use here, but pointer type requires a
  // lifetime bound that must come from the Self type.
  where .Result = bound(??) i32*
{
  fn Make[self: Self](bound ref p: i32) -> i32* { return &p; }
}

// ❌ Error: returning a pointer but there's no `bound` to get a lifetime bound from.
fn F3(e3: E(i32)) -> i32* {
  var i3: i32 = 3;
  let r3: i32* = e3.Make(ref i3);
  // BAD! Returning the address of the local `i3`.
  return r3;}


impl forall [T:! Copy] E(T) as Factory(i32)
  where .Result = T
{
  fn Make[self: Self](ref p: i32) -> .Result { return self.p; }
}

fn F4[T:! type](e4: E(T)) -> E(T).(Factory(i32).Result) {
  var i4: i32 = 4;
  let r4: E(T).(Factory(i32).Result) = e4.Make(ref i4);
  // If our E(i32) specialization was accepted, this would return the address of
  // the local `i4` if `T == i32`.
  //
  // But the `E(i32)` specialization was rejected, so it returns an `i32`.
  return r4;
}
```

&nbsp;

This example makes the interface function able to return a pointer derived from
an input parameter other than `self`.

```rust
interface bound(r) Factory(T:! type) {
  // Now the interface fns can return pointers from their inputs other than
  // from the self type, since there is a name to use.
  let Result:! bound(r) type;
  // The bound on .Result is the union of {bound(r), bound(f)}.
  fn Make[self: Self](bound ref f: T) -> bound((r, f)) Result;
}


impl E(i32) as bound(i) Factory(i32)
  where .Result = bound(i) i32*
{
  fn Make[self: Self](bound(i) ref p: i32) -> bound(i) i32* { return &p; }
}
```

&nbsp;

Rusty versions (no specialization):

[https\://rust.godbolt.org/z/MEEsraTrr](https://rust.godbolt.org/z/MEEsraTrr)

[https\://rust.godbolt.org/z/bPbxeYa91](https://rust.godbolt.org/z/bPbxeYa91)

&nbsp;

## **Shared mutation**

### **Motivating examples (shared mutation)**

Common definitions

```rust
interface Iterate {
  // Returns `None` if container is empty, otherwise
  // returns a cursor identifying the first element.
  fn Start[self: Self]() -> Optional(i32);

  // Return `None` if `cursor` was the last element,
  // otherwise returns a cursor identifying the next
  // element.
  fn Next[self: Self](cursor: i32) -> Optional(i32);

  // Returns a reference to the element identified by
  // `cursor`.
  fn Ref[bound ref self: Self](cursor: i32) -> ref i32;

  // Returns the value of the element identified by
  // `cursor`.
  fn Val[bound self: Self](cursor: i32) -> val i32;

  // Number of elements in container.
  fn Size[self: Self]() -> i32;
}

class Vec {
  // May reallocate, invalidating references to elements.
  fn PushBack[ref self: Self](x: i32);

  // Invalidates cursors.
  fn Clear[ref self: Self]();

  extend impl as Iterate {
    fn Start[self: Self]() -> Optional(i32) {
      return if (self.len > 0) then 0 else None;
    }

    fn Next[self: Self](var cursor: i32) -> Optional(i32) {
      ++cursor;
      return if cursor < self.len then cursor else None;
    }

    fn Ref[bound ref self: Self](cursor: i32) -> ref i32 {
      Assert(cursor >= 0);
      Assert(cursor < self.len);
      return self.buf[cursor];
    }

    fn Val[bound self: Self](cursor: i32) -> val i32 {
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

```rust
fn UseAfterFree() {
  var v: Vec = Make();
  if let cursor: i32 = v.Start() {
    let ref first = v.Ref(cursor);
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
    let ref first = c.v.Ref(cursor);
    c = { .v = Make() };
    // BAD!
    first += 1;
  }
}
```

&nbsp;

#### **Bubble sort (motivation)**

Desirable to allow this code

```rust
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

#### **Find (motivation)**

Desirable to allow this code

```rust
fn Find[T:! Iterate](v: T, element: i32) -> Optional(i32);

fn CallFind[T:! Iterate](ref v: T, ref element: i32) {
  // Okay.
  Find(v, element);
}
```

&nbsp;

#### **SetToAverage (motivation)**

Calls to `SetToAverage` should only be allowed if arguments don't alias.

```rust

fn SetToAverage[T:! Iterate](v: T, ref result: i32);

fn CallSetToAverageError[T:! Iterate](ref v: T) {
  if let start: i32 = v.Start() {
    // BAD!
    SetToAverage(v, ref v.Ref(start));
  }
}

fn CallGeneric[T:! Iterate](ref v: T, ref result: i32) {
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
pointers are additionally parameterized by an _alias set_.

#### **AliasSet**

An `AliasSet` is a non-empty set of `var`s or their data members. Each element
is identified by the name part of a `var` binding, followed by an optional
sequence of member names (each naming a data member of the type of the
previous).

&nbsp;

Only shared pointers and references have `AliasSet`.

##### Bindings

-   A `var` binding creates a new `AliasSet`, with itself as its only element.
-   A `ref` or non-copying `val` binding is associated with the `AliasSet` of
    its scrutinee.

##### Returns

-   An initializing return has the `AliasSet` of the `var` that it initializes.
    Inside the body of the function this is the `var` of the `returned var`.
-   A `ref` or non-copying `val` return has the union of the `AliasSet` of
    `bound` parameters.
    -   This is part of why the `AliasSet` is a set.
    -   Specifying `AliasSet` explicitly in the return will be discussed as
        part of
        [Data structures and shared ownership](#proposed-safety-model-\(data-structures\)).
-   A return type with multiple lifetime bounds inside would require naming
    which `bound` each one can alias in the return type signature.

##### Classes

-   A class has an implicit `AliasSet` parameter that gives the `AliasSet` of
    the `var` it is stored in.
-   A `var` field of a class has its own `AliasSet` that has the class'
    `AliasSet` as a parent/prefix.

&nbsp;

Example:

```js
// Has implicit `AliasSet` parameter, call it `A` (associated with `self`).
class C {
  // The `AliasSet` for `d` is `A.d` which means {`a.d` forall `a` in A}.
  var d: D;
  // The `AliasSet` for `e` is `A.e` which means {`a.e` forall `a` in A}.
  var e: E;
}

var c: C = ...;
```

&nbsp;

-   Something borrowing from `c` aliases a borrow of `c.d` or `c.e`.
-   Something borrowing from `c.d` does not alias a borrow of `c.e`.

&nbsp;

Following a shared pointer member of a class gives something with the `AliasSet`
of the pointer, and is independent of the `AliasSet` of the containing class.

##### Covering and implicit conversions {#covering-and-implicit-conversions}

Assigning a shared pointer to another, you can gain more aliasing in the
resulting view of the pointee, but you can not reduce aliasing. Stated another
way: you can assign shared pointers when the aliasing of the right hand side is
in some sense a subset of the memory of the left side.

-   `AliasSet` `A` _covers_ `AliasSet B` if for every element of `b` in `B`,
    there is an element `a` of `A` that is a prefix of (or equal to) `b`.
-   The `AliasSet` of a class covers all of its data members.
-   This example is allowed if `AliasSet` `A` covers `AliasSet B`, due to an
    implicit conversion defined for `shared` pointers and references:&nbsp;

```js
let q: T shared(B) * = ...;
let p: T shared(A) * = q;
```

-   This defines how `AliasSet` interacts with variance.

##### Overlap, disjoint, and borrowing {#overlap,-disjoint,-and-borrowing}

-   Two `AliasSet`s `A` and `B` _overlap_ if there exists some element `a` of
    `A` and `b` of `B` where `a` is a prefix of `b` or `b` is a prefix of `a`
    (or they are the same).
-   Otherwise `A` and `B` are _disjoint_.
-   An `exclusive` pointer or reference may be reborrowed as a `shared` pointer
    or reference.
    -   The `exclusive` binding is the `AliasSet` of the result.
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

```
fn F(bound ref shared r: R) -> ref immutable Q;

fn G(ref shared r: R) {
  let p: P shared * = &r;
  // `q` borrows from `r`
  let ref immutable q: Q = F(r);
  // Can't use `r` or `p` here (except to reborrow as immutable).
  q.Use();
  // `r` and `p` may be used again.
}
```

-   This means that `shared` arguments to functions must be disjoint from any
    non-copying value parameters, since the immutable borrow for the value
    binding means that anything overlapping can't be used.
-   Example:
    [https\://carbon.godbolt.org/z/d98z5Eqhr](https://carbon.godbolt.org/z/d98z5Eqhr)

##### Aliasing constraints

Functions will need the ability to restrict the relationship between the
`AliasSet` of their different parameters.

&nbsp;

-   By default, parameters are unconstrained, and so each pair of parameters may
    have [overlapping](#overlap,-disjoint,-and-borrowing) `AliasSet`.
    -   Expectation is that the compiler can give a diagnostic if constraints
        are needed by the body of the function definition.
-   To support calling a function that has both value and shared
    reference/pointer parameters, we will want some way to say a parameter (or
    set of parameters?) is [disjoint](#overlap,-disjoint,-and-borrowing) from
    another parameter's (or set of parameters') `AliasSet`.
    -   Placeholder syntax:
        `fn F(x: .., y: ...) require disjoint(x, y) -> ...`
-   We may also want to have a way to specify that one parameter's `AliasSet`
    [covers](#covering-and-implicit-conversions) another's, to support
    assignments between them, or as part of saying one parameter overlaps two
    others that do not overlap.

### **Working through the examples (shared mutation)**

&nbsp;

```rust
interface Iterate {
  // value binding is implicitly "immutable"
  fn Start[self: Self]() -> Optional(i32);

  // value binding is implicitly "immutable"
  fn Next[self: Self](cursor: i32) -> Optional(i32);

  // shared reference input and output
  fn Ref[bound ref shared self: Self](cursor: i32)
     -> ref shared i32;

  // value binding is implicitly "immutable"
  fn Val[bound self: Self](cursor: i32) -> val i32;

  // value binding is implicitly "immutable"
  fn Size[self: Self]() -> i32;
}

class Vec {
  // exclusive: may reallocate, invalidating references to
  // elements.
  fn PushBack[ref exclusive self: Self](x: i32);

  // exclusive: It invalidates cursors, but this is not
  // enforced by the compiler. It would be if the cursors
  // held a reference instead of just an integer index.
  fn Clear[ref exclusive self: Self]();

  extend impl as Iterate {
    fn Start[self: Self]() -> Optional(i32) { ... }

    fn Next[self: Self](var cursor: i32)
        -> Optional(i32) { ... }

    // shared input and output
    fn Ref[bound ref shared self: Self]
        (cursor: i32) -> ref shared i32 {
      // ...
      return self.buf[cursor];
    }

    // If the elements had a reference value representation,
    // the return value would reference `self`, which would
    // require it to be immutable for the as long as that
    // reference was live, but `i32` uses copy value
    // representation so this `bound` is ignored.
    fn Val[bound ref self: Self](cursor: i32) -> val i32 {
      // ...
      return self.buf[cursor];
    }
  }

  private var buf: Core.Buf(i32);
  private var len: i32;
  private var capacity: i32;
}

// Body of `Make` has exclusive access to the `Vec` object
// it creates, and so can call `PushBack` on it to add
// elements before returning it.
fn Make() -> Vec;
```

#### **Use after free (worked)**

Success\! Diagnose this as an error at compile time

```rust
fn UseAfterFree() {
  // Take ownership of `v` once it is returned from `Make`.
  var v: Vec = Make();

  // Call to `v.Start()` makes an `immutable` borrow of `v`
  // since `Start` takes `self` by value binding. Borrow
  // ends once function returns, since return value is
  // independent.
  if let cursor: i32 = v.Start() {

    // `v.Ref()` makes a `shared` borrow of `v`. It returns
    // a reference into that borrow, so that borrow
    // continues until we are done with `first`.
    let ref shared first: i32 = v.Ref(cursor);

    // `v.PushBack` requires an `exclusive` borrow of `v`.
    // This is only valid if there is no shared borrow, so
    // only if there is no use of `first` after this.
    v.PushBack(11);

    // ❌ Error: conflict between needing an exclusive
    // borrow for `PushBack` and a shared borrow for
    // `first`.
    first += 1;
  }
}

class C {
  var v: Vec;
}

fn UseAfterFree() {
  var c: C = { .v = Make() };
  if let cursor: i32 = c.v.Start() {
    // Shared borrow of `c`.
    let ref shared first = c.v.Ref(cursor);
    // Allowed to mutate fields of a shared reference?
    c = { .v = Make() };
    // ❌ Error: conflict between needing an exclusive
    // borrow for assignment (with destruction) and a shared
    // borrow for `first`.
    first += 1;
  }
}
```

##### Scoped versus non-lexical borrows

We have been assuming borrows will be non-lexical rather than scoped, trying to
learn from the experience of Rust.

#### **Bubble sort (worked)**

Success\! Shared references enable this code to compile.

```rust
// Both reference inputs are `shared`, and nothing in the
// body of `Bubble` requires that they not alias.
fn Bubble[T:! Iterate]
    (ref shared v: T,
     ref shared left_ref: i32,
     var right_cursor: i32) {
  while (true) {
    // `v.Ref` requires shared borrow of `v`, and
    // returns a reference that references `v`.
    let ref shared right_ref: v.Ref(right_cursor);

    // Relies on multiple references into `v`.
    if (right_ref < left_ref) {
      var temp: i32 = left_ref;
      left_ref = right_ref;
      right_ref = temp;
    }
    // Okay to have an immutable borrow of `v` to call
    // `v.Next` even though there are shared references
    // to `v`, since there are no shared arguments to
    // `Next` that could allow mutation to `v` during
    // the call.
    right_cursor = v.Next(right_cursor) else break;
  }
}

// Does not reallocate, so only needs `shared` access
// to `v`.
fn BubbleSort[T:! Iterate](ref shared v: T) {
  // Safe transitory immutable borrow of `v`, like
  // the call to `v.Next` in `Bubble`.
  var left_cursor: i32 = v.Start() else return;
  while (true) {

    // Beginning of a shared borrow of `v` that lives
    // as long as `left_ref`.
    let ref shared left_ref: i32 = v.Ref(left_cursor);

    // Safe transitory immutable borrow of `v`.
    if let right_cursor: i32 = v.Next(left_cursor) {

      // Calls `Bubble` with multiple shared
      // references to `v`, but `Bubble` allows
      // aliasing through its parameters.
      Bubble(ref v, ref left_ref, right_cursor);
    }

    // Safe transitory immutable borrow of `v`.
    left_cursor = v.Next(left_cursor) else return;
  }
}
```

&nbsp;

#### **Find (worked)**

Success\! `Find` is safe no matter what kinds of references are used for the
parameters of `CallFind`.

&nbsp;

```rust
// `v` is a value binding that might use an immutable
// reference value representation.
fn Find[T:! Iterate](v: T, element: i32)
    -> Optional(i32);

// ??? -> any kind of reference allowed here
fn CallFind[T:! Iterate](ref ??? v: T,
                         ref ??? element: i32) {
  // Okay: All arguments to `Find` are immutable
  // borrows. No other way for them to be mutated
  // during the call.
  Find(v, element);
}
```

&nbsp;

#### **SetToAverage (worked)**

Success\! Can distinguish potentially bad aliasing.

&nbsp;

```rust

// `v` is an immutable reference, and `result`
// is a shared reference. Never legal for them
// to overlap.
fn SetToAverage[T:! Iterate]
    (v: T, ref shared result: i32);

// Invalid with shared or exclusive reference.
fn CallSetToAverageError[T:! Iterate](ref shared/exclusive v: T) {
  // Okay: transitory immutable borrow of `v`.
  if let start: i32 = v.Start() {
    // ❌ Error: Can't pass an immutable borrow of
    // `v` and a shared reference to `v` to the
    // same function.
    SetToAverage(v, ref v.Ref(start));
  }
}

// Okay if either is exclusive or immutable, or
// if both shared but marked as not overlapping.
fn CallGenericExclusive[T:! Iterate]
    (ref shared v: T, ref exclusive result: i32) {
  // ✅ valid
  SetToAverage(v, ref result);
}

fn CallGenericImmutable[T:! Iterate]
    (ref immutable v: T, ref shared result: i32) {
  // ✅ valid
  SetToAverage(v, ref result);
}

fn CallGenericImmutableExc[T:! Iterate]
    (ref immutable v: T, ref exclusive result: i32) {
  // ✅ valid
  SetToAverage(v, ref result);
}

fn CallGenericExclusive[T:! Iterate]
    (ref exclusive v: T, ref exclusive result: i32) {
  // ✅ valid
  SetToAverage(v, ref result);
}

fn CallGenericDisjoint[T:! Iterate]
    (ref shared v: T, ref shared result: i32)
    require disjoint(v, result) {
  // ✅ valid
  SetToAverage(v, ref result);
}

fn CallGenericBadShared[T:! Iterate]
    (ref shared v: T, ref shared result: i32) {
  // ❌ Error
  SetToAverage(v, ref result);
}

fn AllowedCallToSetToAverage() {
  var v: auto = Make();
  var avg: i32 = 0;
  // Okay since immutable borrow of `v` does not
  // overlap `avg`.
  SetToAverage(v, ref avg);
}
```

&nbsp;

## **Data structures and shared ownership**

### **Motivating examples (data structures)**

#### **Data structure for bubble sort (motivation)**

Desirable to allow this code.

```rust
class BubbleParams(T:! Iterate) {
  var v: T*;
  // `left_ref` is a reference into (pointee is reachable from/aliases with) `v`.
  var left_ref: i32*;
  var right_cursor: i32;
}

// Helper for `BubbleSort`, next.
// Swaps elements of `v` starting with `right_cursor` with
// `left_ref` to make `left_ref` the smallest.
fn Bubble[T:! Iterate](params: BubbleParams(T)) {
  // `left_ref` aliases `params.v` (and `params.left_ref`)
  let ref shared left_ref: i32 = *params.left_ref;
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

// Puts the smallest element in the first position, then
// puts the smallest element in what remains in the second,
// and so on.
fn BubbleSort[T:! Iterate](ref v: T) {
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
where static aliasing information is available from the code structure.

&nbsp;

```rust
// Shared ref-counted ownership of T.
class Rc(T:! type) {
  fn Make(t: T) -> Self;

  // These use ref self to make it clear that there is no copy.

  fn Clone[ref self: const Self]() -> Self;
  fn Get[bound ref self: const Self]() -> T;
  // Mutable access common in C++ (std::shared_ptr, scoped_refptr, etc).
  fn GetMut[bound ref self: const Self]() -> ref T;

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

fn CallsF(h: HoldsRc) -> i32 {
  // Only okay if `p1` and `p2` are not clones.
  return F(h.p1.Get(), h.p2);
}

fn Trouble() {
  var p: Rc(C) = Rc(C).Make({.i = 1});
  var h: HoldsRc = {.p1 = p.Clone(), .p2 = p.Clone()};
  // BAD: mutates memory that should be immutable since it
  // is being referenced by a value.
  CallsF(h);
}
```

#### **Pointer cycles (motivation)**

Data structures may desire back-edges. Doubly-linked lists are another common
example. But these pointers are no longer to the same self object.

&nbsp;

```rust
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

### **Proposed safety model (data structures)** {#proposed-safety-model-(data-structures)}

#### **Deep sharing and shallow immutability**

What do you get when you have an exclusive/shared/immutable reference/pointer to
an instance of a class with exclusive/shared/immutable reference/pointer?

&nbsp;

```js
class C {
  var exclusive_: i32 exclusive*;
  var shared_: i32 shared*;
  var immutable_: i32 immutable*;
};

var p_exclusive: C exclusive* = ...;
var p_shared: C shared* = ...;
var p_immutable: C immutable* = ...;
var value: C = ...;
```

&nbsp;

|  | `->exclusive_` | `->shared_` | `->immutable_` |
| :---- | :---: | :---: | :---: |
| `p_exclusive->` | exclusive | shared | immutable |
| `p_shared->` | shared | shared | immutable |
| `p_immutable->` | shared | shared | immutable |
| `value.` | shared | shared | immutable |

&nbsp;

Note that this means that an exclusive pointer can be treated as a shared
pointer. When that happens its alias set is as if the exclusive pointer points
to a data member of its own. For example, `*p_shared->exclusive_` is associated
with `alias_info(*p_shared).exclusive_.deref`.

&nbsp;

Sharing/aliasing is a deep property, a property of the path. If anything along
the path is aliased, then the result is aliased.

&nbsp;

Immutability is a property of an entity/place, so it can be shallow.

-   Deep immutability should only apply by default to owned pointers. There is a
    separate API question about whether this is the semantics that is exposed,
    but we need the expressiveness for things like Span which want shallow
    immutability.
-   Primitives should model the more expressive construct which is shallow, and
    let APIs that want deep build it.

&nbsp;

([Notes from discussion on 2025-07-10](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.0#heading=h.b0kv3utund55).)

&nbsp;

Will need types that expose deep semantics for those cases that want it, such as
Rust interop...

##### Rust compatibility?

Carbon can express more, so Rust \-\> Carbon is generally straightforward, but
Carbon \-\> Rust works for a limited subset.

&nbsp;

Concern is `p_immutable->exclusive_` being shared rather than immutable. Means
that we can't directly translate an exclusive Rust reference in a data structure
to a Carbon pointer.

&nbsp;

```js
struct S<'a> {
  i: &'a mut i32,
}

fn Rusty(s: &S) -> i32 {
  *s.i = 0;  // No compile.
}

fn Carbony(ref immutable s: S) {
  *s.i = 0;  // Fine.
}
```

&nbsp;

```js
struct S<'a> {
  i: &'a mut i32,
}

fn Rusty() -> i32 {
  let mut i: i32 = 9;
  let s: S = S{ .i = &mut i };
  Carbony(&s);  // UB if Rust reordered reads or whatever.
  return *s.i;  // Rust can return 9 here, but it should return 0 according to Carbony.
}

fn Carbony(ref immutable s: S) {
  *s.i = 0;  // Fine.
}
```

&nbsp;

-   Concern is this would make immutable not compatible with Rust shared
    borrows, by making them weaker than Rust shared borrows

&nbsp;

Instead, we translate Rust exclusive members to something that exposes deep
immutability semantics in Carbon. This will make "// Fine." an error, by not
translating `S.i` into a simple exclusive pointer, but some other pointer-like
thing that implements deep immutability.

```js
class bound(a) S_carbon {
  i: RustMutRef(i32, a);
}
```

-   An immutable reference to `RustMutRef` only gives immutable access to what
    it points to.

##### Thread safety?

Immutable pointers should be sharable across threads, as long as they don't
point to a type that has something thread unsafe. In particular, we say that
neither `shared` nor `exclusive` pointers are
[`Send` or `Sync`](https://doc.rust-lang.org/nomicon/send-and-sync.html), and so
neither are any classes that have them as data members. `RustMutRef`, in
contrast, would be safe to share across threads through an `immutable`
pointer/reference. This suggests that `RustMutRef` should be a vocabulary type
used not just for `Rust` compatibility.

#### **explicit `AliasSet`**

Specifying `AliasSet` explicitly in the return:

-   The return may have `AliasSet` arguments (for example, when returning a
    shared reference) that are explicitly specified.
-   The `AliasSet` may be specified explicitly, to override the default. This is
    required if there are no `bound` parameters.

&nbsp;

A class
([like `Rc`](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?pli=1&tab=t.0#heading=h.tl0atsigz3ov)),
can have `AliasSet` parameters. This allows a shared pointer it contains to have
that as its `AliasSet`, and so can be independent of the class' `AliasSet`.

&nbsp;

An `AliasSet` argument acts like a `shared` pointer with that aliasing, for
purposes of determining overlap.

### **Working through examples (data structures)**

#### **Data structure for bubble sort (worked)**

Shared pointers in a class.

```rust
// Have an `AliasSet` parameter since it contains `shared` pointer
// data members.
class BubbleParams(T:! Iterate, A:! AliasSet) {
  var v: T shared(A) *;
  var left_ref: i32 shared(A) *;

  // Result: `v` and `left_ref` may alias

  var right_cursor: i32;
}

// `params` aliases something in the caller
fn Bubble[T:! Iterate, A:! AliasSet](params: BubbleParams(T, A)) {
  // `left_ref` aliases `params`.
  let ref shared left_ref: i32 = *params.left_ref;
  while (true) {
    // `params.v->Ref` requires shared borrow of `v`, and
    // returns a reference that aliases `v`.
    let ref shared right_ref: i32 =
        params.v->Ref(params.right_cursor);

    // Relies on multiple references into `params` and `v`.
    if (right_ref < left_ref) {
      var temp: i32 = left_ref;
      left_ref = right_ref;
      right_ref = temp;
    }
    // As before, okay to have an immutable borrow of `v` to
    // call `v->Next` even though there are shared references
    // to `v`, since there are no shared arguments to `Next`
    // that could allow mutation to `v` during the call.
    params.right_cursor = params.v->Next(params.right_cursor)
        else break;
  }
}

// Same as before
fn BubbleSort[T:! Iterate](ref shared v: T) {
  var left_cursor: i32 = v.Start() else return;
  while (true) {

    // Beginning of a shared borrow of `v` that lives
    // as long as `left_ref`.
    let ref left_ref: i32 = v.Ref(left_cursor);

    if let right_cursor: i32 = v.Next(left_cursor) {

      // Constructs `BubbleParams` with multiple shared
      // pointers to `v`, but `BubbleParams` allows
      // aliasing through its fields. Temporary `BubbleParams`
      // value has its own `AliasSet` that is used for the
      // the storage of its fields, but its `A` argument needs
      // to be `alias_info(v)`, to be able to hold `&v` and
      // `&left_ref`.
      // NOTE: Will need to make a change so that the `T` and
      // `A` parameters of `BubbleParams` will be deduced here.
      Bubble({.v = &v, .left_ref = &left_ref,
              .right_cursor = right_cursor});
    }

    left_cursor = v.Next(left_cursor) else return;
  }
}

// Again, but explicit:
fn BubbleSort[T:! Iterate, A:! AliasSet](ref shared(A) v: T) {
  var left_cursor: i32 = v.Start() else return;
  while (true) {
    let ref left_ref: i32 = v.Ref(left_cursor);

    if let right_cursor: i32 = v.Next(left_cursor) {
      Bubble({.v = &v, .left_ref = &left_ref,
              .right_cursor = right_cursor}
             as BubbleParams(T, A));
    }

    left_cursor = v.Next(left_cursor) else return;
  }
}
```

&nbsp;

#### **Shared ownership using reference counting (worked)**

&nbsp;

```js
// Everything using the default is assumed to alias.
let DefaultAliasSet:! AliasSet = AliasSet.Make();
// Alternatively:
// var Default: i32;
// let DefaultAliasSet:! AliasSet = alias_set_of(Default);

// Will often want different `A` for different `T`, and sometimes more
// fine grained, but can just leave the default `A` if you don't need
// the precision.
class Rc(T:! type, A:! AliasSet = DefaultAliasSet) {
  fn Make(var t: T) -> Self;
  fn Clone[self: Self]() -> Self;

  // The aliasing of the return is *determined* by the `AliasSet`
  // parameter to `Rc`.
  fn GetMut[bound ref immutable self: Self]() -> ref shared(A) T {
    return data->t;
  }

  // To get exclusive access, have to perform a dynamic test to see
  // if the reference count is 1. If so, the rules of `exclusive`
  // allow us to safely return it, since `self` can't be used until
  // the return value is no longer live.
  fn GetExc[bound ref exclusive self: Self]() -> Optional(T exclusive *) {
    if (data->refs == 1) {
      return data->t;
    } else {
      return None;
    }
  }

  private var data: {.t: T, .refs: i32} unsafe *;
}
```

&nbsp;

Notes on this:

-   Shared access models multiple owners well, with the main trouble around the
    static alias set.
    -   Everything with the same `A` parameter is assumed to alias.
    -   Trade off between ergonomics (using the single default `A`) and
        precision/expressiveness (different `A` values for `Rc` values that
        are disjoint statically).
-   If you need to perform a mutation that requires exclusive access (like
    `PushBack` if we are using a `Rc(Vec)`), either need to use `GetExc` to
    determine dynamically that this is the only reference, or some sort of
    interior mutability, like a `Mutex`, inside the `T` type that dynamically
    verifies there is no other access.&nbsp;&nbsp;
-   We don't provide immutable or value access to the stored `T` object. You can
    get that by promoting the exclusive pointer returned by `GetExc` or the
    shared reference returned by `GetMut`.
    -   `GetExc`: For safety we need both the exclusive borrow of `self` and
        the reference count equals 1 test, otherwise there is a possibility of
        the underlying `T` object being mutated by way of a shared reference
        returned by a call to `GetMut` (on either `self` or clone).
    -   `GetMut`: An immutable borrow will prevent anything with `AliasSet`
        `A` in the current scope from being used.

&nbsp;

Same as before:

```js
class C {
  value_rep = const ref;
  var i: i32;
}
```

&nbsp;

With default `AliasSet` parameter:

```js

fn F(c: C, p: Rc(C)) -> i32 {
  var copy: i32 = c.i;
  ++p.GetMut().i;
  return copy + c.i;
}

class HoldsRc {
  var p1: Rc(C);
  var p2: Rc(C);
}

fn CallsF(h: HoldsRc) -> i32 {
  // ❌ Error: Both have `DefaultAliasSet` and so could alias.
  // Can't both promote `p1` to an immutable value and use `p2`.
  return F(h.p1.GetMut(), h.p2);
}

fn Trouble() {
  var p: Rc(C) = Rc(C).Make({.i = 1});
  var h: HoldsRc = {.p1 = p.Clone(), .p2 = p.Clone()};
  CallsF(h);
}
```

&nbsp;

With fine-grained `AliasSet`:

```js
let A1:! AliasSet = AliasSet.Make();
let A2:! AliasSet = AliasSet.Make();

fn F[A:! AliasSet](c: C, p: Rc(C, A)) -> i32 {
// fn F(c: C, p: Rc(C, A2)) -> i32 {
  var copy: i32 = c.i;
  ++p.GetMut().i;
  return copy + c.i;
}

class HoldsRc {
  var p1: Rc(C, A1);
  var p2: Rc(C, A2);
}

fn CallsF(h: HoldsRc) -> i32 {
  // ✅ valid, can promote from shared(A1) to
  // immutable value binding since the other
  // argument is shared(A2) and so doesn't alias.
  return F(h.p1.GetMut(), h.p2);
}

fn Trouble() {
  var p: Rc(C, A1) = Rc(C, A1).Make({.i = 1});
  // ❌ Can't make a `HoldsRc` with two clones of the
  // same `Rc`.
  var h: HoldsRc = {.p1 = p.Clone(), .p2 = p.Clone()};
  CallsF(h);
}
```

Note how specifying the `AliasSet` parameter is contagious.

&nbsp;

##### Comparison with Rust

In Rust, `Rc` only gives you immutable access to `T`. This is the only choice in
Rust since sharing requires immutability. You can then use interior mutability
in the definition of `T` to allow mutability once given a shared reference to
`T`.

#### **Pointer cycles (worked)**

Data structures may desire back-edges. Doubly-linked lists are another common
example. But these pointers are no longer to the same self object.

&nbsp;

```rust
class bound(a) Node {
  // Non-owning pointer to the parent that has an owning pointer to `self`.
  //
  // The parent will outlive `self` as long as the pointer value stays correct,
  // but it could point to an incorrect node, for example if the child was moved
  // to a different point in the tree.
  var parent: Optional(bound(a) Node *);
  var left_child: Optional(Core.Box(bound(a) Node));
  var right_child: Optional(Core.Box(bound(a) Node));
}
```

&nbsp;

Are these lifetimes constructible?

-   Putting a pointer to the parent into a node holds a borrow on the parent,
    then how do you add the child to the parent?
-   Adding the child to the parent, then adding the back-pointer requires
    borrowing the parent (to store in the child) and then borrowing the parent
    again (to mutate the child).

[https\://rust.godbolt.org/z/6bcExnj7T](https://rust.godbolt.org/z/6bcExnj7T)

&nbsp;

## **Problems, questions, and open issues**

### **Syntax**

-   Lifetimes
-   Pointer and reference type modifiers
    -   What keywords to use?
    -   Is there a default?
    -   Can they be inferred in the body of a function?
-   Aliasing constraints in function signatures
-   Explicit AliasSet

### **Specifying lifetimes and alias information**

**How are we going to express both lifetime and aliasing constraints?**

-   In a function signature?
-   In a class/interface?
-   In an impl’s self type

&nbsp;

In a function signature, we only need to specify aliasing when there are two or
more shared mutable pointers/references. In that case, the information we are
looking for is whether there is any overlap between what is reachable through
them.

&nbsp;

Some possibilities:

-   Lifetimes and aliasing are specified independently. Functions default to
    allowing aliasing, because they can give an error if checking their body
    reveals that aliasing is not provably safe. `require disjoint(`...`)` is
    otherwise written explicitly.
-   Shared references are assumed to alias if they have overlapping lifetime
    parameters, and otherwise are not allowed to alias.

&nbsp;

In a class with a shared mutable pointer member, we need to specify both its
lifetime and its aliasing. Can these be specified together?

&nbsp;

Lifetimes and aliasing
[are not obviously the same](#rust-lifetimes-vs-aliasing), but they are similar
enough that we might be able to include aliasing information using a refinement
of the lifetime information.

-   Different `var`s will have different aliasing and be destroyed at different
    times.
-   Aliasing is only a concern for shared pointers, but destruction is only for
    exclusive pointers and references. So the lifetimes of shared pointers is
    just about the duration of the borrow from an exclusive pointer/reference.
-   Having a shared pointer member means having both a lifetime and an
    `AliasSet` parameter.

### **Generic over exclusivity**

Being generic over exclusivity is likely going to be desirable. For example,
indexing into a container could give the same kind of reference as a result as
you have of the container. This is much the same case as being generic over
`ref`, since you likely also want to return a value if you have a value binding
for the container.

### **Specialization soundness**

Background:

-   [https\://aturon.github.io/blog/2017/07/08/lifetime-dispatch/](https://aturon.github.io/blog/2017/07/08/lifetime-dispatch/).
-   [https\://hackmd.io/GMAa81XCTFuzpW2lhUzI-g](https://hackmd.io/GMAa81XCTFuzpW2lhUzI-g)

&nbsp;

1.  It is possible to constrain what lifetimes appear inside a type.
    1.  `T: ‘static` says that `T` is a type which does not contain any
        lifetimes bounded shorter than `‘static`.
    2.  `struct S<’a> {...}` only matches `T` if constructed with static
        lifetime.
    3.  This is used to constrain generics, for example so that you can pass
        things to another thread. If it’s `’static` there are no pointers to
        things on the current thread, so it will be `Send`: using it on another
        thread won’t violate thread safety through a pointer.
    4.  Carbonated example (with Rust lifetime model):

```rust
class Bar(T:! type) {}
// Only applies if Bar does not contain any non-owning pointers
// to non-static-lifetime data, for example string literals are ok.
// (Note static-lifetime data would also not be mutable
// in Rust.)
impl forall [T:! 'static] Bar<T> as Deferable {}
```

2.  Constraints on lifetimes more specific than no constraints.
3.  Lifetimes are erased before lower (monomorphization) to prevent wasted
    codegen.
4.  Specialization decisions are made during type check to find associated type
    constants.
5.  Specialization decisions are made (again) during lower, when doing call
    dispatch, but lifetimes are gone.
6.  **Different specialization choices can be made during type check and during
    lower.**

&nbsp;

Lifetimes don’t need to be explicit in the constraints to cause this issue:

1.  During type check: Lifetimes are a part of types, a specific type includes a
    specific lifetime
2.  A specialized impl for `(T, T)` means the same type twice \- so whatever
    lifetime was deduced for one type must also be the same for the other.
    1.  Carbonated example (with Rust lifetime model):

```rust
// T has an implied set of lifetimes: one for each generic parameter, where each
// one is 'static if the type of that parameter isn't a non-owning pointer.
impl forall [T:! type] (T, T) as Sneaky {}

var g: i32;
fn F(ref a: i32) {
  (ref g, ref a) as Sneaky;  // Would not match the above blanket impl.
}
```

3.  Lifetimes are erased before lower, so call dispatch doesn’t know if the
    lifetimes match. It may choose this specialization (or not) incorrectly.
4.  **Different specialization choices can be made during type check and during
    lower.**

&nbsp;

Using lifetimes to specialize can be weird, maybe? Rust does not want them to
change **behaviour** like types do.

1.  Lifetimes convert implicitly to be shortened (called “reborrowing”).
2.  Calling a function with a reference/pointer that isn’t explicitly `‘static`
    shortens the lifetime to be bounded by at least the function body.
3.  So `’static` can convert to `’a` and make the `(T, T)` impl match after
    conversion.
4.  This is **not unlike type conversions** but is perhaps less obvious. Rust
    doesn’t want this:
    “[*Making program behavior sensitive to the exact rules around lifetime inference and reborrowing seems extremely risky.*](https://aturon.github.io/blog/2017/07/08/lifetime-dispatch/)”
5.  In particular,
    [the same values would reach different specializations from different places in the code](https://hackmd.io/GMAa81XCTFuzpW2lhUzI-g#Why-is-specialization-over-lifetimes-unsound),
    since lifetime conversions are not type conversions to a new value. The
    associated types from an impl could be different in different places, for
    the same values.
6.  And the number of specifics for a generic function grows considerably,
    unless we can scope it down to just differ by the specialization choices
    somehow instead of
    [for each possible relative relationship between lifetimes](https://hackmd.io/GMAa81XCTFuzpW2lhUzI-g#Implementation-constraint).

```rust
// T has an implied set of lifetimes: one for each generic parameter, where each
// one is 'static if the type of that parameter isn't a non-owning pointer.
impl forall [T:! type] (T, T) as Sneaky {}

var g: i32;
fn F(ref g: i32, ref a: i32) {
  (ref g, ref a) as Sneaky;  // Can now match the above blanket impl.
}
fn G(ref a: i32) {
  // Implicitly converts g's type from `i32: 'static` to a lifetime equal to
  // the type of `a`.
  F(ref g, ref a);

  (ref g, ref a) as Sneaky;  // The same values as in F but would match a different impl.
}
```

### **Need a RustSharedRef too**

TODO: for deep immutability to get Rust compatibility.

&nbsp;

```rust
struct MoreS<'a> {
  s: &'a S,
}

fn Rusty(m: &MoreS) {
  *m.s.i = 0; // No compile.
}

fn Carbony(ref immutable m: MoreS) {
  *m.s.i = 0; // Fine.}

class bound(a) MoreS_carbon {
  S: RustRef(S, a);
}

fn Carbony(ref immutable m: MoreS_carbon {
  *m.s.i = 0;  // No compile.}
```

&nbsp;

### **Self reference**

This example relies on a self-pointer which lifetimes _may_ disallow as cyclic,
but which is a goal to allow:

```
class T {  var i: i32;

  // What aliasing can we write here to allow `self.t2 = &self.i`?
  var t2: T shared *;
}

fn F(t: T) {
  // Must be prevented if `t.t2` can be `&t`.
  t.t2.i++;
}

fn G() {
  var i2: i32 = 0;
  var t: T = {.i = 1, .t2 = &i2};
  t.t2 = &t.i;
  F(t);
}
```

&nbsp;

Likely this will be part of specifying aliasing and lifetime info together, so
we can use the self-reference story for lifetimes for aliasing as well, see
"[Self-reference to field](#self-reference-to-field-\(worked\))."

### **Assignment requiring exclusive versus shared**

TODO

-   The assignment interface requires `exclusive` access in order to overwrite
    `self`.
-   A given type can only require `shared` access in its `impl` of assignment
    (valid variance).
-   What remains is the ability to have a constraint that expresses "assignment
    with only `shared` access."
    -   `T:! Core.Assign where .Op impls call[ref shared self`...

## **Rust lifetimes vs aliasing** {#rust-lifetimes-vs-aliasing}

**Q: Do Rust lifetimes participate in expressing aliasing relationships?**

&nbsp;

Mostly no, as they express the relative length of the lifetime of the object
pointed to.

&nbsp;

Given a function, its baseline lifetime is the body of the function itself. Any
references returned from the function must not outlive the function or you get a
reference to a deleted stack variable.

&nbsp;

When there is an input parameter with a lifetime, you get a longer relative
lifetime that returned references can be related to. References derived from
that input parameter outlive the function body itself, and can be described as
with lifetime at most as long as the input parameter’s.

&nbsp;

When there is more than one input parameter with different lifetimes, it becomes
important to distinguish them with names, so that you may specify which one the
output parameter’s lifetime is bounded by. This allows callers to not have to
assume the output can live as long as _any_ input lifetime.

&nbsp;

Given:

`fn F(i: &i32, j: &i32) -> &i32;`

What if we know the return pointee’s lifetime is bounded only by `i`? (Then it
can outlive `j` in the caller.)

&nbsp;

Caller:

&nbsp;

```rust
fn G() -> i32 {
    let i: i32 = 2;
    // This is not callable unless F tells the caller the return lifetime is related
    // to i and not j.
    let r: &i32 = F(i, &5);
    return *r;}
```

&nbsp;

But aliasing relationships are expressed entirely through `&mut` vs `&`. All `&`
can alias with everything else that is accessible through `&`, but will not
alias with anything accessible through `&mut` or locally owned.

&nbsp;

Given:

`fn F(i: &mut i32, j: &i32);`

There are no lifetimes on `i` and `j` that would change the aliasing
relationship, which is that no data is reachable through both `i` and `j`.

&nbsp;

But **the presence of a lifetime on, or in, a returned type implies that it has
a pointer** that is derived from an input pointer with that lifetime. It means
the input borrows are kept alive by the returned value, which does affect
aliasing restrictions if those borrows are exclusive.

&nbsp;

```rust
##[derive(Debug, Default)]
struct S<'a> {  										//'
    // No reference actually here. Avoiding error for unused lifetime. And the
    // pretend reference here is not mutable.
    _f: std::marker::PhantomData<&'a ()>, 						//'
}

fn F<'a, 'b>(_i: &'a mut i32, _j: &'b mut i32) -> S<'a> { Default::default() }

fn G() {
  let mut i: i32 = 0;
  let mut j: i32 = 0;
  let s: S = F(&mut i, &mut j);

  // This is fine, `s` has no relationship to the borrow of `j`.
  dbg!(&j);

  // Borrowck does not allow `s` to outlive `i`. It does this by keeping the borrow
  // of `i` passed to `F` alive. If the borrow was mutable, then borrowck also
  // prevents _use of_ `i` while `s` is live.
  dbg!(&i);
  dbg!(&s);

  // Okay once `s` is no longer live.
  dbg!(&i);
}

```

&nbsp;

&nbsp;
