# 🟢 Easy — JavaScript Basics

> **Difficulty:** Easy | **Time:** 3–4 hours | **Goal:** Learn variables, data types, functions, objects, arrays, and control flow with many examples

> 💡 **How to follow along:** Open your browser's DevTools Console (F12) and type these examples as you read them. The `// Output:` comments show what you'll see.

---

## Table of Contents

1. [Variables — var, let, const](#1-variables--var-let-const)
2. [Data Types](#2-data-types)
3. [Functions — Three Ways to Write Them](#3-functions--three-ways-to-write-them)
4. [Objects](#4-objects)
5. [Arrays](#5-arrays)
6. [Template Literals](#6-template-literals)
7. [Destructuring](#7-destructuring)
8. [Spread and Rest Operators](#8-spread-and-rest-operators)
9. [Control Flow](#9-control-flow)
10. [Loops](#10-loops)
11. [Type Checking — typeof and instanceof](#11-type-checking--typeof-and-instanceof)
12. [Try It Yourself Exercises](#12-try-it-yourself-exercises)

---

## 1. Variables — var, let, const

JavaScript has three ways to declare variables. Knowing the differences is critical.

### const — Use by default (90% of the time)

```javascript
// const: value cannot be reassigned
const name = "Jane Doe";
const age = 28;
const PI = 3.14159;

// ❌ This throws an error:
name = "Bob"; // TypeError: Assignment to constant variable

// ✅ BUT: for objects and arrays, the REFERENCE is constant, not the content
const user = { name: "Jane", age: 28 };
user.age = 29;        // ✅ Works — modifying object's property
user.email = "jane@example.com"; // ✅ Works — adding new property
user = {};            // ❌ Error — can't reassign user to a new object

const numbers = [1, 2, 3];
numbers.push(4);      // ✅ Works — modifying array
numbers = [5, 6, 7];  // ❌ Error — can't reassign

console.log(user.age);     // Output: 29
console.log(numbers);      // Output: [1, 2, 3, 4]
```

### let — Use when value needs to change

```javascript
// let: value can be reassigned, block-scoped
let count = 0;
count = 1;    // ✅ Works
count += 1;   // ✅ Works (count is now 2)
count++;      // ✅ Works (count is now 3)

console.log(count); // Output: 3

// Block scoping: variable only exists within its {}
{
  let blockVar = "I'm inside a block";
  console.log(blockVar); // Output: I'm inside a block
}
// console.log(blockVar); // ❌ ReferenceError: blockVar is not defined

// Common use: loop counter
for (let i = 0; i < 3; i++) {
  console.log(i); // 0, 1, 2
}
// console.log(i); // ❌ ReferenceError
```

### var — Avoid in modern JavaScript

```javascript
// var: function-scoped (not block-scoped), has hoisting issues
var x = 10;
var x = 20;  // ✅ Redeclaring var is allowed (confusing bug source)
console.log(x); // Output: 20

// Hoisting: var declarations are "hoisted" to top of function
console.log(y); // Output: undefined (not an error!)
var y = 5;
console.log(y); // Output: 5

// The above code behaves as if written:
// var y;
// console.log(y); // undefined
// y = 5;
// console.log(y); // 5

// Block scoping doesn't apply to var:
{
  var leaked = "I escape the block!";
}
console.log(leaked); // Output: I escape the block! 😱
// This is a bug. Use let instead.

// Function scoping DOES apply:
function myFunc() {
  var local = "I'm local";
}
// console.log(local); // ❌ ReferenceError
```

### Quick Decision Guide

```
Need this value to change?
  NO  → const  (default choice)
  YES → let
  
Using someone else's old code? → might see var (it works, just avoid writing it yourself)
```

---

## 2. Data Types

JavaScript has 8 data types. The first 7 are **primitives** (immutable values). The 8th is **object**.

```javascript
// ===== 1. STRING =====
const firstName = "Jane";
const lastName = 'Doe';        // Single or double quotes
const template = `Hello ${firstName}`; // Template literal (backtick)
const multiline = `
  Line 1
  Line 2
`;

console.log(typeof firstName);  // Output: "string"
console.log(firstName.length);  // Output: 4
console.log(firstName.toUpperCase()); // Output: "JANE"
console.log(firstName[0]);      // Output: "J"
console.log("hello".includes("ell")); // Output: true
console.log("  hello  ".trim()); // Output: "hello"
console.log("a,b,c".split(","));  // Output: ["a", "b", "c"]
console.log("hello".replace("l", "r")); // Output: "herlo" (first match)
console.log("hello".replaceAll("l", "r")); // Output: "herro" (all matches)
console.log("hello".startsWith("he")); // Output: true
console.log("hello".endsWith("lo"));   // Output: true
console.log("abc".padStart(5, "0")); // Output: "00abc"
console.log("abc".padEnd(5, "-"));   // Output: "abc--"

// ===== 2. NUMBER =====
const price = 29.99;
const quantity = 5;
const negative = -10;
const bigNum = 1_000_000;  // Underscores for readability (ES2021)

console.log(typeof price);    // Output: "number"
console.log(10 / 3);          // Output: 3.3333333333333335
console.log(10 % 3);          // Output: 1 (remainder/modulo)
console.log(2 ** 10);         // Output: 1024 (exponent)
console.log(Math.floor(3.7)); // Output: 3
console.log(Math.ceil(3.2));  // Output: 4
console.log(Math.round(3.5)); // Output: 4
console.log(Math.abs(-5));    // Output: 5
console.log(Math.max(1, 5, 3)); // Output: 5
console.log(Math.min(1, 5, 3)); // Output: 1
console.log(Math.random());   // Output: 0.xxxx (random 0–1)
console.log(Number("42"));    // Output: 42 (string to number)
console.log(parseInt("42px")); // Output: 42 (parse int from string)
console.log(parseFloat("3.14abc")); // Output: 3.14
console.log(NaN);             // Output: NaN (Not a Number)
console.log(isNaN("hello"));  // Output: true
console.log(isNaN(42));       // Output: false
console.log(Infinity);        // Output: Infinity
console.log(10 / 0);          // Output: Infinity
console.log((3.14159).toFixed(2)); // Output: "3.14"

// ===== 3. BOOLEAN =====
const isLoggedIn = true;
const isAdmin = false;

console.log(typeof isLoggedIn); // Output: "boolean"
console.log(!isLoggedIn);       // Output: false (NOT)
console.log(true && false);     // Output: false (AND)
console.log(true || false);     // Output: true (OR)

// Truthy and falsy values:
// FALSY: false, 0, "", null, undefined, NaN
// TRUTHY: everything else
console.log(Boolean(0));         // Output: false
console.log(Boolean(""));        // Output: false
console.log(Boolean(null));      // Output: false
console.log(Boolean(undefined)); // Output: false
console.log(Boolean(NaN));       // Output: false
console.log(Boolean(1));         // Output: true
console.log(Boolean("hello"));   // Output: true
console.log(Boolean([]));        // Output: true (empty array is truthy!)
console.log(Boolean({}));        // Output: true (empty object is truthy!)

// ===== 4. NULL =====
const selectedUser = null; // Intentional absence of value (you set it)
console.log(typeof null);  // Output: "object" (famous JS bug — it's not an object)
console.log(null == undefined);  // Output: true (loose equality)
console.log(null === undefined); // Output: false (strict equality)

// ===== 5. UNDEFINED =====
let uninitializedVar;       // Not assigned yet
console.log(uninitializedVar); // Output: undefined
console.log(typeof uninitializedVar); // Output: "undefined"

// Common sources of undefined:
// - Variable declared but not assigned
// - Function with no return statement
// - Accessing object property that doesn't exist: {}.missing → undefined
// - Array index out of bounds: [][99] → undefined

// ===== 6. SYMBOL =====
const id = Symbol('unique-id'); // Creates unique identifier
const id2 = Symbol('unique-id');
console.log(id === id2); // Output: false (each Symbol is unique)
// Mainly used as object keys to avoid collisions

// ===== 7. BIGINT =====
const veryLarge = 9007199254740993n; // n suffix makes it BigInt
console.log(typeof veryLarge); // Output: "bigint"
// Used for integers larger than Number.MAX_SAFE_INTEGER

// ===== 8. OBJECT =====
const person = { name: "Jane", age: 28 };
const list = [1, 2, 3];
const today = new Date();
const pattern = /regex/;

console.log(typeof person);  // Output: "object"
console.log(typeof list);    // Output: "object" (arrays are objects)
console.log(typeof today);   // Output: "object"
console.log(typeof null);    // Output: "object" (the famous bug)
console.log(Array.isArray(list));   // Output: true (proper array check)
console.log(Array.isArray(person)); // Output: false
```

---

## 3. Functions — Three Ways to Write Them

```javascript
// ===== WAY 1: FUNCTION DECLARATION =====
// Can be called BEFORE it's defined (hoisted)

greet("Alice"); // ✅ Works! Output: Hello, Alice!

function greet(name) {
  return "Hello, " + name + "!";
}

greet("Bob"); // Output: Hello, Bob!

// With default parameters:
function greetWithDefault(name = "World") {
  return `Hello, ${name}!`;
}
console.log(greetWithDefault());      // Output: Hello, World!
console.log(greetWithDefault("Jane")); // Output: Hello, Jane!

// Multiple parameters:
function add(a, b) {
  return a + b;
}
console.log(add(3, 4)); // Output: 7

// No explicit return → returns undefined:
function logMessage(msg) {
  console.log(msg);
  // implicit: return undefined;
}
const result = logMessage("test"); // Logs: test
console.log(result);               // Output: undefined

// ===== WAY 2: FUNCTION EXPRESSION =====
// Assigned to a variable. Cannot be called before definition.

// greetExpr("Alice"); // ❌ TypeError: greetExpr is not a function

const greetExpr = function(name) {
  return `Hello, ${name}!`;
};

greetExpr("Alice"); // ✅ Output: Hello, Alice!

// Can be anonymous (no name after function keyword):
const double = function(x) { return x * 2; };
console.log(double(5)); // Output: 10

// Or named (useful for stack traces):
const square = function square(x) { return x * x; };
console.log(square(4)); // Output: 16

// ===== WAY 3: ARROW FUNCTION (ES6) =====
// Most concise. Used everywhere in modern JS.
// Key difference: no own 'this' binding (important in classes/React)

const greetArrow = (name) => {
  return `Hello, ${name}!`;
};

// Shorthand: single parameter — no parentheses needed
const greetArrowShort = name => {
  return `Hello, ${name}!`;
};

// Shorthand: single expression — no braces, implicit return
const greetArrowShortest = name => `Hello, ${name}!`;

console.log(greetArrowShortest("Jane")); // Output: Hello, Jane!

// Multiple parameters always need parentheses:
const addArrow = (a, b) => a + b;
console.log(addArrow(3, 4)); // Output: 7

// No parameters:
const sayHello = () => "Hello!";
console.log(sayHello()); // Output: Hello!

// Returning an object literal? Wrap in parentheses:
const createUser = (name, age) => ({
  name: name,
  age: age,
  createdAt: new Date()
});
console.log(createUser("Jane", 28));
// Output: { name: "Jane", age: 28, createdAt: ... }

// Arrow functions with array methods (very common pattern):
const numbers = [1, 2, 3, 4, 5];
const doubled = numbers.map(n => n * 2);    // [2, 4, 6, 8, 10]
const evens = numbers.filter(n => n % 2 === 0); // [2, 4]
const sum = numbers.reduce((acc, n) => acc + n, 0); // 15
console.log(doubled, evens, sum);
```

---

## 4. Objects

Objects store data as **key-value pairs**. They're how you model real-world entities.

```javascript
// ===== CREATING OBJECTS =====

// Object literal (most common)
const user = {
  id: 1,
  firstName: "Jane",
  lastName: "Doe",
  email: "jane@example.com",
  age: 28,
  isAdmin: false,
  address: {                     // Nested object
    street: "123 Main St",
    city: "Austin",
    state: "TX"
  },
  skills: ["Python", "SQL", "Docker"] // Array value
};

// ===== READING PROPERTIES =====
console.log(user.firstName);           // Output: Jane (dot notation)
console.log(user["lastName"]);         // Output: Doe (bracket notation)
console.log(user.address.city);        // Output: Austin (chaining)
console.log(user.skills[0]);           // Output: Python

// Optional chaining: safe access of possibly undefined properties
console.log(user.profile?.avatar);     // Output: undefined (no error)
console.log(user?.profile?.avatar);    // Output: undefined (no error)
// Without optional chaining: user.profile.avatar → TypeError!

// ===== UPDATING PROPERTIES =====
user.age = 29;
user.address.city = "Seattle";
console.log(user.age);           // Output: 29
console.log(user.address.city);  // Output: Seattle

// ===== ADDING PROPERTIES =====
user.phone = "+1 555-1234";
user.preferences = { theme: "dark", language: "en" };
console.log(user.phone); // Output: +1 555-1234

// ===== DELETING PROPERTIES =====
delete user.age;
console.log(user.age); // Output: undefined

// ===== CHECKING IF PROPERTY EXISTS =====
console.log("email" in user);        // Output: true
console.log("age" in user);          // Output: false (we deleted it)
console.log(user.hasOwnProperty("email")); // Output: true

// ===== LISTING PROPERTIES =====
console.log(Object.keys(user));
// Output: ["id", "firstName", "lastName", "email", ...]

console.log(Object.values(user));
// Output: [1, "Jane", "Doe", "jane@example.com", ...]

console.log(Object.entries(user));
// Output: [["id", 1], ["firstName", "Jane"], ...]

// ===== MERGING OBJECTS =====
const defaults = { theme: "light", language: "en", pageSize: 20 };
const userPrefs = { theme: "dark", pageSize: 50 };

// Object.assign (older way)
const merged = Object.assign({}, defaults, userPrefs);
console.log(merged);
// Output: { theme: "dark", language: "en", pageSize: 50 }
// Later properties override earlier ones

// Spread operator (modern way — preferred)
const mergedSpread = { ...defaults, ...userPrefs };
console.log(mergedSpread);
// Same output: { theme: "dark", language: "en", pageSize: 50 }

// ===== SHORTHAND PROPERTY NAMES =====
const name = "Jane";
const age = 28;

// Old way:
const old = { name: name, age: age };

// New way (property name === variable name):
const modern = { name, age };
console.log(modern); // Output: { name: "Jane", age: 28 }

// ===== COMPUTED PROPERTY NAMES =====
const field = "email";
const obj = {
  [field]: "jane@example.com",
  [`${field}_verified`]: true
};
console.log(obj);
// Output: { email: "jane@example.com", email_verified: true }

// ===== METHODS (functions inside objects) =====
const calculator = {
  value: 0,

  add(n) {           // Method shorthand
    this.value += n;
    return this;     // Returning this enables chaining
  },

  subtract: function(n) { // Traditional function
    this.value -= n;
    return this;
  },

  multiply: (n) => {     // ⚠️ Arrow function loses 'this' context
    // this.value here would be undefined
  },

  getResult() {
    return this.value;
  }
};

console.log(
  calculator.add(10).add(5).subtract(3).getResult()
); // Output: 12
```

---

## 5. Arrays

Arrays store ordered lists of values. They're fundamental to JavaScript.

```javascript
// ===== CREATING ARRAYS =====
const fruits = ["apple", "banana", "cherry"];
const mixed = [1, "hello", true, null, { name: "Jane" }]; // Any types
const empty = [];
const fromRange = Array.from({ length: 5 }, (_, i) => i + 1);
console.log(fromRange); // Output: [1, 2, 3, 4, 5]

// ===== ACCESSING ELEMENTS =====
console.log(fruits[0]);   // Output: apple (0-indexed)
console.log(fruits[2]);   // Output: cherry
console.log(fruits[-1]);  // Output: undefined (not negative indexing like Python!)
console.log(fruits.at(-1)); // Output: cherry (ES2022 negative indexing)
console.log(fruits.length); // Output: 3

// ===== MUTATING METHODS (modify original array) =====
const items = [1, 2, 3];

items.push(4);      // Add to end
console.log(items); // Output: [1, 2, 3, 4]

items.pop();        // Remove from end (returns removed item)
console.log(items); // Output: [1, 2, 3]

items.unshift(0);   // Add to beginning
console.log(items); // Output: [0, 1, 2, 3]

items.shift();      // Remove from beginning (returns removed item)
console.log(items); // Output: [1, 2, 3]

items.splice(1, 1);           // Remove 1 element at index 1
console.log(items);           // Output: [1, 3]

items.splice(1, 0, 2);        // Insert 2 at index 1 (remove 0 elements)
console.log(items);           // Output: [1, 2, 3]

items.sort();                  // Sort in place (lexicographic by default!)
console.log([3,1,2].sort());  // Output: [1, 2, 3] (works for single digits)
console.log([10,9,2].sort()); // Output: [10, 2, 9] 😱 (string comparison!)
console.log([10,9,2].sort((a,b) => a - b)); // Output: [2, 9, 10] ✅

items.reverse();               // Reverse in place
console.log([1,2,3].reverse()); // Output: [3, 2, 1]

// ===== NON-MUTATING METHODS (return new array/value) =====
const nums = [1, 2, 3, 4, 5];

// map: transform each element → new array of same length
const doubled = nums.map(n => n * 2);
console.log(doubled); // Output: [2, 4, 6, 8, 10]
console.log(nums);    // Output: [1, 2, 3, 4, 5] (unchanged)

const users = [
  { id: 1, name: "Jane", role: "admin" },
  { id: 2, name: "Bob",  role: "user" },
  { id: 3, name: "Alice", role: "user" },
];
const names = users.map(u => u.name);
console.log(names); // Output: ["Jane", "Bob", "Alice"]

// filter: keep elements that pass test → new array (possibly shorter)
const evens = nums.filter(n => n % 2 === 0);
console.log(evens); // Output: [2, 4]

const admins = users.filter(u => u.role === "admin");
console.log(admins); // Output: [{ id: 1, name: "Jane", role: "admin" }]

// reduce: collapse array to single value
const sum = nums.reduce((accumulator, current) => accumulator + current, 0);
console.log(sum); // Output: 15

// Building an object from array (very common pattern):
const userById = users.reduce((acc, user) => {
  acc[user.id] = user;
  return acc;
}, {});
console.log(userById);
// Output: { 1: {id:1, name:"Jane"...}, 2: {id:2, name:"Bob"...}, ... }

// find: returns FIRST element that passes test (or undefined)
const admin = users.find(u => u.role === "admin");
console.log(admin); // Output: { id: 1, name: "Jane", role: "admin" }

const missing = users.find(u => u.id === 99);
console.log(missing); // Output: undefined

// findIndex: returns INDEX of first match (or -1)
const idx = users.findIndex(u => u.id === 2);
console.log(idx); // Output: 1

// some: true if AT LEAST ONE element passes
const hasAdmin = users.some(u => u.role === "admin");
console.log(hasAdmin); // Output: true

// every: true if ALL elements pass
const allUsers = users.every(u => u.id > 0);
console.log(allUsers); // Output: true

// includes: checks if value is in array (uses ===)
console.log([1, 2, 3].includes(2)); // Output: true
console.log(["a", "b"].includes("c")); // Output: false

// forEach: iterate (like for...of, returns undefined)
nums.forEach((n, index) => {
  console.log(`Index ${index}: ${n}`);
});
// Output: Index 0: 1, Index 1: 2, ...

// flat: flatten nested arrays
const nested = [1, [2, 3], [4, [5, 6]]];
console.log(nested.flat());    // Output: [1, 2, 3, 4, [5, 6]] (1 level)
console.log(nested.flat(2));   // Output: [1, 2, 3, 4, 5, 6] (2 levels)
console.log(nested.flat(Infinity)); // Output: [1, 2, 3, 4, 5, 6] (all levels)

// flatMap: map then flat(1) — very useful
const sentences = ["hello world", "foo bar"];
const words = sentences.flatMap(s => s.split(" "));
console.log(words); // Output: ["hello", "world", "foo", "bar"]

// slice: extract portion (non-mutating)
console.log(nums.slice(1, 3));  // Output: [2, 3] (index 1 to 2, end exclusive)
console.log(nums.slice(-2));    // Output: [4, 5] (last 2 elements)

// concat: merge arrays
console.log([1,2].concat([3,4], [5,6])); // Output: [1,2,3,4,5,6]
console.log([...[1,2], ...[3,4]]);        // Same with spread

// join: array to string
console.log(["a","b","c"].join(", ")); // Output: "a, b, c"
console.log(["a","b","c"].join(""));   // Output: "abc"
```

---

## 6. Template Literals

```javascript
const name = "Jane";
const role = "admin";
const loginCount = 42;

// Old string concatenation:
const old = "Hello, " + name + "! You are " + role + " and have logged in " + loginCount + " times.";

// Template literal (backticks):
const modern = `Hello, ${name}! You are ${role} and have logged in ${loginCount} times.`;
console.log(modern);
// Output: Hello, Jane! You are admin and have logged in 42 times.

// Any expression works inside ${}:
console.log(`Result: ${2 + 2}`);               // Output: Result: 4
console.log(`Upper: ${name.toUpperCase()}`);   // Output: Upper: JANE
console.log(`Is admin: ${role === "admin"}`);  // Output: Is admin: true

// Conditional in template:
const greeting = `Good ${new Date().getHours() < 12 ? 'morning' : 'afternoon'}, ${name}!`;

// Multi-line strings:
const htmlBlock = `
<div class="card">
  <h2>${name}</h2>
  <p>Role: ${role}</p>
</div>
`.trim();

// Nested template literals:
const items = ["Apple", "Banana", "Cherry"];
const list = `<ul>${items.map(item => `<li>${item}</li>`).join("")}</ul>`;
console.log(list);
// Output: <ul><li>Apple</li><li>Banana</li><li>Cherry</li></ul>

// URL building (very common in API calls):
const userId = 123;
const apiUrl = `/api/users/${userId}/profile?format=json`;
console.log(apiUrl); // Output: /api/users/123/profile?format=json
```

---

## 7. Destructuring

Destructuring lets you extract values from objects and arrays into variables.

```javascript
// ===== OBJECT DESTRUCTURING =====
const user = {
  id: 1,
  firstName: "Jane",
  lastName: "Doe",
  email: "jane@example.com",
  role: "admin",
  address: { city: "Austin", state: "TX" }
};

// Old way:
const oldFirstName = user.firstName;
const oldEmail = user.email;

// Destructuring:
const { firstName, email, role } = user;
console.log(firstName, email, role); // Output: Jane jane@example.com admin

// Rename while destructuring:
const { firstName: first, lastName: last } = user;
console.log(first, last); // Output: Jane Doe

// Default values (used if property is undefined):
const { phone = "N/A", address: { city } } = user;
console.log(phone); // Output: N/A
console.log(city);  // Output: Austin

// In function parameters (very common in React):
function displayUser({ firstName, email, role = "user" }) {
  console.log(`${firstName} (${role}) — ${email}`);
}
displayUser(user); // Output: Jane (admin) — jane@example.com

// ===== ARRAY DESTRUCTURING =====
const colors = ["red", "green", "blue", "yellow"];

const [first2, second, third] = colors;
console.log(first2, second, third); // Output: red green blue

// Skip elements with commas:
const [,, thirdColor] = colors;
console.log(thirdColor); // Output: blue

// Rest element (must be last):
const [head, ...tail] = colors;
console.log(head); // Output: red
console.log(tail); // Output: ["green", "blue", "yellow"]

// Swap variables (cool trick):
let a = 1, b = 2;
[a, b] = [b, a];
console.log(a, b); // Output: 2 1

// ===== PRACTICAL EXAMPLES =====

// API response destructuring:
const apiResponse = {
  data: { users: [...] },
  status: 200,
  message: "success"
};
const { data: { users }, status, message } = apiResponse;

// Function returning multiple values:
function getMinMax(arr) {
  return { min: Math.min(...arr), max: Math.max(...arr) };
}
const { min, max } = getMinMax([3, 1, 4, 1, 5, 9, 2]);
console.log(min, max); // Output: 1 9
```

---

## 8. Spread and Rest Operators

Both use `...` but in different contexts.

```javascript
// ===== SPREAD OPERATOR ===== (expands iterable into individual items)

// Spread in array literals:
const arr1 = [1, 2, 3];
const arr2 = [4, 5, 6];
const combined = [...arr1, ...arr2];
console.log(combined); // Output: [1, 2, 3, 4, 5, 6]

// Clone array (shallow):
const original = [1, 2, 3];
const clone = [...original];
clone.push(4);
console.log(original); // Output: [1, 2, 3] (unchanged)
console.log(clone);    // Output: [1, 2, 3, 4]

// Spread in function calls:
const numbers = [1, 5, 3, 2, 4];
console.log(Math.max(...numbers)); // Output: 5
// Without spread: Math.max(numbers) → NaN

// Spread in object literals:
const defaults = { theme: "light", language: "en" };
const overrides = { theme: "dark", fontSize: 16 };
const settings = { ...defaults, ...overrides };
console.log(settings);
// Output: { theme: "dark", language: "en", fontSize: 16 }

// Clone object (shallow):
const user = { name: "Jane", role: "admin" };
const userClone = { ...user };
userClone.role = "user";
console.log(user.role);      // Output: admin (unchanged)
console.log(userClone.role); // Output: user

// Update specific properties:
const updatedUser = { ...user, email: "jane@example.com", role: "superadmin" };

// ===== REST OPERATOR ===== (collects remaining elements)

// Rest in function parameters:
function sum(...numbers) { // numbers is an array
  return numbers.reduce((acc, n) => acc + n, 0);
}
console.log(sum(1, 2, 3));         // Output: 6
console.log(sum(1, 2, 3, 4, 5));   // Output: 15

// First param + rest:
function logWithPrefix(prefix, ...messages) {
  messages.forEach(msg => console.log(`[${prefix}] ${msg}`));
}
logWithPrefix("ERROR", "File not found", "Please try again");
// Output: [ERROR] File not found
// Output: [ERROR] Please try again

// Rest in destructuring (must be last):
const [first3, second2, ...rest] = [1, 2, 3, 4, 5];
console.log(first3, second2); // Output: 1 2
console.log(rest);            // Output: [3, 4, 5]

const { name, ...otherProps } = { name: "Jane", age: 28, role: "admin" };
console.log(name);       // Output: Jane
console.log(otherProps); // Output: { age: 28, role: "admin" }
```

---

## 9. Control Flow

```javascript
// ===== IF / ELSE IF / ELSE =====
const score = 85;

if (score >= 90) {
  console.log("A");
} else if (score >= 80) {
  console.log("B");
} else if (score >= 70) {
  console.log("C");
} else {
  console.log("F");
}
// Output: B

// Short-circuit evaluation:
const user = null;
const name = user && user.name; // If user is falsy, return user, else return user.name
console.log(name); // Output: null

const displayName = user?.name ?? "Anonymous";
// ?. = optional chaining
// ?? = nullish coalescing (returns right side if left is null/undefined)
console.log(displayName); // Output: Anonymous

// ===== TERNARY OPERATOR =====
const isAdmin = true;
const message = isAdmin ? "Welcome, admin!" : "Welcome, user!";
console.log(message); // Output: Welcome, admin!

// Nested ternary (use sparingly — can get confusing):
const status = score >= 90 ? "A" : score >= 80 ? "B" : "C";

// ===== SWITCH =====
const day = "Monday";

switch (day) {
  case "Monday":
  case "Tuesday":
  case "Wednesday":
  case "Thursday":
  case "Friday":
    console.log("Weekday");
    break;
  case "Saturday":
  case "Sunday":
    console.log("Weekend");
    break;
  default:
    console.log("Invalid day");
}
// Output: Weekday

// Switch with HTTP status codes:
function handleStatus(status) {
  switch (status) {
    case 200: return "OK";
    case 201: return "Created";
    case 400: return "Bad Request";
    case 401: return "Unauthorized";
    case 403: return "Forbidden";
    case 404: return "Not Found";
    case 422: return "Validation Error";
    case 500: return "Internal Server Error";
    default:  return `Unknown status: ${status}`;
  }
}
console.log(handleStatus(422)); // Output: Validation Error
```

---

## 10. Loops

```javascript
const users = [
  { id: 1, name: "Alice", active: true },
  { id: 2, name: "Bob",   active: false },
  { id: 3, name: "Carol", active: true },
];

// ===== FOR LOOP =====
for (let i = 0; i < users.length; i++) {
  console.log(users[i].name);
}
// Output: Alice, Bob, Carol

// ===== FOR...OF (iterate over values) =====
for (const user of users) {
  console.log(user.name); // User is the actual object
}
// Output: Alice, Bob, Carol

// With index using entries():
for (const [index, user] of users.entries()) {
  console.log(`${index}: ${user.name}`);
}
// Output: 0: Alice, 1: Bob, 2: Carol

// ===== FOR...IN (iterate over object keys) =====
const config = { host: "localhost", port: 8080, debug: true };
for (const key in config) {
  console.log(`${key}: ${config[key]}`);
}
// Output: host: localhost, port: 8080, debug: true
// Note: for...in includes inherited properties — use Object.keys() to be safe

// ===== WHILE LOOP =====
let attempts = 0;
const maxAttempts = 3;

while (attempts < maxAttempts) {
  console.log(`Attempt ${attempts + 1}`);
  attempts++;
}
// Output: Attempt 1, Attempt 2, Attempt 3

// ===== DO...WHILE (executes at least once) =====
let input;
do {
  input = prompt("Enter a number greater than 10:");
} while (parseInt(input) <= 10);

// ===== BREAK AND CONTINUE =====
for (const user of users) {
  if (!user.active) continue; // Skip inactive users
  console.log(user.name);     // Only active users
}
// Output: Alice, Carol

const items = [1, 2, 3, null, 5, 6];
for (const item of items) {
  if (item === null) break; // Stop on null
  console.log(item);
}
// Output: 1, 2, 3

// ===== forEach (not technically a loop, but used like one) =====
users.forEach((user, index) => {
  console.log(`${index}: ${user.name}`);
});
// Output: 0: Alice, 1: Bob, 2: Carol

// forEach vs for...of:
// - forEach: can't use break/continue, always iterates all elements
// - for...of: can use break/continue, more flexible
```

---

## 11. Type Checking — typeof and instanceof

```javascript
// ===== TYPEOF =====
console.log(typeof "hello");     // Output: "string"
console.log(typeof 42);          // Output: "number"
console.log(typeof 3.14);        // Output: "number"
console.log(typeof true);        // Output: "boolean"
console.log(typeof undefined);   // Output: "undefined"
console.log(typeof null);        // Output: "object" 🐛 (JS bug)
console.log(typeof {});          // Output: "object"
console.log(typeof []);          // Output: "object"
console.log(typeof function(){}); // Output: "function"
console.log(typeof Symbol());    // Output: "symbol"
console.log(typeof 42n);         // Output: "bigint"

// Safe null check:
function isNull(val) {
  return val === null; // Use strict equality
}

// Safe type checks:
function isString(val) { return typeof val === "string"; }
function isNumber(val) { return typeof val === "number" && !isNaN(val); }
function isObject(val) { return val !== null && typeof val === "object" && !Array.isArray(val); }
function isArray(val)  { return Array.isArray(val); }
function isFunction(val) { return typeof val === "function"; }

// ===== INSTANCEOF =====
// Checks if object was created by a constructor
class Animal {}
class Dog extends Animal {}

const fido = new Dog();
console.log(fido instanceof Dog);    // Output: true
console.log(fido instanceof Animal); // Output: true (inheritance)
console.log(fido instanceof Object); // Output: true (all objects)
console.log(fido instanceof Array);  // Output: false

const today = new Date();
console.log(today instanceof Date);  // Output: true
console.log([] instanceof Array);    // Output: true

// ===== EQUALITY: == vs === =====
// Always use === (strict equality) unless you have a specific reason
console.log(1 == "1");   // Output: true  (type coercion — coerces "1" to 1)
console.log(1 === "1");  // Output: false (no coercion — different types)
console.log(null == undefined);  // Output: true
console.log(null === undefined); // Output: false
console.log(0 == false);  // Output: true
console.log(0 === false); // Output: false
console.log("" == false); // Output: true
console.log("" === false); // Output: false

// The one useful case for ==:
// Check for both null and undefined at once:
if (value == null) { // True for both null and undefined
  // handle missing value
}
// Equivalent but verbose:
if (value === null || value === undefined) { }
```

---

## 12. Try It Yourself Exercises

### Exercise 1 — Array Manipulation
Given this array of products:
```javascript
const products = [
  { id: 1, name: "Laptop", price: 999, category: "electronics", inStock: true },
  { id: 2, name: "Book", price: 25, category: "books", inStock: true },
  { id: 3, name: "Headphones", price: 149, category: "electronics", inStock: false },
  { id: 4, name: "Desk", price: 349, category: "furniture", inStock: true },
  { id: 5, name: "Keyboard", price: 89, category: "electronics", inStock: true },
];
```
Write code to:
1. Get names of all products in stock
2. Get total value of all in-stock electronics
3. Find the most expensive product
4. Group products by category (hint: use reduce)

### Exercise 2 — Object Manipulation
Build a function `updateUser(user, updates)` that:
- Takes a user object and an updates object
- Returns a NEW object (don't mutate the original) with updates applied
- Test with: `updateUser({ name: "Jane", age: 28, role: "user" }, { age: 29, role: "admin" })`

### Exercise 3 — Function Styles
Write the same function three ways — as a declaration, expression, and arrow function:
- Function that takes an array of numbers and returns the average

### Exercise 4 — Destructuring API Response
Given this response (like you'd get from a FastAPI endpoint):
```javascript
const response = {
  status: "success",
  data: {
    user: {
      id: 1,
      profile: { firstName: "Jane", lastName: "Doe" },
      permissions: ["read", "write", "delete"]
    }
  },
  meta: { page: 1, total: 50 }
};
```
Extract in one line: `firstName`, `lastName`, first permission, and `total`.

### Exercise 5 — Build a Mini Inventory System
Create an array of inventory items. Write functions to:
- `addItem(items, item)` — add item, return new array
- `removeItem(items, id)` — remove by id, return new array
- `updateItem(items, id, updates)` — update item, return new array
- `getTotal(items)` — return total value (price × quantity)

---

*Next: [02-intermediate.md — Async JavaScript & Browser APIs](./02-intermediate.md)*
