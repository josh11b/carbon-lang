# Safety Unit No. 45: permissive mode

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

A number of recent discussions have considered options for how permissive mode
would work:

-   [2026-03-03](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.vpoawjki3gtb)
-   [2026-03-06](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.ueff6xpzowqe)
-   2026-03-12
    [a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.zg007dlz4pq1)
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.1dvbbrp5a6t3)
    [c](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.tdfoi5f3nylo)
-   [\#safety Discord discussion starting on 2026-03-13](https://discord.com/channels/655572317891461132/708431848715452476/1482182671047065802)
-   [2026-03-16](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.lh3pl3n8x23f)
-   [2026-03-18](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.qfh4u2nj12x6)
-   2026-03-24
    [a](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.oi9xrxykij96)
    [b](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.djllo472glru)

## **Goals**

We have three goals for permissive mode:

-   Allow convenient use of C++ APIs which don't have a clear safety contract.
-   To be an ergonomic target of migrated C++ code, before it is ready for
    strict mode.
-   To be approximately as safe as C++: we don't want switching to Carbon to
    ever feel like a safety _regression_.

## **Proposal**

We should aim to be _slightly_ safer than C++:

-   We don't want there to be a regression in safety.
    -   Constructs that are commonly diagnosed as unsafe in C++ should also
        generally be diagnosed in Carbon.
-   We do want to require `unsafe` for things that are already considered
    dangerous in C++ (like `reinterpret_cast`), where it would not be surprising
    to a C++ developer that the Carbon syntax would involve an `unsafe` marking.
-   It would be reasonable to require unsafe markings for constructs that are
    unsafe and are not common in C++ code.
-   However, we don't want there to be a significant burden moving C++ code to
    permissive Carbon, nor a lot of `unsafe` markings in the result that would
    clutter the code or harm readability.

&nbsp;

We allow these operations in permissive mode that would require an `unsafe`
marking in strict mode:

-   using invalidated pointers
-   calling C++ functions without following their
    [heuristic parameter aliasing restrictions](https://docs.google.com/document/d/1sXzXLttz93aQv5Dql_lPAIhk0B9njJKB3SsvRvV3UWk/edit?tab=t.0#heading=h.wjezimeftfml)
    -   Do we allow calling Carbon functions while ignoring parameter aliasing
        restrictions?
-   calling Carbon functions with unsafe signatures
-   **QUESTION:** Allow or forbid casting place set arguments to different
    values?
-   **QUESTION:** Do we want to allow or forbid mutations to objects that are
    immutably borrowed?
    -   Forbidding means trusting the static analysis to know which place sets
        may overlap.
-   **QUESTION:** More?

&nbsp;

Note that we still run the same checking computations as strict mode Carbon, in
order to be able determine types and flow-sensitive state. However, some code
paths that would be errors in strict mode would instead be recovered from.

&nbsp;

To this end, we shall say that permissive mode diagnoses when the code would
definitely be undefined behavior if executed. Example:

```carbon
fn ErrorEvenInPermissive() -> i32* {
  var x: i32 = 0;
  // ❌ returning address of local going out of scope
  return &x;
}
```

In this case, `&x` gives an `^x i32*`, which is definitely invalidated by `x`
going out of scope, and so should be diagnosed when returned. However, a pointer
that could point to either something valid or invalid would be allowed.

&nbsp;

The ordinary `[[invalidate(^A)]]` effect is insufficiently precise to generate
these diagnoses:

-   It represents an invalidation of some place in `^A`, not every place in
    `^A`.
-   It could also represent a conditional invalidation, where the invalidation
    doesn't happen in every execution.
-   It could also represent a conservative approximation, for example calling a
    C++ function that we don't know it does.

### **`[[destroy(^A)]]` effect**

So we introduce a more specific effect that has the semantics that allow
diagnosing errors in permissive mode:

-   `destroy` is a placeholder name.
    -   The name means "definitely destroyed" rather than "conservatively
        invalidate pointers."
-   We expect this effect to generally be applied to places not place sets,
    since it is expected to be difficult to prove that every place in a place
    set is affected (particularly with the lower level of checking in permissive
    mode).
-   This effect `[[invalidate]]`s but does not `[[destroy]]` owned members of
    those objects in `^A` \-- tracking of invalidation of owned data is
    conservative, not precise, in permissive mode.
    -   In those cases where we can say "everything in the owned place set was
        definitely destroyed," we can use a separate explicit `[[destroy]]`
        effect on the owned place set&nbsp;
-   The `^A` argument to `[[destroy(^A)]]` must be a place owned by something
    writable \-- if it can't be invalidated, it can't be destroyed.
-   This effect is generated automatically by the compiler for local variables
    going out of scope.
-   This effect is subsumed by an invalidation effect that covers the same
    places, with a loss of precision.
-   Developers will have the option to use this effect instead of
    `[[invalidate]]` to get more accurate checking in permissive mode.

&nbsp;

We would need to decide what `Core` APIs would have this effect, in addition to
locals going out of scope. Perhaps it would be on the basic deallocation APIs?

### **Safe signatures and unsafe returns**

In permissive mode, we should support three different kinds of functions:

-   Functions with an unsafe signature, meaning callers would have to mark their
    calls as unsafe.
    -   This would mean: "the signature isn't accurate, but trust me this call
        is okay."
-   Functions with a safe signature, but an unsafe marking on the return
    statement.
    -   The unsafe return would mean that the signature is accurate, even if
        the checking of the function can't prove that.
    -   For example, this would allow specifying the contract for a wrapper
        around a C++ function without the checker being able to say what the
        C++ function's safety contract is.
-   Functions with a safe signature, and the Carbon compiler's checking
    validates that the return statement fulfills that safety contract.
    -   Permissive mode would allow other operations in the body of the
        function that would require `unsafe` markings in strict mode.
