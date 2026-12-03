# Safety Unit No. 49: C++ callback examples

<!--
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
-->

## **Background**

We recently presented at Google about the Carbon memory safety model. One of the
feedback we got on the safety model is wanting some C++ examples where:

a) Callbacks that replace (remove) themselves

b) Callbacks modify shared mutable state that owns them

&nbsp;

I put together an example from my experience in Chromium, which is a system
entirely built around these sorts of behaviours. So we can then think about what
that looks like in our memory safety story: what is unsafe, what is not, etc.

## **C++ example**

[https\://cxx.godbolt.org/z/eWP4fT691](https://cxx.godbolt.org/z/eWP4fT691)

```c
#include <algorithm>
#include <functional>
#include <iostream>
#include <memory>
#include <vector>

// ====================== OBSERVER LIST LIBRARY API =========================

namespace base {

// Observers all subclass this, for unsafe downcasting.
// https://source.chromium.org/chromium/chromium/src/+/main:base/observer_list_types.h;l=26;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
class CheckedObserver {};

// https://source.chromium.org/chromium/chromium/src/+/main:base/observer_list_internal.h;l=71;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
struct CheckedObserverAdaptor {
  template <class ObserverType>
  ObserverType* Get() {
    static_assert(std::is_base_of_v<CheckedObserver, ObserverType>);
    // NOTABLE: This is unsafe.
    return static_cast<ObserverType*>(observer_);
  }

  void MarkForRemoval() { removed_ = true; }
  bool IsMarkedForRemoval() const { return removed_; }
  bool IsEqual(const CheckedObserver* rhs) const {
    return !removed_ && observer_ == rhs;
  }

  bool removed_ = false;
  CheckedObserver* observer_;
};

// https://source.chromium.org/chromium/chromium/src/+/main:base/observer_list.h;l=133;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
template <class ObserverType>
class ObserverList {
 public:
  // https://source.chromium.org/chromium/chromium/src/+/main:base/observer_list.h;l=170;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
  class Iter {
   public:
    Iter(ObserverList* list)
        : list_(list), index_(0), max_index_(list_->observers_.size()) {
      EnsureValidIndex();
    }

    bool is_end() const { return !list_ || index_ == clamped_max_index(); }

    void Inc() {
      ++index_;
      EnsureValidIndex();
    }

    CheckedObserverAdaptor* At() { return &list_->observers_[index_]; }

   private:
    size_t clamped_max_index() const {
      return std::min(max_index_, list_->observers_.size());
    }

    void EnsureValidIndex() {
      while (index_ < clamped_max_index() &&
             list_->observers_[index_].IsMarkedForRemoval()) {
        ++index_;
      }
    }

    ObserverList* list_;
    size_t index_;
    size_t max_index_;
  };

  void AddObserver(ObserverType* observer) {
    const auto it = std::ranges::find_if(
        observers_, [observer](const auto& o) { return o.IsEqual(observer); });
    if (it != observers_.end()) {
      return;
    }
    observers_.push_back(CheckedObserverAdaptor{.observer_ = observer});
  }

  void RemoveObserver(ObserverType* observer) {
    const auto it = std::ranges::find_if(
        observers_, [observer](const auto& o) { return o.IsEqual(observer); });
    if (it == observers_.end()) {
      return;
    }
    if (iterator_count_ == 0) {
      observers_.erase(it);
    } else {
      it->MarkForRemoval();
    }
  }

  template <class Method, class... Args>
    requires std::invocable<Method, ObserverType*, const Args&...>
  void Notify(Method method, const Args&... args) {
    ++iterator_count_;
    for (Iter iter(this); !iter.is_end(); iter.Inc()) {
      CheckedObserverAdaptor* observer_adaptor = iter.At();
      std::invoke(method, observer_adaptor->template Get<ObserverType>(),
                  args...);
    }
    --iterator_count_;

    if (iterator_count_ == 0) {
      // Erase observers that were removed during iteration.
      auto [begin, end] = std::ranges::remove_if(
          observers_, [&](const CheckedObserverAdaptor& adaptor) {
            return adaptor.IsMarkedForRemoval();
          });
      observers_.erase(begin, end);
    }
  }

 private:
  std::vector<CheckedObserverAdaptor> observers_;
  // Defers removing observers until iteration is done.
  int iterator_count_ = 0;
};

}  // namespace base

// ================ CALLBACK REGISTRATION AND NOTIFICATION LIBRARY API ===================

namespace content {

// https://source.chromium.org/chromium/chromium/src/+/main:content/public/browser/web_contents_observer.h;l=124;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
class WebContentsObserver : public base::CheckedObserver {
 public:
  virtual void DidStartLoading() {}
  virtual void DidStopLoading() {}
};

// https://source.chromium.org/chromium/chromium/src/+/main:content/browser/web_contents/web_contents_impl.h;l=203;drc=0a98722e133f5570346ef8d35421ad52259c79b4
class WebContentsImpl {
 public:
  // Clients must be sure to remove the observer before they go away.
  void AddObserver(WebContentsObserver* observer);
  void RemoveObserver(WebContentsObserver* observer);

  void LoadEvent(bool complete) {
    observers_.Notify(&WebContentsObserver::DidStartLoading);
    if (complete) {
      observers_.Notify(&WebContentsObserver::DidStopLoading);
    }
  }

  base::ObserverList<WebContentsObserver> observers_;
};

// https://source.chromium.org/chromium/chromium/src/+/main:content/browser/web_contents/web_contents_impl.cc;l=1181;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
void WebContentsImpl::AddObserver(WebContentsObserver* observer) {
  observers_.AddObserver(observer);
}

// https://source.chromium.org/chromium/chromium/src/+/main:content/browser/web_contents/web_contents_impl.cc;l=1186;drc=fcc8e2e643f4beab78d87a7a8566f0ed50332666
void WebContentsImpl::RemoveObserver(WebContentsObserver* observer) {
  observers_.RemoveObserver(observer);
}

}

// ====================== APPLICATION CODE =========================

class MyObserver;

class ObserverOwner {
 public:
  ObserverOwner(content::WebContentsImpl* impl);
  ~ObserverOwner();

  MyObserver* observer() { return observer_.get(); }
  content::WebContentsImpl* impl() { return impl_; }

  void SetLoaded() { loaded_ = true; }
  bool loaded() { return loaded_; }

 private:
  content::WebContentsImpl* impl_;
  std::unique_ptr<MyObserver> observer_;
  bool loaded_ = false;
};

class MyObserver : public content::WebContentsObserver {
 public:
  MyObserver(ObserverOwner* owner) : owner_(owner) {}

  virtual void DidStartLoading() {
    // NOTABLE: Modifies its owner.
    owner_->SetLoaded();
  }
  virtual void DidStopLoading() {
    // NOTABLE: Remove itself, during iteration.
    owner_->impl()->RemoveObserver(this);
  }

 private:
  ObserverOwner* owner_;
};

ObserverOwner::ObserverOwner(content::WebContentsImpl* impl)
    : impl_(impl), observer_(std::make_unique<MyObserver>(this)) {
  impl_->AddObserver(observer_.get());
}

ObserverOwner::~ObserverOwner() {
  // Just in case load didn't complete.
  impl_->RemoveObserver(observer_.get());
}

int main() {
  content::WebContentsImpl impl;

  ObserverOwner owner(&impl);

  std::cerr << "Loaded: " << owner.loaded() << "\n";
  impl.LoadEvent(/*complete=*/true);
  std::cerr << "Loaded: " << owner.loaded() << "\n";
}
```

&nbsp;

## **Carbon version**

-   `CheckedObserverAdaptor` and `ObserverList` are parameterized by the same
    place set, since they have non-owning references to `ObserverType` objects
    -   Place set must encompass all observers that are ever added to the
        `ObserverList`.
    -   Requires that no uses of their methods after `ObserverType` objects
        are destroyed
    -   In this case `ObserverType` is `WebContentsObserver`, of which
        `MyObserver` is a derived class.
-   `MyObserver` created and owned by `ObserverOwner`.
    -   `ObserverOwner`'s destructor invalidates the place of the
        `MyObserver`.
-   Requirement that will be enforced is that `Notify` is not called after any
    observer or `ObserverOwner` is destroyed.
-   Example code is fine, since no call to `Notify` after `ObserverOwner` is
    destroyed, but real code has notifies after destructions and would not
    check.

&nbsp;

```c
{
  ...

  {
    ObserverOwner owner(&impl);

    std::cerr << "Loaded: " << owner.loaded() << "\n";
    impl.LoadEvent(/*complete=*/false);
    std::cerr << "Loaded: " << owner.loaded() << "\n";
  }

  // Calls WebContentsObserver::DidStopLoading() after ObserverOwner is gone, and
  // MyObserver is removed.
  impl.DoneLoadEvent();
}

```

&nbsp;

-   Goal: any `Notify` call will not invoke a method on a destroyed observer
    -   `Notify` implementation dynamically ensures it does not invoke methods
        on observers if they have been "removed", whether or not they have
        been erased from `observers_`.
    -   Relies on the `CheckedObserverAdaptor` continuing to exist even if the
        observer is destroyed.
-   An idea: If AddObserver returns a witnessing object with a place of the
    Observer internally. (A pointer to the observer). And RemoveObserver
    consumes this witnessing object. Then the Observer can’t be destroyed before
    removing it, because destroying this witnessing object would try to use an
    invalidated pointer to the Observer.
    -   Relies on the witnessing object to not be leaked.
-   An idea: The pointers in the ObserverList should be WeakPointers that wrap
    the observer, and know if it’s destroyed.
    -   Perhaps we can define a `WeakPointer` that has a safe API
    -   Relies on the `WeakPointer` having a place set that it returns
        pointers to, and invalidates, but is itself not invalidated, like RC.

&nbsp;

```carbon
class C {
  fn Get(ref self) -> WeakPointer(^self) { return self.factory.GetWeakPointer(); }

  // Because it's the last field and C is final, it's destroyed before
  // self and any of self's fields!
  var factory: WeakPointerFactory(^self) = ??unsafe .Make(ref self)??
}
```

-   Have an implicit cast from `WeakPointer(^A)` to `WeakPointer(^B)` if
    `^A <= ^B`.
-   Safety relies on correct notification to the `WeakPointer` object that the
    pointer can no longer be used. This relies on `factory` being the last
    field, which also requires that no derived class adds a field afterward.
-   Can add an assert that elements of the observer list are either removed or
    the `WeakPointer` is still valid.
    -   Ultimately a dynamic check of a dynamic invariant that we can't
        statically prove.

&nbsp;
