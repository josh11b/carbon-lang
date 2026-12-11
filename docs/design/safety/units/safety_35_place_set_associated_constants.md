# Safety Unit No. 35: place set associated constants

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background and goals**

This unit covers place-set associated constants in interfaces. Single ownership
and ownership transfer are specified in
[safety unit 39](safety_39_ownership.md) (see
[decisions/safety_effects.md](../decisions/safety_effects.md#ownership-transfer-effects-mix-versus-move));
shared ownership (`Rc`) is specified in
[safety unit 52](safety_52_rc_ref-counted_ownership.md).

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

A class can use an `alias`
([safety unit 31](safety_31_const_and_mutable.md#public-names-for-groups-of-fields))
or a forward-declared place-set member
([safety unit 46](safety_46_place_set_members_of_types.md)) to provide a public
name for a combination of (potentially private) place sets as the value of a
place-set associated constant.

&nbsp;

Per [safety unit 33b](safety_33b_place_sets_in_returns.md), an associated place
set in an interface implementation can reference:

-   `^self.any` which includes:
    -   `^self`
    -   `^self.fields.any` (fields/subobjects and transitively reachable places)
    -   `^self.owned.any` (things with their own lifetimes and transitively
        reachable places)
    -   `^self.erased_external.any` (external place sets for `self` are all
        erased in an interface, plus transitively reachable places)
-   arguments to the interface itself.

&nbsp;
