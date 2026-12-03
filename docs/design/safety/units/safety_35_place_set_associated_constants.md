# Safety Unit No. 35: place set associated constants

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and goals**

FIXME: previously safety unit
[9](https://docs.google.com/document/d/1ECKK-IGeyTQReEHXQSC-lrO1mTp700vzG-y8KXP_6sw/edit?tab=t.0)
and
[17](https://docs.google.com/document/d/1V1V-qzCFbgwU5z-7m1ACJPKavKFTKY2N5Rf4KyVhhYQ/edit?tab=t.0)

-   ownership transfer (later designed in
    [safety unit 39](safety_39_ownership.md); see
    [decisions/safety_effects.md](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move))
-   shared ownership (RC, previously in
    [safety unit 20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo);
    later designed in [safety unit 52](safety_52_rc_ref-counted_ownership.md))

## **Proposal**

FIXME

### **Place set associated constants**

&nbsp;

Syntax: `let` `^`\<id\> \[ `const` \| `mutable` \] \[ `of` \<type expression\>
\] `;`

_(Note: [safety unit 46](safety_46_place_set_members_of_types.md) also uses
`let ^A [of T];` to forward-declare class member and local place sets separately
from `^A var` definitions; see
[decisions/places_and_place_sets.md](../decisions/places_and_place_sets.md#separate-declaration-and-definition-of-place-sets).)_

&nbsp;

Example:

```carbon
interface Container {
  let T: type;
  // Owned (for example, Box or Buf), fields/subobjects, or external.
  let ^Elts of T;
  fn Front(ref self) -> ^self.Elts ref T;
}
```

&nbsp;

Note that
[safety unit 31](https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0#heading=h.3gc9j0pk3ci1)
discussed how you might use an `alias` to create a public name for a combination
of (potentially private) place sets that could be used as the value of a place
set associated constant.

&nbsp;

[Safety unit 33b](https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0#heading=h.4s2zugz1e33l)
determined the constraints on what an associated place set can reference in an
implementation of the interface:

-   `^self.any` which includes:
    -   `^self`
    -   `^self.fields.any` (fields/subobjects and transitively reachable places)
    -   `^self.owned.any` (things with their own lifetimes and transitively
        reachable places)
    -   `^self.erased_external.any` (external place sets for `self` are all
        erased in an interface, plus transitively reachable places)
-   arguments to the interface itself.

&nbsp;
