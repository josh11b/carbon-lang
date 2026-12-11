# Safety Unit No. 25: hybrid flow-sensitive and fixed-by-types permissions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

Carbon adopts a hybrid memory safety model combining local flow-sensitive
tracking with permissions fixed by types across function boundaries and in
class fields (see [proposal #8118](/proposals/p008118-memory-safety-intro.md),
[decisions/erasure_and_polymorphism.md](../decisions/erasure_and_polymorphism.md#call-effects-and-effect-restriction-hierarchy),
and
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#hybrid-encoding-patterns-and-unnamable-local-flow-state)).

## **Proposal**

The caller of a generic function arranges to pass it types that are only capable
of operations that the caller knows are permitted, while preserving local
precision through a hybrid approach:

-   We allow a small amount of per-object and per-place-set state to be tracked
    in a flow-sensitive way within the local context of a single function body.
-   Types are used to represent permissions when calling a function or on class
    fields.
-   As a consequence of the previous two points, some function calls may require
    their arguments to go through a type change to reflect the current
    flow-sensitive state.
-   We have a small set of effect annotations on functions, primarily used
    when there is a point-in-time event rather than an enduring invariant. These
    events are outputs of the function, generally signaling an update to the
    flow-sensitive state being tracked in the caller. Keeping the flow-sensitive
    state small and simple reduces the complexity of the specification of these
    effects. We err on the side of using fewer effects and using types instead
    unless there is a clear benefit to using effects for a particular safety
    property or tracked information. (Input overlap constraints —
    `[[may_overlap]]`, `[[disjoint]]`, and `[[^A <= ^B]]` — are specified in
    [safety unit 33](safety_33_place_set_parameter_declarations.md), with
    syntax in [safety unit 41](safety_41_effect_syntax.md).)
    -   Example: we use effects to represent when a function performs
        initialization of a `MaybeUnformed(T)` object it is given, updating
        the flow-sensitive "initialized" boolean, since we don't have a good
        way of representing that event in types, as seen in
        [proposal \#7640](https://github.com/carbon-language/carbon-lang/pull/7640)
        (see
        [decisions/initialization.md](../decisions/initialization.md#two-versus-three-local-initialization-flow-states)).

&nbsp;

We have two different approaches to use for information being tracked in a
flow-sensitive way locally inside a function but using types outside (see
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#hybrid-encoding-patterns-and-unnamable-local-flow-state)):

-   Flow-sensitive state controls whether a type change is needed when
    transitioning a value or object out of the local context. For example, an
    object of type `T` needs to be converted to type `MaybeUnformed(T)` if it is
    not known to be initialized when being passed to a function. This _encodes_
    the flow-sensitive state relevant to a called API into static _types_, so
    `impl` lookup and Carbon's definition-checked generics model operate on
    static types — preserving soundness and definition checking without having
    to describe transitive behaviors in effects or build a parallel generic type
    system mirroring the existing one.
-   Types have an optional component that is omitted in a function-local context
    but specified in the type of fields and in function signatures. Checking
    runs in two passes
    ([safety unit 29](safety_29_flow_sensitivity_and_impl_selection.md)): pass 1
    leaves omitted arguments unknown during `impl` selection, and pass 2 checks
    flow-sensitive state (using the place-set syntax in
    [safety unit 32](safety_32_place_set_argument_syntax.md)). This minimizes
    ergonomic burden within a local function body while explicitly reifying the
    requisite state across function boundaries; unlike ordinary generic
    parameters, these optional components carry strong defaults and receive
    special treatment in type structure and erasure.
-   For mutability, `const` is a capability in types and place sets while
    immutable borrows from value bindings are tracked flow-sensitively
    ([safety unit 31](safety_31_const_and_mutable.md),
    [proposal #8118](/proposals/p008118-memory-safety-intro.md), and
    [decisions/safety_effects.md](../decisions/safety_effects.md#const-capabilities-instead-of-write-effects)).

&nbsp;

Note that in this formulation, flow-sensitive local state never has a name that
can be used in source code, and can't be referenced directly. Snapshots of that
state can be observed, though, as part of checking calls against static types.

&nbsp;

All _inputs_ needed to write a function and check the validity of a call are
encoded in the function signature so they participate in the generics system.
Function effects are strictly _outputs_: they _update_ the flow-sensitive state
of the caller without depending on it. This gives a clean criterion for when a
safety mechanism belongs in an effect: updates to caller state that are
difficult to encapsulate in a return type — such as initialization of a specific
argument or pointer invalidation (which uses an `invalidate` effect gated by
write access to an owner per [proposal #8118](../README.md#temporal-safety);
see
[decisions/safety_effects.md](../decisions/safety_effects.md#invalidate-effect-versus-lifetime-type-capabilities)).

### **Choosing between type capabilities and safety effects**

For each safety property and piece of information tracked by the compiler, the
hybrid model leaves design freedom to determine what is best represented with
type capabilities, what with safety effects, and what with a combination of
both. Each mechanism has distinct strengths (see the
[2026-12-04 Ending safety effects discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt)):

-   **Strengths of safety effects:**
    -   Provide high precision when tracking local flow-sensitive state updates
        within a function body.
    -   Naturally express output updates to a caller's flow-sensitive state that
        are difficult to encapsulate in a return type (such as `init` on a
        `MaybeUnformed(T)` argument or `invalidate` on an owned place set).
    -   Fit **point-in-time events** (such as `invalidate`), **non-reentrant
        state toggles** (such as acquiring and releasing non-reentrant locks),
        and **permanent transitions** no longer tied to a tracked object's
        lifetime (such as leaking a thread in unstructured concurrency, where
        the `shared` effect propagates to callers whenever it affects parameters
        or returns).
-   **Strengths of type capabilities:**
    -   Compose directly with definition-checked generics, `impl` lookup, and
        type erasure by bounding what a callee can do through the static types
        passed to it.
    -   Fit enduring invariants, capabilities, and **lifetime-scoped** temporary
        properties ("as long as this object lives, it is assumed to be
        exercising its capabilities" — for example, temporary immutability from
        value acquisitions or Rust shared borrows, and scoped threads in
        structured concurrency).
    -   Tie temporary restrictions directly to an object's lifetime using
        non-erasable place parameters (a capability inside the type and a
        restriction outside, where callers convert a place's type to satisfy the
        parameter constraint when constructing the object — connecting inputs to
        returns automatically whenever the place parameter appears in the return
        type).
    -   Provide conservatively correct approximations that stay simple and sound
        across container transfers (such as moving scoped threads between
        containers) and idempotent operations (such as repeated joins),
        requiring less detail in signatures.

_(See
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)
and
[safety unit 48](safety_48_structured_threads.md#scoped-sharing-and-unstructured-sharing-effects);
exact type-system mechanics for scoped threads and first-class immutable borrows
remain open.)_

## **Related safety units**

Subsequent safety units apply this hybrid approach to specific safety
properties:

-   Initialized versus unformed state:
    [safety unit 26](safety_26_initialized_and_unformed_state.md)
-   `impl` selection:
    [safety unit 29](safety_29_flow_sensitivity_and_impl_selection.md)
-   Points-to, aliasing, overlap, and non-overlap for pointers:
    [safety unit 30](safety_30_points-to_and_aliasing.md),
    [safety unit 33](safety_33_place_set_parameter_declarations.md)
-   `const`, mutability, value acquisition, and writing to objects:
    [safety unit 31](safety_31_const_and_mutable.md)
-   Ownership: [safety unit 39](safety_39_ownership.md)
    -   Ownership transfer: [safety unit 39](safety_39_ownership.md)
    -   Shared ownership (`Rc`/`Arc`):
        [safety unit 52](safety_52_rc_ref-counted_ownership.md)
    -   Invalidation, deallocation, reallocation, and preventing
        use-after-free: [safety unit 39](safety_39_ownership.md) (and
        `[[destroy]]` in permissive mode in
        [safety unit 45](safety_45_permissive_mode.md))
-   Thread safety, atomics, and preventing data races:
    [proposal #8118](../README.md#data-race-safety) (`guarded` place sets, lock
    constraints/effects, `shared` attribute on places),
    [safety unit 43](safety_43_unstructured_threads_pt_2.md),
    [safety unit 48](safety_48_structured_threads.md), and open lock-free
    unformed-state questions in
    [safety unit 27](safety_27_threads_and_unformed_state.md)
-   Globals: [safety unit 55](safety_55_globals.md)
-   Specialization and erasure:
    [safety unit 47](safety_47_separate_compilation.md)
-   Inheritance: [safety unit 36](safety_36_inheritance.md)
-   Function types / higher-order functions:
    [safety unit 53](safety_53_higher-order_functions.md)
-   Rust interop story: [safety unit 54](safety_54_rust_interop.md)
