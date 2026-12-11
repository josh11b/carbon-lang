# Safety Unit No. 52: Rc (ref-counted ownership)

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

We have designed the concept of single ownership in safety unit
[39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0),
and it was previously discussed in safety units
[9](https://docs.google.com/document/d/1ECKK-IGeyTQReEHXQSC-lrO1mTp700vzG-y8KXP_6sw/edit?tab=t.0),
[17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0),
and
[20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo).
In
[39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.r4p9ajv1uxy9)
we introduced the `owned` keyword to
[define a place set](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.4fov24nbidls)
in the scope of a class that is owned by `self`, and which either is `disjoint`
from or `may_overlap` with `^self.any`.

&nbsp;

We have designed cross-thread sharing effects and place set modifiers in safety
unit
[43](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit).
In particular the `shared` modifier for a place set, and the shared effect
applied to any place named by a place set that crosses to another thread. The
shared effect makes the place `shared`, which does two things:

-   Any pointer with a place set that overlaps with the place, and which is not
    modified as `shared` is invalidated (flow sensitive place sets may be
    updated to be `shared`).
-   Any place set derived from the place thereafter is modified as `shared`.

&nbsp;

Prior safety units on ownership introduced `Core.Box` for heap-based single
ownership. Here we introduce heap-based shared ownership through reference
counting.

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

-   `(abstract ^A, abstract ^B) T*` \=\> `abstract (^A, ^B) T*`
    -   The resulting place set is abstract.
-   `(abstract ^A, ^B) T*` \=\> `(^A, ^B) T*`
    -   The resulting place set is _not_ abstract.
-   `^A T*` \=\> `^A T*`
    -   The resulting place set is _not_ abstract.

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
allocator API). _(For the rejected alternative where `Leak()` was `unsafe`, see
[decisions/ownership.md#boxleak-and-converting-unsafe-place-sets](../decisions/ownership.md#boxleak-and-converting-unsafe-place-sets).)_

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

class Rc(T: type, abstract unsafe disjoint owned ^Q = ^DefaultRcPlaceSet);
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
impl as Destroy {
  fn Op(ref self: partial Self) [[invalidate(^Q)]];
}
```

&nbsp;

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
impl as Deref {
  where Result = T;
  fn Op(self) -> ^Q ref T;
}

```

&nbsp;

The `Deref` interface was specified in proposal #5434 and updated in
proposal #8110 (removing `bound`), though it has not yet been added to the
prelude (`core/prelude/`). It represents the output of the dereferencing `*`
operator, and is also used as part of the `->` member access operator.

&nbsp;

The return type uses the `^Q` place set from the parameter. It is not marked
`abstract` here, as we’ve attached the place of the `Rc`’s heap-allocated
payload to that place set. Because `^Q` is considered owned, it can be
invalidated by the `Destroy` impl seen above. This ensures that when an `Rc` is
destroyed and the refcount is decremented, which may cause destruction of the
underlying `T`, that references to the `T` are invalidated.

### **Copy impl**

&nbsp;

```carbon
impl as Copy {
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
  var db: box(Data) = .Make({ .t = ~t, .refs = 1 });
  return { .data = db.Leak() unsafe as ^Q Data* };
}
```

&nbsp;

The `Rc` is in charge of allocating its heap storage, since it uses a private
`Data` type to hold the ref-counted object and the reference count. The
construction does some new things introduced in this safety unit:

1.  It uses a `box` to do the heap allocation, but it gets an owning raw pointer
    from the `box` by way of `Leak()`.
2.  An owning raw pointer has no useful place set on its own. It must never be
    invalidated, since it is the owning pointer. So the place set returned from
    `Leak()` is `^unsafe`.
3.  The `Rc` class then modifies the place set on the pointer by making it part
    of its `owned` `^Q` place set. An `^unsafe` place set can be converted to
    any other place set with `unsafe as`.

&nbsp;

_(For the rejected intrusive `RcData` ref-counting alternative, see
[decisions/ownership.md#non-intrusive-versus-intrusive-reference-counting](../decisions/ownership.md#non-intrusive-versus-intrusive-reference-counting).)_

&nbsp;

**Alternative**: We could provide a `Make` that receives the arguments for a
constructor on `T` and forwards them through.

&nbsp;

```carbon
// TODO: Correct variadic syntax
fn Make(... fwd args: ... Args) -> Self {
  var db: box(Data) = .Make({ .t = .Make(...each fwd args), .refs = 1 });
  return { .data = db.Leak() unsafe as ^Q Data* };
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

`Rc` has a similar structure, so it behaves similarly. When sent to another
thread, the `shared` effect occurs on the `Rc` which:

-   Makes any place set that overlaps with its `data` field’s place set `^Q`
    (and isn’t also being sent across threads) become modified as `shared`. Any
    place set without `shared` is thus invalidated.
    -   In particular, **this invalidates the `data` field in other `Rc`
        objects**, even though they consider the place set to be `owned`.
-   Invokes the effects of `Destroy` on the origin thread, which invalidates all
    pointers held outside of `Rc` that are overlapping with `^Q`.

### **Arc (Thread-safe ref-counted ownership)**

From the [Thread safety](#thread-safety) section, we can see how to design a
thread-safe reference counted class. We need the following modifications:

-   The `data` field is given a `shared` place set, so it is not invalidated by
    sending another `Arc` across threads.
-   The reference count is made atomic, so that it can be used/modified through
    `shared`.
-   The reference returned by `Deref` has a `shared` place set, since it is
    accessed through a `shared` pointer.

&nbsp;

```carbon
private class Data {
  var t: T;
  // Placeholder name for an atomic integer.
  var refs: Core.AtomicInt(32);
}
private var data: shared ^Q Data*;
```

&nbsp;

In order to be useful, the `T` type will also need to be useful through a
`shared` pointer, like an atomic or a class with a `Core.Mutex` guarding its
data.

&nbsp;

Then, when an `Arc` is shared across threads, there is a `shared` effect on the
`Arc`. This invalidates any raw pointers outside of `Arc` that overlap with
`^Q`, but has no side effects on other `Arc` objects.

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
-   If `auto` or elision of the place set is used, the compiler still needs to
    determine the place set, and it can not since it will have to refer to a
    place that does not yet exist.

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

This invariant is preserved with forward-declared place sets
([safety unit 46](safety_46_place_set_members_of_types.md)) because a variable
or field cannot be added to a forward-declared place set that appears (directly
or transitively) in its own type, so `let ^P; ^P var p: Optional(Rc(C(^P)))`
(and the analogous `buf(C(^B))` case from
[2026-05-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.exmvdaiddvw5))
is also rejected (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#acyclicity-of-forward-declared-place-sets)).
Note that cyclic `Rc` graphs built using an `abstract` place set (for example,
`class Node { var next: Optional(Rc(Node)); }`) can still exist without unowned
back-pointers; use-after-free during `r->Foo()` in those graphs is prevented by
`Rc`'s `[[invalidate(^Q)]]` destruction effect together with non-overlap
checking rather than by cycle impossibility.

&nbsp;

## **Full Rc Class**

&nbsp;

```carbon
private abstract ^DefaultRcPlaceSet;

class Rc(T: type, abstract unsafe disjoint owned ^Q = ^DefaultRcPlaceSet) {
  private class Data {
    var t: T;
    var refs: i32;
  }
  private var data: ^Q Data*;

  fn Make(var t: T) -> Self {
    var db: box(Data) = .Make({ .t = ~t, .refs = 1 });
    return { .data = db.Leak() unsafe as ^Q Data* };
  }

  impl as Destroy {
    fn Op(ref self: partial Self) [[invalidate(^Q)]] {
      self.data->refs -= 1;
      if (self.data->refs == 0) {
        // Placeholder syntax to delete `Data`.
        unsafe Allocator.Delete(self.data);
      }
    }
  }

  impl as Deref {
    where Result = T;
    fn Op(self) -> ^Q ref T { return self.data->t; }
  }

  impl as Copy {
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
