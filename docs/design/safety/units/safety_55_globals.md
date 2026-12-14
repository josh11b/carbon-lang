# Safety Unit No. 55: globals

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

_Draft Model 3 unit collecting memory- and thread-safety design decisions and
open questions for global variables._

## Dynamic initialization before threads start

Per the
[2026-09-01 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges),
dynamic initialization of Carbon globals **must happen before the first thread
is spawned**.

-   Carbon will **not** limit the effects of global initializers, because C++
    global initializers have no such restrictions.
-   **Open question:** How to support dynamic global initialization (since
    globals are rarely fully constant — for example, computing the address
    difference between two globals, or allocating memory) alongside unrestricted
    C++ global initializers.

_(See
[decisions/threads.md](../decisions/threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts),
[Safety Unit No. 43: unstructured threads pt 2](safety_43_unstructured_threads_pt_2.md),
and
[Safety Unit No. 26: initialized and unformed state](safety_26_initialized_and_unformed_state.md).)_

## Forward-declared place sets and destruction order

Per the
[2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
forward-declared place sets (from
[Safety Unit No. 46](safety_46_place_set_members_of_types.md)) stay sound under
reverse-order destruction: if an earlier field or object holds a pointer into a
forward-declared place defined later, destroying the later object invalidates
its place set, making any subsequent use of the pointer (in a destructor or
otherwise) a compile-time error:

```carbon
class Pair {
  var a: C;
  let ^B of C;
  var p: ^(a, B) C*;

  // When `b` is destroyed, `^B` is invalidated; any later use of `self.p` in
  // `Pair`'s destructor is an error.
  ^B var b: C;
}
```

At file scope, globals instead become `shared` after initialization and global
pointers use `^unsafe` (see
[Shared globals, global pointers, and unsafe writes](#shared-globals-global-pointers-and-unsafe-writes)).
If file-scope globals are destroyed in reverse order, the same invalidation
rule applies.

**Open question (`2026-05-26`):** Whether globals are destroyed at all (which
affects global pointers and their invalidation), and if so how destruction
interacts with globals being `shared` (since ordinary `Destroy` takes a
non-`shared` `ref self`, and ending the lifetime of a `shared` place is an error
per
[decisions/threads.md](../decisions/threads.md#lifetime-and-invalidation-of-shared-places-in-unstructured-threads)).
See
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets).

## Shared globals, global pointers, and unsafe writes

Global variable rules (see
[2026-05-26](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd),
[2026-07-21](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.b0ymzbechk5j),
and
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)):

-   **Globals are automatically `shared` after initialization (decided):** Once
    initialized, global variables have `shared` place sets (see
    [Safety Unit No. 43](safety_43_unstructured_threads_pt_2.md) and
    [Safety Unit No. 54](safety_54_rust_interop.md#exclusive-mutable-references)).
    Restricting Carbon access to C++ globals unless permissive mode or `unsafe`
    is used is acceptable. Handling of `ThreadLocal(T)` (see
    [Safety Unit No. 43](safety_43_unstructured_threads_pt_2.md#propagating-sharing-effects-and-threadlocal))
    and global destruction remain open.
-   **Global pointers use a never-invalidated (`^unsafe`) place set:** Storing a
    pointer in a global uses an `^unsafe` (never-invalidated) place set,
    converting to the global pointer's place set with `unsafe as` (see
    [Safety Unit No. 52](safety_52_rc_ref-counted_ownership.md#unsafe-place-sets)).
    Pointing a global pointer at an object also produces a sharing effect and
    requires the object to already be leaked and unsafely cast to the global
    pointer's place set
    ([2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)).
-   **Unsafe writes to a `shared` place (placeholder `unsafe=` syntax):** To
    support fields guarded by an atomic rather than a mutex, an unsafe
    assignment operation writes through a `shared` place (placeholder syntax;
    exact syntax open):

```carbon
class OnceCell(T) {
  fn Make(init: Callback(fn() -> T)) -> Self {
    return {
      .atomic = State.Unset,
      .init = init,
    };
  }

  fn Get(shared ref self: Self) -> T {
    let a = self.atomic.read_atomic();
    if (a == Unset) {
      self.value unsafe= self.init();  // Placeholder syntax
    }
    self.atomic.write_atomic(Set);
    return self.value;
  }

  private choice State {
    Unset,
    Set
  }
  private var atomic: Atomic(State);
  private var init: Callback(fn() -> T);  // Placeholder syntax
  private var value: MaybeUnformed(T);
}

var global: OnceCell(i32) = .Make(...);
```

_(See
[decisions/threads.md](../decisions/threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places).)_
