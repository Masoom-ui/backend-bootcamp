# 🔴 Advanced — JavaScript Patterns & Performance

> **Difficulty:** Advanced | **Time:** 3–4 hours | **Goal:** Deep JavaScript — prototypes, event patterns, performance optimization, modules, and memory management

---

## Table of Contents

1. [Prototypes and the Prototype Chain](#1-prototypes-and-the-prototype-chain)
2. [Event Bubbling, Capturing, and Delegation](#2-event-bubbling-capturing-and-delegation)
3. [Debouncing — Implementation from Scratch](#3-debouncing--implementation-from-scratch)
4. [Throttling — Implementation from Scratch](#4-throttling--implementation-from-scratch)
5. [JavaScript Modules — import/export](#5-javascript-modules--importexport)
6. [WeakMap, WeakSet, WeakRef — Memory Management](#6-weakmap-weakset-weakref--memory-management)
7. [Generators and Iterators](#7-generators-and-iterators)
8. [Proxy and Reflect](#8-proxy-and-reflect)
9. [Memory Leaks and How to Avoid Them](#9-memory-leaks-and-how-to-avoid-them)
10. [Web Workers Overview](#10-web-workers-overview)
11. [Try It Yourself Exercises](#11-try-it-yourself-exercises)

---

## 1. Prototypes and the Prototype Chain

Every JavaScript object has a hidden `[[Prototype]]` property — a reference to another object. This chain of prototypes is how JavaScript implements inheritance.

```
myObject
│  (own properties)
│  name: "Jane"
│  age: 28
│
└─ [[Prototype]] → Object.prototype
                    │  (shared methods)
                    │  toString()
                    │  hasOwnProperty()
                    │  valueOf()
                    │
                    └─ [[Prototype]] → null (end of chain)
```

```javascript
// When you access a property:
// 1. Check the object itself
// 2. Check object's prototype
// 3. Check prototype's prototype
// ... until null is reached

const jane = {
  name: "Jane",
  greet() { return `Hello, I'm ${this.name}`; }
};

console.log(jane.name);          // Found on jane itself: "Jane"
console.log(jane.greet());       // Found on jane itself: "Hello, I'm Jane"
console.log(jane.toString());    // Not on jane → found on Object.prototype: "[object Object]"
console.log(jane.nonexistent);   // Not anywhere → undefined

// View prototype:
console.log(Object.getPrototypeOf(jane) === Object.prototype); // Output: true

// ===== CONSTRUCTOR FUNCTIONS (pre-class syntax) =====

function Person(name, age) {
  this.name = name;  // Own properties
  this.age = age;
}

// Methods on prototype are SHARED between all instances (memory efficient)
Person.prototype.greet = function() {
  return `Hi, I'm ${this.name}`;
};

Person.prototype.isAdult = function() {
  return this.age >= 18;
};

const alice = new Person("Alice", 25);
const bob = new Person("Bob", 17);

console.log(alice.greet());   // Output: Hi, I'm Alice
console.log(bob.isAdult());   // Output: false

// Both instances share the same greet function (not copied per instance)
console.log(alice.greet === bob.greet); // Output: true

// ===== CLASS SYNTAX (ES6 — sugar over prototypes) =====

class Animal {
  constructor(name, species) {
    this.name = name;
    this.species = species;
  }

  // Goes on Animal.prototype
  speak() {
    return `${this.name} makes a sound.`;
  }

  toString() {
    return `[${this.species}: ${this.name}]`;
  }

  // Static method — called on the class, not instances
  static create(name, species) {
    return new Animal(name, species);
  }
}

class Dog extends Animal {
  constructor(name) {
    super(name, "Canis lupus familiaris"); // Call parent constructor
    this.tricks = [];
  }

  // Overrides Animal.prototype.speak
  speak() {
    return `${this.name} barks: Woof!`;
  }

  learn(trick) {
    this.tricks.push(trick);
    return this; // Enable chaining
  }
}

/*
Prototype chain for fido:
fido
  └─ [[Prototype]] → Dog.prototype
                       └─ [[Prototype]] → Animal.prototype
                                            └─ [[Prototype]] → Object.prototype
                                                                 └─ null
*/

const fido = new Dog("Fido");
console.log(fido.speak());     // Output: Fido barks: Woof!
console.log(fido.toString());  // Output: [Canis lupus familiaris: Fido] (from Animal)
fido.learn("sit").learn("shake");
console.log(fido.tricks);      // Output: ["sit", "shake"]

console.log(fido instanceof Dog);    // Output: true
console.log(fido instanceof Animal); // Output: true (inheritance chain)
console.log(fido instanceof Object); // Output: true (all objects)
```

---

## 2. Event Bubbling, Capturing, and Delegation

### Event Propagation Phases

When you click on a nested element, the event travels through three phases:

```
┌──────────────────────────────────────────┐
│ Document                                 │
│ ┌────────────────────────────────────┐   │
│ │ <html>                             │   │  Phase 1: CAPTURING
│ │ ┌────────────────────────────────┐ │   │  (event travels DOWN from document)
│ │ │ <body>                         │ │   │
│ │ │ ┌────────────────────────────┐ │ │   │
│ │ │ │ <div class="card">         │ │ │   │
│ │ │ │ ┌────────────────────────┐ │ │ │   │  Phase 2: TARGET
│ │ │ │ │ <button> ← YOU CLICKED │ │ │ │   │  (element that was clicked)
│ │ │ │ └────────────────────────┘ │ │ │   │
│ │ │ └────────────────────────────┘ │ │   │  Phase 3: BUBBLING
│ │ └────────────────────────────────┘ │   │  (event travels UP from target)
│ └────────────────────────────────────┘   │
└──────────────────────────────────────────┘
```

### Bubbling

```javascript
document.getElementById("outer").addEventListener("click", () => {
  console.log("Outer div clicked");
});

document.getElementById("inner").addEventListener("click", () => {
  console.log("Inner div clicked");
});

document.getElementById("button").addEventListener("click", () => {
  console.log("Button clicked");
});

// When you click the button, output:
// Button clicked   ← target phase
// Inner div clicked ← bubbling up
// Outer div clicked ← bubbling up

// Stop bubbling with stopPropagation():
document.getElementById("button").addEventListener("click", (e) => {
  e.stopPropagation(); // Stop event from bubbling up
  console.log("Button clicked (won't bubble)");
});
```

### Event Delegation — The Important Pattern

Instead of adding a listener to every item, add ONE listener to the parent and check which child was clicked.

```html
<ul id="todo-list">
  <li data-id="1">
    <span>Buy groceries</span>
    <button class="btn-complete">✓</button>
    <button class="btn-delete">✕</button>
  </li>
  <li data-id="2">
    <span>Write documentation</span>
    <button class="btn-complete">✓</button>
    <button class="btn-delete">✕</button>
  </li>
  <!-- 100 more items... -->
</ul>
```

```javascript
// ❌ Naive approach: add listener to each button
// For 100 items × 2 buttons = 200 event listeners!
document.querySelectorAll(".btn-delete").forEach(btn => {
  btn.addEventListener("click", handleDelete);
});
// Problem: if you add new items dynamically, they won't have listeners

// ✅ Event delegation: ONE listener on the parent
const todoList = document.getElementById("todo-list");

todoList.addEventListener("click", (event) => {
  // event.target = the actual element that was clicked
  const target = event.target;

  // Complete button
  if (target.classList.contains("btn-complete")) {
    const listItem = target.closest("li"); // Find nearest li ancestor
    const id = listItem.dataset.id;
    markComplete(id);
    listItem.classList.add("completed");
  }

  // Delete button
  if (target.classList.contains("btn-delete")) {
    const listItem = target.closest("li");
    const id = listItem.dataset.id;
    deleteItem(id);
    listItem.remove(); // Remove from DOM
  }

  // Click on the span (item text)
  if (target.tagName === "SPAN") {
    const listItem = target.closest("li");
    listItem.classList.toggle("expanded");
  }
});

// Works for dynamically added items too!
function addTodoItem(text, id) {
  const li = document.createElement("li");
  li.dataset.id = id;
  li.innerHTML = `
    <span>${text}</span>
    <button class="btn-complete">✓</button>
    <button class="btn-delete">✕</button>
  `;
  todoList.appendChild(li); // The parent listener handles it automatically
}

addTodoItem("New item", 101); // Works without adding any new event listeners
```

### Capturing Phase

```javascript
// Third parameter: useCapture (default false = bubbling)
element.addEventListener("click", handler, false); // Bubbling (default)
element.addEventListener("click", handler, true);  // Capturing

// Or with options object:
element.addEventListener("click", handler, {
  capture: false,  // Phase: false=bubbling, true=capturing
  once: true,      // Automatically remove after first fire
  passive: true    // Promise not to call preventDefault() (improves scroll perf)
});
```

---

## 3. Debouncing — Implementation from Scratch

**Debouncing** delays the execution of a function until a certain time has passed since the last invocation. If invoked again before the delay, the timer resets.

**Use case:** Search input — don't send API request on every keystroke, only after user stops typing.

```
Without debounce (user types "react"):
r → API call
re → API call
rea → API call
reac → API call
react → API call
         5 API calls in < 500ms

With debounce (500ms):
r → starts timer
e → reset timer (r timer cancelled)
a → reset timer
c → reset timer
t → reset timer
[500ms pass, no more input]
     → API call: "react"
         1 API call!
```

### Implementation

```javascript
function debounce(fn, delay) {
  let timerId = null; // Closed over by returned function

  return function debounced(...args) {
    // Cancel previous timer if called again before delay
    if (timerId) {
      clearTimeout(timerId);
    }

    // Set new timer
    timerId = setTimeout(() => {
      fn.apply(this, args); // Call original function with correct context
      timerId = null;
    }, delay);
  };
}

// Usage:
const searchInput = document.getElementById("search");

async function searchUsers(query) {
  console.log(`Searching for: "${query}"`);
  const response = await fetch(`/api/users?q=${encodeURIComponent(query)}`);
  const data = await response.json();
  displayResults(data);
}

// Create debounced version (500ms delay)
const debouncedSearch = debounce(searchUsers, 500);

searchInput.addEventListener("input", (e) => {
  debouncedSearch(e.target.value); // Fires debounced function
});

// ===== ADVANCED DEBOUNCE with immediate option =====
function debounceAdvanced(fn, delay, immediate = false) {
  let timerId = null;

  return function(...args) {
    const callNow = immediate && !timerId;

    clearTimeout(timerId);

    timerId = setTimeout(() => {
      timerId = null;
      if (!immediate) fn.apply(this, args);
    }, delay);

    if (callNow) fn.apply(this, args);
  };
}

// immediate=true: fire on LEADING edge (first call) not trailing
const handleButtonClick = debounceAdvanced(submitForm, 1000, true);
// First click fires immediately, subsequent clicks within 1s are ignored
```

---

## 4. Throttling — Implementation from Scratch

**Throttling** ensures a function runs at most once per specified time interval. Unlike debounce, it guarantees regular calls.

**Use case:** Scroll handler — update UI at most 60 times per second, not 1000+ times.

```
Without throttle (scroll event fires ~100 times/second):
scroll → handler
scroll → handler
scroll → handler
...100 calls in 1 second

With throttle (1 call per 100ms):
scroll → handler
scroll → (throttled, skip)
scroll → (throttled, skip)
[100ms pass]
scroll → handler
scroll → (throttled, skip)
...10 calls in 1 second ✅
```

### Implementation

```javascript
function throttle(fn, interval) {
  let lastCallTime = 0;

  return function throttled(...args) {
    const now = Date.now();

    if (now - lastCallTime >= interval) {
      lastCallTime = now;
      fn.apply(this, args);
    }
    // If called too soon, silently skip
  };
}

// Usage:
function updateScrollIndicator() {
  const scrollPercent = Math.round(
    (window.scrollY / (document.body.scrollHeight - window.innerHeight)) * 100
  );
  document.getElementById("scroll-indicator").style.width = `${scrollPercent}%`;
}

const throttledScroll = throttle(updateScrollIndicator, 16); // ~60fps
window.addEventListener("scroll", throttledScroll);

// ===== THROTTLE WITH TRAILING CALL =====
// Ensures the last call in a burst always executes
function throttleTrailing(fn, interval) {
  let lastCallTime = 0;
  let trailingTimer = null;

  return function(...args) {
    const now = Date.now();
    const remaining = interval - (now - lastCallTime);

    if (remaining <= 0) {
      clearTimeout(trailingTimer);
      trailingTimer = null;
      lastCallTime = now;
      fn.apply(this, args);
    } else {
      clearTimeout(trailingTimer);
      trailingTimer = setTimeout(() => {
        lastCallTime = Date.now();
        trailingTimer = null;
        fn.apply(this, args);
      }, remaining);
    }
  };
}
```

### Debounce vs Throttle Comparison

| | Debounce | Throttle |
|---|---|---|
| Fires | After inactivity period | At regular intervals |
| Use case | Search, form validation, resize handler | Scroll, drag, rate limiting API |
| What happens to "extra" calls | Reset the timer | Silent drop |
| Guarantees the last call fires? | Yes (after delay) | Not necessarily |
| Call pattern | `XXXXXX....call` | `call.X.call.X.call` |

---

## 5. JavaScript Modules — import/export (ES Modules)

ES Modules (ESM) is the official JavaScript module system. In browsers, add `type="module"` to your script tag.

### Named Exports

```javascript
// ===== math.js =====
// Named exports — export multiple things
export function add(a, b) { return a + b; }
export function subtract(a, b) { return a - b; }
export function multiply(a, b) { return a * b; }
export const PI = 3.14159265358979;

export class Vector {
  constructor(x, y) { this.x = x; this.y = y; }
  add(other) { return new Vector(this.x + other.x, this.y + other.y); }
  magnitude() { return Math.sqrt(this.x ** 2 + this.y ** 2); }
}

// ===== main.js =====
// Named imports — pick what you need
import { add, multiply, PI } from "./math.js";
console.log(add(2, 3));     // Output: 5
console.log(PI);            // Output: 3.14159...

// Rename on import
import { add as sum, Vector as Vec } from "./math.js";
console.log(sum(1, 2));     // Output: 3

// Import everything as namespace
import * as Math from "./math.js";
console.log(Math.add(2, 3));    // Output: 5
console.log(Math.PI);            // Output: 3.14159...
```

### Default Export

```javascript
// ===== ApiClient.js =====
// Default export — each module can have ONE
class ApiClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
  }
  // ...methods
}

export default ApiClient;

// Can also export default inline:
export default class ApiClient { ... }
export default function handler() { ... }
export default { key: "value" }; // Object

// ===== main.js =====
// Default import — name can be anything you want
import ApiClient from "./ApiClient.js";
import Client from "./ApiClient.js";     // Same thing, different name
import MyApiClient from "./ApiClient.js"; // Also valid

const api = new ApiClient("http://localhost:8000");
```

### Mixed Exports

```javascript
// ===== userService.js =====
// Default + named exports in same file
const BASE_URL = "/api/users";

export async function getUser(id) {
  const r = await fetch(`${BASE_URL}/${id}`);
  return r.json();
}

export async function createUser(data) {
  const r = await fetch(BASE_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });
  return r.json();
}

// Default export: the most important thing from this module
export default { getUser, createUser };

// ===== main.js =====
import UserService, { getUser, createUser } from "./userService.js";
```

### Re-exports (Barrel Files)

```javascript
// ===== services/index.js (barrel file — re-exports everything) =====
export { default as UserService } from "./userService.js";
export { default as AuthService } from "./authService.js";
export { default as ProjectService } from "./projectService.js";
export * from "./utils.js";

// ===== main.js =====
// Import from barrel — clean, one import for the whole services module
import { UserService, AuthService, ProjectService } from "./services/index.js";
```

### Dynamic Imports

```javascript
// Import at runtime (lazy loading — only load when needed)
async function loadAnalytics() {
  // Module is only downloaded when this function is called
  const { init, track } = await import("./analytics.js");
  init();
  return track;
}

// Code splitting in React:
const HeavyChart = React.lazy(() => import("./components/HeavyChart.jsx"));
```

---

## 6. WeakMap, WeakSet, WeakRef — Memory Management

These data structures hold **weak references** — they don't prevent garbage collection.

### WeakMap

A `WeakMap` is a Map where:
- Keys must be objects (not primitives)
- Keys are weakly held — if the object is garbage collected, its entry is automatically removed
- Not iterable (you can't list all entries — they might disappear any time)

```javascript
const userCache = new WeakMap();

function getUserData(userObject) {
  if (userCache.has(userObject)) {
    return userCache.get(userObject); // Cache hit
  }

  const data = { /* computed data */ };
  userCache.set(userObject, data);
  return data;
}

// When userObject is garbage collected, cache entry disappears automatically
// No memory leak!

// ===== PRACTICAL USE CASE: Private data for objects =====
const _private = new WeakMap();

class BankAccount {
  constructor(owner, balance) {
    // Store private data associated with 'this' object
    _private.set(this, { balance, transactions: [] });
    this.owner = owner;
  }

  deposit(amount) {
    const priv = _private.get(this);
    priv.balance += amount;
    priv.transactions.push({ type: "deposit", amount, date: new Date() });
  }

  getBalance() {
    return _private.get(this).balance;
  }
}

const account = new BankAccount("Jane", 1000);
account.deposit(500);
console.log(account.getBalance()); // Output: 1500
console.log(account._private);     // Output: undefined (truly private)
```

### WeakSet

Like Set, but holds weak references to objects:

```javascript
const processedElements = new WeakSet();

function processElement(element) {
  if (processedElements.has(element)) {
    console.log("Already processed");
    return;
  }
  // Do processing...
  processedElements.add(element);
  // When element is removed from DOM and GC'd, WeakSet cleans up automatically
}

// Tracking event listeners to avoid duplicates:
const listenersAttached = new WeakSet();

function ensureClickHandler(button) {
  if (listenersAttached.has(button)) return;
  button.addEventListener("click", handleClick);
  listenersAttached.add(button);
}
```

### WeakRef

A `WeakRef` holds a weak reference to an object. You can check if it's still alive and get it if it is:

```javascript
class ExpensiveResource {
  constructor(id) {
    this.id = id;
    this.data = new Array(1000).fill(0); // Big data
  }
  compute() { return this.data.reduce((a, b) => a + b, 0); }
}

const cache = new Map(); // Strong references — might leak
const weakCache = new Map(); // Map to WeakRefs

function getCachedResource(id) {
  const weakRef = weakCache.get(id);

  if (weakRef) {
    const resource = weakRef.deref(); // Get the object (may be null if GC'd)
    if (resource) {
      console.log("Cache hit");
      return resource;
    }
  }

  console.log("Cache miss — creating new resource");
  const resource = new ExpensiveResource(id);
  weakCache.set(id, new WeakRef(resource));
  return resource;
}

// FinalizationRegistry: run cleanup when object is GC'd
const registry = new FinalizationRegistry((id) => {
  console.log(`Resource ${id} was garbage collected — cleaning up`);
  weakCache.delete(id);
});

function createAndRegister(id) {
  const resource = new ExpensiveResource(id);
  registry.register(resource, id); // Register for cleanup notification
  return resource;
}
```

---

## 7. Generators and Iterators

**Generators** are functions that can pause and resume execution, yielding values one at a time.

```javascript
// Generator function: defined with function*
function* counter(start = 0, end = Infinity) {
  let current = start;
  while (current <= end) {
    yield current; // Pause here, return current value
    current++;     // Resumehere on next call
  }
}

// Create generator (doesn't run yet)
const gen = counter(1, 5);

console.log(gen.next()); // Output: { value: 1, done: false }
console.log(gen.next()); // Output: { value: 2, done: false }
console.log(gen.next()); // Output: { value: 3, done: false }
console.log(gen.next()); // Output: { value: 4, done: false }
console.log(gen.next()); // Output: { value: 5, done: false }
console.log(gen.next()); // Output: { value: undefined, done: true }

// Generators are iterable — use with for...of:
for (const num of counter(1, 5)) {
  console.log(num); // 1, 2, 3, 4, 5
}

// ===== PRACTICAL: Infinite ID generator =====
function* idGenerator(prefix = "id") {
  let n = 1;
  while (true) {
    yield `${prefix}_${String(n++).padStart(6, "0")}`;
  }
}

const makeId = idGenerator("usr");
console.log(makeId.next().value); // Output: usr_000001
console.log(makeId.next().value); // Output: usr_000002

// ===== PRACTICAL: Pagination =====
async function* paginate(url, pageSize = 20) {
  let page = 1;
  let hasMore = true;

  while (hasMore) {
    const response = await fetch(`${url}?page=${page}&limit=${pageSize}`);
    const data = await response.json();

    yield data.items; // Yield one page at a time

    hasMore = data.items.length === pageSize;
    page++;
  }
}

// Usage: iterate pages without loading all at once
for await (const page of paginate("/api/users", 20)) {
  processPage(page);
}
```

---

## 8. Proxy and Reflect

**Proxy** lets you intercept and customize fundamental operations on objects (property access, assignment, function calls, etc.).

```javascript
// ===== VALIDATION PROXY =====
function createValidatedObject(schema) {
  return new Proxy({}, {
    set(target, key, value) {
      if (schema[key]) {
        const { type, min, max, required } = schema[key];
        if (typeof value !== type) {
          throw new TypeError(`${key} must be of type ${type}`);
        }
        if (type === "number") {
          if (min !== undefined && value < min) throw new RangeError(`${key} must be >= ${min}`);
          if (max !== undefined && value > max) throw new RangeError(`${key} must be <= ${max}`);
        }
      }
      target[key] = value;
      return true;
    },
    get(target, key) {
      if (!(key in target) && schema[key]?.required) {
        throw new Error(`${key} is required but not set`);
      }
      return target[key];
    }
  });
}

const user = createValidatedObject({
  name: { type: "string", required: true },
  age:  { type: "number", min: 0, max: 150, required: true }
});

user.name = "Jane"; // ✅ Works
user.age = 28;      // ✅ Works
// user.age = -5;   // ❌ RangeError: age must be >= 0
// user.name = 42;  // ❌ TypeError: name must be of type string

// ===== LOGGING PROXY =====
function createLoggingProxy(obj, label) {
  return new Proxy(obj, {
    get(target, key) {
      const value = Reflect.get(target, key);
      if (typeof value === "function") {
        return function(...args) {
          console.log(`[${label}] ${key}(${args.map(a => JSON.stringify(a)).join(", ")})`);
          const result = value.apply(target, args);
          console.log(`[${label}] ${key} returned:`, result);
          return result;
        };
      }
      console.log(`[${label}] GET ${key}:`, value);
      return value;
    },
    set(target, key, value) {
      console.log(`[${label}] SET ${key}:`, value);
      return Reflect.set(target, key, value);
    }
  });
}

const loggedArray = createLoggingProxy([], "array");
loggedArray.push(1, 2, 3);
// [array] push(1, 2, 3) called
// [array] push returned: 3
```

---

## 9. Memory Leaks and How to Avoid Them

A **memory leak** occurs when memory that's no longer needed isn't released. In JavaScript, this usually means objects that can't be garbage collected because something still references them.

### Common Memory Leaks

```javascript
// ===== LEAK 1: Forgotten event listeners =====
class ComponentWithLeak {
  constructor() {
    // ❌ This handler captures 'this' (the component)
    // If handleResize is anonymous, you can't remove it later
    window.addEventListener("resize", this.handleResize.bind(this));
  }

  handleResize() {
    console.log("resize");
  }

  // No cleanup! window still holds reference to this component
  destroy() {} // ← this should remove the listener
}

class ComponentFixed {
  constructor() {
    // ✅ Store reference so we can remove it
    this.boundHandleResize = this.handleResize.bind(this);
    window.addEventListener("resize", this.boundHandleResize);
  }

  handleResize() { console.log("resize"); }

  destroy() {
    // ✅ Remove listener in cleanup
    window.removeEventListener("resize", this.boundHandleResize);
  }
}

// ===== LEAK 2: Detached DOM nodes =====
let detachedTree = null;

function createLeak() {
  const tree = document.createElement("div");
  tree.innerHTML = "<span>Data</span>".repeat(10000);
  detachedTree = tree; // ❌ Variable holds reference to removed DOM tree
  document.body.appendChild(tree);
  document.body.removeChild(tree);
  // tree removed from DOM but still referenced by detachedTree
}

// ✅ Fix:
function cleanupDetachedTree() {
  detachedTree = null; // Release the reference
}

// ===== LEAK 3: Closures capturing large objects =====
function createHandler() {
  const hugeData = new Array(1_000_000).fill("data"); // 8MB

  return function handler(e) {
    // ❌ handler closes over hugeData even if it never uses it
    console.log("clicked");
  };
}

function createHandlerFixed() {
  const hugeData = new Array(1_000_000).fill("data");

  // Use what you need from hugeData, then let it go
  const summary = hugeData.length; // Extract only what's needed

  // Now hugeData can be GC'd, handler only captures 'summary'
  return function handler(e) {
    console.log(`clicked, data length was: ${summary}`);
  };
}

// ===== LEAK 4: Timers and intervals =====
class PollingComponent {
  constructor(url) {
    this.url = url;
    // ❌ If this component is destroyed, interval keeps running
    this.interval = setInterval(() => this.poll(), 5000);
  }

  async poll() {
    const data = await fetch(this.url).then(r => r.json());
    this.data = data;
  }

  destroy() {
    // ✅ Always clear intervals when component is removed
    clearInterval(this.interval);
  }
}

// ===== LEAK 5: Unbounded caches =====
const cache = new Map(); // ❌ Will grow forever

function getCachedData(key) {
  if (cache.has(key)) return cache.get(key);
  const data = computeExpensiveData(key);
  cache.set(key, data); // Always adds, never removes
  return data;
}

// ✅ LRU Cache with size limit:
class LRUCache {
  constructor(maxSize) {
    this.cache = new Map();
    this.maxSize = maxSize;
  }

  get(key) {
    if (!this.cache.has(key)) return null;
    // Move to end (most recently used)
    const value = this.cache.get(key);
    this.cache.delete(key);
    this.cache.set(key, value);
    return value;
  }

  set(key, value) {
    if (this.cache.has(key)) this.cache.delete(key);
    if (this.cache.size >= this.maxSize) {
      // Delete least recently used (first item in Map)
      this.cache.delete(this.cache.keys().next().value);
    }
    this.cache.set(key, value);
  }
}
```

---

## 10. Web Workers Overview

**Web Workers** run JavaScript on a background thread, separate from the main thread. This prevents expensive computations from blocking the UI.

```
Main Thread                     Worker Thread
────────────────────────────────────────────────
DOM access: ✅                  DOM access: ❌
UI interactions: ✅             Network requests: ✅
Light computation: ✅           Heavy computation: ✅
Heavy computation: ❌ (blocks UI) postMessage: ✅
postMessage: ✅
```

```javascript
// ===== main.js =====
const worker = new Worker("/worker.js");

// Send data to worker
worker.postMessage({
  type: "COMPUTE",
  data: { numbers: [1, 2, 3, ..., 10_000_000] }
});

// Receive results from worker
worker.addEventListener("message", (event) => {
  console.log("Worker result:", event.data);
  document.getElementById("result").textContent = event.data.sum;
});

worker.addEventListener("error", (error) => {
  console.error("Worker error:", error.message);
});

// Terminate worker when done
function cleanup() {
  worker.terminate();
}

// ===== worker.js =====
// No access to DOM or window (except for some APIs)
self.addEventListener("message", (event) => {
  const { type, data } = event.data;

  if (type === "COMPUTE") {
    // This runs on a separate thread — main thread UI stays responsive
    const sum = data.numbers.reduce((a, b) => a + b, 0);
    const average = sum / data.numbers.length;
    const max = Math.max(...data.numbers);
    const min = Math.min(...data.numbers);

    // Send result back to main thread
    self.postMessage({ sum, average, max, min });
  }
});
```

---

## 11. Try It Yourself Exercises

### Exercise 1 — Prototype Chain
Create an `EventEmitter` class from scratch using prototype-based inheritance with:
- `on(event, handler)` — register handler
- `off(event, handler)` — remove handler
- `emit(event, ...args)` — call all handlers for event
- `once(event, handler)` — handler fires once then auto-removes

### Exercise 2 — Event Delegation in Action
Build a dynamic todo list with:
- Add items via an input + button
- Each item has: checkbox (toggle complete), edit button (inline edit), delete button
- Use event delegation — only ONE event listener on the list container
- Items added dynamically must work without adding new listeners

### Exercise 3 — Build Real Debounce/Throttle
Implement `debounce` with a `cancel()` method that cancels pending invocations, and `flush()` that immediately invokes the pending call.

### Exercise 4 — Proxy Validation
Build a `createStore(schema)` function that returns a proxy-based observable store:
- Validates types and constraints on set
- Emits a "change" event when any property changes
- Supports `subscribe(key, handler)` to watch specific keys

### Exercise 5 — Memory Leak Hunt
Given this code, identify all memory leaks and fix them:
```javascript
class Dashboard {
  constructor(userId) {
    this.userId = userId;
    this.data = null;
    window.addEventListener("resize", this.onResize);
    document.addEventListener("click", this.onClick);
    this.pollInterval = setInterval(() => {
      fetch(`/api/users/${this.userId}/stats`)
        .then(r => r.json())
        .then(data => this.data = data);
    }, 1000);
  }

  onResize() { console.log("resize"); }
  onClick(e) { console.log("click", e.target); }
  destroy() {} // <-- fix this
}
```

---

*This completes the JavaScript module. Continue to [Module 04 — React](../module-04-react/README.md)*
