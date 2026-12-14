# Safety Unit No. 52: Rc (ref-counted ownership)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

Single ownership (including `Core.Box` and the `owned` keyword for defining a
class-scoped place set that is `disjoint` from or `may_overlap` with
`^self.any`) is specified in [safety unit 39](safety_39_ownership.md).

&nbsp;

Cross-thread sharing effects and the `shared` place-set modifier are specified
in [safety unit 43](safety_43_unstructured_threads_pt_2.md). Applying the
`shared` effect to a place makes it `shared`, which:

-   invalidates any overlapping fixed non-`shared` place set (while updating
    overlapping local unnamed flow-sensitive place sets to `shared`), and
-   marks any place set derived from that place thereafter as `shared`.

&nbsp;

This unit specifies heap-based shared ownership through reference counting.

## **Proposal**

We introduce the type `Core.Rc`, a generic class that provides shared ownership
of a heap-allocated object. Constructing a new `Core.Rc` allocates a new place
on the heap and takes ownership of it. Copying `Core.Rc` adds a reference count
on the heap place, and destroying `Core.Rc` removes a reference. The object on
the heap is destroyed and the heap place is deallocated when the reference count
drops to 0\. This should sound perfectly familiar and analogous to
`std::shared_ptr` in C++.

&nbsp;

We introduce some new functionality in the type system for place sets in order
to support the shared owner model:

### **Abstract place sets**

We allow defining an empty place set with an `abstract` keyword. An `abstract
^A;` statement defines an empty place set `^A` within the current name scope.

&nbsp;

We allow modifying a place set to be `abstract`. Place sets cannot convert to
`abstract`, and the union of an `abstract` place set with any non-`abstract`
place set is another non-`abstract` place set. This means a `class C(abstract
^A)` can only be monomorphized with a class argument that is an `abstract` place
set.

&nbsp;

We note that this also means an `abstract ^A T*` pointer can only be assigned
from a pointer that has an `abstract` place set. However this is largely
nonsensical to write, as a pointer implies an intention for a place set that is
not empty, in order to point to an object in some place.

&nbsp;

An `abstract` place set can convert to a regular place set, and can be unioned
with other regular place sets. Writing the name of the `abstract` place set,
without modifying it, makes a regular place set from the `abstract` one. Given
the definitions `abstract ^A; abstract ^B;` we get

-   `^(abstract A, abstract B)`
    -   The resulting place set is `abstract`.
-   `^(abstract A, B)`
    -   The resulting place set is _not_ `abstract`.
-   `^A`
    -   The resulting place set is _not_ `abstract`.

&nbsp;

Motivation: We find it may be strange that a user could give the place set of a
`var` within some scope to an `Rc` to use. When the `var` goes out of scope, and
its place is destroyed, the `Rc` could continue to exist and still be using that
place set for its owned heap-allocated payloads. By requiring the `Rc` to be
given an `abstract` place set, we remove the possibility of this scenario.

### **Owned place set parameters**

We allow a place set class parameter to be marked `unsafe owned`. This allows
the class to treat the place set as if it owns the places it refers to,
including to invalidate them. This is wildly unsafe, as it creates the
opportunity for a double free if there are multiple places in a program that
believe they uniquely own the same _place_ in that place set.

&nbsp;

It also means that when the place set is invalidated by an `invalidate` effect,
any fields in the class using the owned place set are _not_ invalidated. If all
the place sets in the type of fields are `owned` place sets, the `^self.any`
place set remains intact until all of `^self` is invalidated.

&nbsp;

Motivation: This allows for shared ownership of a place in the place set where
that ownership is coordinated between all owners. The coordination and ownership
must be encapsulated in order to provide a safe API in order to avoid memory
safety bugs.

### **Unsafe place sets**

`^unsafe T*` is a pointer to `T` that:

-   Is never invalidated.
-   Can convert to any other place set with `unsafe as`.

&nbsp;

Both of these can cause memory safety bugs, which makes it unsafe, thus we call
the place set `^unsafe`.

-   By never being invalidated, the object can be freed and the compiler will
    not prevent UAF through the pointer.
-   By converting to another place set, the pointer becomes attached to the
    invalidation events of that place set. But if that place set is not
    invalidated when the object is destroyed, it leads to UAF through the
    pointer. And the compiler can not guarantee that the invalidation will be
    correctly signaled to the new place set for this pointed-to object being
    destroyed.

&nbsp;

Careful encapsulation, as done with the `Rc` smart pointer, can soundly use an
`^unsafe` place set without exposing any unsafety or unsoundness through its
API.

&nbsp;

An `^unsafe` place set is restricted from other interactions with non-unsafe
place sets. It can not be unioned with another place set except with `^unsafe`.
Otherwise, the resulting place set may be partially unable to be invalidated,
which increases the complexity of the type system.

### **Box.Leak**

Returns a pointer with an `^unsafe` place set that is owning but without
ownership annotation. It can’t be invalidated, so it needs to be attached to a
place set to be used soundly, and that place set must be invalidated when the
pointed-to heap memory is freed.

&nbsp;

`Leak()` itself is safe, and converting the returned `^unsafe T*` to another
place set requires `unsafe as` (destroying the memory also requires an `unsafe`
allocator API; see
[decisions/ownership.md](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets)).

&nbsp;

**Open question:** Directly dereferencing a mutable `^unsafe T*` (such as
`^unsafe buf(i32)*`) can mutate and invalidate owned subobjects (like
`(*p).Elts`) without calling an `unsafe` allocator API (see
[2026-02-19](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.squfca8sksm0)).
Whether safe dereferencing of `^unsafe T*` is allowed — leaning toward limiting
"never invalidated" to `^unsafe` itself while still tracking and invalidating
owned subobjects across `^unsafe` aliases, if viable and sound with `shared`
global `^unsafe` pointers in
[safety unit 55](safety_55_globals.md#shared-globals-global-pointers-and-unsafe-writes)
— remains open; see
[decisions/ownership.md#boxleak-and-converting-unsafe-place-sets](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets).

### **Rc signature**

&nbsp;

```carbon
private abstract ^DefaultRcPlaceSet;

class Rc(T: type,
         abstract unsafe disjoint owned ^Q = abstract ^DefaultRcPlaceSet);
```

&nbsp;

The `Rc` class owns an object of type `T`, and takes an `abstract` place set.
The heap allocated object owned by `Rc` is added to the place set, and the place
set is invalidated when `Rc` is destroyed. This invalidation is allowed because
the place set has been marked `owned` where it’s declared.

&nbsp;

As we will see below, we have both pointers to `Data` and `T` using the `^Q`
place set parameter. As such, the place set parameter is untyped and separated
into its own parameter from `T`.

### **Destroy impl**

&nbsp;

```carbon
impl as Core.Destroy {
  fn Op(ref self) invalidate(^Q.any);
}
```

&nbsp;

Using `invalidate(^Q.any)` rather than `invalidate(^Q)` ensures that destroying
the last `Rc` (which runs `T`'s destructor) also invalidates unowned references
and non-copying values into `disjoint owned` storage owned by `T` (such as
`Rc(buf(i32))` or nested `Rc`s) as well as external owners mutated by `T`'s
destructor through untyped `^Q.erased_external` (see
[decisions/ownership.md](../decisions/ownership.md#corerc-and-corearc-destruction-invalidating-qany)).
By default all `Rc` objects overlap through `^DefaultRcPlaceSet`. Destroying any
`Rc` object will invalidate pointers retrieved from any `Rc` object. The user
can provide their own `abstract` place set to partition objects of an `Rc` type,
if they need to prevent indirect invalidation of raw pointers.

&nbsp;

By working with the `Rc` object directly, such as `rc->Foo()` the user never has
to think about invalidation, as the reference retrieved from the `rc` is only
used once and not held.

### **Heap-allocated storage**

The `Rc` class contains a nested `Data` class and a pointer to it which points
into the heap. The heap-based `Data` object contains the owned `T` object as
well as an ownership reference count, representing the number of `Rc` objects
pointing to and sharing ownership of the `T` object.

&nbsp;

```carbon
private class Data {
  var t: T;
  var refs: i32;
}
private var data: ^Q Data*;
```

&nbsp;

The `self.data` pointer uses the `^Q` parameter place set. Because the place set
is marked `owned`, the `^self.data` place set is _not invalidated_ when `^Q` is
invalidated by the `Destroy` impl. This allows each `Rc` to maintain ownership
and continue to be used after another `Rc` object is destroyed.

### **Deref impl**

&nbsp;

```carbon
impl as Core.Deref where .Result = T {
  fn Op(self) -> ^Q ref T;
}

```

&nbsp;

The `Deref` interface (specified in proposal #5434) represents the output of the
dereferencing `*` operator, and is also used as part of the `->` member access
operator.

&nbsp;

The return type uses the `^Q` place set from the parameter. It is not marked
`abstract` here, as we’ve attached the place of the `Rc`’s heap-allocated
payload to that place set. Because `^Q` is considered owned, it can be
invalidated by the `Destroy` impl seen above. This ensures that when an `Rc` is
destroyed and the refcount is decremented, which may cause destruction of the
underlying `T`, that references to the `T` (and anything `T` transitively owns)
are invalidated.

### **Copy impl**

&nbsp;

```carbon
impl as Core.Copy {
  fn Op(self) -> Self {
    self.data->refs += 1;
    return { .data = self.data };
  }
}
```

&nbsp;

The `Copy` interface is not fully designed yet, but we presume its existence in
this form for now as a placeholder. Copying an `Rc` object forms a new `Rc`
object that also owns the underlying `T` on the heap, and that means the
reference count is incremented.

### **Construction**

&nbsp;

```carbon
fn Make(var t: T) -> Self {
  var db: Core.Box(Data) = .Make({ .t = ~t, .refs = 1 } as Data);
  return { .data = (~db).Leak() unsafe as ^Q Data* };
}
```

&nbsp;

The `Rc` is in charge of allocating its heap storage, since it uses a private
`Data` type to hold the ref-counted object and the reference count. Construction
relies on three mechanisms:

1.  It uses a `box` to do the heap allocation, but it gets an owning raw pointer
    from the `box` by way of `Leak()`.
2.  An owning raw pointer has no useful place set on its own. It must never be
    invalidated, since it is the owning pointer. So the place set returned from
    `Leak()` is `^unsafe`.
3.  The `Rc` class then modifies the place set on the pointer by making it part
    of its `owned` `^Q` place set. An `^unsafe` place set can be converted to
    any other place set with `unsafe as`.

&nbsp;

_(See
[decisions/ownership.md](../decisions/ownership.md#non-intrusive-versus-intrusive-reference-counting).)_

&nbsp;

**Alternative**: We could provide a `Make` that receives the arguments for a
constructor on `T` and forwards them through.

&nbsp;

```carbon
// TODO: Correct variadic syntax
fn Make(... fwd args: ... Args) -> Self {
  var db: Core.Box(Data) =
      .Make({ .t = .Make(...each fwd args), .refs = 1 } as Data);
  return { .data = (~db).Leak() unsafe as ^Q Data* };
}
```

&nbsp;

### **Thread safety**

`Rc` is explicitly not thread-safe, but we need to prevent creating a copy of an
`Rc` on two threads at the same time, as their shared access to the reference
count would create data races, and could result in UAF from either thread.

&nbsp;

In safety unit
[43](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?pli=1&tab=t.0)
we describe what happens when an object is sent across threads, by capturing it
in a lambda and giving that lambda to a function like `CreateThread`.

&nbsp;

`Box` has a similar structure to `Rc` but has an `owned` place set for its
pointer field, like:

&nbsp;

```carbon
class Box(T: type) {
  disjoint owned ^Q of T;
  var ptr: ^Q T*;
  ...
}
```

&nbsp;

The `Box` class declares an owned place `Q`, which since it is `owned` by the
class being sent across threads, is not made `shared`. But the `shared` effect
occurs on the `Box` which:

-   Makes any place set that overlaps with its `ptr` field’s place set `^Q` (and
    isn’t also being sent across threads) become modified as `shared`. Any place
    set written without `shared` is thus invalidated.
-   Invokes the effects of `Destroy` on the origin thread, which further
    invalidates all pointers overlapping with `^Q`.

&nbsp;

The sharing effect in `Box` seems redundant since the `Destroy` invalidates all
pointers overlapping `^Q` on the origin thread. But it is more important for
`Rc`.

&nbsp;

Sending an object across threads inspects its place-set parameters (rather than
private fields) and invokes its `Destroy` invalidation effects on the origin
thread. `Rc` declares its `owned` place-set parameter `^Q` without `shared`, so
when an `Rc` is sent to another thread:

-   A `shared` effect applies to `^Q`, making overlapping place sets on the
    origin thread become `shared` and invalidating any fixed non-`shared` place
    set overlapping `^Q`.
    -   In particular, **this invalidates the `data` field in other `Rc`
        objects**, even though they consider the place set to be `owned`.
-   The effects of `Destroy` (`invalidate(^Q.any)`) run on the origin thread,
    invalidating all external pointers and non-copying values held outside of
    `Rc` that overlap `^Q.any`.

### **Arc (Thread-safe ref-counted ownership)**

From the [Thread safety](#thread-safety) section, we can see how to design a
thread-safe reference counted class. We need the following modifications:

-   The `data` field is given a `shared` place set, so it is not invalidated by
    sending another `Arc` across threads.
-   The reference count is made atomic, so that it can be used/modified through
    `shared`.
-   The reference returned by `Deref` has a `shared` place set, since it is
    accessed through a `shared` pointer.
-   The owned place-set parameter of the class is marked `shared` so that when
    an `Arc` is moved across threads, there is no `shared` effect on the
    (already `shared` and `owned`) parameter `^Q`.

&nbsp;

```carbon
private abstract ^DefaultArcPlaceSet;

class Arc(
    T: type,
    abstract shared unsafe disjoint owned ^Q = abstract ^DefaultArcPlaceSet) {
  private class Data {
    var t: T;
    // Placeholder name for an atomic integer.
    var refs: Core.AtomicInt(32);
  }
  private var data: shared ^Q Data*;
  ...
}
```

&nbsp;

In order to be useful, the `T` type will also need to be useful through a
`shared` pointer, like an atomic or a class with a `Core.Mutex` guarding its
data.

&nbsp;

When an `Arc` is moved across threads, its `Destroy` invalidation effect
(`invalidate(^Q.any)`) runs on the origin thread — invalidating raw pointers and
non-copying values outside of `Arc` that overlap `^Q.any`, with no side effects
on other `Arc` objects — while no `shared` effect is emitted on `^Q` itself
because `^Q` is `shared owned` (leaving `Arc`'s place invalidatable on
destruction). By
contrast, capturing an unowned reference obtained from `Arc.Deref` (or a type
carrying an unowned `shared` place-set parameter inside `T`, such as
`Arc(C(shared ^A))`) into `CreateThread` emits the unstructured `shared` effect
on that place, making subsequent destruction of an owning `Arc` an error (see
[safety unit 43](safety_43_unstructured_threads_pt_2.md#shared-effect) and
[decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)).

### **Arena-backed Rc**

When an `Rc` points into an arena (see
[safety unit 39](safety_39_ownership.md#arena)), resetting the arena invalidates
the arena's place set, after which the `Rc` must not be destroyed — despite `Rc`
owning its own place set (`^Q`). Per the
[2026-10-08 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.9ut8edmi2g6h),
an arena-backed `Rc` is expected to take a type parameter for the arena carrying
a non-owning place set (declared `owned` in the arena's definition) and use both
`Rc`'s owning place set and that non-owning place set together on its `data`
pointer field, so invalidating the arena invalidates the arena-associated `Rc`
objects. _(Concrete syntax for combining both place sets is not yet specified;
see
[decisions/ownership.md](../decisions/ownership.md#arena-backed-rc-combining-owning-and-non-owning-place-sets).)_

## **Smart pointer destruction cycles**

It is not possible to create a cycle where an `Rc` is destroyed while invoking a
method through it. The same must be true for `Core.Box` for the same reasons.
Both `Rc` and `Box` will invalidate the `Deref` reference on destruction, so it
must not be in use as a parameter to some function.

&nbsp;

```carbon
fn F(ref r: Rc(C)) {
  // Not possible to cause `r` to be destroyed while executing Foo(), leading to UAF.
  r->Foo();
}
```

&nbsp;

The `Rc` protects the reference given to the method as `self`. This follows
from:

-   If a class wishes to destroy itself, it needs access to an unowned pointer,
    which means it needs a place set parameter.
-   That place set parameter may be for the place of the class, or some
    intermediary, but it must provide access to the place that holds the class.
-   The `Rc` type must include the full type of the class within, which must
    include a place set that gives access to the place owning the `Rc`. It’s not
    possible to write this type at the place that owns the `Rc` since the place
    is currently being declared.
-   If `auto` or elision of the place set is used for flow-sensitive tracking,
    the acyclicity restriction forbids widening the flow-sensitive place set to
    create a cycle through `p` (directly or mutually across variables).

&nbsp;

```carbon
class C(^R) {
  var p: ^R Optional(Rc(C(^R)))*;
  var i: i32;
  fn DestroyMe(self) {
    // Destroys `*p` which was an Rc(Self) holding `self`.
    *self.p = .None;
    // UAF.
    self.i;
  }
}

fn F() {
  // ERROR: Can't write `^p` in here like we need to.
  var p: Optional(Rc(C(????))) = .None;
  // Requires `.p` to have a place set that includes `^p`.
  p = .Make({.p = &p, .i = 0});
}
```

&nbsp;

This invariant is preserved across both forward-declared place sets
([safety unit 46](safety_46_place_set_members_of_types.md)) and flow-sensitive
place-set widening ([safety unit 30](safety_30_points-to_and_aliasing.md)) by
forbidding cycles in the place-dependency graph, rejecting
`let ^P; ^P var p: Optional(Rc(C(^P)))`, flow-sensitive
`var p: Optional(Rc(C()))` widening to include `^p` (or forming a mutual cycle),
and the analogous `buf(C(^B))` cases from
[2026-05-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5)
(see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#acyclicity-of-forward-declared-place-sets)).
Note that cyclic `Rc` graphs built solely through `unsafe owned` `abstract`
edges (for example, `class Node { var next: Optional(Rc(Node)); }`) can still
exist without unowned back-pointers, while unowned pointers targeting an
`abstract` place set (such as `Rc(Outer(^Q), abstract ^Q)` or cross-`abstract`
cycles with an unowned back-edge) are rejected by the acyclicity restriction;
use-after-free during `r->Foo()` in pure `Rc` cycles is prevented by `Rc`'s
`invalidate(^Q.any)` destruction effect together with non-overlap checking
rather than by cycle impossibility.

&nbsp;

## **Full Rc Class**

&nbsp;

```carbon
private abstract ^DefaultRcPlaceSet;

class Rc(T: type,
         abstract unsafe disjoint owned ^Q = abstract ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }
  private var data: ^Q Data*;

  fn Make(var t: T) -> Self {
    var db: Core.Box(Data) = .Make({ .t = ~t, .refs = 1 } as Data);
    return { .data = (~db).Leak() unsafe as ^Q Data* };
  }

  impl as Core.Destroy {
    fn Op(ref self) invalidate(^Q.any) {
      self.data->refs -= 1;
      if (self.data->refs == 0) {
        // Placeholder syntax to delete `Data`.
        unsafe Allocator.Delete(self.data);
      }
    }
  }

  impl as Core.Deref where .Result = T {
    fn Op(self) -> ^Q ref T { return self.data->t; }
  }

  impl as Core.Copy {
    fn Op(self) -> Self {
      self.data->refs += 1;
      return { .data = self.data };
    }
  }
}
```

&nbsp;

### **Usage**

&nbsp;

```carbon
fn WithPrimitive(var r: Core.Rc(i32)) {
  {
    var q: Core.Rc(i32) = r;
    *q += 1;
  }
  *r += 1;
}

fn F() {
  var p: Core.Rc(i32) = .Make(0);
  // Copies `p`, and destroys the copy before returning.
  WithPrimitive(p);
  *p -= 1;
  // Moves `p`, and destroys the last reference to the i32 before returning.
  WithPrimitive(~p);
}
```

&nbsp;

```carbon
class Frog {
  var speed: i32;
  fn Make() -> Self;
  fn SetWobble(ref self, w: i32);
  fn GetWobble(self) -> i32;
}

fn WithClass(var r: Core.Rc(Frog)) -> i32 {
  r->speed += 1;
  r->SetWobble(5);
  // Makes a copy of `r` which increments `refs`.
  var q: Core.Rc(Frog) = r;
  return q->GetWobble();
  // The copy `q` is destroyed which decrements `refs`.
  // The copy `r` is destroyed which decrements `refs`.
}

fn F() -> bool {
  var c: Core.Rc(Frog) = .Make(Frog.Make());

  // Copies `c`, and destroys the copy before returning.
  let w: i32 = WithClass(c);
  c->SetWobble(w);
  // Adds a second reference to Frog in `d`.
  var d: Core.Rc(Frog) = c;
  // Moves `c`, and destroys the moved `c` before returning.
  let x: i32 = WithClass(~c);
  return x == d->GetWobble();
  // Destroys `d` which is the last reference to Frog.
}
```

&nbsp;
