# Index to safety units

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

> [!NOTE] This directory is **frozen as read-only historical provenance**. Do
> not edit files in `units/` to reflect new design changes. For the active
> specification, read the landing-target design documents in
> `docs/design/safety/` (starting at [Safety README](../README.md)); for
> decision rationale and provenance, read [decisions/](../decisions/README.md);
> for authority and workflow rules, read
> [process/README.md](../process/README.md).

[Proposal #8118](/proposals/p008118-memory-safety-intro.md) adopted the hybrid
memory safety model (Model 3, introduced in Unit 25; see
[Safety README](../README.md#carbons-memory-safety-model)), put Model 1
(Ante-inspired pointer modes) on hold as a backup, and rejected Model 2 (pure
flow-sensitive safety effects).

Before being frozen, the local Markdown copies of superseded or partially
superseded units (Model 1, Model 2, and early Model 3 Units 27 and 37) were
pruned of superseded designs and updated to Model 3 syntax, while the linked
Google Docs preserve the original unpruned history and
[decisions/](../decisions/README.md) records decision packets and alternatives
considered. Use this table to trace public Google Doc provenance URLs and
original human discussions when drafting proposals. For units without a
standalone Google Doc (`—` below, Units 54 and 55), cite the public
open-discussion Google Doc URLs linked inside those files.

| Google Doc URL | Local Markdown | Status |
| :--- | :--- | :--- |
| https://docs.google.com/document/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit?tab=t.0 | [Temporal memory safety (2025 summit)](safety_summit_2025_07.md) | Pruned Model 1 (model superseded by #8118; retains goals, non-goals, and motivating examples) |
| https://docs.google.com/document/d/1wKtNR-x4YFfafpZ-XwObHwYPf1B3-cly8xNBbZ2zTvs/edit?tab=t.0 | [Safety Unit No. 6: singly linked list and infinite regular place sets](safety_06_singly_linked_list_and_infinite_regular_place_sets.md) | Pruned Model 2 (updated to Model 3; retains `^A.B.any.(as C).M` fixed-point rule, non-singleton updates, and open question) |
| https://docs.google.com/document/d/1ECKK-IGeyTQReEHXQSC-lrO1mTp700vzG-y8KXP_6sw/edit?tab=t.0 | [Safety Unit No. 9: linked \-\> owned](safety_09_linked_owned.md) | Pruned Model 2 → Model 3 (ownership superseded by Unit 39; retains ownership-cycle sketch, library-helper open question, and effects-vs-impl principle) |
| https://docs.google.com/document/d/1nuNDjDOWhSAsSZ4aWOOYNwwjvDNjG573-1lJ-q0bj8Y/edit?tab=t.0 | [Safety Unit No. 11: type erasure](safety_11_type_erasure.md) | Pruned Model 2 (updated to Model 3; inheritance in Unit 36; retains motivating example, `^A.(as T)`, and generic erasure requirement) |
| https://docs.google.com/document/d/1vBgR-1hPExxj5QkqTPBRKIHg6WAY1gH-kfJlx1eGX1g/edit?tab=t.0 | [Safety Unit No. 14: interface effects](safety_14_interface_effects.md) | Pruned Model 2 (solutions in Units 39, 40, and 53; retains motivating interface-effects problem) |
| https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0 | [Safety Unit No. 20: examples from summit](safety_20_examples_from_summit.md) | Pruned Model 2 (updated to Model 3; `Rc` in Unit 52; retains motivating example and ownership/copy-depth table) |
| https://docs.google.com/document/d/1BPx9uG8e2LqpzT-z0SJasimbs39MhOtdhwarcWu2418/edit?tab=t.0 | [Safety Unit No. 21: call effect](safety_21_call_effect.md) | Pruned Model 2 (call effects superseded by Unit 53; retains `SecretCopy` repeated-call caveat) |
| https://docs.google.com/document/d/1sAMSF7rC9XqX2HtoieswvVygjcyzTcVmc4Bsg4XUtuU/edit?tab=t.0 | [Safety Unit No. 24: reducing effects](safety_24_reducing_effects.md) | Pruned transitional Model 2 → Model 3 (full rules in Units 30, 32, 33, and 40; retains pointer-assignment rule and widening/`Destroy` example) |
| https://docs.google.com/document/d/1snTRAXs8AYGw0TCmKeiZQMR8suhLbpuhWJFbEohOf9Y/edit?tab=t.0 | [Safety Unit No. 25: hybrid flow-sensitive and fixed-by-types permissions](safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md) | Model 3 |
| https://docs.google.com/document/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit?tab=t.0 | [Safety Unit No. 26: initialized and unformed state](safety_26_initialized_and_unformed_state.md) | Model 3 |
| https://docs.google.com/document/d/1iaZYwiJBjUpoPqSNuUGAsG8SVRdlaLw3BKvDNTD81WE/edit?tab=t.0 | [Safety Unit No. 27: threads and unformed state](safety_27_threads_and_unformed_state.md) | Pruned early Model 3 (type-based thread model superseded by Units 43, 48, and #8118; retains lock-free unformed-state examples and resolution under `shared` places) |
| https://docs.google.com/document/d/1YFDgTB0ADN3MPkaExqK8mBrXq7vaKK0IvsOZn20d_F4/edit?tab=t.0 | [Safety Unit No. 28: type equality and place sets](safety_28_type_equality_and_place_sets.md) | Model 3 |
| https://docs.google.com/document/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit?tab=t.0 | [Safety Unit No. 29: flow sensitivity and `impl` selection](safety_29_flow_sensitivity_and_impl_selection.md) | Model 3 |
| https://docs.google.com/document/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit?tab=t.0 | [Safety Unit No. 30: points-to and aliasing](safety_30_points-to_and_aliasing.md) | Model 3 |
| https://docs.google.com/document/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit?tab=t.0 | [Safety Unit No. 31: const and mutable](safety_31_const_and_mutable.md) | Model 3 |
| https://docs.google.com/document/d/1d0Vi6M72wemy2UWk10-QrZ_Gt9zf0lR1iXS-A2PH_S8/edit?tab=t.0 | [Safety Unit No. 32: place set argument syntax](safety_32_place_set_argument_syntax.md) | Model 3 |
| https://docs.google.com/document/d/198w8Zr6ZaLT7sTzp2zIb5mB_jRNYbP0Girhwqfnt85Y/edit?tab=t.0 | [Safety Unit No. 33: place set parameter declarations](safety_33_place_set_parameter_declarations.md) | Model 3 |
| https://docs.google.com/document/d/1Yflg3Mi59lnrM4YaFexdRI1qAbndOChRr8TTLQdXvis/edit?tab=t.0 | [Safety Unit No. 33b: place sets in returns](safety_33b_place_sets_in_returns.md) | Model 3 |
| https://docs.google.com/document/d/1J3P_uEKtLFscz2zw1VWsBm4EBiHXd6yGJvjCLSeojJ8/edit?tab=t.0 | [Safety Unit No. 34: place set shortcuts](safety_34_place_set_shortcuts.md) | Model 3 |
| https://docs.google.com/document/d/1MDeYpubGoyJC0UyK4Dtbuop-iaB5JxDBmgpo1frivAc/edit?tab=t.0 | [Safety Unit No. 35: place set associated constants](safety_35_place_set_associated_constants.md) | Model 3 |
| https://docs.google.com/document/d/1iIdFpb_B9K9_uyB61PBvbYN-0OU9L06hiVGs3ESRTLs/edit?tab=t.0 | [Safety Unit No. 36: inheritance](safety_36_inheritance.md) | Model 3 |
| https://docs.google.com/document/d/1WCpAS5RynIsV0g1Y8QNl0UYiN591gGYontr362mfbcw/edit?tab=t.0 | [Safety Unit No. 37: unstructured threads](safety_37_unstructured_threads.md) | Pruned early Model 3 (unstructured thread model superseded by Unit 43 and #8118; retains concurrency framing and open questions) |
| https://docs.google.com/document/d/19NO1pBXB8VUFb6kO08qssE6RkuW84SzLU8WjWT91mEg/edit?tab=t.0 | [Safety Unit No. 38: C++ const& params](safety_38_cpp_const_params.md) | Model 3 |
| https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0 | [Safety Unit No. 39: ownership](safety_39_ownership.md) | Model 3 |
| https://docs.google.com/document/d/1wkOJaUyp19iMywKdbhCRjTvEe7s2RqDLZ2k--81OeMQ/edit?tab=t.0 | [Safety Unit No. 40: catalog](safety_40_catalog.md) | Model 3 |
| https://docs.google.com/document/d/1rgonUoknwKor3qzHcHROMbdHmUoMg9SDUgQqAcJr1nY/edit?tab=t.0 | [Safety Unit No. 41: effect syntax](safety_41_effect_syntax.md) | Model 3 |
| https://docs.google.com/document/d/1WnEMJCXTDex1OEmlafHDomJ7FYb5EGOgLHlKXb0haRY/edit?tab=t.0 | [Safety Unit No. 42: place terminology](safety_42_place_terminology.md) | Model 3 |
| https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0 | [Safety Unit No. 43: unstructured threads pt 2](safety_43_unstructured_threads_pt_2.md) | Model 3 |
| https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0 | [Safety Unit No. 44: calling C++](safety_44_calling_cpp.md) | Model 3 |
| https://docs.google.com/document/d/1kfgjozZBNbvSl32m4mzf4JA2l7R87HE2A0HmL8GLwqY/edit?tab=t.0 | [Safety Unit No. 45: permissive mode](safety_45_permissive_mode.md) | Model 3 |
| https://docs.google.com/document/d/1wweaC1sBmbV1HNaSxDvwlyQXO8EXBlmY9MuVuTMaCsQ/edit?tab=t.0 | [Safety Unit No. 46: place set members of types](safety_46_place_set_members_of_types.md) | Model 3 |
| https://docs.google.com/document/d/14TjtgXoIB4eAp_JDO_2BF_bpOukU229iOeI0ZR8oidc/edit?tab=t.0 | [Safety Unit No. 47: separate compilation](safety_47_separate_compilation.md) | Model 3 |
| https://docs.google.com/document/d/1thUAArSHobE44yiwpkXQXg7E6d8OQxeNoYRPWimYCPU/edit?tab=t.0 | [Safety Unit No. 48: structured threads](safety_48_structured_threads.md) | Model 3 |
| https://docs.google.com/document/d/1HnUDlHLd1gj3v0LkCkiESAI61sJNYmwV25gtkDv54O4/edit?tab=t.0 | [Safety Unit No. 49: C++ callback examples](safety_49_cpp_callback_examples.md) | Model 3 |
| https://docs.google.com/document/d/15i97ROSLnbdwCuPYvpLMwyXqIE-mvqQG_hVc7VRciHc/edit?tab=t.0 | [Safety Unit No. 51: example APIs](safety_51_example_apis.md) | Model 3 |
| https://docs.google.com/document/d/1hei7srfGmDU9Em0-MZjgwvMPGfFOa41Cx-BdmCNPAJA/edit?tab=t.0 | [Safety Unit No. 52: Rc (ref-counted ownership)](safety_52_rc_ref-counted_ownership.md) | Model 3 |
| https://docs.google.com/document/d/1SseNkqulL7pk1D7B-JAKXNaRQ9u5o9cj4R5vwEo3fQU/edit?tab=t.0 | [Safety Unit No. 53: higher-order functions](safety_53_higher-order_functions.md) | Model 3 |
| — | [Safety Unit No. 54: Rust interop](safety_54_rust_interop.md) | Model 3 (draft) |
| — | [Safety Unit No. 55: globals](safety_55_globals.md) | Model 3 (draft) |
