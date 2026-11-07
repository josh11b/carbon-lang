# Safety Unit No. 28: type equality and alias sets

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

Type equality is a key design constraint in the Carbon toolchain. Specifically the constant evaluation model represents a type as a canonical constant id, and performs type equality by comparing constant ids.

&nbsp;

[Safety unit 24](https://docs.google.com/document/d/1sAMSF7rC9XqX2HtoieswvVygjcyzTcVmc4Bsg4XUtuU/edit?pli=1&tab=t.0) proposed the ability to annotate a type with alias set parameters, such as `class C |^A| {...}` and `fn F(c: C |^A|)`. In order to support replacing the `call` effect in generics, we think these alias sets need to be *part of the types*, subject to type conversions. Not just an annotation or higher level on top of types. This was [discussed on 2025-12-04](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.zee2vsspwf4l).

## **Proposal**

We propose here that alias set parameters (inferred or otherwise) are part of a type, and different alias sets are different types.

### **Alias sets in types**

A class that contains non-owning pointers must have at least one alias set parameter, which is used to name the alias set for those pointers. These are named in pipes at the end of the class declaration, such as `class C |^A|` or `class C(T:! type) |^A|`.

&nbsp;

Generic (symbolic) types do not have any alias set parameters, such as for `U` in `fn F[U:! Z](T:! U)`.

&nbsp;

Any time a concrete type appears, it may be followed by alias set parameters or they are inferred. The rules for inference are not specified here.

&nbsp;

A `fn` can create alias set names by putting them in pipes after the function name.

&nbsp;

```carbon
class C(T:! type) |^P| {
                  ^ defines the name ^P
  var t: T* |^P|;
            ^ relates the parameter to this field
}

fn F|^A|(var a: C(i32) |^A|) -> C {
    ^                  ^         ^ omitted and inferred
    ^                  ^ required
    ^ defines the name ^A

  var p: C(i32) |^A|* = &a;
                ^    ^ omitted and inferred (initially ^a)
                ^ required
}
```

### **Type equality**

We say that give alias sets `^A` and `^B` that are not equal, the types `C |^A|` and `C |^B|` are also not equal.

&nbsp;

A primary concern is that this will lead to friction as types become unwieldy. However we build on two ideas:

1. [Safety unit 25](https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0) lays out that local alias sets (such as `^*p` in the above code) are expanded via conversion on function calls to match what the receiver requires.  
2. When an alias set is named multiple times in a parameter list, it becomes the union of all incoming alias sets in those positions. The incoming alias sets are not required to be identical, instead they each convert to the union.

&nbsp;

```carbon
fn F|^A|(a: C(i32) |^A|* |^A|, b: i32* |^A|) {}

fn G() {
  var i: i32 = 0;
  var t: i32 = 1;
  var c: C(i32) = {.t = &t };

  // The ^A in F becomes |^c + ^t + ^i|. 
  // - The ^c comes from the `a` binding pointer.
  // - The ^t comes from the `C` parameter in the `a` binding.
  // - The ^i comes from the `b` binding pointer. 
  F(&c, &i);
}
```

&nbsp;

This allows both C \|^A\| and C \|^B\| to be able to be passed to a C function parameter, unless it is constrained in some way to require disjoint alias sets and ^A and ^B are both passed and are not disjoint.

&nbsp;

This will function much like the alias sets not being part of type equality. In particular, we use gadgets like the following to test for type equality in tests:

&nbsp;

```carbon
class WrapType(T:! type) {}
fn AssertSame[T:! type](a: WrapType(T), b: WrapType(T)) {}
fn Type(T:! type) -> WrapType(T) { return {}; }

fn Run() {
  AssertSame(Type(i32), Type(i32));
  AssertSame(Type(i64), Type(i64));

  // Fail, as we deduce T as both i64 and i32.
  AssertSame(Type(i64), Type(i32));
}
```

&nbsp;

Right now deduce does not allow the deduced type of an argument to be converted, differently in different positions. `T` is deduced as `i64` so it does not allow `i32` to convert to `i64` for the second argument.

&nbsp;

```carbon
fn DeduceSame[T:! type](_: T, _: T) {}

fn Test() {
  let a: i64 = 1;
  let b: i32 = 2;
  // Error: inconsistent deductions for value of generic parameter T
  DeduceSame(a, b);
}
```

&nbsp;

We propose to have deduce build the union of all argument alias sets as the deduced alias set for an alias set parameter.

&nbsp;

```carbon
fn DeduceSame[T:! type](_: T, _: T) {}

fn Test|^A, ^B|(a: i32* |^A|, b: i32* |^B|) {
  // Deduce should do:
  // - Deduce T as i32* |A|
  // - Deduce T as i32* |B|, gets combined into i32* |A+B|
  DeduceSame(a, b);
}
```

&nbsp;

Then, while the types differ, they can deduce to the same type, keeping alias sets mostly outside of type equality in practice.

&nbsp;

&nbsp;

#### **\[bqe\] Thoughts of Type Equality and constraints/facts**

\[bqe: just how I think about these things… I state these as if they were some mathematical truth, but it is just a contribution towards a proposal, may well be off/wrong and missing some basics, please correct\]

&nbsp;

When we see something of concrete type C with exactly one alias set parameter, we can invent a fresh name ^X and get C \|^X\|. When we do that again, we get a C \|^Y\|. At the level of syntax, there is no inherent meaning in the alias sets and for a crude syntactic equality, we have  
&nbsp;C \|^X\| \!=\_syntax C \|^Y\|

because the names are different.

&nbsp;

A more "meaningful" type equality relation can be defined as&nbsp;

(facts about ^X, ^Y) \|- C \|^X\| \==\_type C \|^Y\| IF there are known facts/constraints provide evidence that  X and Y are equivalent.&nbsp;&nbsp;

Importantly, it can be the case that the facts do **not** provide that evidence, or provide evidence to the contrary.  When ^X and ^Y are disjoint, then C \|^X\|  is different from C \|^Y\|.

&nbsp;

We can reconstruct (infer, deduce) facts. For example, a variable  x: C\|^Z\| which gets assigned a C\|^X\| and later a C\|^Y\| can be accepted as long as ^Z \= ^X \+ ^Y.

&nbsp;

There are two sources of facts:

1\. stated explicitly by user as part of declarations (like lifetime bounds in Rust), including implicit rules that declarations have (like &'a &'b T in Rust) and&nbsp;

2\. inferred from code (say, effects of operations). For some amount of checking, the info from declarations is sufficient to detect whether something is acceptable or not.

For instance, checking whether fn F(x: C\|^X\|, y: C\|^Y\|) { G(x, y); } is ok only needs information from the declaration and the contract of G.

&nbsp;

We can and need to add information based on code (e.g. \`^X\` invalid after move), which leads to facts that are different at different program points (e.g. branches, loops).

&nbsp;

There is then a design choice:&nbsp;&nbsp;

* the facts get widened / abstracted (e.g. union, as suggested), and in the end they must match what is declared (like lifetime parameters in in Rust)  
* we tolerate the differences \- but then type identity / equality is very much flow-sensitive

&nbsp;

Similarly, inequality / subtyping C\|^X\| \<: C\|^Y\| can be defined with a context of facts that say things about ^X and ^Y, which can then possibly interact with some form of variance.