# Safety Unit No. 36: inheritance

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Proposal**

I think the issues with inheritance should basically be the same as with
[Rust's dyn Trait objects](https://doc.rust-lang.org/reference/types/trait-object.html).
FIXME: How does it work?

&nbsp;

Taking a stab at a Carbon story: I think we need the base class in the safe case
to have a place set parameter that contains all the place sets of its derived
classes.

&nbsp;

So we would forbid this:

```carbon
base class B {}

class D(^X, ^Y, ^Z) {
  // ❌ Invalid: `B` doesn't include `^X`, `^Y`, and `^Z`
  extend base: B;
}
```

&nbsp;

You would then have a choice of being unsafe:

```carbon
base class B {}

class D(^X, ^Y, ^Z) {
  // Allowed, but conversion from `D` to `B` is unsafe.
  unsafe extend base: B;
}
```

This would be particularly useful for extending C++ base classes in Carbon.

&nbsp;

Or to change the base class to include a place set parameter that can encompass
the derived classes':

```carbon
base class B(^W) {}

class D(^X, ^Y, ^Z) {
  // Allowed and safe since base includes all external place sets.
  extend base: B(^(X, Y, Z));
}
```

&nbsp;

The end result of the safe model is establishing the invariant that all
external/non-owned pointers are included within the union of the external place
set parameters to the class. We need this to meet the requirements
[discovered in safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.4s2zugz1e33l).

&nbsp;

These same issues arise in `dyn` \<interface\>, as seen in
[an example from the July 2025 summit](https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0#heading=h.484giniadv4),
which was revisited in
[safety unit 20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.484giniadv4)
_(see [safety unit 11](safety_11_type_erasure.md); the local copy of
[safety unit 20](safety_20_examples_from_summit.md) covers only the `Rc`
example)_.
So we will need a similar solution, perhaps `dyn` itself takes a place set
parameter that is required to encompass the union of external place sets of any
type that is converted to that type.
