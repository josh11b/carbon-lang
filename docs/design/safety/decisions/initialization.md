# Initialization safety decisions

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## Two versus three local initialization flow states

-   **Status:** decided _(2026-12-19: adopted three states plus static-only
    uninitialized from
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640);
    2026-12-23: `#7640` aligned strict mode on compile-time rejection for all
    types and broadened permissive mode for maybe-unformed direct formed
    uses, accepted for our safety design alongside the `README.md` fail-stop
    relaxation principle)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md)
-   **Related:**
    [README: Initialization safety](../README.md#initialization-safety),
    [PR #7640 discussion comment](https://github.com/carbon-language/carbon-lang/pull/7640#discussion_r4318980424)
    (PR #7640 replaced closed proposal #5913),
    [initialization.md#flow-sensitive-tracking-and-uninitialized-declarations](../initialization.md#flow-sensitive-tracking-and-uninitialized-declarations)

### Problem

`safety_26` specifies a 2-state local flow bit (`"definitely initialized"`
versus `"maybe unformed"`), whereas `README.md` (added by proposal #8118) lists
3 states (`initialized`, `uninitialized`, or `maybe unformed`). Whether the
analysis should include a third `"definitely unformed"` / `"uninitialized"`
state was left open pending PR #7640.

### Options considered

1.  **Two states (`"definitely initialized"` / `"maybe unformed"`)**
    (`safety_26`; not adopted)
    -   **Pluses / Minuses:** Single bit of flow-sensitive state, but moving out
        of a local or field (`~b1`) leaves it _maybe unformed_, forcing
        `b1 = ~b2;` in swaps to run teardown and emit `invalidate(^b1.Elt.any)`.
2.  **Three states (_definitely initialized_, _definitely unformed_,
    _maybe unformed_, plus static-only _uninitialized_ for
    `Core.DefaultOrUnformed`-only generics)** (`README.md`,
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640);
    adopted)
    -   **Pluses:** Moves definite unformed-read errors to compile time,
        supports direct in-place initialization (with no destructor and no
        `invalidate`) on genuinely _definitely unformed_ assignment targets
        such as `SwapBoxes` and `Swap(PairOfBoxes)`, and supports
        member-by-member initialization of eligible composites.
    -   **Minuses:** Requires tracking demotion from _definitely unformed_ to
        _maybe unformed_ on overlapping mutable accesses and lock releases.

### Decision and rationale

Adopted option 2 on `2026-12-19`, aligning with pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) and
[README.md](../README.md#initialization-safety): tracked places carry three
primary flow states (_definitely initialized_, _definitely unformed_, and
_maybe unformed_) plus static-only _uninitialized_ for checked generics
constrained only to `Core.DefaultOrUnformed`. Local `var x: T;` declarations
without an initializer select between `Core.Default` and `Core.UnformedInit` by
way of compiler-sealed `Core.DefaultOrUnformed` (restricted strictly to local
variables inside function bodies). On `2026-12-23`, updated PR `#7640` dropped
implicit runtime `Core.IsUnformed` checks from strict Carbon (aligning with
compile-time rejection for all types, with future explicit fail-stop assertions
and `if let` left for later), and broadened permissive Carbon to permit direct
formed uses of _maybe unformed_ places of static type `T` for all types
(guarded by an implicit local fail-stop `Core.IsUnformed` check when statically
available without changing flow state, and unchecked with initialization
hardening otherwise). That permissive-mode rule and the accompanying `README.md`
fail-stop relaxation principle were accepted on `2026-12-23` (`josh11b`), while
keeping explicit non-`const` C++ `T&`/`T*` out-parameter calls excluding
implicit `ref self` (`this`), keeping temporarily unformed `T` fields from
escaping across calls/return/`Unlock()`, and requiring `unsafe return` or an
unsafe signature when returning an unchecked _maybe unformed_ value from a
permissive function.

### Agent analysis

Agent soundness auditing (`2026-12-19`) established four guards required for
3-state tracking under Carbon's place-set and checked-generic rules:

-   Checked-generic `var x: T;` constrained to `T: Core.UnformedInit` without
    knowing whether concrete `T` also implements `Core.Default` starts
    statically in _maybe unformed_ (avoiding a join bug when one branch
    remains at the `Core.DefaultOrUnformed` start state and another branch moves
    out of `x`).
-   Any call or write passing or writing through a mutable place set overlapping
    a genuinely _definitely unformed_ place `^x` (including opaque wrappers,
    closures, erased external place sets, mutable pointers/references, or
    non-singleton `init` calls) demotes `x` to _maybe unformed_, and
    `Core.ThreadGuard.Unlock()` demotes tracked `Core.MaybeUnformed(T)` places
    in `^Guarded` to _maybe unformed_.
-   Direct singleton `~x` acts as a destructive move (requiring `T: Core.Move`
    only) when every subsequent path either skips destruction at scope exit or
    directly re-initializes `x` without observing `Core.MaybeUnformed(T)`;
    otherwise `T: Core.UnformedInit` is required and `~x` writes
    `T.impl(Core.UnformedInit.Op)()` before any observation or transition.
-   Safe member-by-member initialization applies only to statically named or
    constant-indexed members of eligible member-wise composites of static type
    `Composite` (tracking per-member 3-state flow while marking the enclosing
    composite _maybe unformed_ for whole-object operations until all members
    are _definitely initialized_).

## Omitting initializer for types with neither `Core.Default` nor `Core.UnformedInit`

-   **Status:** open
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [issue #6739](https://github.com/carbon-language/carbon-lang/issues/6739),
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)

### Problem

Under leads issue #6739, declaring `var x: T;` without an initializer calls
`Core.Default.Op()` if `T` implements `Core.Default`, else
`Core.UnformedInit.Op()` if `T` implements `Core.UnformedInit`, else is an
error. An open question is whether to also allow omitting the initializer for a
type with neither an unformed state nor a default constructor when the code has
a point where it definitely initializes `x` from a never-initialized state (and
no control-flow convergence between initialized and uninitialized paths, as
noted parenthetically in #6739).

### Options considered

1.  **Reject `var x: T;` when `T` implements neither `Core.Default` nor
    `Core.UnformedInit`** (current `#6739` and pending
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640)
    `Core.DefaultOrUnformed` baseline)
    -   **Pluses / Minuses:** Not separately recorded beyond noting current
        proposals do not allow it (`#6739`).
2.  **Allow `var x: T;` when definitely initialized from a never-initialized
    state** (without convergence between initialized and uninitialized paths)
    -   **Pluses / Minuses:** Not separately recorded.

### Decision and rationale

Open (deferred post-`#7640`; `#7640` keeps option 1 as its baseline, and option
2 remains a forward-compatible relaxation if concrete-type delayed
initialization motivates it).

### Agent analysis

Agent review (`2026-12-23`) noted the tradeoff under `#7640`'s
`Core.DefaultOrUnformed` baseline: option 1 preserves checked-generic coherence
and ensures every local variable has a well-defined object representation before
assignment without introducing a separate non-`UnformedInit` uninitialized flow
state, whereas option 2 supports straight-line or single-join delayed
initialization of non-`Default`, non-`UnformedInit` concrete types (such as a
handle with a custom destructor and no sentinel niche) at the cost of an extra
flow state that does not generalize to arbitrary checked generics without a
separate constraint.

## Types for which `MaybeUnformed(T)` is valid

-   **Status:** decided _(2026-12-19: constrained to `T: Core.UnformedInit`,
    aligning with
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640))_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m),
    [PR #7640: Reworking unformed state, again](https://github.com/carbon-language/carbon-lang/pull/7640),
    [ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf](ownership.md#raw-storage-versus-heaparray-of-maybeunformed-for-buf)

### Problem

Whether `MaybeUnformed(T)` should be valid for all types `T` or only types `T`
that have an unformed state (and if valid for all `T`, whether it implements
`UnformedInit` for all `T`).

### Options considered

Recorded in the
[2026-10-22 open discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.agbavytkv95s#heading=h.239h5dr936m)
(attendees: `geoffromer`, `lnihlen`, `chandlerc`, `dwblaikie`, `josh11b`,
`danakj`):

1.  **`MaybeUnformed(T)` valid for all `T` and implementing `UnformedInit` for
    all `T`** (earlier PR `#7640` draft; rejected)
    -   **Pluses:** Allows writing generic code over `MaybeUnformed(T)` for all
        `T`.
    -   **Minuses:** Raises a destruction bug when `T` has a non-trivial
        destructor and does not implement `IsUnformed` (destroying a value
        created with `UnformedInit` must run `T`'s destructor); the motivating
        `buf(T)` case for `Core.HeapArray(MaybeUnformed(T))` was dropped in
        favor of raw storage (`2026-10-22`; `josh11b` noted the earlier PR
        `#7640` option did not appear to work).
2.  **`MaybeUnformed(T)` valid only when `T` has an unformed state
    (`T: Core.UnformedInit`)** (updated PR `#7640`; adopted)
    -   **Pluses:** Eliminates non-trivial destruction hazards on types without
        an unformed state; easiest option to start with and migrate from later
        if use cases motivate relaxing it (`2026-10-22`); routes arbitrary-`T`
        backing storage (`Core.Buf`, `Core.Optional` default storage,
        `OnceCell.value`) cleanly to `Core.Storage(T)`.
    -   **Minuses:** Generic code using `MaybeUnformed(T)` requires
        `T: Core.UnformedInit`.
3.  **`MaybeUnformed(T)` always valid, implementing `UnformedInit` only when `T`
    does** (not adopted)
    -   **Pluses:** Allows `unsafe as T` for any `T` without creating unformed
        values of types that lack an unformed state (`2026-10-22`).
    -   **Minuses:** Supports `unsafe as T`, but nothing else for types without
        `UnformedInit` (`2026-10-22`).

Additional `2026-10-22` notes: attendees also briefly considered dedicated
syntax rather than a parameterized type for idempotency (noting natural keywords
suggest "definitely unformed" rather than "maybe unformed", and discussing
`indeterminate` -- a single word, though in C/C++ it describes objects rather
than types and allows bit-masking with `0` to produce `0`, unlike poisoned
uninitialized memory), and `josh11b` noted it was unclear how developers tell
which checking tier (static, dynamic, or unsafe) applies.

### Decision and rationale

Adopted option 2 on `2026-12-19`, aligning with updated pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640):
`Core.MaybeUnformed(T)` is constrained to `T: Core.UnformedInit`, and containers
or synchronization wrappers storing uninitialized backing memory for arbitrary
`T` (`Core.Buf`, `Core.Optional` default storage, `OnceCell.value`) use
`Core.Storage(T)` instead. On `2026-12-24`, aligned with PR `#7640` (`8e68d6dc`)
by switching `Core.MaybeUnformed(T)` from an idempotent built-in `fn` to a
**non-idempotent generic class** (`class Core.MaybeUnformed(T:
Core.UnformedInit)`) adapting a compiler-internal representation with
`unsafe adapt` semantics -- preserving checked-generic substitution, injectivity
for `impl forall` deduction, uniform read-only `Core.MaybeUnformed(M)` composite
member access, `Core.TrivialDestroy` preservation
(gating subobject destruction on `T: Core.Destroy`), and a standalone `final`
`T as Core.ImplicitAs(Core.MaybeUnformed(T))` blanket that leaves identity
`T as Core.ImplicitAs(T)` non-`final`.

### Agent analysis

Agent soundness auditing (`2026-12-19`, updated `2026-12-24`) noted three
coupled consequences:

-   Constrained unformed heap-array construction moves out of
    `Core.HeapArray(T: Core.Destroy)` into checked generic free factories
    (`Core.MakeUnformedHeapArray` / `Core.MakeUnformedUnsafeHeapArray` taking
    `generic T: Core.UnformedInit & Core.Destroy`).
-   `OnceCell(T: Core.Copy & Core.Destroy)` switches `private var value` from
    `Core.MaybeUnformed(T)` to `Core.Storage(T)` (with raw-storage
    initialization and explicit `T` destruction when `.Set`).
-   After stripping any leading `partial` qualifier (and `const` in pre-safety
    PR `#7640`), user `impl`s whose `Self` evaluated type structure is a type
    parameter, associated type, or `Core.MaybeUnformed(`...`)` are forbidden for
    `Core.Default` (orphan-safe, breaking no open blankets) and
    `Core.AssignUnformedWith` (syntactic type-structure rule; see the
    `2026-12-23` update below). `Core.AssignWith`, `Core.ImplicitAs`, and
    `Core.As` stay open on `Core.MaybeUnformed(`...`)` so separate-compilation
    blankets (`impl forall [T: MyInterface] T as Core.AssignWith(LocalTag)`,
    `impl forall [Dest: MyInterface] MySource as Core.As(Dest)`) remain valid:
    zero-`unsafe` minting of _definitely initialized_ state is blocked instead
    by routing concrete `=` on `Core.MaybeUnformed(T)` strictly through
    compiler-sealed `T as Core.AssignToUnformedWith(U)`, forwarding
    `Core.MaybeUnformed(T) as Core.AssignWithPrimitive(U)` to
    `T as Core.AssignToUnformedWithPrimitive(U)` inside a `final match_first`
    block in `Core` (prioritizing `Core.MaybeUnformed(^A T*)` with
    `[[uses(self, ^none)]] [[overwrites(self)]]` ahead of the general blanket,
    without adding
    `init(^self)`, and excluding `Core.AssignWithPrimitive` / `Core.AssignWith`
    from restrictive-to-uncertain two-type `impl` lookup to prevent `#5337`
    `final impl` lookup cycles), and marking
    `var y: Core.MaybeUnformed(T) = expr;` _definitely initialized_ only for
    the built-in `T -> Core.MaybeUnformed(T)` conversion, `Core`'s standalone
    `final` `T: Core.Copy & Core.UnformedInit` `Core.ImplicitAs` blanket, or a
    tracked _definitely initialized_ `Core.MaybeUnformed(T)` transfer without
    user `Core.Copy`/`Core.ImplicitAs` (never a user `Core.ImplicitAs`, which
    leaves `y` _maybe unformed_). Under `#5337`, that `final match_first`
    narrows the three-way trade-off between open `Core.AssignWith` blankets,
    initializing concrete `m = u;`, and generic-vs-concrete `=` equivalence so
    generic `=` and concrete `m = u;` never both compile and execute different
    implementations (diverging only when `T` does not satisfy
    `Core.AssignToUnformedWithPrimitive(U)`).

## Lock-free synchronization with an unformed object

-   **Status:** decided _(for safe code under `safety_43` / proposal #8118;
    concrete `unsafe` write/mutation syntax on `shared` places remains open
    under
    [threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places))_
-   **Units:** [safety_27](../units/safety_27_threads_and_unformed_state.md),
    [safety_43](../units/safety_43_unstructured_threads_pt_2.md),
    [safety_55](../units/safety_55_globals.md)
-   **Related:** [threads.md](threads.md),
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
    [2026-05-26 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.3ifnhz83n73d#heading=h.zo1oeawdwpd)

### Problem

Open soundness questions from `safety_27` (written before `safety_43`'s
`shared` place-set model):

1.  Where `unsafe` and diagnostics belong in `SwapWithAtomicGuard`.
2.  Whether cross-thread synchronization (`atomic.Release(1)`) must be
    diagnosed as an error while a `ref`'s unformed bit is set
    (`SwapWithAtomicForSomeReason`).

### Options considered

No competing alternatives were enumerated in `safety_27`.

### Decision and rationale

Resolved for safe code (`2026-12-12` human review, following `safety_43`'s
`shared` place-set model in proposal #8118 and `safety_55`):

1.  **Where `unsafe` and diagnostics belong (`SwapWithAtomicGuard`):** Under
    `safety_43`, references passed across threads must be `shared ref`, which
    is deeply `const`. Moving from or assigning to `shared ref a` / `shared
    ref b` (`~a`, `a = ~b`, `b = ~c`) is already diagnosed as a compile-time
    error in safe code. Mutating or moving from a `shared` place guarded by an
    atomic instead of a `Core.ThreadGuard` requires an `unsafe` primitive on
    `shared` places (exact syntax open under
    [threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places),
    such as `2026-05-26`'s placeholder `unsafe=` or `2026-03-10`'s `unsafe`
    critical-section primitive).
2.  **Atomic synchronization while unformed (`SwapWithAtomicForSomeReason`):**
    Safe code does **not** diagnose atomic operations merely because an
    unformed bit is set on a non-`shared` place: no other safe thread can
    observe a non-`shared` `ref b`, so calling an unrelated atomic (such as a
    counter) while `^b` is temporarily unformed is sound. Conversely, safe code
    cannot make a `shared` place unformed at all; in `unsafe` lock-free code,
    preventing another thread from observing an unformed `shared` place across
    `atomic.Release(1)` is part of the `unsafe` soundness contract.

### Agent analysis

Agent analysis (`2026-12-12`, updating `safety_27` and carried into
[data_race_safety.md](../data_race_safety.md#unformed-state-and-threads))
derived both safe-code resolutions above from `safety_43` and `safety_55` and
noted an open point to confirm with `danakj`: unlike unrelated atomic operations
on non-`shared` locals, `Core.ThreadGuard.Unlock()` exposes `^Guarded` to other
threads and should require non-`Core.MaybeUnformed` `guarded` places to be
initialized before unlocking per `safety_26`.

## Initialization and move-from effects on MaybeUnformed parameters

-   **Status:** proposed (#8118) _(open sub-question noted below)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_25](../units/safety_25_hybrid_flow-sensitive_and_fixed-by-types_permissions.md),
    [safety_40](../units/safety_40_catalog.md)
-   **Related:** [safety_effects.md](safety_effects.md),
    [2025-12-08 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.9jqqns7h6no7),
    [2025-12-08 memory safety discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.4cs329h7qmlx),
    [2025-12-11 open discussion](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.6k7rnspkx3mh#heading=h.u5u5rah7e90w),
    [2026-11-19 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)

### Problem

How functions express initialization and move-from state transitions on
`MaybeUnformed(T)` parameters, and why `move_from` is required even when the
parameter type is `MaybeUnformed(T)`.

### Options considered

1.  **Explicit `init(^A)` and `move_from(^A)` effects** (`safety_26`,
    `safety_40`, `2025-12-08` memory safety discussion, `danakj`, `josh11b`,
    `burakemir`)
    -   `init(^A)` requires the function to initialize `^A` (optionally
        conditional, such as on a success return), increasing the caller's
        capability; `move_from(^A)` permits the function to move from `^A` and
        requires callers not to use it afterward as initialized.
    -   **Pluses:** Factors initialization and move-from into functions without
        assuming every `MaybeUnformed(T)` reference initializes its target, and
        diagnoses unformed state when callers pass initialized `T` to a
        `MaybeUnformed(T)` parameter (`2025-12-08`, `safety_26`).
    -   **Minuses:** Not separately recorded beyond adding the two effects.
2.  **Assume any function taking `ref MaybeUnformed(T)` initializes it**
    (`2025-12-08` memory safety discussion, rejected)
    -   **Pluses:** Avoids an explicit `init` effect.
    -   **Minuses:** Untenable for types with conditionally unformed subobjects:
        for example, a function taking `ref MaybeUnformed(ArrayOfSizeAtMost2)`
        is not expected to initialize all elements of
        `data: array(MaybeUnformed(i32), 2)` (`2025-12-08`).
3.  **Require `unsafe` at calls converting `ref T -> ref MaybeUnformed(T)`
    instead of a `move_from` effect** (`2025-12-08` memory safety discussion)
    -   **Pluses:** Avoids a `move_from` effect on `MaybeUnformed(T)`
        parameters.
    -   **Minuses:** Requires `unsafe` at the call site whenever passing
        initialized `ref T` to `ref MaybeUnformed(T)` (`2025-12-08`;
        `safety_26` adopted `move_from` instead).
4.  **Related representation question: unformed state in the form
    (`unformed ref self: Self`) versus in the type
    (`ref self: MaybeUnformed(Self)`)** (`2025-12-08` open discussion,
    `2025-12-11`)
    -   On `2025-12-08` (`josh11b`, `danakj`, `geoffromer`, `dwblaikie`),
        attendees noted classes can have form parameters but not form fields,
        and raised the concern that having separate assignment interfaces for
        `MaybeUnformed(Self)` versus `Self` would mean the `MaybeUnformed`
        overload almost never matches overload resolution because it requires a
        conversion.
    -   On `2025-12-11` (`jonmeow`, `geoffromer`, `danakj`, `dwblaikie`,
        `josh11b`), attendees noted overloading assignment on initialized
        `ref self: Self` versus `ref self: MaybeUnformed(Self)` could avoid
        branching on whether the LHS is formed (and reuse buffers), and asked
        whether `unformed ref self: Self` in the form would be better than in
        the type, while observing it still does not avoid the question of
        overloading on flow-sensitive state.

### Decision and rationale

Requires `move_from` even on `MaybeUnformed(T)` parameters because callers can
pass initialized `T` by way of implicit adapter conversion
(`T -> MaybeUnformed(T)`) and must know the argument may now be unformed
(`safety_26`, `safety_40`).

**Open sub-question (`safety_26`, `2025-12-08`):** Whether calling `G(`...`)`
while a `T` field is temporarily unformed (as in `PairOfPointers` `Swap`) is an
error only when `G` has a parameter that can transitively reference the
containing object, or for any call if global reachability is possible without
`unsafe`. Note that on
[2026-11-19](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.uvyw2c4zrz9e#heading=h.gcf7yqjm4b14)
(`josh11b`, `danakj`), globals in Carbon are automatically `shared`, and
pointing a global pointer at an object produces a sharing effect and requires
leaking and unsafely casting the pointer (`unsafe as`), so a non-`shared`
object cannot become reachable through a global without `unsafe` (see
[threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places](threads.md#shared-globals-global-pointers-and-unsafe-writes-to-shared-places)).

## Raw-storage initialization and double-initialization

-   **Status:** decided _(2026-07-07: double-initialization is erroneous
    behavior rather than UB, and raw-storage initialization is a statement /
    pattern operator rather than a function; final keyword name and
    parameter/return-position support remain open)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_39](../units/safety_39_ownership.md)
-   **Related:**
    [2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv)

### Problem

1.  What happens when memory is initialized a second time without first
    destroying the previous object?
2.  How should code initialize raw storage (including inline storage and
    container backing storage) directly from an initializing expression?

### Options considered

Recorded in the
[2026-07-07 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.k8f9m2vciixb#heading=h.z71f5qkaw0jv)
(attendees: `chandlerc`, `danakj`, `ragh`, `josh11b`):

**Double-initialization semantics:**

1.  **Undefined behavior (UB)** (rejected)
    -   **Pluses / Minuses:** Not separately enumerated beyond choosing
        erroneous behavior instead of UB.
2.  **Erroneous behavior (not UB)** (adopted)
    -   **Pluses / Minuses:** Not separately enumerated beyond avoiding UB.

**Raw-storage initialization construct:**

1.  **Builtin function** (rejected)
    -   **Pluses:** Not separately recorded.
    -   **Minuses:** A builtin function would require a `var` parameter to
        accept an initializing expression, preventing eliding initialization of
        that `var` argument so storage is initialized directly without moving
        out of a temporary; its parameter semantics would also differ from all
        other functions (`2026-07-07`).
2.  **Dedicated statement / pattern operator** (placeholder
    `init(ref storage) = <initializing expression>;`, adopted)
    -   Takes a dynamic input for the storage location and initializes it
        directly from an initializing expression (such as a function or lambda
        call, relying on lambdas being efficient enough), producing a `ref T`
        binding with implicit `ref` bindings like a `var` pattern. Destroying
        raw storage uses the `Destroy` interface, and converting
        `ref Storage(T)` to `ref T` requires `unsafe as`.
    -   **Pluses:** Initializes raw storage directly without an intermediate
        `var` move; aligns with assignment being a statement (`2026-07-07`).
    -   **Minuses:** Pattern operator taking a dynamic storage input is unusual
        and trickier in function parameters (would need an earlier storage
        reference parameter to refer to); using the name `init` collides with
        "initializing expressions" returning a `var` (`2026-07-07`).

### Decision and rationale

Adopted erroneous behavior (not UB) for double-initialization without
destruction, and a statement / pattern operator rather than a function for
initializing raw storage (`2026-07-07`), for the direct-initialization and
parameter-semantics reasons recorded above.

Remaining open sub-questions (`2026-07-07`):

-   Choosing a name other than `init` so Carbon does not have two different
    meanings of "initializing expression".
-   Whether to support the pattern operator in function parameters (referencing
    an earlier storage parameter) and/or in return position (initializing
    provided storage and producing `ref T`).

## Non-destructive move alongside destructive move for C++ interop

-   **Status:** decided _(2026-03-10: Carbon will need non-destructive move in
    addition to destructive move for C++ interop; move-operation design and C++
    `&&` parameter/return mapping remain open, deferred past PR #7640)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_44](../units/safety_44_calling_cpp.md)
-   **Related:**
    [2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf),
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640),
    [cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c](cpp_interop_and_permissive_mode.md#heuristic-safety-classification-and-aliasing-for-calling-c)

### Problem

Whether Carbon can rely solely on destructive moves, or also needs
non-destructive move semantics to interoperate with C++ types.

### Options considered

Recorded in the
[2026-03-10 memory safety discussion](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.0#heading=h.uohs4zpoythf)
(attendees: `josh11b`, `burakemir`, `danakj`, `chandlerc`):

1.  **Destructive move only** (rejected)
    -   **Pluses:** Not separately enumerated (noting Carbon's use of
        place/alias sets instead of exclusivity already makes destructive moves
        less critical to safety, and fields can be temporarily moved from as
        long as the object is never observed in an invalid state).
    -   **Minuses:** While well-known C++ types such as `std::unique_ptr` can be
        given Carbon semantics, the long tail of C++ types will retain C++
        non-destructive move semantics until migrated to Carbon (`2026-03-10`).
2.  **Support non-destructive move in addition to destructive move** (adopted)
    -   **Pluses:** Supports the long tail of C++ types prior to migration while
        still allowing well-known types such as `std::unique_ptr` to use Carbon
        semantics (`2026-03-10`); pairs with `safety_26`'s flow-sensitive
        unformed state and `move_from` effect (noted as future work in
        [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640),
        and aligned with `safety_44`'s `2026-03-29` note considering mapping C++
        `&&` parameters to `ref` with `move_from` instead of `var`).
    -   **Minuses:** Not separately enumerated beyond needing both move models
        (exact move syntax and C++ `&&` translation remain open).

### Decision and rationale

Carbon will need non-destructive move in addition to destructive move for C++
code (`2026-03-10`), because while well-known types such as `std::unique_ptr`
can be given Carbon semantics, the long tail of C++ types will have C++
non-destructive semantics until migrated to Carbon. Detailed move operations,
how non-destructively moved-from objects enter unformed state (deferred to
follow-up proposals after PR `#7640`), and C++ rvalue-reference (`&&`)
parameter/return translation (`safety_44`) remain open.

## Directional `Core.MaybeUnformed(T)` conversions and PR `#7640` alignment

-   **Status:** decided _(2026-12-18; open reconciliation note against pending
    PR `#7640` on implicit versus explicit `as T` for flow-proven
    `Core.MaybeUnformed(T)`)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)
-   **Related:**
    [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640),
    [initialization.md#coremaybeunformedt-and-adapter-conversions](../initialization.md#coremaybeunformedt-and-adapter-conversions),
    [places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions](places_and_place_sets.md#separating-place-set-type-compatibility-from-pointer-and-reference-conversions)

### Problem

`safety_26` described `T -> Core.MaybeUnformed(T)` as "implicit and always
allowed", which let mutable container pointers such as `&items.Ref(0)` convert
to mutable `Core.MaybeUnformed(T)*` and overwrite elements as unformed.
Meanwhile, pending PR `#7640` gave `Core.MaybeUnformed(T)` `unsafe adapt`
semantics, restricted mutable `T -> Core.MaybeUnformed(T)`, and changed
flow-proven `Core.MaybeUnformed(T) -> T` from implicit to explicit `as T`.

### Options considered

For `Core.MaybeUnformed(T) -> T` when flow-sensitive analysis proves a tracked
place is definitely initialized (`2026-12-18` human review):

1.  **Keep built-in flow-checked implicit `Core.MaybeUnformed(T) -> T` (along
    with explicit `as T`) and use `unsafe as T` as the escape hatch**
    (`2026-12-18`; adopted for the safety design, noting reconciliation with
    pending PR `#7640`)
    -   **Pluses:** Matches `safety_26` and `flow_sensitivity.md`'s two-type
        conversion model; avoids redundant `as T` casts when passing a locally
        initialized `Core.MaybeUnformed(T)` to a `T` target.
    -   **Minuses:** Differs from pending PR `#7640`, which currently requires
        explicit `as T` even when flow-proven definitely initialized.
2.  **Require explicit `as T` matching PR `#7640`** (`2026-12-18`; not adopted
    here, kept open for integrating `#7640` in the initialization safety
    proposal)
    -   **Pluses:** Matches pending PR `#7640` directly and avoids pass-1
        implicit conversion matching before pass-2 flow checks.
    -   **Minuses:** More verbose than implicit conversion on flow-proven
        tracked places.

### Decision and rationale

Adopted option 1 alongside PR `#7640`'s `unsafe adapt` restrictions on
`2026-12-18`:

-   `T -> Core.MaybeUnformed(T)` is safe (implicit) only for initializing
    expressions, `const` references and pointers, tracked non-escaping mutable
    reference call arguments (on types with an unformed state and no transitive
    `Core.CppCompat.Const` subobjects; never local `let ref` bindings), and
    copyable or bit-preserving value expressions; mutable
    `T* -> Core.MaybeUnformed(T)*` and untracked or escaping mutable references
    require `unsafe as`.
-   `Core.MaybeUnformed(T) -> T` stays a built-in (non-`Core.ImplicitAs`,
    non-`Core.As`) conversion stripping **only one outer `Core.MaybeUnformed`
    layer**, available implicitly or with `as T` when flow analysis proves a
    tracked place is _definitely initialized_ (leaving static type, deduction,
    and `impl` lookup on `Core.MaybeUnformed(T)`), and requires `unsafe as T`
    otherwise (including all pointer conversions). The difference with PR
    `#7640`'s explicit `as T` is tracked as an open reconciliation item for the
    initialization safety proposal.
-   **Single-layer _definitely initialized_ proofs (`2026-12-24`, aligned with
    non-idempotent `Core.MaybeUnformed(T)` in PR `#7640` `8e68d6dc`):** Define
    each tracked place `P`'s target formed type `F(P)` as `U` when `P`'s
    declared type (after stripping any leading `partial` qualifier) is
    `Core.MaybeUnformed(U)` and `P`'s declared type otherwise. The _definitely
    initialized_ state proves only that `P` holds a formed `F(P)`: nested
    `Core.MaybeUnformed` layers, `Core.MaybeUnformed` fields on formed objects,
    and safe-adapter casts (`w as Core.MaybeUnformed(U)` and reverse
    `m as WrapMaybe`) never inherit or mint a formed `U` proof across a
    `Core.MaybeUnformed` boundary. Keeping non-`Core.UnformedInit` tracked
    places _definitely initialized_ under `unsafe as` (placing restoration on
    `unsafe as`'s unchecked contract) was also aligned on `2026-12-24`.

### Agent analysis

Agent soundness auditing (`2026-12-18`) identified three necessary guards for
these rules:

-   **Signature-level non-escaping mutable
    `ref T -> ref Core.MaybeUnformed(T)`:** Restricting safe mutable conversion
    strictly to direct function-call arguments (forbidding local `let ref`
    bindings) and rejecting it whenever the return type or any other parameter's
    type, type arguments, erased external place sets, or `call` constraints can
    carry a place set overlapping the converted argument blocks escapes through
    direct pointer returns (`TakeUnformedAddr`), opaque wrappers
    (`UnformedHolder(^A)`), value-passed `Core.Rc`/pointers/slices, and
    callbacks under separate compilation.
-   **`may_overlap owned ^Elt of T;`, `Core.UnformedInit` gating, and
    `move_from` on transitions to unformed (`2026-12-24`, `josh11b`):**
    `Core.MaybeUnformed(T)` itself requires `T: Core.UnformedInit` (excluding
    types with transitive `Core.CppCompat.Const` subobjects and preventing
    in-place destruction and reconstruction without invalidation) and declares
    `may_overlap owned ^Elt of T;` (matching `Core.Optional(T)` and
    `Core.Storage(T)`). Flow-checked `Core.MaybeUnformed(T) -> T` yields a place
    in `^m.Elt` (included in `^m.owned.any`), while `&m` retains shell place
    `^m`. Overwriting or unforming `Core.MaybeUnformed(T)` -- or an enclosing
    safe adapter `WrapMaybe`, composite with `Core.MaybeUnformed` fields, or
    nested `Core.MaybeUnformed(Core.MaybeUnformed(U))` -- automatically emits
    `invalidate(^self.owned.any)` (covering `^Elt.any`), closing cross-function
    and checked-generic dangling-handle exploits (including on `^x i32*`
    payloads with empty `^U.owned.any`), demoting any tracked _definitely
    initialized_ `Core.MaybeUnformed(U)` whose `^Elt` is invalidated (closing
    untracked `&(m as WrapMaybe)` and same-class/public-field `OkClear`
    exploits), leaving `^m Core.MaybeUnformed(T)*` shell pointers valid, and
    letting classes reset `Core.MaybeUnformed` fields with
    `invalidate(^self.owned.any)` instead of `move_from(^self)`. Across safe
    non-escaping `ref b: T -> ref m: Core.MaybeUnformed(T)`, `^m.Elt` maps to
    `^b` and `^m.Elt.owned.any` maps to `^b.owned.any`, so
    `Core.AssignUnformedWith` / `Core.AssignToUnformedWith` declare
    `invalidate(^self.Elt.owned.any)` (matching `Core.AssignWith`'s
    `invalidate(^self.owned.any)` in `Core`'s forwarding blankets while still
    covering nested `Core.MaybeUnformed.Elt` inside `T`). Direct
    caller-reachable transitions to unformed (`~`, `Core.MakeUnformed`, mutable
    `m as WrapMaybe`, or mutable
    `ref Core.MaybeUnformed(U) -> ref Core.MaybeUnformed(Core.MaybeUnformed(U))`)
    still require `move_from` to demote the caller's flow state (and directly
    invalidate `^P` handles on non-`Core.MaybeUnformed` `T` places).
-   **Single-layer `F(P)` compatibility, exact-unformed-state check, and
    forward/reverse adapter tracking (`2026-12-24`, updated `2026-12-25` to
    align with PR `#7640` `8969604e`):** Replacing narrow safe-adapter
    equivalence with _same-layer compatibility_ (requiring identical place sets
    and qualifiers on pointers and external place-set parameters, crossing no
    `unsafe adapt` or base/derived) paired with the _exact-unformed-state check_
    (requiring `T` to share an exact unformed state with `P`'s declared type or
    `F(P)` across mutable and non-_definitely initialized_ read-only
    `T -> Core.MaybeUnformed(T)` conversions without `Core.Copy`/`ImplicitAs`,
    non-`Core.MaybeUnformed` unformed/maybe-unformed `=` exempting Rule 2
    destructive-move dead storage and reverse casts, non-destructive `~`, and
    non-`Core.MaybeUnformed` `move_from`, while stopping `P`
    resolution at the innermost tracked `Core.MaybeUnformed` place `P_inner` so
    adapter unwraps like `((w as Core.MaybeUnformed(U)) as U)` and
    triple-nested `Core.MaybeUnformed` keep working) closes cross-instantiation
    `C(A)`/`C(B)` unformed-read exploits and cross-place-set/qualifier pointer
    cast exploits (`(p as const ^c i32*) = &c`) while allowing same-place-set
    compatible pointer init (`(p as ^a AliasInt*) =` ...). On forward adapter
    views `w as Core.MaybeUnformed(U)` (permitted on non-dead-storage
    delegating adapters and _uninitialized_ `Core.DefaultOrUnformed &
    Core.CompatibleWith(Core.MaybeUnformed(U))` generics), mutable operations
    transition `w` to _definitely initialized_ (preventing destructor skip on
    previously _definitely unformed_ `w`), force reachable preceding `~w` and
    any `~P_inner` to be non-destructive (preventing double-free), and
    translate `move_from(^P_inner)` into `invalidate(^w.owned.any)` (keeping
    `w` formed while invalidating inner handles). Reverse safe-adapter writes
    `(m as WrapMaybe) = `... dispatch `=` at formed `WrapMaybe` (Rule 1,
    emitting `invalidate(^m.owned.any)`) while transitioning `m` to _maybe
    unformed_ and requiring `move_from(^m)` when caller-reachable.
-   **Built-in only (not `Core.ImplicitAs(T)`):** Keeping
    `Core.MaybeUnformed(T)` from implementing `Core.ImplicitAs(T)` prevents
    checked generics (`fn G[U: Core.ImplicitAs(T)](u: U) -> T`) from bypassing
    flow checking.
-   **Safe-adapter custom-`Destroy` underlying-place guard (`2026-12-23`):**
    Safe adapters declaring a custom `Core.Destroy` do not inherit `T`'s
    `Core.UnformedInit`, yet `b as T` is a safe reference conversion to `ref T`.
    Requiring the underlying tracked place's own declared type (resolved through
    `let ref` aliases and safe-adapter casts) to implement `Core.UnformedInit`
    across safe mutable `ref T -> ref Core.MaybeUnformed(T)`, non-destructive
    `~`, and overlapping `move_from(^A)` calls blocks unforming `b` behind its
    custom destructor (including chained adapters), while still allowing
    custom-destructor-free safe adapters and local temporary unforming/restoring
    of individual `Core.UnformedInit` fields inside a safe-adapted composite.
-   **Explicit `as T` versus implicit conversion for operators and generic
    deduction (`2026-12-23`):** Because static `impl` lookup and generic
    deduction remain on `Core.MaybeUnformed(T)` even when a tracked place is
    flow-proven _definitely initialized_, binary operators and generic calls
    such as `x + (y as i32)` already require explicit `as T`. This is relevant
    when reconciling option 1 against `#7640`'s uniform explicit `as T` (option
    2).

## Unformed-state `unsafe interface`s, `Core.IsUnformed` synthesis, and `Core.AssignUnformedWith`

-   **Status:** decided _(2026-12-19: adopted from pending
    [PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) with
    memory safety integration)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md),
    [safety_29](../units/safety_29_flow_sensitivity_and_impl_selection.md)
-   **Related:**
    [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640),
    [PR #5389: Generic across extended types](https://github.com/carbon-language/carbon-lang/pull/5389),
    [initialization.md#unformed-state-and-runtime-enforcement](../initialization.md#unformed-state-and-runtime-enforcement),
    [initialization.md#assignment-to-unformed-and-maybe-unformed-targets](../initialization.md#assignment-to-unformed-and-maybe-unformed-targets),
    [core_interfaces.md#coredefault-coredefaultorunformed-and-coreunformedinit](../process/core_interfaces.md#coredefault-coredefaultorunformed-and-coreunformedinit)

### Problem

Prior safety docs left `Core.UnformedInit` as an empty safe marker interface,
left `Core.AssignWith(U)` fixed at restrictive formed `ref self: Self` without a
mechanism for assigning to _maybe unformed_ or `Core.MaybeUnformed(T)`
targets, and did not specify synthesis rules for `Core.IsUnformed` or
unformed-state hardening.

### Options considered

1.  **Unformed-state `unsafe interface` family, strict `Core.IsUnformed`
    synthesis without `Core.MaybeUnformed` forwarding, and
    `Core.AssignUnformedWith` / sealed `Core.AssignToUnformedWith` /
    `Core.AssignDefaultOrUnformedWith`** (pending PR `#7640`; adopted)
    -   **Pluses:** Makes custom unformed-state invariants auditable (`unsafe
        interface` / `unsafe impl` with defining-library sealing and structural
        destruction checks), keeps `Core.AssignWith(U)` fixed at formed
        `ref self: Self` (preserving buffer reuse and avoiding two-type `impl`
        lookup collisions on `Core.AssignWith`), prevents
        `Core.Optional(Core.MaybeUnformed(T))` niche conflation by not
        forwarding `Core.IsUnformed`, and lets `Core.AssignUnformedWith` /
        `Core.AssignToUnformedWith` compose cleanly with `invalidate` effects
        and `#5389` extended-type / move-only assignment.
    -   **Minuses:** Adds six `unsafe interface`s and three assignment companion
        interfaces in `Core`.
2.  **Overload `Core.AssignWith` directly on `Core.MaybeUnformed(Self)` or make
    `Core.AssignWith.Op` always take `ref self: Core.MaybeUnformed(Self)`**
    (not adopted)
    -   **Pluses:** Fewer assignment interfaces.
    -   **Minuses:** Forces types without a queryable unformed sentinel to
        either check runtime state they do not have or give up formed-target
        buffer reuse; collides with checked-generics substitution and two-type
        `impl` lookup.

### Decision and rationale

Adopted option 1 on `2026-12-19` alongside pending
[PR #7640](https://github.com/carbon-language/carbon-lang/pull/7640) (and
assuming [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389)
for category-preserving extended-type conversions and move-only assignment), and
provisionally adopting `#7640`'s declaration modifier order across the safety
design docs (`extend final unsafe impl`, `extend unsafe base`; note that
`toolchain/check/keyword_modifier_set.h` fixes `Extend -> Decl` but does not yet
include `unsafe`, so `unsafe`'s final slot remains open for `#7640`).

On `2026-12-23` (`josh11b`), three further refinements were settled while
reviewing `#7640`'s update:

-   **Optional pre-flow unformed-assignment lookup narrowed to tracked
    `lhs: T`:** Keep optional witness lookup for
    `Core.AssignToUnformedWith(U)` and `Core.AssignDefaultOrUnformedWith(U)` in
    the typecheck pass (without error when absent), narrowed to **tracked**
    `lhs: T` (skipping untracked targets such as `*p = rhs;` or container
    elements). Moving witness lookup into the flow-check pass would force
    interleaving `impl` lookup with the flow-check pass's CFG fixed-point loop
    once `Core.AssignWith` / `Core.AssignToUnformedWith` carry an associated
    `Core.Effect` -- motivated by assignment destroying external owners (such as
    `Core.Rc(^Q, T)` invalidating `^Q.any`, arena handles, or scope guards),
    imported C++ `operator=` carrying `unknown`, and ownership-transferring
    `move` or pointer `[[overwrites]]` effects.
-   **Syntactic type-structure negative `Self` ban on `Core.AssignUnformedWith`
    (and `Core.Default`):** After stripping any leading `partial` qualifier
    (and `const` in pre-safety PR `#7640`, superseded by place-set mutability in
    `mutability.md`), require the evaluated type structure of `Self` to have a
    concrete non-`Core.MaybeUnformed` root type (rejecting a type parameter,
    associated type, or `Core.MaybeUnformed(`...`)` at its declaration). A
    semantic reachability check ("can instantiate to `Core.MaybeUnformed(`...`)`
    given constraints") was not adopted: most tag/literal RHS types should
    implement `Core.ImplicitAs(T)` (already handled by `AssignToUnformedWith`
    Arms 2-4), in-place builders needing arbitrary `T: Core.UnformedInit &
    MyIface` would still be rejected, semantic reachability only unlocks the
    narrow subset constrained on interfaces `Core.MaybeUnformed(`...`)` can
    never implement (`Core.IsUnformed`, `Core.UnformedNoop`, `Core.Default`),
    and it would require closed-world negative reasoning that makes adding
    future `Core` `impl`s on `Core.MaybeUnformed(T)` a breaking change. The
    syntactic rule stays simple and forward-compatible with relaxing blankets
    later.
-   **Drop the redundant all-`MaybeUnformed` compiler rule on
    `Core.UnformedInvalid`:** Because `Core.MaybeUnformed(`...`)` fields in
    either `StructT` or declared on `Self` already disable `Core.IsUnformed`
    synthesis (forcing an explicit `unsafe impl as Core.IsUnformed`) and
    compatible participating fields must be `private`, a rule rejecting
    all-`MaybeUnformed` declared fields "unless another non-`MaybeUnformed`
    field or custom `Core.IsUnformed` distinguishes unformed from formed" is
    tautological. (A stricter non-tautological guardrail rejecting
    `Core.UnformedInvalid` when every participating field has
    `Core.MaybeUnformed(`...`)` as _both_ its declared type on `Self` and its
    `StructT` type was noted as an alternative if a compile-time check against
    the `OptionalBox` mistake is desired, at the cost of false positives on
    classes storing a reserved pointer sentinel inside
    `Core.MaybeUnformed(Ptr(T))`.)

On `2026-12-24` (`josh11b`), aligned `P12b`'s unformed-interface, hardening,
and assignment rules with updated PR `#7640` (`8e68d6dc`) (while recording
non-idempotent `Core.MaybeUnformed(T)` and single-layer `F(P)` rules in `P12a`'s
packets above):

-   **Rule 2 guard for custom `Core.AssignUnformedWith`, opaque generic
    witnesses, and C++ assignment:** Gated Rule 2 mandatory direct
    initialization on genuinely _definitely unformed_ targets so it fires only
    for destructive-move dead storage or when `T`'s `Core.AssignToUnformedWith`
    witness is statically known (never an opaque generic witness) not to
    dispatch to a user-defined `Core.AssignUnformedWith`, a composite with a
    transitively custom member `Core.AssignUnformedWith`, or a C++ type with a
    non-trivial `operator=` or non-trivial copy constructor on copy assignment
    (remaining mandatory for built-in, trivial, transitively synthesized
    composite, and Arm 3/4 `Core.IsUnformed`/`Core.UnformedNoop` + `Core.Move`
    targets such as `Core.Box` and `PairOfBoxes`).
-   **Byte-complete hardening fill inside `StructT`, all-or-nothing
    `Core.IsUnformed` synthesis, delegating types, and atomic exclusions
    (`2026-12-24`, updated `2026-12-25` to align with PR `#7640` `8969604e`):**
    Strengthened automatic hardening fill to cover indeterminate bytes inside
    `StructT` fields as well as padding and non-`StructT` bytes (using hardened
    lowering for Carbon-defined runtime `Op`, witness-carried hardened entry
    points for checked generics, and equivalent guarantees from opaque C++
    TUs); switched `Core.IsUnformed` synthesis to all-or-nothing per root type
    with same-file root anchoring for all six unformed-state interfaces,
    enclosing/redeclaring `[final] match_first` arm-position placement, banned
    overlapping `Core.UnformedNoop` with `Core.UnformedInvalid`/`IsUnformed`
    (even within one `match_first`), and completion-time verification; added
    `StructT = {}` on `Core.MaybeUnformed(T)`, _delegating types_ (eligible as
    `Core.UnformedNoop` participating fields and composite no-op members, never
    non-participating/`unsafe adapt` targets), `Core.DestroyPrimitive`-gated
    no-op `Core.SubobjectDestroy`, checked-generic `Core.TrivialDestroy`
    (requiring `Core.Destroy`), and `Effect(^self) = invalidate(^self.Elt.any)`
    on `Core.MaybeUnformed(T)`'s `"no_op"` `Core.TrivialDestroy` arm; added
    unconditional pre-flow `Core.UnformedHardenInit` (and `~x`
    `Core.UnformedInit`/`Core.UnformedHardenInit`) lookups with concrete and
    symbolic present-and-absent poisoning; and excluded `Core.Atomic`,
    `Core.AtomicInt`, `Core.Mutex`, C++ atomics (`std::atomic<T>`,
    `std::atomic_flag`, `_Atomic`, `atomic_flag`), C++ reference types, and C++
    classes/unions with transitive atomic/`const`/reference subobjects from
    `Core.UnformedInit` synthesis and `StructT`.

### Agent analysis

Agent adversarial auditing (`2026-12-19`, updated `2026-12-24`) identified six
soundness and checked-generics refinements folded into
[initialization.md](../initialization.md),
[core_interfaces.md](../process/core_interfaces.md), and
[library_examples.md](../library_examples.md):

-   **Typed singleton `init(^param)`, single-layer `F(P)` same-layer
    compatibility, and two-type `impl` lookup guard:** Restricting
    `init(^param)` to parameters syntactically typed `Core.MaybeUnformed(X)`,
    requiring `X` to be same-layer compatible with `P`'s target formed type
    `F(P)` across `=` and singleton `init(^param)` (with transition-to-unformed
    demotion, live-handle invalidation, and `move_from` on mutable
    `m as WrapMaybe`, nested
    `ref Core.MaybeUnformed(Core.MaybeUnformed(U))`, and overlapping outer-place
    writes, plus the exact-unformed-state check on unformed/maybe-unformed
    operations), and excluding interfaces with covariant `Self` outputs
    (including `init(^param)` on `Core.MaybeUnformed(Self)`) from
    restrictive-to-uncertain two-type `impl` lookup closes nested
    `Core.MaybeUnformed` and safe-adapter unformed-minting bypasses.
-   **Non-escaping `ref self` on `Core.AssignUnformedWith(U).Op`:** Requiring
    unannotated `ref self` and function-scoped non-escaping `^self` (cannot
    widen into `Op`'s `^default`/`^any` or any place set surviving `Op`) makes
    `Core`'s `T as Core.AssignWith(U)` blanket sound for untracked container
    elements under separate compilation, while forbidding temporary unforming
    without `move_from(^self)` blocks aliased-`other` unformed reads.
-   **Two-pass, post-`rhs` 3-state `=` dispatch and return-slot non-aliasing:**
    The typecheck pass optionally records `AssignToUnformedWith` and
    `AssignDefaultOrUnformedWith` for tracked `lhs: T` without reading flow
    state; the flow-check pass selects Rules 1/2/3 from `lhs`'s **post-`rhs`**
    flow state (demoting _definitely unformed_ `lhs` to Rule 3 whenever a user
    conversion or `Core.Copy.Op` can mutate `^lhs`), and Rule 2 elides a
    temporary into `&lhs` only when `rhs` cannot read or write `^lhs` (not even
    `const`).
-   **`Core.AssignToUnformedWith` Arm 3 TOCTOU re-check, Arm 4 `Core.Move` +
    `Core.Destroy`, and `[[overwrites]]` on pointers:** Arm 3 materializes
    `other as T` and re-checks `Core.IsUnformed(self)` before initializing
    `self` (eliding only for initializing expressions or pure bitwise copies,
    not user `Core.Copy.Op` or `Core.ImplicitAs`); Arms 3 and 4 constrain
    `T: Core.Move & Core.Destroy`; `Core.DefaultOrUnformed` declares
    `require impls Core.Destroy; let ResultT: Core.Destroy;` (with
    `& Core.Destroy` on both `Core.DefaultOrUnformed` and
    `Core.AssignDefaultOrUnformedWith` arms, eliminating any special-case
    destruction witness; generalized to `Core.DestroyPrimitive` and associated
    `Effect` on `Assign*WithPrimitive` on `2026-12-24` per
    [erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints](erasure_and_polymorphism.md#standard-core-interface-safety-design-coreextreturn-associated-coreeffect-and-two-tier-constraints));
    `Core.AssignDefaultOrUnformedWith` applies strictly to
    _uninitialized_ places (never moved-from places); and `^A T*` gets
    dedicated `[[uses(self, ^none)]] [[overwrites(self)]]` arms (originally
    spelled `[[overwrites(^self, ^A)]]` prior to the `2026-12-27` Gap `#64`
    unification) with `^B <= ^A` across all three
    assignment interfaces plus the first arm of `Core`'s `final match_first`
    forwarding `Core.MaybeUnformed` block on `Core.AssignWithPrimitive`.
-   **Member-wise composite `AssignUnformedWith` guards:** Eligible composites
    synthesize member-wise `Core.AssignUnformedWith(Self)` only when no field
    carries a sibling-field-relative place set and every member satisfies
    `Core.AssignToUnformedWith` plus `Core.Move` or `Core.Copy` (consuming
    `var other` whenever any member is `!Core.Copy`).
-   **`Core.IsUnformed` API-file synthesis timing and inactive-field guards:**
    All `Core.UnformedHarden` / `Core.UnformedHardenInit` `impl`s for any
    API-file type (public or `private`) must appear in that file before
    `Core.IsUnformed` synthesis completes, and `Core.MaybeUnformed(`...`)` or
    `Core.Storage(`...`)` fields in either `StructT` or declared on `Self`
    disable synthesis (with `Core.UnformedInvalid.StructT` fields evaluated
    before hardened-only fields by short-circuiting `and`).

## Flow-sensitive initialization hardening sites

-   **Status:** decided _(2026-12-23: flow-check pass reaching-sets with
    conservative separate-compilation escapes and no signature effects; open
    sub-question on runtime explicit `Core.UnformedInit.Op()` calls)_
-   **Units:**
    [safety_26](../units/safety_26_initialized_and_unformed_state.md)
-   **Related:**
    [PR #7640: Reworking unformed state](https://github.com/carbon-language/carbon-lang/pull/7640),
    [initialization.md#initialization-hardening-sites](../initialization.md#initialization-hardening-sites),
    [flow_sensitivity.md#two-pass-checking](../flow_sensitivity.md#two-pass-checking),
    [README.md#build-modes](../README.md#build-modes)

### Problem

Release-build initialization hardening cannot mutate a possibly formed object at
an `unsafe as` cast, escape, or permissive unchecked formed-use site; instead,
hardening must run at the unformed-initialization sites that can reach those
hazards. PR `#7640` deferred specifying how the compiler determines which
unformed-initialization sites require hardening (both within a function and
across call boundaries) to the memory safety design's flow-sensitive analysis.

### Options considered

1.  **Flow-check pass reaching unformed-init sets with conservative escape sinks
    and no signature effects** (`2026-12-23`, `josh11b`; adopted)
    -   Track `reaching_unformed(q)` per tracked place (and per member on
        member-wise composites) in the flow-check pass and mark all sites in
        `reaching_unformed(q)` hardening-required whenever `q` overlaps an
        `unsafe as` sink, permissive unchecked formed-use sink, permissive C++
        output-parameter sink, or escape / non-exempt observation sink.
    -   **Pluses:** Zero hardening overhead on ordinary safe code (branches,
        destructive moves, local non-escaping `&y`); sound across separate
        compilation by way of the inductive invariant that every unformed value
        crossing a function boundary hardens inside its creating function;
        preserves `unsafe` encapsulation in function signatures; pairs naturally
        with inlining/DSE/IPO and `Core.Storage(T)` for guaranteed-unhardened
        hot buffers.
    -   **Minuses:** Passing a local unformed buffer to an opaque non-inlined
        function taking `Core.MaybeUnformed(T)` conservatively hardens at the
        caller even if the callee happens to be pure safe Carbon (relying on
        inlining/DSE or `Core.Storage(T)` when overhead matters).
2.  **Add a cross-function hardening effect (such as `harden(^p)`) to function
    signatures** (rejected)
    -   Require callees whose body (or transitive callees) may perform
        `unsafe as` or permissive unchecked access on a `Core.MaybeUnformed(T)`
        parameter to declare that effect in their signature.
    -   **Pluses:** Avoids conservative caller hardening when calling a pure
        safe out-of-line `Core.MaybeUnformed(T)` function.
    -   **Minuses:** Breaks `unsafe` encapsulation (switching a function's
        internal implementation between safe Carbon and `unsafe`/C++ changes its
        public signature) and collapses back to conservative hardening on
        polymorphic interfaces (`Core.AssignUnformedWith`, `Core.Destroy`,
        callbacks).

### Decision and rationale

Adopted option 1 on `2026-12-23` (`josh11b`), placing the reaching-set analysis
in the flow-check pass
([initialization.md#initialization-hardening-sites](../initialization.md#initialization-hardening-sites))
and keeping function signatures free of hardening effects. Also clarified the
hardening byte-initialization contract (automatic fill never overwrites fields
initialized by a runtime `Core.UnformedInit.Op` / `Core.UnformedHardenInit.Op`
such as a Row 4 C++ default constructor, and leaves no untouched non-`StructT`
or padding bytes uninitialized on value returns).

### Agent analysis

Fresh-context adversarial auditing (`2026-12-23`) identified five refinements
folded into
[initialization.md#initialization-hardening-sites](../initialization.md#initialization-hardening-sites):

-   **No blanket exemption for user `Core.Destroy` or custom
    `Core.IsUnformed`:** A `Core.UnformedNoop` class with `StructT != {}` may
    define a custom `Core.Destroy` running unconditionally on _maybe unformed_
    (and called by `Core.AssignToUnformedWith` Arm 4), and a custom
    (non-synthesized) `Core.IsUnformed` runs user `unsafe` code; only
    transitively compiler-generated/trivial operations with no user `Destroy`,
    `AssignUnformedWith`, custom `IsUnformed`, or opaque generic witness are
    exempt from Sink 4 (and Sink 2).
-   **Transitive escape reachability and dropping the outer non-initialized
    gate:** Safe strict code can capture `const ^x Core.MaybeUnformed(i32)*`
    inside an external-place-set wrapper, `VoidBase*`, closure, or formed
    aggregate containing a `Core.MaybeUnformed` field (`var w: Wrapper = {.m =
    x};`), or copy through `*p` before overwriting `x`. Firing on any non-empty
    `reaching_unformed(q)` overlapping the sink (parent-to-child and
    child-to-parent), propagating indirect `*p` copies, and checking Sink 4 over
    all reachable values, pointers, external place sets, closures, and
    `Core.MaybeUnformed` subobjects closes these bypasses.
-   **Non-singleton `Core.MakeUnformed(ref *p)` and caller-reachable fields:**
    Non-singleton `Core.MakeUnformed` unions `{S}` into all overlapping tracked
    places without clearing prior sites (immediately marking Sink 4 if
    overlapping untracked/escaped storage), and function-exit escape covers all
    caller-reachable places (including `guarded` fields modified under
    `where locked(`...`)`).
-   **Sink check before definite-init kill, Branch 2 reaching-set transfer, and
    value-return fill contract (`2026-12-23`, updated `2026-12-25`):** Rule 3
    `=` and singleton `init(^p)` evaluate `rhs` and check Sink 4 before
    clearing `reaching_unformed(p)`; forward adapter views
    `P_inner = (w as Core.MaybeUnformed(U))` on _definitely unformed_, _maybe
    unformed_, or _uninitialized_ `w` absorb `reaching_unformed(w)` (retaining
    those sites on `P_inner` across non-initializing mutable views even as `w`
    transitions to _definitely initialized_, and exempting delegating-type
    subobjects/inner views from sibling-field clears); and the
    byte-initialization contract uses hardened lowering across value/register
    returns (carried in `Core.UnformedInit`/`Core.DefaultOrUnformed` witnesses
    for checked generics) with an equivalent guarantee required inside opaque
    C++ constructors.
-   **Heap unformed factories and explicit `Core.UnformedInit.Op()`:**
    `Core.MakeUnformedHeapArray` / `Core.MakeUnformedUnsafeHeapArray` always
    harden when hardening is enabled; whether runtime explicit
    `T.impl(Core.UnformedInit.Op)()` calls should also participate in
    flow-sensitive hardening (beyond compile-time `where Value =` ...
    initializers) is recorded as an inline open question.

## Related decisions in other topic files

-   Dynamic initialization of globals before the first thread starts (open;
    deferring to `Run()` rejected on
    [2026-09-01](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.8973cke7ijhm#heading=h.ira4y1vfyges)):
    see
    [threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts](threads.md#dynamic-initialization-of-globals-before-the-first-thread-starts).
-   Alternative return paths, error returns, and per-branch effects (such as
    `init(^A)` gated on a success return; open per
    [2026-04-15](https://docs.google.com/document/d/1mjllGO3ZCL4qGt9uJHUtcxKoHAGEY7Y999ie4EtBWB8/edit?tab=t.h6lecvcwu214#heading=h.gkvlt02317b7)):
    see
    [safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects](safety_effects.md#alternative-return-paths-error-returns-and-per-branch-effects).
-   `impl`-lookup fallback for `MaybeUnformed(T)` and `const` (open leads issue
    [#6068](https://github.com/carbon-language/carbon-lang/issues/6068);
    [2025-11-20](https://docs.google.com/document/d/1Yt-i5AmF76LSvD4TrWRIAE_92kii6j5yFiW-S7ahzlg/edit?tab=t.1ji9ixn9bbnn#heading=h.krdp35i2de3k)
    expected interface-opt-in conversions per
    [PR #5389](https://github.com/carbon-language/carbon-lang/pull/5389) rather
    than automatic fallback): see
    [capabilities.md#mutability-on-place-sets-versus-object-types](capabilities.md#mutability-on-place-sets-versus-object-types).
