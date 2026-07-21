# 🟡 Intermediate — Async JavaScript & Browser APIs

> **Difficulty:** Intermediate | **Time:** 3–4 hours | **Goal:** Understand how JavaScript handles async operations, the Event Loop, Promises, Async/Await, Closures, and how to make HTTP requests to your backend

---

## Table of Contents

1. [The Event Loop — Detailed Explanation](#1-the-event-loop--detailed-explanation)
2. [Callbacks & Callback Hell](#2-callbacks--callback-hell)
3. [Promises](#3-promises)
4. [Async/Await](#4-asyncawait)
5. [Closures](#5-closures)
6. [The Fetch API](#6-the-fetch-api)
7. [Browser → FastAPI: The Complete Flow](#7-browser--fastapi-the-complete-flow)
8. [CORS — What It Is and How to Fix It](#8-cors--what-it-is-and-how-to-fix-it)
9. [Try It Yourself Exercises](#9-try-it-yourself-exercises)

---

## 1. The Event Loop — Detailed Explanation

JavaScript is **single-threaded** — it can only do one thing at a time. Yet it handles user interactions, network requests, and timers simultaneously. How?

### The Players

```
┌─────────────────────────────────────────────────────────┐
│                   JavaScript Runtime                     │
│                                                         │
│  ┌───────────────┐    ┌──────────────────────────────┐  │
│  │  Call Stack   │    │        Web APIs              │  │
│  │ (what's       │    │  (provided by browser,       │  │
│  │  running now) │    │   not part of JS itself)     │  │
│  │               │    │                              │  │
│  │  [main()]     │    │  setTimeout()                │  │
│  │  [greet()]    │    │  fetch()                     │  │
│  │  [console.log]│    │  addEventListener()          │  │
│  │               │    │  setInterval()               │  │
│  └───────────────┘    │  XMLHttpRequest              │  │
│                        └──────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────┐  ┌────────────────────────┐   │
│  │  Microtask Queue     │  │   Callback Queue        │   │
│  │  (Promises, queueM.) │  │   (setTimeout, I/O,     │   │
│  │  ← Checked FIRST     │  │    events)              │   │
│  │                      │  │   ← Checked SECOND      │   │
│  └──────────────────────┘  └────────────────────────┘   │
│                                                         │
│  ┌──────────────────────────────────────────────────┐   │
│  │              Event Loop                          │   │
│  │  while(true) {                                   │   │
│  │    if (callStack is empty) {                     │   │
│  │      drain microtask queue completely            │   │
│  │      take ONE item from callback queue           │   │
│  │    }                                             │   │
│  │  }                                               │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### Step-by-Step Example

```javascript
console.log("1 - Start"); // Sync: runs immediately on call stack

setTimeout(() => {
  console.log("4 - setTimeout callback"); // Goes to Callback Queue after 0ms
}, 0);

Promise.resolve().then(() => {
  console.log("3 - Promise microtask"); // Goes to Microtask Queue
});

console.log("2 - End"); // Sync: runs immediately

// Output ORDER:
// 1 - Start
// 2 - End
// 3 - Promise microtask    ← Microtask queue (checked before callback queue)
// 4 - setTimeout callback  ← Callback queue
```

### Why the Order Matters

```javascript
async function fetchUser(id) {
  console.log("A: Fetching user...");  // 1. Runs synchronously
  const user = await fetch(`/api/users/${id}`); // 2. fetch() is sent to Web API
  // 3. Execution PAUSES here, returns control to event loop
  // 4. ... (event loop runs other code) ...
  // 5. When fetch() completes, continuation is queued as microtask
  const data = await user.json();
  console.log("B: Got user data", data); // 6. Runs from microtask queue
}

console.log("Before fetchUser call");   // Runs: 1st
fetchUser(1);                           // Starts, hits await, pauses
console.log("After fetchUser call");    // Runs: 2nd (fetchUser is paused!)
// Eventually: "A: Fetching user..." then "B: Got user data..."
```

> 🎯 **Key insight for backend engineers:** This is why you can't write `const data = fetch('/api/users')` — fetch() is async. You must use `.then()` or `await` to get the response. This trips up most backend developers coming to JavaScript.

---

## 2. Callbacks & Callback Hell

A **callback** is a function passed as an argument to another function, to be called when that function finishes.

```javascript
// Basic callback:
function greet(name, callback) {
  console.log(`Hello, ${name}!`);
  callback(); // Call the callback when done
}

greet("Jane", function() {
  console.log("Greeting complete.");
});
// Output: Hello, Jane!
// Output: Greeting complete.

// Async callback: Node.js style (error-first callback)
function readUserFromDB(userId, callback) {
  // Simulating async DB call
  setTimeout(() => {
    if (userId <= 0) {
      callback(new Error("Invalid user ID"), null); // Error first
    } else {
      callback(null, { id: userId, name: "Jane" }); // null error, then data
    }
  }, 100);
}

readUserFromDB(1, (error, user) => {
  if (error) {
    console.error("Error:", error.message);
    return;
  }
  console.log("Got user:", user);
});
```

### Callback Hell (The Problem)

When async operations depend on each other, you get deeply nested callbacks:

```javascript
// ❌ Callback hell — hard to read, hard to handle errors
function loadDashboard(userId) {
  authenticateUser(userId, (authError, token) => {
    if (authError) { handleError(authError); return; }

    fetchUserProfile(token, (profileError, profile) => {
      if (profileError) { handleError(profileError); return; }

      fetchUserProjects(profile.id, (projectsError, projects) => {
        if (projectsError) { handleError(projectsError); return; }

        fetchProjectStats(projects[0].id, (statsError, stats) => {
          if (statsError) { handleError(statsError); return; }

          // Finally do something with data — buried 4 levels deep
          renderDashboard(profile, projects, stats);
        });
      });
    });
  });
}
```

Promises and async/await solve this.

---

## 3. Promises

A **Promise** is an object representing a value that will be available in the future. It can be in one of three states:

```
PENDING → FULFILLED (resolved with value)
PENDING → REJECTED  (rejected with error)
```

### Creating a Promise

```javascript
// Creating a promise
const myPromise = new Promise((resolve, reject) => {
  // resolve: call this when successful (changes state to FULFILLED)
  // reject: call this when failed (changes state to REJECTED)

  const success = Math.random() > 0.5;

  if (success) {
    resolve({ data: "Here's your data!" });
  } else {
    reject(new Error("Something went wrong"));
  }
});

// Consuming a promise with .then() and .catch()
myPromise
  .then(value => {
    console.log("Success:", value); // value = { data: "Here's your data!" }
  })
  .catch(error => {
    console.log("Error:", error.message);
  })
  .finally(() => {
    console.log("Always runs, success or failure");
  });
```

### Promise Chaining

```javascript
// Each .then() returns a new Promise — this enables chaining
function fetchUser(id) {
  return fetch(`/api/users/${id}`)
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
      }
      return response.json(); // Returns another Promise
    });
}

// ✅ Chain: authenticate → get profile → get projects
authenticateUser("jane@example.com", "password")
  .then(authResult => {
    console.log("Auth success, token:", authResult.token);
    return fetchUserProfile(authResult.token); // Return another promise
  })
  .then(profile => {
    console.log("Profile:", profile.name);
    return fetchUserProjects(profile.id);
  })
  .then(projects => {
    console.log("Projects:", projects.length);
    renderDashboard(projects);
  })
  .catch(error => {
    // ONE catch handles ALL errors in the chain
    console.error("Error at some step:", error.message);
  });
```

### Promise.all — Run in Parallel

```javascript
// Run multiple promises simultaneously, wait for ALL to complete
const userId = 1;

Promise.all([
  fetch(`/api/users/${userId}`).then(r => r.json()),
  fetch(`/api/users/${userId}/projects`).then(r => r.json()),
  fetch(`/api/users/${userId}/notifications`).then(r => r.json())
])
.then(([user, projects, notifications]) => {
  // All three completed successfully
  // Destructuring the results array
  console.log("User:", user.name);
  console.log("Projects:", projects.length);
  console.log("Notifications:", notifications.length);
})
.catch(error => {
  // If ANY promise rejects, this catches the error
  // Other pending promises continue but their results are ignored
  console.error("One of the requests failed:", error);
});
```

### Promise.allSettled — Run in Parallel, Collect All Results

```javascript
// Unlike Promise.all, this waits for ALL promises regardless of success/failure
Promise.allSettled([
  fetch("/api/critical-data").then(r => r.json()),
  fetch("/api/optional-data").then(r => r.json()),
  fetch("/api/another-optional").then(r => r.json())
])
.then(results => {
  results.forEach((result, index) => {
    if (result.status === "fulfilled") {
      console.log(`Request ${index} succeeded:`, result.value);
    } else {
      console.log(`Request ${index} failed:`, result.reason.message);
    }
  });
});
```

### Promise.race — Timeout Pattern

```javascript
// Returns the result of the FIRST promise to settle (fulfilled or rejected)
function withTimeout(promise, ms) {
  const timeout = new Promise((_, reject) =>
    setTimeout(() => reject(new Error(`Request timed out after ${ms}ms`)), ms)
  );
  return Promise.race([promise, timeout]);
}

withTimeout(fetch("/api/slow-endpoint"), 5000)
  .then(r => r.json())
  .then(data => console.log("Got data:", data))
  .catch(error => console.error("Error:", error.message));
// If fetch takes > 5s: "Error: Request timed out after 5000ms"
```

---

## 4. Async/Await

`async/await` is syntactic sugar over Promises — it makes async code look and read like synchronous code.

```javascript
// Any async function returns a Promise
async function fetchUserData(userId) {
  // await pauses execution until the Promise resolves
  const response = await fetch(`/api/users/${userId}`);
  const user = await response.json();
  return user; // This is returned as a resolved Promise
}

// Calling it:
fetchUserData(1).then(user => console.log(user));
// or:
const user = await fetchUserData(1); // Only valid inside async function
```

### Error Handling with try/catch

```javascript
async function loginUser(email, password) {
  try {
    // Any await that throws goes to the catch block
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });

    if (!response.ok) {
      // Response received but not 2xx — throw to trigger catch
      const error = await response.json();
      throw new Error(error.detail || "Login failed");
    }

    const data = await response.json();
    console.log("Login successful:", data.access_token);
    return data;

  } catch (error) {
    // Catches both network errors AND our thrown errors
    if (error.name === "TypeError" && error.message.includes("Failed to fetch")) {
      console.error("Network error — is the server running?");
    } else {
      console.error("Login error:", error.message);
    }
    throw error; // Re-throw so callers can handle it
  } finally {
    // Always runs (like Python's `finally`)
    setLoading(false);
  }
}
```

### Parallel Requests with Async/Await

```javascript
// ❌ Sequential — slow (total time = t1 + t2 + t3)
async function loadDashboardSlow(userId) {
  const user = await fetchUser(userId);          // Wait for this...
  const projects = await fetchProjects(userId);  // Then wait for this...
  const stats = await fetchStats(userId);        // Then wait for this...
  return { user, projects, stats };
}

// ✅ Parallel — fast (total time = max(t1, t2, t3))
async function loadDashboardFast(userId) {
  const [user, projects, stats] = await Promise.all([
    fetchUser(userId),
    fetchProjects(userId),
    fetchStats(userId)
  ]);
  return { user, projects, stats };
}
```

### Async in a Loop

```javascript
const userIds = [1, 2, 3, 4, 5];

// ❌ forEach doesn't work with async/await properly
userIds.forEach(async (id) => {
  const user = await fetchUser(id); // These run "in parallel" uncontrolled
  console.log(user); // Order may not match
});

// ✅ for...of loop (sequential)
for (const id of userIds) {
  const user = await fetchUser(id); // Each waits for previous
  console.log(user);
}

// ✅ Promise.all with map (parallel — recommended for independent requests)
const users = await Promise.all(userIds.map(id => fetchUser(id)));
console.log(users); // All users, in order
```

---

## 5. Closures

A **closure** is a function that remembers the variables from its outer scope, even after the outer function has returned.

```javascript
// Basic closure:
function createCounter(startValue = 0) {
  let count = startValue; // This variable is "closed over"

  return {
    increment() { count += 1; },
    decrement() { count -= 1; },
    getCount()  { return count; },
    reset()     { count = startValue; }
  };
}

const counter = createCounter(10);
counter.increment();
counter.increment();
counter.increment();
console.log(counter.getCount()); // Output: 13
counter.reset();
console.log(counter.getCount()); // Output: 10

// The variable 'count' is private — can't access it directly
console.log(counter.count); // Output: undefined
```

### Closure — Practical Use Cases

```javascript
// 1. Creating private state (module pattern)
function createUserStore() {
  let users = []; // Private state
  let nextId = 1;

  return {
    addUser(name, email) {
      const user = { id: nextId++, name, email, createdAt: new Date() };
      users.push(user);
      return user;
    },
    getUser(id) {
      return users.find(u => u.id === id);
    },
    getAllUsers() {
      return [...users]; // Return copy, not original
    },
    removeUser(id) {
      users = users.filter(u => u.id !== id);
    },
    get count() {
      return users.length;
    }
  };
}

const store = createUserStore();
const jane = store.addUser("Jane", "jane@example.com");
const bob = store.addUser("Bob", "bob@example.com");
console.log(store.count); // Output: 2
console.log(store.getUser(1)); // Output: { id: 1, name: "Jane", ... }
store.removeUser(2);
console.log(store.count); // Output: 1

// 2. Creating configurable functions
function createApiClient(baseUrl, token) {
  // baseUrl and token are closed over
  async function request(method, path, body = null) {
    const response = await fetch(`${baseUrl}${path}`, {
      method,
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: body ? JSON.stringify(body) : null
    });
    if (!response.ok) throw new Error(`${method} ${path} failed: ${response.status}`);
    return response.json();
  }

  return {
    get: (path) => request("GET", path),
    post: (path, body) => request("POST", path, body),
    put: (path, body) => request("PUT", path, body),
    delete: (path) => request("DELETE", path)
  };
}

const api = createApiClient("https://api.myapp.com", "my-jwt-token");
const users = await api.get("/users");
const newUser = await api.post("/users", { name: "Jane" });

// 3. Event handlers with captured state (common in React)
function setupButtonWithCount(button) {
  let clickCount = 0; // Closed over by the event handler

  button.addEventListener("click", () => {
    clickCount++; // Remembers count between clicks
    button.textContent = `Clicked ${clickCount} times`;
  });
}

// 4. The classic interview question: loop + closure problem
// ❌ Bug: all buttons show "5" because var leaks
for (var i = 0; i < 5; i++) {
  const button = createButton();
  button.addEventListener("click", () => {
    console.log(i); // Always 5! var is not block-scoped
  });
}

// ✅ Fix 1: use let (block-scoped creates new binding per iteration)
for (let i = 0; i < 5; i++) {
  const button = createButton();
  button.addEventListener("click", () => {
    console.log(i); // Correctly shows 0, 1, 2, 3, 4
  });
}

// ✅ Fix 2: IIFE (Immediately Invoked Function Expression)
for (var i = 0; i < 5; i++) {
  (function(capturedI) {
    const button = createButton();
    button.addEventListener("click", () => {
      console.log(capturedI); // Works correctly
    });
  })(i);
}
```

---

## 6. The Fetch API

`fetch()` is the browser's built-in function for making HTTP requests. It returns a Promise.

### GET Request

```javascript
// ===== GET: Fetch a list of users =====
async function getUsers() {
  try {
    const response = await fetch("/api/users");

    // Check HTTP status code
    if (!response.ok) {
      throw new Error(`HTTP error: ${response.status} ${response.statusText}`);
    }

    // Parse JSON body (also returns a Promise)
    const data = await response.json();
    console.log("Users:", data);
    return data;

  } catch (error) {
    console.error("Failed to fetch users:", error.message);
    throw error;
  }
}

// GET with query parameters:
async function searchUsers(query, page = 1, limit = 20) {
  const params = new URLSearchParams({
    q: query,
    page: page,
    limit: limit
  });

  const response = await fetch(`/api/users?${params}`);
  // URL: /api/users?q=jane&page=1&limit=20

  return response.json();
}
```

### POST Request with JSON Body

```javascript
// ===== POST: Send JSON to your FastAPI backend =====
async function createUser(userData) {
  const response = await fetch("/api/users", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",   // Tell server you're sending JSON
      "Accept": "application/json",          // Tell server you want JSON back
    },
    body: JSON.stringify(userData)           // Convert JS object to JSON string
  });

  if (!response.ok) {
    const errorData = await response.json();
    // FastAPI validation errors look like:
    // { detail: [{ loc: ["body", "email"], msg: "invalid email", type: "value_error" }] }
    throw new Error(errorData.detail || "Failed to create user");
  }

  return response.json(); // Returns created user
}

// Usage:
const newUser = await createUser({
  first_name: "Jane",  // Note: snake_case to match Python/FastAPI conventions
  last_name: "Doe",
  email: "jane@example.com",
  password: "securepassword123"
});
console.log("Created:", newUser);
```

### POST with Authentication

```javascript
// ===== POST with JWT Bearer Token =====
async function getProtectedData(userId) {
  const token = localStorage.getItem("access_token");

  if (!token) {
    throw new Error("Not authenticated — no token in localStorage");
  }

  const response = await fetch(`/api/users/${userId}`, {
    method: "GET",
    headers: {
      "Authorization": `Bearer ${token}`,
      "Content-Type": "application/json"
    }
  });

  if (response.status === 401) {
    // Token expired or invalid
    localStorage.removeItem("access_token");
    window.location.href = "/login";
    return;
  }

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json();
}
```

### Handling Different Response Types

```javascript
async function handleResponse(url) {
  const response = await fetch(url);

  // Check Content-Type
  const contentType = response.headers.get("Content-Type");

  if (contentType?.includes("application/json")) {
    return response.json();         // Parse as JSON
  } else if (contentType?.includes("text/")) {
    return response.text();         // Parse as string
  } else if (contentType?.includes("image/")) {
    return response.blob();         // Parse as binary
  } else {
    return response.arrayBuffer();  // Parse as raw bytes
  }
}

// File upload with fetch:
async function uploadFile(file) {
  const formData = new FormData();
  formData.append("file", file);                  // The file
  formData.append("title", "My uploaded file");   // Additional fields

  const response = await fetch("/api/upload", {
    method: "POST",
    // NOTE: Don't set Content-Type header for multipart/form-data
    // The browser automatically sets it with the correct boundary
    body: formData
  });

  return response.json();
}

// Usage:
const fileInput = document.getElementById("file-input");
fileInput.addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (file) {
    const result = await uploadFile(file);
    console.log("Uploaded:", result);
  }
});
```

### Complete API Client Pattern

```javascript
class ApiClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
    this.token = null;
  }

  setToken(token) {
    this.token = token;
    localStorage.setItem("access_token", token);
  }

  clearToken() {
    this.token = null;
    localStorage.removeItem("access_token");
  }

  loadToken() {
    this.token = localStorage.getItem("access_token");
  }

  async request(method, path, options = {}) {
    const { body, params, headers: extraHeaders } = options;

    // Build URL with query params
    let url = `${this.baseUrl}${path}`;
    if (params) {
      url += `?${new URLSearchParams(params)}`;
    }

    // Build headers
    const headers = {
      "Content-Type": "application/json",
      "Accept": "application/json",
      ...extraHeaders
    };

    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    try {
      const response = await fetch(url, {
        method,
        headers,
        body: body ? JSON.stringify(body) : undefined
      });

      if (response.status === 401) {
        this.clearToken();
        window.dispatchEvent(new Event("auth:expired"));
        throw new Error("Authentication expired");
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const message = errorData.detail || `HTTP ${response.status}: ${response.statusText}`;
        throw new Error(message);
      }

      // 204 No Content — no body to parse
      if (response.status === 204) return null;

      return response.json();

    } catch (error) {
      if (error.name === "TypeError") {
        throw new Error("Network error — cannot reach server");
      }
      throw error;
    }
  }

  get(path, params)         { return this.request("GET", path, { params }); }
  post(path, body)          { return this.request("POST", path, { body }); }
  put(path, body)           { return this.request("PUT", path, { body }); }
  patch(path, body)         { return this.request("PATCH", path, { body }); }
  delete(path)              { return this.request("DELETE", path); }
}

// Usage:
const api = new ApiClient("http://localhost:8000");
api.loadToken(); // Load from localStorage on page load

// Login:
const { access_token } = await api.post("/api/auth/login", {
  email: "jane@example.com",
  password: "password123"
});
api.setToken(access_token);

// Authenticated request:
const users = await api.get("/api/users", { page: 1, limit: 20 });
```

---

## 7. Browser → FastAPI: The Complete Flow

Let's trace exactly what happens when a React or plain JS frontend logs in to a FastAPI backend.

```
USER BROWSER                                    FASTAPI BACKEND

1. User fills form:                             
   email: jane@example.com                     
   password: secret123                         
                                               
2. onclick → JS runs:                          
   fetch("/api/auth/login", {                  
     method: "POST",                           
     headers: {                                
       "Content-Type": "application/json"      
     },                                        
     body: '{"email":"jane@example.com",       
             "password":"secret123"}'          
   })                                          
                                               
3. Browser sends HTTP request:                 
                                 ─────────────►
                                               4. FastAPI receives:
                                                  POST /api/auth/login HTTP/1.1
                                                  Content-Type: application/json
                                                  Body: {"email":"jane@example.com",...}
                                               
                                               5. Pydantic validates body:
                                                  class LoginRequest(BaseModel):
                                                      email: EmailStr
                                                      password: str
                                               
                                               6. Service layer runs:
                                                  user = db.query(User).filter_by(email=...)
                                                  verify_password(password, user.hashed_password)
                                               
                                               7. If valid, create JWT:
                                                  token = create_access_token({"sub": user.id})
                                               
                                               8. Return response:
                                                  return {"access_token": token, "token_type": "bearer"}
                                ◄─────────────
9. Browser receives:                           
   HTTP/1.1 200 OK                             
   Content-Type: application/json              
   Body: {"access_token":"eyJ...", ...}        
                                               
10. JS stores token:                           
    localStorage.setItem("access_token", token)
                                               
11. Next API request adds header:              
    headers: {                                 
      "Authorization": "Bearer eyJ..."         ─────────────►
    }                                          12. FastAPI verifies JWT:
                                                   from fastapi import Depends
                                                   async def get_current_user(
                                                       token: str = Depends(oauth2_scheme)
                                                   ):
                                                       payload = jwt.decode(token, SECRET_KEY)
                                                       return get_user(payload["sub"])
```

### The FastAPI Side

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
import jwt

app = FastAPI()

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    user = await get_user_by_email(request.email)
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    token = create_access_token({"sub": str(user.id)})
    return LoginResponse(access_token=token)
```

---

## 8. CORS — What It Is and How to Fix It

**CORS** (Cross-Origin Resource Sharing) is a browser security mechanism that prevents JavaScript on one domain from making requests to a different domain.

### What Is an "Origin"?

An origin is: `scheme://hostname:port`

```
https://myapp.com          ← origin
https://myapp.com:443      ← same origin (443 is default HTTPS port)
http://myapp.com           ← DIFFERENT (different scheme)
https://api.myapp.com      ← DIFFERENT (different subdomain)
https://myapp.com:8000     ← DIFFERENT (different port)
http://localhost:3000      ← an origin (React dev server)
http://localhost:8000      ← DIFFERENT origin (FastAPI dev server)
```

### Why CORS Happens During Development

When you develop locally:
- Your React app runs at: `http://localhost:3000`
- Your FastAPI runs at: `http://localhost:8000`

These are **different origins** (different ports). When React tries to `fetch("http://localhost:8000/api/users")`, the browser:

1. Sends a **preflight request** (OPTIONS method) to check if the server allows this
2. If the server doesn't respond with the right headers — **CORS error**, request blocked

```
BROWSER CONSOLE ERROR:
Access to fetch at 'http://localhost:8000/api/users' from origin 
'http://localhost:3000' has been blocked by CORS policy: No 
'Access-Control-Allow-Origin' header is present on the requested resource.
```

### How the Preflight Works

```
Browser:                              FastAPI:

OPTIONS /api/users HTTP/1.1
Origin: http://localhost:3000
Access-Control-Request-Method: POST
Access-Control-Request-Headers: Content-Type, Authorization
─────────────────────────────────────────►

                                      HTTP/1.1 200 OK
                                      Access-Control-Allow-Origin: http://localhost:3000
                                      Access-Control-Allow-Methods: GET, POST, PUT, DELETE
                                      Access-Control-Allow-Headers: Content-Type, Authorization
◄─────────────────────────────────────────

Now the actual request is allowed to proceed.

POST /api/users HTTP/1.1
─────────────────────────────────────────►
```

### How to Fix CORS in FastAPI

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# ===== DEVELOPMENT: Allow everything =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # Allow any origin
    allow_credentials=True,
    allow_methods=["*"],           # Allow any HTTP method
    allow_headers=["*"],           # Allow any header
)

# ===== PRODUCTION: Restrict to specific origins =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://myapp.com",
        "https://www.myapp.com",
        "http://localhost:3000",   # Dev: React dev server
        "http://localhost:5173",   # Dev: Vite dev server
    ],
    allow_credentials=True,        # Allow cookies and Authorization header
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
    expose_headers=["X-Request-ID"],  # Headers browser JS can read
    max_age=86400,  # Cache preflight response for 24 hours
)
```

### What Each Option Means

| Option | Value | What it does |
|---|---|---|
| `allow_origins` | `["https://myapp.com"]` | Only allow requests from these origins |
| `allow_origins` | `["*"]` | Allow requests from ANY origin (❌ don't use with `allow_credentials=True`) |
| `allow_credentials` | `True` | Allow cookies, auth headers, TLS client certificates |
| `allow_methods` | `["GET", "POST"]` | Which HTTP methods are allowed |
| `allow_headers` | `["Authorization"]` | Which request headers are allowed |
| `expose_headers` | `["X-Total-Count"]` | Which response headers JS can read |
| `max_age` | `86400` | How long browser caches preflight response (seconds) |

> ⚠️ **Security:** Never use `allow_origins=["*"]` with `allow_credentials=True` in production. When credentials are involved, you must specify exact origins.

---

## 9. Try It Yourself Exercises

### Exercise 1 — Event Loop Prediction
What is the output order? Reason through each line before running it:
```javascript
console.log("A");
setTimeout(() => console.log("B"), 0);
Promise.resolve().then(() => console.log("C"));
setTimeout(() => console.log("D"), 1);
Promise.resolve().then(() => {
  console.log("E");
  return Promise.resolve();
}).then(() => console.log("F"));
console.log("G");
```

### Exercise 2 — Promise Chain to Async/Await
Convert this Promise chain to async/await with proper error handling:
```javascript
function loadUserDashboard(userId) {
  return fetch(`/api/users/${userId}`)
    .then(r => r.json())
    .then(user => fetch(`/api/users/${user.id}/posts`))
    .then(r => r.json())
    .then(posts => ({ user: {}, posts }))
    .catch(err => console.error(err));
}
```

### Exercise 3 — Build a Login Function
Write a complete `login(email, password)` function that:
- Sends POST to `/api/auth/login` with JSON body
- Handles 200 (success): stores token in localStorage
- Handles 401 (wrong credentials): throws error with message "Invalid credentials"
- Handles 422 (validation error): throws error with the validation message from FastAPI
- Handles network errors: throws error with "Cannot connect to server"

### Exercise 4 — Closure Challenge
Create a `createRateLimiter(maxCalls, windowMs)` function that:
- Returns a function that wraps any async function
- Tracks how many times the wrapped function was called in the last `windowMs` milliseconds
- Throws an error if `maxCalls` is exceeded within `windowMs`

### Exercise 5 — CORS Debug
Your React app at `http://localhost:3000` makes a request to your FastAPI at `http://localhost:8000/api/data`. You see a CORS error. Walk through:
1. What specific error message does the browser show?
2. What change do you make in FastAPI?
3. How do you test the fix?

---

*Next: [03-advanced.md — JavaScript Patterns & Performance](./03-advanced.md)*
