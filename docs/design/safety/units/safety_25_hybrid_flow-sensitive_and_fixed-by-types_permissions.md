# Safety Unit No. 25: hybrid flow-sensitive and fixed-by-types permissions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

We have been pursuing an approach where safety properties (aliasing, mutation,
invalidation, etc.) are tracked in a flow-sensitive way (see for example
[safety unit \#2](https://docs.google.com/document/u/0/d/1nbzqSqy2VRh1t3mHyOktrOqdFqTKEWzQ3fhOXy2lMks/edit)),
with
[functions annotated with effects that describe how those properties should be updated in a precise way when they are called](https://docs.google.com/document/u/0/d/1VTZYFerXB1gH4e7YARwuHBz-a7qSqyw5omcSw1tTxO0/edit).
This seemed promising at first, leading to high precision in a number of
scenarios, so we could be expected to prove a large portion of safe code as safe
and give specific diagnostics pointing to conflicts that could cause unsafe
accesses.

&nbsp;

The biggest problem that arose had to do with large degradation in the
compiler's tracking when there was some form of type erasure, as in safety units
[\#11](https://docs.google.com/document/u/0/d/1nuNDjDOWhSAsSZ4aWOOYNwwjvDNjG573-1lJ-q0bj8Y/edit)
and
[\#14](https://docs.google.com/document/u/0/d/1vBgR-1hPExxj5QkqTPBRKIHg6WAY1gH-kfJlx1eGX1g/edit),
culminating in
[safety unit \#21](https://docs.google.com/document/u/0/d/1BPx9uG8e2LqpzT-z0SJasimbs39MhOtdhwarcWu2418/edit),
which introduced the `call` and `template` effects which were our best solution
for generic code, but had significant downsides:

-   Dependence on implementation specifics, like which generic calls are made in
    which order.
-   For the `call` effect, a complex contract that is both hard to reason about
    and represent in source code.
-   For the `template` effect, reduced ability to do definition checking and
    poorer diagnostics in the case of errors.

&nbsp;

A secondary problem was complex function contract specification, with many
different possible effect annotations that developers need to be aware of.

## **Proposal**

The biggest change is how generic functions are specified. Instead of a generic
function attempting to bound or describe the effects it has (so that the caller
can decide if those effects are in conflict with anything in the caller, and use
those effects to update the information it is tracking in a flow-sensitive way),
the caller of a generic function arranges to pass it types that are only capable
of operations that the caller knows are permitted, in a way more similar to
[the type-capability approach from the July summit](https://docs.google.com/document/u/0/d/1ta7ttfezNxsYdNmxx_cE7t5oMEfGgAN8jkoA_rZBfsc/edit).

&nbsp;

However, we do not want to completely give up the precision and expressiveness
of flow-sensitive information tracking. So we adopt a hybrid approach:

-   We allow a small amount of per-object and per-place-set state to be tracked
    in a flow-sensitive way within the local context of a single function body.
-   Types are used to represent permissions when calling a function or on class
    fields.
-   As a consequence of the previous two points, some function calls may require
    their arguments to go through a type change to reflect the current
    flow-sensitive state.
-   We have a reduced set of effect annotations on functions, primarily used
    when there is a point-in-time event rather than an enduring invariant. These
    events are outputs of the function, generally signaling an update to the
    flow-sensitive state being tracked in the caller. Keeping the flow-sensitive
    state small and simple reduces the complexity of the specification of these
    effects. We err on the side of using fewer effects and using types instead
    unless there is a clear benefit to using effects for a particular safety
    property or tracked information. _(Note:
    [safety unit 33](safety_33_place_set_parameter_declarations.md) later also
    placed input overlap constraints — `[[may_overlap]]`, `[[disjoint]]`, and
    `[[^A <= ^B]]` — in `[[...]]`; syntax remains open in
    [safety unit 41](safety_41_effect_syntax.md).)_
    -   Example: we should use effects to represent when a function performs
        initialization of a `MaybeUnformed(T)` object it is given, updating
        the flow-sensitive "initialized" boolean, since we don't have a good
        way of representing that event in types, as seen in
        [proposal \#7640](https://github.com/carbon-language/carbon-lang/pull/7640)
        (replacing closed \#5913).

&nbsp;

We have two different approaches to use for information being tracked in a
flow-sensitive way locally inside a function but using types outside:

-   Flow-sensitive state controls whether a type change is needed when
    transitioning a value or object out of the local context. For example, an
    object of type `T` needs to be converted to type `MaybeUnformed(T)` if it is
    not known to be initialized when being passed to a function.
    -   \[chandlerc\] This _encodes_ the flow-sensitive state relevant to a
        particular called API into the _types_ which are what we can do `impl`
        lookup for and build a definition-checked generics model for.
        -   Without that encoding, we either lose soundness, lose definition
            checking, flatten the generic type system we are interacting
            with in an effect that has to describe the _transitive_
            behaviors, or re-build a parallel generic type system that
            mirrors each step of the existing one.
-   Types have an optional component that is omitted in a function-local context
    but specified in the type of fields and in function signatures. The type
    change that happens when calling a function is to fill in the omitted
    arguments, based on the flow-sensitive state at the time of the call. For
    example, see the `|`...`|` syntax from
    [safety unit \#24](https://docs.google.com/document/u/0/d/1sAMSF7rC9XqX2HtoieswvVygjcyzTcVmc4Bsg4XUtuU/edit)
    _(later refined into two passes in
    [safety unit 29](safety_29_flow_sensitivity_and_impl_selection.md): pass 1
    leaves omitted arguments unknown during `impl` selection, and pass 2 checks
    flow-sensitive state; unit 24's `|`...`|` syntax was replaced by
    [safety unit 32](safety_32_place_set_argument_syntax.md))_.
    -   \[chandlerc\] I like the general observation that there are components
        of types that we want to work hard to track in a flow-sensitive way,
        and ideally minimize the ergonomic burden of within a local context,
        but then explicitly reify the requisite state across the function
        boundary.
        -   Also seems not the only thing distinct about these ...
        -   They also seem to have strong "defaults" compared to a normal
            "parameter"
        -   They also seem like they may be things we want to consider
            (somewhat) specially in contexts such as type-structure,
            overloading, and specialization? Not 100% sure, but feel like
            this is also a likely difference....
    -   \[chandlerc\] Where does `const` fall?
        -   Should we model `const` in a flow-sensitive way in function
            bodies and then synthesize it across the call boundary?
        -   _Resolved by
            [proposal #8118](/proposals/p008118-memory-safety-intro.md):_
            `const` replaces `write` effects as a capability in types/places,
            while immutable borrows from value bindings are tracked
            flow-sensitively (see
            [decisions/safety_effects.md](../decisions/safety_effects.md#const-capabilities-instead-of-write-effects)).

&nbsp;

Note that in this formulation, flow-sensitive local state never has a name that
can be used in source code, and can't be referenced directly. Snapshots of that
state can be observed, though, as part of the process of determining a specific
type at a function call.

&nbsp;

\[chandlerc\] The remaining function "effects" are strictly _outputs_ \-\> they
_update_ the flow-sensitive state of the caller, but do not depend on it. They
let us encode updates that are particularly difficult to encapsulate in a return
type \-- such as invalidation or initialization of a specific argument set.

-   This seems like it might give us something exciting: a _good_ way to talk
    about and model "when should this be an effect", and have very little (no?)
    overlap: effects are for _outputs_ to the caller which _aren't_ encoded in
    the return type.
-   All _inputs_ needed to write the function (and to check the validity of a
    call) should be _types_ in the function signature so they can participate in
    the generics system. I think this is just re-stating the above, maybe in a
    different way.

There is still design freedom though: invalidation could be represented by an
event marking when the invalidation happens in an effect or, as in Rust with
lifetime parameters, by type capabilities indicating that the value is valid for
the duration of its use. For all of the safety properties and information
tracked by the compiler, we will need to determine what is done with effects,
what is done with types, and what is done with some combination.
_([Proposal #8118](../README.md#temporal-safety) chose an `invalidate` effect
gated by write access to an owner; see
[decisions/safety_effects.md](../decisions/safety_effects.md#invalidate-effect-versus-lifetime-type-capabilities).)_

### **Effects versus types for lifetime-scoped properties**

Per the
[2026-12-04 Ending safety effects discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.6un82re27krq#heading=h.u4ps3cecezvt),
the division between safety effects and types follows how the property is
scoped:

-   **Effects** fit point-in-time events (such as `invalidate`), non-reentrant
    state toggles (such as locks), and permanent transitions no longer tied to a
    tracked object's lifetime (such as leaking a thread in unstructured
    concurrency).
-   **Types** fit capabilities and **lifetime-scoped** temporary properties ("as
    long as this object lives, it is assumed to be exercising its capabilities"
    — for example, temporary immutability from value acquisitions or Rust shared
    borrows, and scoped threads in structured concurrency). These are modeled
    with non-erasable place parameters (a capability inside the type and a
    restriction outside), accepting conservatively correct type-system
    approximations over complex effect tracking.

_(For rationale and alternatives considered — including how scoped threads fit
into the type system as an open follow-up — see
[decisions/flow_sensitivity.md](../decisions/flow_sensitivity.md#effects-versus-types-for-lifetime-scoped-safety-properties)
and
[safety unit 48](safety_48_structured_threads.md#scoped-sharing-and-unstructured-sharing-effects).)_

## **Future work**

Future safety units will dive into applying this approach to the different
safety properties of concern in Carbon:

-   Initialized versus unformed state:
    [safety unit 26](https://docs.google.com/document/u/0/d/1Aegbp2LwLI8NuWCpfv8G8pOfBqTGWoczBM6Ej5M4WQA/edit)
-   Impl selection:
    [safety unit 29](https://docs.google.com/document/u/0/d/1jUbB1FEvPI80dFqN9SQI6yETnan3wKB0k2zkSjLYB68/edit)
-   Points-to and aliasing for pointers:
    [safety unit 30](https://docs.google.com/document/u/0/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit)
-   Overlap and disjoint for pointers:
    [safety unit 30](https://docs.google.com/document/u/0/d/1Hjr98zpZMz5FSku_IJfPLV8qs7RmrzmFjTB5oGScNgM/edit)
-   Const, mutability, value acquisition, and writing to objects:
    [safety unit 31](https://docs.google.com/document/u/0/d/11uPz2JFcq72v7pA8WnPvs98ntTDdfYO59ezygZbLwrE/edit)
-   Ownership:
    [safety unit 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0)
    -   ownership transfer
        ([also in 39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.38itzhcv142))
    -   shared ownership (RC, previously in
        [safety unit 20](https://docs.google.com/document/d/10mIOM3cOoR9Ewohjw5Qku4Hy6As53MupzF_EUUoktBU/edit?tab=t.0#heading=h.5y9itumh2szo),
        almost unchanged by
        [39](https://docs.google.com/document/d/144k9aoV7ABxcbJChjsuIwt7iRA5Jt-NIwpeW57de2xc/edit?tab=t.0#heading=h.38itzhcv142);
        later designed in
        [safety unit 52](safety_52_rc_ref-counted_ownership.md))
    -   Invalidation, deallocation, reallocation, and preventing
        use-after-free: [safety unit 39](safety_39_ownership.md) (and
        `[[destroy]]` in permissive mode in
        [safety unit 45](safety_45_permissive_mode.md))
-   Thread safety, atomics, and preventing data races
    -   Direction adopted in [proposal #8118](../README.md#data-race-safety)
        (`guarded` place sets, lock constraints/effects, `shared` attribute on
        places)
    -   [Examples](https://docs.google.com/document/d/1d6QYzR4lNT32ZMUfK8v6Ff9oFuhD19tA-fviWpp7JDU/edit?tab=t.e2wembz1kcfh#heading=h.lmtmcn7hexe0)
    -   Safety units
        [27](https://docs.google.com/document/d/1iaZYwiJBjUpoPqSNuUGAsG8SVRdlaLw3BKvDNTD81WE/edit?tab=t.0),
        [37](https://docs.google.com/document/d/1WCpAS5RynIsV0g1Y8QNl0UYiN591gGYontr362mfbcw/edit?tab=t.0),
        [43](https://docs.google.com/document/d/1WVWcmJdVBlapza_kPj2l3mOO-yw_hNXpb2u-Ren-I5M/edit?tab=t.0),
        [48](safety_48_structured_threads.md)
-   Globals: [safety unit 55](safety_55_globals.md)
-   Specialization: see [safety unit 47](safety_47_separate_compilation.md)
-   Inheritance:
    [safety unit 36](https://docs.google.com/document/d/1iIdFpb_B9K9_uyB61PBvbYN-0OU9L06hiVGs3ESRTLs/edit?tab=t.0)
-   Function types / higher-order functions:
    [safety unit 53](safety_53_higher-order_functions.md)
-   Rust interop story: [safety unit 54](safety_54_rust_interop.md)
