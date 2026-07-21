# React Overview — Frontend to Backend Communication

> **Goal:** Understand React components, state, hooks, and most importantly — how React talks to your FastAPI backend

---

## Table of Contents

1. [What is React and Why It Exists](#1-what-is-react-and-why-it-exists)
2. [Components — Functional Components with JSX](#2-components--functional-components-with-jsx)
3. [Props — Passing Data Down](#3-props--passing-data-down)
4. [State — useState Hook](#4-state--usestate-hook)
5. [useEffect — Side Effects and API Calls](#5-useeffect--side-effects-and-api-calls)
6. [Event Handlers](#6-event-handlers)
7. [Conditional Rendering](#7-conditional-rendering)
8. [Lists and Keys](#8-lists-and-keys)
9. [React Router — Basic Routing](#9-react-router--basic-routing)
10. [Making API Calls with Axios](#10-making-api-calls-with-axios)
11. [Context API — Global State Overview](#11-context-api--global-state-overview)
12. [The Complete Data Flow Diagram](#12-the-complete-data-flow-diagram)
13. [Environment Variables in React](#13-environment-variables-in-react)
14. [Try It Yourself Exercises](#14-try-it-yourself-exercises)

---

## 1. What is React and Why It Exists

### The Problem React Solves

Before React, building dynamic UIs meant manually updating the DOM whenever data changed:

```javascript
// Pre-React: update UI manually (painful and error-prone)
let count = 0;

function incrementCount() {
  count++;
  document.getElementById("count").textContent = count; // Manual DOM update
  if (count > 10) {
    document.getElementById("warning").classList.remove("hidden"); // Another manual update
    document.getElementById("warning").textContent = `Warning: ${count}!`; // Yet another
  }
}
// With complex UIs, this becomes an unmaintainable mess
```

React introduces a better model: **describe what the UI should look like for any given state**, and React figures out the minimal DOM updates needed.

```jsx
// React: describe the UI declaratively
function Counter() {
  const [count, setCount] = useState(0); // State drives the UI

  return (
    <div>
      <p>Count: {count}</p>
      {count > 10 && <p style={{color: "red"}}>Warning: {count}!</p>}
      <button onClick={() => setCount(count + 1)}>Increment</button>
    </div>
  );
}
// React automatically updates only the changed parts of the DOM
```

### Key React Concepts

- **Components:** Reusable UI pieces (like Python classes or functions)
- **State:** Data that changes over time and triggers re-renders
- **Props:** Data passed from parent to child component (like function arguments)
- **Virtual DOM:** React's in-memory representation of the UI (React diffs it to find minimal DOM updates)
- **JSX:** JavaScript + XML — HTML-like syntax inside JavaScript files

---

## 2. Components — Functional Components with JSX

A **component** is a JavaScript function that returns JSX (HTML-like syntax).

```jsx
// ===== SIMPLEST COMPONENT =====
function HelloWorld() {
  return <h1>Hello, World!</h1>;
}

// ===== JSX RULES =====
function JsxRules() {
  const name = "Jane";
  const isLoggedIn = true;
  const items = ["Apple", "Banana", "Cherry"];

  return (
    // 1. JSX must have ONE root element (or use <> fragment)
    <div className="container"> {/* className, not class */}

      {/* 2. Expressions in curly braces */}
      <h1>Hello, {name}!</h1>
      <p>2 + 2 = {2 + 2}</p>
      <p>Uppercase: {name.toUpperCase()}</p>

      {/* 3. Attributes use camelCase */}
      <input
        type="text"
        onChange={handleChange}
        placeholder="Enter text"
        tabIndex={1}         {/* Number attributes use curly braces */}
        style={{ color: "blue", fontSize: "16px" }} {/* Inline style = object */}
        aria-label="Search" {/* aria- and data- stay hyphenated */}
        data-testid="search-input"
      />

      {/* 4. Self-closing tags must close */}
      <img src="/logo.png" alt="Logo" />
      <br />
      <input type="text" />

      {/* 5. for → htmlFor (for is a JS keyword) */}
      <label htmlFor="email">Email</label>
      <input type="email" id="email" />

    </div>
  );
}

// ===== FRAGMENT: Multiple root elements =====
function MultipleRoots() {
  return (
    <>  {/* React.Fragment shorthand — renders no DOM element */}
      <h1>Title</h1>
      <p>Paragraph</p>
    </>
  );
}

// ===== COMPONENT COMPOSITION =====
function Avatar({ src, alt, size = 40 }) {
  return (
    <img
      src={src}
      alt={alt}
      width={size}
      height={size}
      style={{ borderRadius: "50%", objectFit: "cover" }}
    />
  );
}

function UserBadge({ user }) {
  return (
    <div className="user-badge">
      <Avatar src={user.avatarUrl} alt={`${user.name}'s avatar`} size={32} />
      <span>{user.name}</span>
      {user.isAdmin && <span className="badge">Admin</span>}
    </div>
  );
}

function NavBar() {
  return (
    <nav className="navbar">
      <a href="/" className="logo">MyApp</a>
      <UserBadge user={{ name: "Jane", avatarUrl: "/jane.jpg", isAdmin: true }} />
    </nav>
  );
}
```

---

## 3. Props — Passing Data Down

**Props** (properties) are how parent components pass data to child components. They're read-only in the child.

```jsx
// ===== BASIC PROPS =====
function Card({ title, description, imageUrl, variant = "default" }) {
  // Destructured props in function parameters
  return (
    <div className={`card card--${variant}`}>
      {imageUrl && <img src={imageUrl} alt={title} />}
      <div className="card__body">
        <h2 className="card__title">{title}</h2>
        <p className="card__description">{description}</p>
      </div>
    </div>
  );
}

// Usage:
function App() {
  return (
    <>
      <Card
        title="Getting Started"
        description="Learn the basics of our platform"
        imageUrl="/images/getting-started.jpg"
        variant="featured"
      />
      <Card
        title="API Documentation"
        description="Explore our REST API endpoints"
        // No imageUrl — component handles it with conditional rendering
      />
    </>
  );
}

// ===== CHILDREN PROP =====
function Container({ children, className = "" }) {
  return (
    <div className={`container ${className}`}>
      {children}  {/* Render whatever is between open and close tags */}
    </div>
  );
}

function Button({ children, onClick, variant = "primary", disabled = false }) {
  return (
    <button
      className={`btn btn--${variant}`}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}

// Usage:
<Container className="dashboard">
  <h1>Dashboard</h1>
  <Button onClick={() => alert("Clicked!")} variant="primary">
    🚀 Get Started
  </Button>
</Container>

// ===== PASSING FUNCTIONS AS PROPS =====
function Modal({ title, children, onClose, onConfirm, isLoading }) {
  return (
    <div className="modal-overlay">
      <div className="modal">
        <header className="modal__header">
          <h2>{title}</h2>
          <button onClick={onClose} aria-label="Close modal">✕</button>
        </header>
        <div className="modal__body">{children}</div>
        <footer className="modal__footer">
          <Button onClick={onClose} variant="secondary">Cancel</Button>
          <Button onClick={onConfirm} disabled={isLoading}>
            {isLoading ? "Loading..." : "Confirm"}
          </Button>
        </footer>
      </div>
    </div>
  );
}

// Usage:
<Modal
  title="Delete Account"
  onClose={() => setShowModal(false)}
  onConfirm={handleDeleteAccount}
  isLoading={isDeleting}
>
  <p>Are you sure you want to delete your account? This cannot be undone.</p>
</Modal>
```

---

## 4. State — useState Hook

**State** is data that changes over time and causes React to re-render the component.

```jsx
import { useState } from "react";

// ===== COUNTER EXAMPLE =====
function Counter() {
  // useState returns [currentValue, setterFunction]
  const [count, setCount] = useState(0); // Initial value: 0

  return (
    <div>
      <p>Count: {count}</p>
      <button onClick={() => setCount(count + 1)}>+</button>
      <button onClick={() => setCount(count - 1)}>−</button>
      <button onClick={() => setCount(0)}>Reset</button>
    </div>
  );
}

// ===== LOGIN FORM EXAMPLE (critical for backend engineers) =====
function LoginForm() {
  // Each piece of form data is a state variable
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault(); // Prevent page reload (HTML form default)
    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,      // ← These come from state
          password,   // ← Tied to input via onChange handlers
          remember_me: rememberMe
        })
      });

      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || "Login failed");
      }

      const { access_token } = await response.json();
      localStorage.setItem("access_token", access_token);
      window.location.href = "/dashboard"; // Redirect

    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="login-card">
      <h1>Sign In</h1>

      {/* Show error if exists */}
      {error && (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="email">Email</label>
          <input
            type="email"
            id="email"
            value={email}                             {/* Controlled input: value from state */}
            onChange={(e) => setEmail(e.target.value)} {/* Update state on change */}
            required
            disabled={isLoading}
          />
        </div>

        <div className="form-group">
          <label htmlFor="password">Password</label>
          <input
            type="password"
            id="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            disabled={isLoading}
          />
        </div>

        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={rememberMe}
            onChange={(e) => setRememberMe(e.target.checked)} {/* .checked for checkboxes */}
          />
          Remember me
        </label>

        <button type="submit" disabled={isLoading}>
          {isLoading ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </div>
  );
}

// ===== OBJECT STATE (for complex forms) =====
function RegistrationForm() {
  const [formData, setFormData] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    role: "user"
  });

  // Update one field at a time (spread to keep other fields)
  function handleChange(event) {
    const { name, value, type, checked } = event.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value
    }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const response = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(formData) // formData matches FastAPI's RegisterRequest model
    });
    // Handle response...
  }

  return (
    <form onSubmit={handleSubmit}>
      <input name="first_name" value={formData.first_name} onChange={handleChange} />
      <input name="last_name" value={formData.last_name} onChange={handleChange} />
      <input name="email" type="email" value={formData.email} onChange={handleChange} />
      <input name="password" type="password" value={formData.password} onChange={handleChange} />
      <select name="role" value={formData.role} onChange={handleChange}>
        <option value="user">User</option>
        <option value="admin">Admin</option>
      </select>
      <button type="submit">Register</button>
    </form>
  );
}
```

---

## 5. useEffect — Side Effects and API Calls

`useEffect` runs code after the component renders. It's used for:
- Fetching data from APIs
- Setting up subscriptions / WebSockets
- Updating the document title
- Starting/stopping timers

```jsx
import { useState, useEffect } from "react";

// ===== BASIC useEffect =====
function UserProfile({ userId }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    // This function runs after every render... unless we specify dependencies

    async function fetchUser() {
      try {
        setIsLoading(true);
        setError(null);

        const token = localStorage.getItem("access_token");
        const response = await fetch(`/api/users/${userId}`, {
          headers: { "Authorization": `Bearer ${token}` }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const userData = await response.json();
        setUser(userData);
      } catch (err) {
        setError(err.message);
      } finally {
        setIsLoading(false);
      }
    }

    fetchUser();

    // Cleanup function (optional):
    // Runs before next effect execution or when component unmounts
    return () => {
      // Cancel pending requests, clear timers, unsubscribe, etc.
    };

  }, [userId]); // Dependencies array: re-run effect when userId changes

  // Rendering states
  if (isLoading) return <div className="spinner">Loading...</div>;
  if (error) return <div className="error">Error: {error}</div>;
  if (!user) return <div>No user found</div>;

  return (
    <div className="profile">
      <h1>{user.first_name} {user.last_name}</h1>
      <p>{user.email}</p>
    </div>
  );
}

// ===== DEPENDENCY ARRAY RULES =====
useEffect(() => {
  // Run once: when component mounts
  // (empty array = no dependencies = never re-run after first render)
}, []);

useEffect(() => {
  // Run on every render
  // (no array = always re-run after every render)
});

useEffect(() => {
  // Run when userId OR token changes
}, [userId, token]);

// ===== CLEANUP EXAMPLE: WebSocket subscription =====
function NotificationBell({ userId }) {
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/notifications/${userId}`);

    ws.onmessage = (event) => {
      const notification = JSON.parse(event.data);
      if (notification.type === "new_notification") {
        setUnreadCount(prev => prev + 1);
      }
    };

    ws.onerror = console.error;

    // Cleanup: close WebSocket when component unmounts
    return () => {
      ws.close();
    };
  }, [userId]);

  return (
    <button className="notification-bell">
      🔔 {unreadCount > 0 && <span className="badge">{unreadCount}</span>}
    </button>
  );
}

// ===== CUSTOM HOOK: Reusable fetch logic =====
function useFetch(url, options = {}) {
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false; // Prevent state update if component unmounts

    async function fetchData() {
      try {
        setIsLoading(true);
        setError(null);

        const token = localStorage.getItem("access_token");
        const response = await fetch(url, {
          ...options,
          headers: {
            "Content-Type": "application/json",
            ...(token ? { "Authorization": `Bearer ${token}` } : {}),
            ...options.headers
          }
        });

        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          throw new Error(errorData.detail || `HTTP ${response.status}`);
        }

        const json = await response.json();
        if (!cancelled) setData(json);

      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    fetchData();
    return () => { cancelled = true; };

  }, [url]); // Re-fetch when URL changes

  return { data, isLoading, error };
}

// Usage (clean and simple):
function UserList() {
  const { data: users, isLoading, error } = useFetch("/api/users");

  if (isLoading) return <p>Loading...</p>;
  if (error) return <p>Error: {error}</p>;

  return (
    <ul>
      {users?.map(user => (
        <li key={user.id}>{user.name}</li>
      ))}
    </ul>
  );
}
```

---

## 6. Event Handlers

```jsx
function EventExamples() {
  // ===== CLICK =====
  function handleClick(event) {
    console.log("Clicked!", event.target);
  }

  // With data:
  function handleDeleteUser(userId) {
    console.log("Delete user:", userId);
  }

  // ===== SUBMIT =====
  function handleSubmit(event) {
    event.preventDefault(); // ← ALWAYS do this for forms
    // Otherwise: form submits with GET/POST HTML behavior (page reload)
    const data = new FormData(event.target);
    console.log(Object.fromEntries(data));
  }

  // ===== CHANGE (text input, select, textarea) =====
  function handleChange(event) {
    const { name, value, type, checked, files } = event.target;
    // type = "checkbox" → use .checked
    // type = "file" → use .files[0]
    console.log(`${name}: ${type === "checkbox" ? checked : value}`);
  }

  // ===== KEY EVENTS =====
  function handleKeyDown(event) {
    if (event.key === "Enter") {
      submitSearch();
    }
    if (event.key === "Escape") {
      closeModal();
    }
    if (event.ctrlKey && event.key === "k") { // Ctrl+K
      event.preventDefault();
      openCommandPalette();
    }
  }

  // ===== FOCUS / BLUR =====
  function handleFocus(e) { e.target.select(); } // Select all text on focus
  function handleBlur(e) { validateField(e.target); }

  // ===== MOUSE EVENTS =====
  const handleMouseEnter = () => setIsHovered(true);
  const handleMouseLeave = () => setIsHovered(false);

  return (
    <div>
      <button onClick={handleClick}>Click me</button>

      {/* Pass arguments with arrow function */}
      <button onClick={() => handleDeleteUser(42)}>Delete User 42</button>

      {/* Inline handler */}
      <button onClick={() => setCount(c => c + 1)}>Increment</button>

      <form onSubmit={handleSubmit}>
        <input
          name="search"
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          onFocus={handleFocus}
          onBlur={handleBlur}
        />
      </form>

      <div
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
      >
        Hover me
      </div>
    </div>
  );
}
```

---

## 7. Conditional Rendering

```jsx
function Dashboard({ user, isAdmin }) {
  const hasNotifications = true;
  const notificationCount = 5;

  return (
    <div>
      {/* If/else with ternary */}
      {user
        ? <p>Welcome, {user.name}!</p>
        : <p>Please log in.</p>
      }

      {/* Simple condition with && (short-circuit) */}
      {isAdmin && <AdminPanel />}

      {/* Watch out: 0 is falsy but renders as "0" in JSX! */}
      {notificationCount > 0 && <span className="badge">{notificationCount}</span>}
      {/* ❌ Bug: notificationCount && <span> → renders "0" if count is 0 */}
      {/* ✅ Fix: */ notificationCount !== 0 && <span>{notificationCount}</span>}

      {/* Nullish coalescing for defaults */}
      <p>{user?.bio ?? "No bio provided"}</p>

      {/* Conditional className */}
      <button className={`btn ${isAdmin ? "btn--admin" : "btn--user"}`}>
        Dashboard
      </button>

      {/* Conditional styles */}
      <div style={{ display: user ? "block" : "none" }}>
        User content
      </div>

      {/* Early return pattern (cleaner for complex conditions) */}
    </div>
  );
}

// ===== LOADING/ERROR/SUCCESS PATTERN (very common) =====
function UserCard({ userId }) {
  const [state, setState] = useState("idle"); // idle | loading | success | error
  const [user, setUser] = useState(null);
  const [error, setError] = useState(null);

  // Render based on state
  if (state === "loading") {
    return (
      <div className="card card--skeleton">
        <div className="skeleton skeleton--avatar" />
        <div className="skeleton skeleton--text" />
        <div className="skeleton skeleton--text" />
      </div>
    );
  }

  if (state === "error") {
    return (
      <div className="card card--error">
        <p>Failed to load user: {error}</p>
        <button onClick={() => loadUser()}>Try again</button>
      </div>
    );
  }

  if (state === "success" && user) {
    return (
      <div className="card">
        <img src={user.avatarUrl} alt={user.name} />
        <h2>{user.name}</h2>
        <p>{user.email}</p>
      </div>
    );
  }

  return null; // idle state
}
```

---

## 8. Lists and Keys

```jsx
function UserList({ users }) {
  return (
    <ul className="user-list">
      {users.map(user => (
        // key: unique identifier for each list item
        // React uses this to efficiently update the DOM
        // ❌ Don't use index as key if list order can change
        // ✅ Use a stable unique ID
        <li key={user.id} className="user-list__item">
          <img src={user.avatarUrl} alt={user.name} />
          <div>
            <strong>{user.name}</strong>
            <span>{user.email}</span>
          </div>
          <span className={`badge badge--${user.role}`}>{user.role}</span>
        </li>
      ))}
    </ul>
  );
}

// ===== NESTED LISTS =====
function ProjectList({ projects }) {
  return (
    <div className="projects">
      {projects.map(project => (
        <div key={project.id} className="project-card">
          <h2>{project.name}</h2>
          <ul>
            {project.tasks.map(task => (
              <li key={task.id}>{task.title}</li>
              // key only needs to be unique among siblings, not globally
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

// ===== EMPTY STATE =====
function DataTable({ rows }) {
  if (rows.length === 0) {
    return (
      <div className="empty-state">
        <p>No data found.</p>
      </div>
    );
  }

  return (
    <table>
      <tbody>
        {rows.map(row => (
          <tr key={row.id}>
            <td>{row.name}</td>
            <td>{row.value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

---

## 9. React Router — Basic Routing Concept

React Router allows navigation between different "pages" without full page reloads.

```jsx
// Install: npm install react-router-dom
import { BrowserRouter, Routes, Route, Link, useParams, useNavigate } from "react-router-dom";

// ===== APP SETUP =====
function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Route: path → component */}
        <Route path="/" element={<HomePage />} />
        <Route path="/users" element={<UserListPage />} />
        <Route path="/users/:userId" element={<UserDetailPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={
          <PrivateRoute>  {/* Protect route if not logged in */}
            <DashboardPage />
          </PrivateRoute>
        } />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
}

// ===== NAVIGATION =====
function NavBar() {
  return (
    <nav>
      {/* Link: like <a> but no page reload */}
      <Link to="/">Home</Link>
      <Link to="/users">Users</Link>
      <Link to="/dashboard">Dashboard</Link>
    </nav>
  );
}

// ===== URL PARAMS =====
function UserDetailPage() {
  const { userId } = useParams(); // Gets :userId from URL
  // URL: /users/42 → userId = "42"

  const { data: user, isLoading } = useFetch(`/api/users/${userId}`);

  if (isLoading) return <p>Loading...</p>;
  return <h1>{user.name}</h1>;
}

// ===== PROGRAMMATIC NAVIGATION =====
function LoginPage() {
  const navigate = useNavigate();

  async function handleLogin(formData) {
    await login(formData);
    navigate("/dashboard"); // Redirect after login
  }
}

// ===== PROTECTED ROUTE =====
function PrivateRoute({ children }) {
  const token = localStorage.getItem("access_token");
  const navigate = useNavigate();

  useEffect(() => {
    if (!token) navigate("/login");
  }, [token, navigate]);

  if (!token) return null;
  return children;
}
```

---

## 10. Making API Calls with Axios

**Axios** is a popular HTTP client library that wraps fetch with more features (interceptors, automatic JSON, better error handling).

```bash
# Install:
npm install axios
```

```jsx
import axios from "axios";

// ===== SETUP: Create an axios instance =====
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  headers: {
    "Content-Type": "application/json"
  },
  timeout: 10000  // 10 second timeout
});

// Request interceptor: add token to every request
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: handle 401 globally
api.interceptors.response.use(
  (response) => response,  // 2xx: pass through
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// ===== GET /users =====
async function getUsers({ page = 1, limit = 20, search = "" } = {}) {
  try {
    const response = await api.get("/api/users", {
      params: { page, limit, q: search || undefined }
    });
    // axios automatically parses JSON
    // response.data = the parsed JSON
    return response.data;
  } catch (error) {
    // axios wraps the response in error.response
    if (error.response) {
      throw new Error(error.response.data.detail || `HTTP ${error.response.status}`);
    }
    throw new Error("Network error");
  }
}

// ===== POST /auth/login =====
async function login(email, password) {
  try {
    const response = await api.post("/api/auth/login", {
      email,     // Sent as JSON body
      password
    });
    return response.data; // { access_token: "...", token_type: "bearer" }
  } catch (error) {
    if (error.response?.status === 401) {
      throw new Error("Invalid email or password");
    }
    if (error.response?.status === 422) {
      // FastAPI validation error format:
      // { detail: [{ loc: ["body", "email"], msg: "...", type: "..." }] }
      const details = error.response.data.detail;
      const messages = details.map(d => `${d.loc.join(".")}: ${d.msg}`).join(", ");
      throw new Error(`Validation error: ${messages}`);
    }
    throw new Error("Login failed");
  }
}

// ===== Complete Login Component with Axios =====
function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      const { access_token } = await login(email, password);
      localStorage.setItem("access_token", access_token);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      {error && <div className="alert--error">{error}</div>}
      <input
        type="email"
        value={email}
        onChange={e => setEmail(e.target.value)}
        placeholder="Email"
        required
      />
      <input
        type="password"
        value={password}
        onChange={e => setPassword(e.target.value)}
        placeholder="Password"
        required
      />
      <button type="submit" disabled={isLoading}>
        {isLoading ? "Signing in..." : "Sign In"}
      </button>
    </form>
  );
}

// ===== Complete User List Component =====
function UsersPage() {
  const [users, setUsers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const data = await getUsers({ page, search });
        setUsers(data.items);
      } catch (err) {
        setError(err.message);
      } finally {
        setIsLoading(false);
      }
    }
    load();
  }, [page, search]);

  const debouncedSearch = useMemo(
    () => debounce((value) => setSearch(value), 300),
    []
  );

  async function handleDeleteUser(userId) {
    if (!window.confirm("Delete this user?")) return;
    try {
      await api.delete(`/api/users/${userId}`);
      setUsers(prev => prev.filter(u => u.id !== userId)); // Optimistic update
    } catch (err) {
      alert(`Failed to delete: ${err.message}`);
    }
  }

  return (
    <div>
      <input
        type="search"
        placeholder="Search users..."
        onChange={e => debouncedSearch(e.target.value)}
      />

      {isLoading && <div className="spinner" />}
      {error && <p className="error">{error}</p>}

      {!isLoading && !error && (
        <table>
          <thead>
            <tr><th>Name</th><th>Email</th><th>Role</th><th>Actions</th></tr>
          </thead>
          <tbody>
            {users.map(user => (
              <tr key={user.id}>
                <td>{user.first_name} {user.last_name}</td>
                <td>{user.email}</td>
                <td>{user.role}</td>
                <td>
                  <button onClick={() => handleDeleteUser(user.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <button onClick={() => setPage(p => p - 1)} disabled={page === 1}>Previous</button>
      <button onClick={() => setPage(p => p + 1)}>Next</button>
    </div>
  );
}
```

---

## 11. Context API — Global State Overview

Context lets you share state across many components without passing props at every level.

```jsx
import { createContext, useContext, useState } from "react";

// ===== CREATE CONTEXT =====
const AuthContext = createContext(null);

// ===== PROVIDER: Wraps your app, holds shared state =====
function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem("access_token"));

  async function login(email, password) {
    const response = await api.post("/api/auth/login", { email, password });
    const { access_token, user: userData } = response.data;
    setToken(access_token);
    setUser(userData);
    localStorage.setItem("access_token", access_token);
  }

  function logout() {
    setToken(null);
    setUser(null);
    localStorage.removeItem("access_token");
  }

  const value = {
    user,
    token,
    isAuthenticated: !!token,
    login,
    logout
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

// ===== CUSTOM HOOK: Access auth from any component =====
function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}

// ===== USAGE: Access auth state anywhere in the tree =====
function App() {
  return (
    <AuthProvider>        {/* Wrap whole app */}
      <Router>
        <NavBar />       {/* Can use useAuth() */}
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/dashboard" element={<Dashboard />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

function NavBar() {
  const { user, isAuthenticated, logout } = useAuth(); // Access from context

  return (
    <nav>
      {isAuthenticated ? (
        <>
          <span>Welcome, {user.first_name}!</span>
          <button onClick={logout}>Logout</button>
        </>
      ) : (
        <Link to="/login">Login</Link>
      )}
    </nav>
  );
}
```

---

## 12. The Complete Data Flow Diagram

This is the most important diagram in this entire bootcamp for understanding full-stack communication.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           BROWSER (React App)                           │
│                                                                         │
│  1. User types email + password in the LoginForm component              │
│     ↓ onChange handlers                                                 │
│  2. React updates state: setEmail(), setPassword()                      │
│     ↓ User clicks "Sign In"                                             │
│  3. onSubmit handler fires                                              │
│     event.preventDefault()                                             │
│     ↓                                                                   │
│  4. axios.post("/api/auth/login", { email, password })                  │
│     ↓ axios serializes to JSON, adds headers                            │
│  5. Browser sends HTTP request:                                         │
│     POST http://localhost:8000/api/auth/login HTTP/1.1                  │
│     Content-Type: application/json                                      │
│     Origin: http://localhost:3000                                       │
│     Body: {"email":"jane@example.com","password":"secret"}             │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ HTTP over network (or localhost)
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      FASTAPI BACKEND                                    │
│                                                                         │
│  6. CORSMiddleware processes preflight (if needed)                      │
│     Adds Access-Control-Allow-Origin header                             │
│     ↓                                                                   │
│  7. Router matches: POST /api/auth/login                                │
│     ↓                                                                   │
│  8. Pydantic validates request body:                                    │
│     class LoginRequest(BaseModel):                                      │
│         email: EmailStr                                                 │
│         password: str                                                   │
│     → If invalid: returns 422 Unprocessable Entity                      │
│     ↓                                                                   │
│  9. Service layer:                                                      │
│     user = await user_service.get_by_email(email)                      │
│     if not user: raise 401                                             │
│     if not verify_password(password, user.hashed_pw): raise 401        │
│     ↓                                                                   │
│  10. Generate JWT:                                                      │
│      token = create_access_token({"sub": str(user.id),                 │
│                                   "exp": datetime.now() + timedelta(...)│
│      ↓                                                                  │
│  11. Return response:                                                   │
│      HTTP/1.1 200 OK                                                    │
│      Content-Type: application/json                                     │
│      Access-Control-Allow-Origin: http://localhost:3000                 │
│      Body: {"access_token": "eyJhbG...", "token_type": "bearer"}       │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ Response
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        BROWSER (React App continued)                    │
│                                                                         │
│  12. axios receives response                                            │
│      response.data = { access_token: "eyJhbG...", token_type: "bearer"}│
│      ↓                                                                  │
│  13. React stores token:                                                │
│      localStorage.setItem("access_token", access_token)                │
│      setUser(userData)  → triggers re-render                           │
│      ↓                                                                  │
│  14. Navigate to dashboard:                                             │
│      navigate("/dashboard")                                             │
│      ↓                                                                  │
│  15. Dashboard loads, useEffect triggers:                               │
│      axios.get("/api/users/me", {                                       │
│        headers: { "Authorization": "Bearer eyJhbG..." }               │
│      })                                                                 │
│      ↓                                                                  │
│  16. FastAPI's auth dependency:                                         │
│      async def get_current_user(token = Depends(oauth2_scheme)):       │
│          payload = jwt.decode(token, SECRET_KEY)                       │
│          user = await get_user(payload["sub"])                          │
│          return user                                                    │
│      ↓                                                                  │
│  17. Protected endpoint runs with user context                          │
│  18. Returns user data → React renders dashboard                        │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 13. Environment Variables in React

React apps use environment variables to configure different environments (development, staging, production).

```bash
# In Create React App (CRA), variables MUST start with REACT_APP_
# In Vite projects, variables MUST start with VITE_
```

```bash
# .env (for local development — DO NOT commit to git)
REACT_APP_API_URL=http://localhost:8000
REACT_APP_WEBSOCKET_URL=ws://localhost:8000
REACT_APP_ENVIRONMENT=development

# .env.production (used when building for production)
REACT_APP_API_URL=https://api.myapp.com
REACT_APP_WEBSOCKET_URL=wss://api.myapp.com
REACT_APP_ENVIRONMENT=production

# .env.example (commit this — shows what vars are needed)
REACT_APP_API_URL=
REACT_APP_ENVIRONMENT=
```

```javascript
// Access in your code:
const API_URL = process.env.REACT_APP_API_URL;
console.log(process.env.REACT_APP_ENVIRONMENT); // "development" or "production"

// Use in axios setup:
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000"
});

// Vite uses import.meta.env:
const API_URL = import.meta.env.VITE_API_URL;
```

> ⚠️ **Security:** Environment variables in React are **bundled into the JavaScript** that's served to users. They're visible in the browser! Never put secrets, private API keys, or passwords in frontend env variables. Only put public config (API base URLs, feature flags, etc.)

---

## 14. Try It Yourself Exercises

### Exercise 1 — Component Hierarchy
Design the component tree for a "Project Management Dashboard" with:
- Sidebar navigation
- Header with user menu
- Main content area showing a list of projects
- Each project card with name, status, and members

Draw the hierarchy and decide: what goes in props, what goes in state, what goes in context?

### Exercise 2 — Login Form
Build a complete login form component that:
- Has controlled inputs for email and password
- Shows a loading spinner during the API call
- Shows error messages from FastAPI (including 422 validation errors formatted nicely)
- Stores the token in localStorage on success
- Redirects to `/dashboard` on success

### Exercise 3 — User Table
Build a `UsersTable` component that:
- Fetches `GET /api/users` with pagination (page, limit params)
- Shows loading skeleton while fetching
- Shows each user in a row with their ID, name, email, role, and a Delete button
- Delete sends `DELETE /api/users/:id` and removes the row optimistically
- Search input that debounces and filters results

### Exercise 4 — Auth Context
Implement a full `AuthContext` with:
- `user`, `token`, `isAuthenticated` state
- `login(email, password)` function
- `logout()` function
- `refreshToken()` function that hits `POST /api/auth/refresh`
- A `PrivateRoute` component that redirects to `/login` if not authenticated

### Exercise 5 — Axios Interceptor + Refresh Token
Implement an axios setup with:
- Request interceptor that adds the Bearer token
- Response interceptor that:
  - On 401: tries to refresh the token using `POST /api/auth/refresh`
  - If refresh succeeds: retries the original failed request
  - If refresh fails: clears tokens and redirects to `/login`

---

## Summary

You've covered the essential frontend knowledge for a backend engineer:

| Topic | Key Takeaway |
|---|---|
| HTML | Forms send data with `name` attributes as keys |
| CSS | Box model, Flexbox, Grid, responsive design |
| JavaScript | Async/await, closures, event loop |
| Fetch/Axios | How HTTP requests leave the browser |
| CORS | Why it happens, how to fix it in FastAPI |
| React State | `useState` drives UI, controlled inputs |
| React useEffect | API calls, cleanup, dependency array |
| JWT Flow | Token stored in localStorage, sent in Authorization header |
| Data Flow | User form → React state → HTTP request → FastAPI → response → React re-render |

---

*This completes Phase 01: Frontend Overview. You now have the foundation to understand any full-stack discussion.*
