# Safety Unit No. 34: place set shortcuts

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and goals**

[Safety unit \#32](https://docs.google.com/document/u/0/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit)
proposed a syntax for specifying place set arguments. We would like to resolve
questions about how place set parameters are introduced, and how they can be
specified with minimal ceremony.

&nbsp;

Implicitly declaring place-set parameters on first use improves the ergonomics
of safety annotations, reflecting Carbon's goal of making safety annotations
concise, contextual, and low-ceremony (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)):

-   The main goal for safety annotations is to prove that the code is safe _to
    the compiler_. Since the audience is not humans, we want to minimize the
    footprint of these annotations in the source to make them easier to author,
    and less of a distraction when reading the code. The compiler has less
    difficulty using context and validating the correctness of annotations.
-   We want to limit the semantic impact of safety annotations so they are
    largely about validity: place-set parameters are erased before lowering
    ([safety unit 47](safety_47_separate_compilation.md),
    [proposal #8118](../README.md#compile-time-enforcement)), and `impl`s are
    either constrained by safety properties or agnostic to them (for example,
    generic to be
    [const preserving](safety_31_const_and_mutable.md#const-preserving); see
    [decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).

&nbsp;

There are a number of criteria for evaluating the ergonomic cost of a particular
syntax (from
[2026-01-27](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.v5sbrwwer2a7)):

-   Can we make the defaults sufficient as much as possible?
-   Can we reduce the frequency of needing to disambiguate using parens
    `(`...`)`?
-   Can we use [places](safety_42_place_terminology.md) (`^`*param\_name* like
    `^x` in `ref x: C`) instead of introducing new names?
-   To what extent can we rely on only using implicitly introduced place set
    names instead of needing to explicitly declare them?
    -   Particularly if using implicitly introduced place sets is shorter, it
        would be good to have the consistency of generally using that approach
        in a particular context.
-   Can we avoid ever having to write `^default`? It is a long name and has a
    somewhat complex definition.

## **Proposal**

### **Place sets may be declared implicitly by first use in parameters**

In addition to place sets automatically named for each parameter, you can
implicitly declare a place set in a (`fn`, `impl`, `class`, `interface`,...)
declaration by using a `^`\-name without that name being previously defined. We
say these place sets are "implicitly introduced." This naming was
[discussed on 2026-02-18](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.rqzlfn8r9nep#heading=h.ve4fx5rzox4a).

&nbsp;

If `^A` is implicitly introduced, it is as if it was declared `[^A]`, with its
effective mutability and type determined consistently across all uses in the
signature (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)).
This benefits from efforts in
[safety unit 33](https://docs.google.com/document/u/0/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit)
to make that default have meaning that is derived from how it is used:

-   mutability always equivalent to "maybe\_const" default
    -   same as mutable if not used with `const` in any parameter
    -   same as const if always used with `const` in parameters and returns
    -   preserve const if `const` for some or all parameters, non-`const` for
        returns
-   typed if used with a single consistent type across the signature; becomes
    untyped if used with different types (for example,
    `^X ref a: C, ^X ref b: D`)
    -   simple member access (`^X.y`) requires `^X` to have been introduced
        earlier and to have a single consistent type across the signature:
        -   ✅ `^X ref a: C, ^X.y ref e: E` (when `C` has member `y` of type
            `E`)
        -   ❌ `^X ref a: C, ^X.y ref e: E, ^X ref b: D` and
            `^X ref a: C, ^X ref b: D, ^X.y ref e: E` (`^X` cannot both be
            untyped and support member access `^X.y`)

&nbsp;

In this example:

```carbon
fn F(^A ref x: i32, ^A ref y: i32) -> ^A ref i32;
```

the `^A` parameter is implicitly introduced. It is as if it was declared
explicitly, as in:

```carbon
fn F[^A](^A ref x: i32, ^A ref y: i32) -> ^A ref i32;
```

Since `^A` is only used for mutable references to `i32` objects, this is
equivalent to:

```carbon
fn F[^A mutable of i32](^A ref x: i32, ^A ref y: i32) -> ^A ref i32;
```

&nbsp;

**Question:** Do we want to restrict implicitly introduced place sets to not
start with a lowercase letter (just uppercase or `_`), to reduce accidentally
introducing a new name due to misspelling?

&nbsp;

**Question:** Should the scope of an implicitly introduced place set inside a
type expression be restricted to a nested name scope for that type expression
rather than the whole function signature — making it an error to reuse the name
in different type expressions unless it also appears outside a type expression
(for example, on a `ref` parameter or an explicit `[^A]` introduction)? (Raised
in the
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.lidlepusgssk)
discussion; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand).)

&nbsp;

Note that there are situations where place sets will need to be declared
explicitly, such as when it is an explicit rather than deduced parameter, as
happens commonly with types:

```carbon
class C(^A of i32) {
  var p: ^A*;
}
```

and members of interfaces (as associated constants) and other types.

&nbsp;

Place sets may be implicitly introduced in `impl` declarations, avoiding the
need for `forall` unless types also vary; place-set parameters are erased before
lowering (see [safety unit 47](safety_47_separate_compilation.md),
[proposal #8118](../README.md#compile-time-enforcement), and
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#erasing-place-set-parameters-before-lowering-versus-checked-generic-specialization)).

### **`^` means disjoint place set in parameters**

A `^` followed by a space instead of a name or other expression acts like a new
place set that is disjoint, as if it were followed by a fresh name not used
elsewhere in the declaration (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)).
This can be used as a type parameter or before a binding.

-   Needs to have a space after `^`, otherwise things like `p: ^C*` would be
    ambiguous: is that `p: ^(C*)` where `C` is a type, or `p: (^C)*` where `^C`
    is a named place set. With the space `p: ^ C*` is the first and `p: ^C*` is
    the second.
-   Unlike an explicitly named `^A`, `^` does not exclude the place set from
    the default return.
-   Example:

```carbon
fn F(ref x: C, ^ ref y: C, ref z: C);
```

-   Here `^x` may overlap `^z` but not `^y`. So the `^` causes `^y` to be
    disjoint from `^x` and `^z`, as if the function were declared
    `fn F(ref x: C, ^A ref y: C, ref z: C);`.
-   `^y` is included in `^default` for return aliasing, but not for overlap
    with other parameters.
-   Like distinct named place-set parameters, bare `^` requires **deep**
    non-overlap (`^y.any`, including `owned` and `erased_external`, and may also
    be written on `val` parameters); see
    [safety unit 33](safety_33_place_set_parameter_declarations.md#disjoint-or-may-overlap)
    and
    [decisions/alias_tracking.md](../decisions/alias_tracking.md#deep-versus-shallow-disjoint-rules-for-place-set-parameters-and-explicit-annotations).

### **`^any` means a possibly overlapping place set in parameters**

`^any` is also supported in parameters, in addition to
[in returns](safety_33b_place_sets_in_returns.md#any) (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)).

-   Like `^`, doesn't introduce a name.
-   Can overlap anything with compatible mutability, including parameters marked
    `^`.
-   When used on a non-const reference binding, it excludes value places, as
    [happens with reference bindings more generally](safety_33b_place_sets_in_returns.md#type-parameters-and-ref-returns).

&nbsp;

The use case for `^any` in parameters is as an argument to a type with an
unowned pointer that we are not going to use, expressing that we do not restrict
its value in any way (see `fn FromWork(work: Work(^C, ^any))` in
[the "Preserving multiple lifetimes in a return" example](#preserving-multiple-lifetimes-in-a-return)).

### **`^self.X` can be written `^X` in `class` scope**

In class scope, it is common to want to reference fields and place set members
of `self`. Furthermore, we expect the name of the field or other class member to
be found by name lookup in that context, but that the result would not have a
defined meaning unless it was associated with an instance of the class that had
a memory location. Accordingly, `^X` means `^self.X` in a method or other
class-scope declaration (such as a `var`) where there is a clear current
instance (see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#place-set-shortcuts-implicit-introduction-disjoint-caret-any-member-shorthand)).

## **Examples**

Common definitions assumed to be in the `Core` package for examples:

```carbon

package Core;

class Str(^A const of char) {
  var p: ^A char*;
  var size: u64;
}

// Mutable slice if ^A is mutable.
class Slice(^A of T: type) {
  var p: ^A T*;
  var size: u64;
}

class BufWriter(^A mutable of u8);
```

&nbsp;

Examples using this syntax (from
[2026-01-27](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.v5sbrwwer2a7)
and
[2026-01-29](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.l2zcu4m5ni3p#heading=h.ud1ozxda9n7s)
discussions):

```carbon
// Overlap but disjoint from ^default
fn F(t: (^A i32*)*) -> ^A i32*;

// Field relationship to another pointer.
fn F(t: C()*) -> i32*;
// Equivalent to:
//   fn F(t: C(^A)*) -> ^A i32*;
// since there are no other place sets in the signature.

// Field relationship to another pointer, disjoint from ^default.
fn F(t: C(^A)*, ref u: i32) -> ^A i32*;

// Field relationship with overlap, disjoint from ^default.
fn F(t: C(^A)*, u: (^A i32*)*) -> ^A i32*;

// Param disjoint from ^default
fn F(t: ^ i32*, u: i32*);

// Const preserving with a non-generic type.
fn F(i: const i32*) -> i32*;
fn F[^A of i32](i: const ^A*) -> ^A*;

// Const preserving with a generic type
fn F[T: type](t: const T*, u: const T*) -> T*;
fn F[^A of T: type](t: const ^A*, u: const ^A*) -> ^A*;

// A pointer and value can overlap.
fn F(t: const C*, u: C);

// Result captures argument
fn NewBufWriter(buf: u8*) -> BufWriter();
// Equivalent to:
//   fn NewBufWriter(buf: ^A u8*) -> BufWriter(^A);

// Returning one of two pointers that can't overlap.
fn Disjoint(a: ^A i32*, b: i32*) -> ^A i32*;

// Returning one of two pointers that can overlap.
fn Overlap(a: i32*, b: i32*) -> ^*a i32*;
fn Overlap(a: ^A i32*, b: ^any i32*) -> ^A i32*;

class HasAccessor {
  // Public forward-declared place set (per safety unit 46, public methods only
  // mention public place sets).
  let ^Field of C;

  // Only returns const ref access
  // Uses `^Field` as a shortcut for `^self.Field`
  fn Getter(const ref self) -> const ^Field ref C;

  // Const preserving
  // Uses `^Field` as a shortcut for `^self.Field`
  fn GetRef(const ref self) -> ^Field ref C;

  private ^Field var fieldname: C;
}

// Const-preserving gets passed into a class type.
class C(^A of i32) { var i: ^A*; }
fn F(i: const i32*) -> C();
// Equivalent to:
//   fn F(i: const ^A i32*) -> C(^A);

// Const-preserving as a class argument (`^A` is `maybe_const`).
class C(^A of i32) { var i: ^A*; }
fn F(c: C(^A)) -> C(^A);

// Const-preserving as a class argument, destructured.
fn F(c: C(^A)) -> ^A*;

// Implicitly inventing an unconstrained place set in the return (must be
// illegal; explicit existential disjoint subsets in returns are separate, see
// safety unit 33b).
// ❌ fn F() -> ^A i32*

// Using `ref self` and a non-self ^default.
// The returned pointer allowed to alias with the contents of C, and with *i.
class C {
  fn F(ref self, i: i32*) -> i32*;
  // fn F(^A ref self, i: ^A i32*) -> ^A.any i32*;
}
```

&nbsp;

```carbon
class C {
  // Not invalidated since not resizable.
  private var a: array(i32, 10);
  private var v: Cpp.std.vector(i32);

  // Public place-set aliases for private fields' elements (per safety unit 46,
  // public methods only mention public place sets).
  alias ^AElts = ^a.elts;
  alias ^VElts = ^v.elts;

  // Uses `^AElts` as a shortcut for `^self.AElts`
  fn GetA(const ref self, index: i32) -> ^AElts i32* {
    return &self.a[index];
  }
  fn InvV(ref self, x: i32) [[invalidate(^VElts)]] {
    self.v.push_back(x);
  }
}

fn F(ref c: C) {
  let pa: i32* = c.GetA(2);
  c.InvV(7);
  Core.Print(*pa);
}
```

&nbsp;

### **Lifetime elision examples from The Rustonomicon**

Examples from
[Lifetime Elision \- The Rustonomicon](https://doc.rust-lang.org/nomicon/lifetime-elision.html)

```rust
// Rust
fn print(s: &str);                                      // elided
fn print<'a>(s: &'a str);                               // expanded

fn debug(lvl: usize, s: &str);                          // elided
fn debug<'a>(lvl: usize, s: &'a str);                   // expanded

fn substr(s: &str, until: usize) -> &str;               // elided
fn substr<'a>(s: &'a str, until: usize) -> &'a str;     // expanded

fn get_str() -> &str;                                   // ILLEGAL

fn frob(s: &str, t: &str) -> &str;                      // ILLEGAL

fn get_mut(&mut self) -> &mut T;                        // elided
fn get_mut<'a>(&'a mut self) -> &'a mut T;              // expanded

fn args<T: ToCStr>(&mut self, args: &[T]) -> &mut Command                  // elided
fn args<'a, 'b, T: ToCStr>(&'a mut self, args: &'b [T]) -> &'a mut Command // expanded

fn new(buf: &mut [u8]) -> BufWriter;                    // elided
fn new<'a>(buf: &'a mut [u8]) -> BufWriter<'a>          // expanded
```

&nbsp;

Translated previous Rust examples to Carbon:

```carbon
fn Print(s: str);
// means: fn Print(s: str(const ^default));

fn Debug(lvl: u64, s: str);
// means: fn Debug(lvl: u64, s: str(const ^default));

fn SubStr(s: str, until: u64) -> str;
// means: fn SubStr(s: str(const ^default), until: u64) -> str(const ^default.any);
// or: fn SubStr(s: str(^A), until: u64) -> str(^A);
// or: fn SubStr(s: str, until: u64) -> str(^any);

// ILLEGAL: `-> str(const ^default.any)` invalid since no parameter uses `^default`
// ❌ fn GetStr() -> str;

// ✅ Allowed, unlike Rust
fn Frob(s: str, t: str) -> str;
// means: fn Frob(s: str(const ^default), t: str(const ^default))
//            -> str(const ^default.any);
// Here ^default.any is the same as ^default since it has type `char`. So this could
// be: fn Frob(s: str(^A), t: str(^A)) -> str(^A);
// or: fn Frob(s: str, t: str) -> str(^any);

fn GetMut(ref self) -> ref T;
// means: fn GetMut(^default ref self) -> ^default.any ref T;
// where ^default = ^self, so this could also be written:
//        fn GetMut(ref self) -> ^self.any ref T;

// Default for slice place set parameter is mutable unless you say `const`.
fn Args[T: ToCStr](ref self, args: slice(const T)) -> ref Command;
// uses constraint ^self ⊆ ^default
// so this is equivalent to:
//   fn Args[T: ToCStr](^A ref self, args: slice(const ^A T))
//       -> ^A.any ref Command;
// Note that the meaning is different from Rust, since here the return can reference
// the contents of `args`, not just `self`. That would be written:
//   fn Args[T: ToCStr](ref self, args: slice(const T))
//       -> ^self.any ref Command;

fn New(buf: slice(u8)) -> BufWriter();
// means: fn New(buf: slice(^default u8)) -> BufWriter(^default.any);
// or: fn New(buf: slice(^A u8)) -> BufWriter(^A);
// (don't need ^A.any in the return here since `^A` has type `u8`)
// which means: fn New[^A mutable](buf: slice(^A u8)) -> BufWriter(^A);
```

### **From safety unit 20**

This is only looking at the syntax of declarations from the examples in
[safety unit 20](https://docs.google.com/document/u/0/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit).
Some examples of invalid code have been skipped as being redundant or less
informative. I've chosen the most concise option, including omitting the type of
pointers when it is carried by a place set.

#### **Returning pointers**

Returning pointers directly.

```carbon
// ❌ Invalid: no place set in return, and no default since no parameters.
fn ReturnDangling() -> i32*;

// Specifying the type of the pointee is optional.
fn ReturnSneakierOkay(ref b: Core.Box(i32)) -> const ^b.Elt*;
```

&nbsp;

Returned pointers can be part of a class, in which case the pointer is part of a
class defn.

```carbon
class C(const ^A of i32) {
  // Specifying the type of the pointee is optional.
  var i: ^A*;
}

fn ReturnSmuggledOk(b: Core.Box(i32)) -> C(^b.Elt);
```

&nbsp;

Returned pointers can be part of an aggregate type (like a tuple), where the
pointers are still written directly in the return type.

```carbon
fn SwapPointers(a: const i32*, b: const i32*) ->
    // Specifying the type of the pointee in return is optional
    // (though it makes this example look weird).
    // Could omit `const` in return to make const-preserving.
    (const ^*b*, const ^*a*) {
  return (b, a);
}

fn Zero() -> i32 { return 0; }

// Specifying the type of the pointee is optional
// (though it makes this example look weird).
fn SwappedGood(long: const i32*) -> const ^*long* {
  // Okay, we're returning `long`.
  return SwapPointers(long, &Zero()).1;
}
```

&nbsp;

#### **Self-reference to field**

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
  // Specifying the type of the pointee is optional.
  var first_invalid: Optional(^packet.(header.Elts, body.Elts)*);
}
```

&nbsp;

#### **Self-reference into pointed-to thing**

A class may want to safely hold a non-owning pointer into its owned heap data.

&nbsp;

```carbon
class DataAndCursor {
  // Some non-trivial data structure. A graph or linked list would also do.
  var data: Core.RelBuf(Core.RelBuf(Core.RelBuf(Core.RelBuf(i32))));
  // A non-owning pointer into `data`, rather than storing four indices to track
  // the position.
  // Specifying the type of the pointee is optional.
  var cursor: ^data.Elts.Elts.Elts.Elts*;
}
```

&nbsp;

#### **Preserving multiple lifetimes in a return**

A class may group together multiple non-owning pointers with different
lifetimes.

&nbsp;

```carbon
class Scope {
  var id: i32;
}

class Context {
  // These Scopes are owned by the Context.
  private var scopes: Core.Buf(Scope);
  // Public place-set alias (per safety unit 46, public functions only mention
  // public place sets).
  alias ^Scopes = ^scopes.Elts;

  // Uses `^Scopes` as a shortcut for `^self.Scopes`
  fn GetExistingParentScope(ref self) -> ^Scopes ref Scope;
  fn GetExistingGlobalScope(ref self) -> ^Scopes ref Scope;

  fn UseParent(self) -> bool;

  fn MakeNewParentScope(self) -> Scope;
  fn MakeNewGlobalScope(self) -> Scope;
}

class Work(^C of Context, ^S of Scope) [[may_overlap(^C, ^S)]] {
  // These pointers may point to overlapping memory.
  var context: ^C Context*;
  var scope: const ^S Scope*;

  fn Go(self);
}

fn MakeWork(
    ref context: Context,
    const ref parent: Scope,
    const ref global: Scope) -> Work(^context, ^(parent, global)) {
  if (context.UseParent()) {
    return { .context = &context, .scope = &parent };
  } else {
    return { .context = &context, .scope = &global };
  }
}

fn GoodWork(ref context: Context) -> Work(^context, ^context.Scopes) {
  let const ref parent: Scope = context.GetExistingParentScope();
  let const ref global: Scope = context.GetExistingGlobalScope();
  let work: Work() = MakeWork(ref context, ref parent, ref global);
  return work;
}

class PendingWork(^A of Context) {
  var context: ^A Context*;
  var scope_id: i32;

  // ^any to mean this can overlap anything since it won't be used.
  fn FromWork(work: Work(^C, ^any)) -> PendingWork(^C) {
    return { .context = work.context, .scope_id = work.scope->id };
  }
}

fn CarefulWork(ref context: Context) -> PendingWork(^context);
```

&nbsp;

#### **Generic types with non-owning pointers inside**

These examples include type erasure like inheritance, which is future work
discussed in
[safety unit 36](https://docs.google.com/document/d/1iIdFpb_B9K9_uyB61PBvbYN-0OU9L06hiVGs3ESRTLs/edit?tab=t.0).

#### **Generics and specialization with pointers**

Specifics and specializations of an impl may create different behaviour wrt
holding/returning pointers, even including introducing dangling pointers.

&nbsp;

```carbon
class E(T: type) {
  var e: T;
}

fn ReturnGeneric[T: type](var t: T) -> E(T);
```

&nbsp;

**Note:** This is using implicit place set parameters instead of `forall` for
`impl` declarations _(per [safety unit 47](safety_47_separate_compilation.md),
erased before lowering under
[proposal #8118](../README.md#compile-time-enforcement))_.

```carbon
// Need ^F parameter, so `Result` can include references to `f`.
// See discussion in #safety:
// https://discord.com/channels/655572317891461132/708431848715452476/1476005452549587057
// Alternatively we could make Result a generic associated type (GAT), as in
// https://rust.godbolt.org/z/qP9KW74j6 and
// https://discord.com/channels/655572317891461132/708431848715452476/1476974620220330054
// This would have the advantage of reducing the scope of the place set parameter
// to just those methods that need it, rather than the whole interface, at the cost
// of having to support the generic associated type feature in Carbon (which we will
// likely eventually end up doing, but is additional language complexity).
interface Factory(^F of T: type) {
  let Result: type;
  fn Make(self, ^F ref f: T) -> Result;
}

// Note: effectively final since only parameterized by place sets
// QUESTION: Can we leave off the `^F` and have it use `^default` instead?
impl E(^A i32*) as Factory(^F i32) where .Result = ^A i32* {
// Or:
// impl forall [^A of i32, ^F of i32] E(^A*) as Factory(^F) where .Result = ^A* {

  fn Make(self, ^F ref _: i32) -> ^A i32* { return self.e; }
}

// Using defaults, this is equivalent to:
//   fn F1(e1: E(^A i32*)) -> ^A i32* {
fn F1(e1: E(i32*)) -> i32* {
  var i1: i32 = 1;
  // Returns the specific `Result` type from the impl.
  // Doesn't seem likely that we could leave off the `^i1` here.
  // r1's flow type includes the place set from `e1` not `i1`.
  let r1: i32* = e1.(Factory(^i1 i32).Make)(ref i1);
  return r1;
}

class Ptr(^A of T: type) {
  // Specifying the type of the pointee is optional.
  var p: ^A*;
}

// Would not be effectively final without `final` since
// parameterized by `T` in addition to `^A` and `^F`.
// QUESTION: Would this be allowed?
//   final impl Ptr(^A) as Factory(^F i32)
// Concern: Doesn't make it clear that there is a type parameter.
final impl forall [T: type] Ptr(^A T) as Factory(^F i32)
// Or:
//   final impl forall [^A of T: type, ^F of i32] Ptr(^A) as Factory(^F)
    // Specifying the type of the pointee is optional.
    where .Result = ^A* {
  // `^A` could be written `^self.*p` or `^*p` here.
  // Specifying the type of the pointee is optional.
  fn Make(self, ^F ref _: i32) -> ^A*
      { return self.p; }
}

// Equivalent to:
//   fn F2[T: type](p2: Ptr(T)) -> ^p2.*p T*
//   fn F2[T: type](p2: Ptr(^A T)) -> ^A T*
fn F2[T: type](p2: Ptr(T)) -> T* {
  var i2: i32 = 2;
  // Can use the specific `Result` from the impl since it is `final`.
  let r2: T* = p2.(Factory(^i2 i32).Make)(ref i2);
  // Flow state: ^*r2 = ^p2.*p

  // Okay. Returning an input pointer.
  return r2;
}

// Note, not `E(i32*)` as above!
// This is where we use the `^F` parameter to `Factory`. Without
// it there would be no way to specify the place set in `.Result`.
// This is the same workaround as would be needed in Rust, see
// https://rust.godbolt.org/z/Ka14cYP7G
impl E(i32) as Factory(^F i32) where .Result = ^F i32* {
  fn Make(self, ^F ref p: i32) -> ^F i32* { return &p; }
}

// ❌ Invalid: only value place sets in parameters, so nothing for
// the default place set in the return pointer.
fn F3(e3: E(i32)) -> i32* {
  var i3: i32 = 3;
  let r3: i32* = e3.(Factory(^i3 i32).Make)(ref i3);
  // Flow state: ^*r3 = ^i3
  // BAD! Returning the address of the local `i3`, which is
  // being invalidated when the function returns.
  return r3;
  // ❌ Error: return value may reference local variable `i3`.
}

// ❌ Invalid! Can't specify the relevant place set in the argument
// to `Factory(i32)`. And we don't want to allow specifying `^i4`
// since it won't live long enough to be used in the return.
// In the generic associated type approach, the issue would arise
// from not being able to supply an argument to `.Result`.
fn F4[T: type](e4: E(T)) -> E(T).impl(Factory(i32).Result) {
  var i4: i32 = 4;
  // Can only use the `Result` from the interface.
  let r4: E(T).impl(Factory(^i4 i32).Result) = e4.(Factory(^i4 i32).Make)(ref i4);
  // If we used the generic associated type approach, this would instead be:
  // let r4: E(T).impl(Factory(i32).Result(^i4)) = e4.(Factory(i32).Make)(ref i4);

  // Goal is to reject because we didn't prove this to be safe.
  // Returns the address of the local `i4` if `T == i32` but not if `T == i32*`.
  return r4;
  // Error: return value may reference local variable `i4` (since type of `r4`
  // includes `^i4`).
}
```

&nbsp;

#### **Common definitions**

&nbsp;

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
  // `cursor`. By using the default place sets, we are
  // saying that the return can reference any part of
  // `self` or what it can externally reference.
  fn Ref(ref self, cursor: i32) -> ref i32;

  // Returns the value of the element identified by
  // `cursor`. `i32` has a copying value representation
  // so no need to mark its place sets, but by default
  // it could come from any parameter `self` or `cursor`.
  fn Val(self, cursor: i32) -> val i32;

  // Number of elements in container.
  fn Size(self) -> i32;
}
```

&nbsp;

```carbon
class Vec {
  // Declared before `alias ^Elts` so `^buf` is in scope (or forward-declare
  // `disjoint owned ^Elts of i32;` per safety unit 46).
  private var buf: Core.Buf(i32);
  // Public place set is an alias for private owning place set.
  alias ^Elts = ^buf.Elts;

  // May reallocate, invalidating references to elements.
  // Uses `^Elts` as a shortcut for `^self.Elts`
  fn PushBack(ref self, x: i32) [[invalidate(^Elts)]];

  // Invalidates cursors.
  // Uses `^Elts` as a shortcut for `^self.Elts`
  fn Clear(ref self) [[invalidate(^Elts)]];

  extend impl as Iterate {
    fn Start(self) -> Optional(i32);

    fn Next(self, var cursor: i32) -> Optional(i32);

    // More specific signature.
    // Uses `^Elts` as a shortcut for `^self.Elts`
    fn Ref(ref self, cursor: i32) -> ^Elts ref i32;

    // Return would be marked ^self.Elts if `i32` had a non-copying value repr.
    fn Val(self, cursor: i32) -> val i32;
  }

  private var len: i32;
  private var capacity: i32;
}

fn Make() -> Vec;
```

&nbsp;

#### **Use after free**

These are examples of invalid code, and contain only trivial signatures.

#### **Bubble sort**

Desirable to allow this code

```carbon
// `left_ref` is a reference into (is reachable from/aliases with) `v`.
// Defaults allow them to overlap.
fn Bubble[T: Iterate]
    (ref v: T, ref left_ref: i32, var right_cursor: i32);

fn BubbleSort[T: Iterate](ref v: T);
```

&nbsp;

#### **Find**

Desirable to allow this code

```carbon
fn Find[T: Iterate](v: T, element: i32) -> Optional(i32);

fn CallFind[T: Iterate](ref v: T, ref element: i32);
```

&nbsp;

#### **SetToAverage**

Calls to `SetToAverage` should only be allowed if arguments don't alias.

```carbon
// Mutable reference `result` must not alias/overlap value `v`.
fn SetToAverage[T: Iterate](v: T, ref result: i32);

// Requires that `v` and `result` don't overlap.
fn CallGenericFixed[T: Iterate](^ ref v: T, ^ ref result: i32);
```

&nbsp;

#### **Data structure for bubble sort**

Desirable to allow this code.

```carbon
class BubbleParams(^A of T: Iterate) {
  var v: ^A T*;
  // `left_ref` is a reference into (pointee is reachable from/aliases with) `v`.
  var left_ref: ^A.any i32*;
  var right_cursor: i32;
}

// ^A in BubbleParams is set to `^default T`
fn Bubble[T: Iterate](params: BubbleParams(T));

fn BubbleSort[T: Iterate](ref v: T) {
  var left_cursor: i32 = v.Start() else return;
  while (true) {
    let ref left_ref: i32 = v.Ref(left_cursor);
    if let right_cursor: i32 = v.Next(left_cursor) {
      // QUESTION: Can the compiler figure out
      // `BubbleParams(^default T)` on its own here?
      Bubble({.v = &v, .left_ref = &left_ref,
              .right_cursor = right_cursor});
    }
    left_cursor = v.Next(left_cursor) else return;
  }
}
```

&nbsp;

#### **Shared ownership using reference counting**

See [safety unit 52](safety_52_rc_ref-counted_ownership.md).

#### **Pointer cycles**

Data structures may desire back-edges. Doubly-linked lists are another common
example. But these pointers are no longer to the same self object.

&nbsp;

```carbon
// ^A is the set containing **all ancestors**.
class Node(^A) {
  // Non-owning pointer to the parent that has an owning pointer to `self`.
  var parent: Optional(^A Node(^A)*);
  var left_child: Optional(Core.Box(Node(^(self, A))));
  var right_child: Optional(Core.Box(Node(^(self, A))));
}

// ^A = ^none fine for `parent` if it does not contain a value, as is the
// case for a root node.
alias RootNode = Node(^none);
```

&nbsp;
