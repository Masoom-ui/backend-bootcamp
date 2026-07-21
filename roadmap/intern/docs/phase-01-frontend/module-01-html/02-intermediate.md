# 🟡 Intermediate — Forms, Accessibility & Data

> **Difficulty:** Intermediate | **Time:** 2–3 hours | **Goal:** Understand how HTML forms communicate with backends, validation, accessibility, and data attributes

---

## Table of Contents

1. [Form Validation Attributes](#1-form-validation-attributes)
2. [How Forms Submit Data to a Backend](#2-how-forms-submit-data-to-a-backend)
3. [Form Encoding Types](#3-form-encoding-types)
4. [Accessibility — ARIA & Best Practices](#4-accessibility--aria--best-practices)
5. [HTML Tables for Data Display](#5-html-tables-for-data-display)
6. [HTML5 Data Attributes](#6-html5-data-attributes)
7. [Multi-page App HTML Structure](#7-multi-page-app-html-structure)
8. [What the Backend Receives](#8-what-the-backend-receives)
9. [Try It Yourself Exercises](#9-try-it-yourself-exercises)

---

## 1. Form Validation Attributes

HTML5 provides built-in validation that runs **in the browser before the form is submitted**. This is called **client-side validation**.

> ⚠️ **Critical backend rule:** Client-side validation is a convenience for users, not a security measure. A user can bypass it with browser developer tools or by sending a raw HTTP request (via `curl`, Postman, or a script). **Always validate data on the backend too.**

### Complete Validation Attributes Reference

```html
<form action="/api/register" method="POST" novalidate>
  <!--
    novalidate: disables browser's built-in validation UI
    (remove this in production to enable browser validation)
    Useful when you want to implement custom error messages with JS
  -->

  <!-- required: field must have a non-empty value to submit -->
  <input type="text" name="username" required />

  <!-- minlength / maxlength: character count constraints -->
  <input
    type="text"
    name="username"
    minlength="3"
    maxlength="20"
    required
  />

  <!-- min / max: numeric value constraints -->
  <input type="number" name="age" min="18" max="120" required />

  <!-- min / max on dates -->
  <input
    type="date"
    name="booking_date"
    min="2024-01-01"
    max="2024-12-31"
    required
  />

  <!-- pattern: must match this JavaScript regex -->
  <!-- Username: letters, numbers, underscores only -->
  <input
    type="text"
    name="username"
    pattern="[a-zA-Z0-9_]+"
    title="Only letters, numbers, and underscores allowed"
    required
  />

  <!-- Phone number format -->
  <input
    type="tel"
    name="phone"
    pattern="\+?[1-9]\d{1,14}"
    title="Enter a valid international phone number"
    placeholder="+15551234567"
  />

  <!-- Password complexity: min 8 chars, at least one letter and one number -->
  <input
    type="password"
    name="password"
    pattern="(?=.*[A-Za-z])(?=.*\d).{8,}"
    title="Password must be at least 8 characters and contain letters and numbers"
    required
  />

  <!-- step: for number/range inputs, value must be a multiple of step -->
  <!-- Only allows whole numbers (step="1" is also default) -->
  <input type="number" name="quantity" min="1" max="100" step="1" />

  <!-- step with decimal — allows increments of 0.5 -->
  <input type="number" name="rating" min="0" max="5" step="0.5" />

  <!-- size: display width (not validation) -->
  <input type="text" name="zip_code" size="10" maxlength="10" />

  <!-- readonly: user can see but not edit -->
  <input type="text" name="user_id" value="usr_12345" readonly />

  <!-- disabled: not sent with form at all -->
  <input type="text" name="invite_code" value="BETA2024" disabled />

  <!-- autocomplete hints: helps password managers and browsers -->
  <input type="text" name="first_name" autocomplete="given-name" />
  <input type="email" name="email" autocomplete="email" />
  <input type="password" name="password" autocomplete="new-password" />

  <button type="submit">Register</button>
</form>
```

### Custom Validation Messages

To show custom error messages instead of browser defaults:

```html
<form id="signup-form">
  <div class="field">
    <label for="email">Email</label>
    <input
      type="email"
      id="email"
      name="email"
      required
      aria-describedby="email-error"
    />
    <span id="email-error" class="error-message" role="alert"></span>
  </div>

  <button type="submit">Sign Up</button>
</form>

<script>
  const form = document.getElementById('signup-form');
  const emailInput = document.getElementById('email');
  const emailError = document.getElementById('email-error');

  emailInput.addEventListener('invalid', (e) => {
    e.preventDefault(); // Stop browser's default bubble
    if (emailInput.validity.valueMissing) {
      emailError.textContent = 'Please enter your email address.';
    } else if (emailInput.validity.typeMismatch) {
      emailError.textContent = 'That doesn\'t look like a valid email.';
    }
  });

  emailInput.addEventListener('input', () => {
    emailError.textContent = ''; // Clear error when user types
  });
</script>
```

### Validation API Reference

The `validity` object on an input has these boolean properties:

| Property | True when... |
|---|---|
| `validity.valid` | All constraints are satisfied |
| `validity.valueMissing` | `required` but empty |
| `validity.typeMismatch` | Value doesn't match `type` (e.g., invalid email) |
| `validity.patternMismatch` | Doesn't match `pattern` regex |
| `validity.tooShort` | Shorter than `minlength` |
| `validity.tooLong` | Longer than `maxlength` |
| `validity.rangeUnderflow` | Below `min` |
| `validity.rangeOverflow` | Above `max` |
| `validity.stepMismatch` | Not a valid `step` increment |

---

## 2. How Forms Submit Data to a Backend

Understanding this flow is **essential** for backend engineers.

### The GET Submission Flow

```
User clicks Search → Browser builds URL → Navigates to new URL → Backend receives query params
```

```html
<form action="/search" method="GET">
  <input type="text" name="q" value="python tutorial" />
  <input type="number" name="page" value="1" />
  <button type="submit">Search</button>
</form>
```

**What happens:**
1. Browser collects all named inputs: `q=python+tutorial`, `page=1`
2. Builds URL: `/search?q=python+tutorial&page=1`
3. Navigates the browser to that URL
4. Backend receives a GET request at `/search` with query parameters

**FastAPI handler:**
```python
@app.get("/search")
async def search(q: str, page: int = 1):
    # q = "python tutorial"
    # page = 1
    return {"results": [...]}
```

### The POST Submission Flow

```
User clicks Submit → Browser builds request body → Sends HTTP POST → Backend receives body
```

```html
<form action="/api/auth/login" method="POST">
  <input type="email" name="email" value="jane@example.com" />
  <input type="password" name="password" value="secret123" />
  <button type="submit">Log In</button>
</form>
```

**What happens:**
1. Browser collects all named inputs
2. Builds request body: `email=jane%40example.com&password=secret123`
3. Sets `Content-Type: application/x-www-form-urlencoded`
4. Sends HTTP POST to `/api/auth/login`

**HTTP Request that leaves the browser:**
```
POST /api/auth/login HTTP/1.1
Host: myapp.com
Content-Type: application/x-www-form-urlencoded
Content-Length: 44

email=jane%40example.com&password=secret123
```

**FastAPI handler:**
```python
from fastapi import Form

@app.post("/api/auth/login")
async def login(
    email: str = Form(...),
    password: str = Form(...)
):
    # email = "jane@example.com"  (URL-decoded automatically)
    # password = "secret123"
    ...
```

### The action Attribute

```html
<!-- Absolute URL — sends to different server (cross-origin) -->
<form action="https://api.myapp.com/submit" method="POST">

<!-- Relative URL — sends to same server -->
<form action="/api/contact" method="POST">

<!-- No action — submits to current URL -->
<form method="POST">

<!-- JavaScript hijacked — action is bypassed by JS -->
<form action="/api/submit" method="POST" id="my-form">
  <!-- JS will intercept onsubmit and use fetch() instead -->
</form>
```

> 📌 **Modern web:** In React/Vue/Angular apps, forms almost never use the HTML `action` attribute. Instead, JavaScript intercepts the submit event and uses `fetch()` or `axios()` to send data as JSON. But understanding `action` is important because many backend systems (Django forms, PHP, Jinja2 templates) still rely on it.

---

## 3. Form Encoding Types

The `enctype` attribute on `<form>` controls how data is encoded in the request body.

### application/x-www-form-urlencoded (Default)

```html
<form action="/api/update-profile" method="POST">
  <!-- enctype defaults to application/x-www-form-urlencoded -->
  <input type="text" name="username" value="jane_doe" />
  <input type="text" name="bio" value="I love Python & APIs!" />
  <button type="submit">Save</button>
</form>
```

**Resulting request body:**
```
username=jane_doe&bio=I+love+Python+%26+APIs%21
```

Rules of URL encoding:
- Spaces → `+` or `%20`
- `&` → `%26`
- `@` → `%40`
- `/` → `%2F`

This is efficient for text-only data but **cannot handle binary file data**.

### multipart/form-data

Required when your form includes **file uploads**. Each field becomes a separate "part" in the request.

```html
<form action="/api/upload" method="POST" enctype="multipart/form-data">
  <input type="text" name="title" value="My Photo" />
  <input type="file" name="photo" />
  <button type="submit">Upload</button>
</form>
```

**Resulting raw HTTP request:**
```
POST /api/upload HTTP/1.1
Content-Type: multipart/form-data; boundary=----WebKitFormBoundaryABC123

------WebKitFormBoundaryABC123
Content-Disposition: form-data; name="title"

My Photo
------WebKitFormBoundaryABC123
Content-Disposition: form-data; name="photo"; filename="sunset.jpg"
Content-Type: image/jpeg

<binary file data here>
------WebKitFormBoundaryABC123--
```

**FastAPI handler for file upload:**
```python
from fastapi import UploadFile, File, Form

@app.post("/api/upload")
async def upload_photo(
    title: str = Form(...),
    photo: UploadFile = File(...)
):
    # title = "My Photo"
    # photo.filename = "sunset.jpg"
    # photo.content_type = "image/jpeg"
    contents = await photo.read()  # Read file bytes
    # Save to disk, S3, etc.
    ...
```

### text/plain

Rarely used — sends data as plain text. No URL encoding. Not recommended for production.

```html
<form action="/submit" method="POST" enctype="text/plain">
  <input type="text" name="message" value="Hello World" />
</form>
```

Result: `message=Hello World`

### Summary Table

| enctype | Use when | File support |
|---|---|---|
| `application/x-www-form-urlencoded` | Text-only forms (default) | ❌ No |
| `multipart/form-data` | Forms with file uploads | ✅ Yes |
| `text/plain` | Debugging only | ❌ No |

---

## 4. Accessibility — ARIA & Best Practices

**Accessibility** (a11y) means making your web content usable by people with disabilities. This includes:
- People with visual impairments using **screen readers** (software that reads page content aloud)
- People who navigate with **keyboard only** (no mouse)
- People with motor impairments using alternative input devices

> 💼 **Why backend engineers care:** Accessibility requirements are law in many countries (ADA in the USA, WCAG internationally). Understanding the HTML structure helps you write backend templates that are accessible by default.

### ARIA Labels

**ARIA** (Accessible Rich Internet Applications) attributes add semantic meaning when HTML elements alone aren't descriptive enough.

```html
<!-- aria-label: provides a text label for screen readers -->
<!-- Use when there's no visible label -->
<button aria-label="Close dialog">✕</button>
<button aria-label="Search">🔍</button>

<!-- aria-labelledby: points to the ID of an element that labels this element -->
<h2 id="shipping-heading">Shipping Address</h2>
<form aria-labelledby="shipping-heading">
  ...
</form>

<!-- aria-describedby: points to an element that describes this input -->
<input
  type="password"
  id="password"
  aria-describedby="password-hint"
  required
/>
<p id="password-hint" class="hint">
  Must be at least 8 characters with letters and numbers.
</p>

<!-- aria-required: tell screen readers a field is required -->
<input type="email" aria-required="true" />

<!-- aria-invalid: tell screen readers the field has an error -->
<input type="email" aria-invalid="true" aria-describedby="email-error" />
<span id="email-error" role="alert">Invalid email format.</span>

<!-- role="alert": tells screen readers to announce this immediately -->
<div role="alert" class="error-banner">
  Login failed. Please check your credentials.
</div>

<!-- aria-expanded: for accordions, dropdowns -->
<button aria-expanded="false" aria-controls="nav-menu">Menu</button>
<ul id="nav-menu" hidden>
  <li><a href="/">Home</a></li>
  <li><a href="/about">About</a></li>
</ul>

<!-- aria-live: announce dynamic content changes -->
<div aria-live="polite" id="status-message">
  <!-- When JS changes this content, screen reader announces it -->
</div>

<!-- aria-hidden: hide decorative elements from screen readers -->
<span aria-hidden="true">⭐</span> 4.5 out of 5 stars
```

### The Role Attribute

Roles give semantic meaning to elements that don't have it natively:

```html
<!-- Navigation landmark -->
<div role="navigation" aria-label="Main navigation">
  <a href="/">Home</a>
</div>

<!-- Better: just use <nav> — same effect, cleaner -->
<nav aria-label="Main navigation">
  <a href="/">Home</a>
</nav>

<!-- Search landmark -->
<div role="search">
  <input type="search" name="q" />
  <button type="submit">Search</button>
</div>

<!-- Status message -->
<div role="status">Profile saved successfully!</div>

<!-- Alert (immediately announced) -->
<div role="alert">Error: Something went wrong.</div>

<!-- Tab interface -->
<div role="tablist" aria-label="Account settings">
  <button role="tab" aria-selected="true" aria-controls="profile-tab">Profile</button>
  <button role="tab" aria-selected="false" aria-controls="security-tab">Security</button>
</div>
<div id="profile-tab" role="tabpanel">Profile settings here...</div>
<div id="security-tab" role="tabpanel" hidden>Security settings here...</div>
```

### Alt Text for Images

```html
<!-- ✅ Descriptive alt text -->
<img src="team-photo.jpg" alt="The engineering team at the 2024 offsite in Austin, Texas" />

<!-- ✅ For functional images (buttons with images) — describe the action -->
<button>
  <img src="search-icon.png" alt="Search" />
</button>

<!-- ✅ For purely decorative images — empty alt (screen reader skips it) -->
<img src="decorative-swirl.png" alt="" role="presentation" />

<!-- ❌ Bad — no alt text -->
<img src="profile.jpg" />

<!-- ❌ Bad — useless alt text -->
<img src="chart.png" alt="image" />
<img src="chart.png" alt="chart.png" />

<!-- ✅ Complex image — reference a longer description -->
<img
  src="sales-chart.png"
  alt="Bar chart showing monthly sales. Described in the table below."
  aria-describedby="sales-description"
/>
<table id="sales-description">
  <!-- Full data in table form -->
</table>
```

### Keyboard Navigation

Ensure all interactive elements are keyboard accessible:

```html
<!-- ✅ Native buttons and links are keyboard accessible by default -->
<button type="button">Click me</button>
<a href="/page">Go to page</a>

<!-- ❌ Div acting as button — NOT keyboard accessible by default -->
<div class="btn" onclick="doSomething()">Click me</div>

<!-- ✅ If you must use a div as a button, add these: -->
<div
  class="btn"
  role="button"
  tabindex="0"
  onclick="doSomething()"
  onkeypress="if(event.key==='Enter') doSomething()"
>
  Click me
</div>

<!-- tabindex: controls keyboard tab order -->
<!-- tabindex="0": added to natural tab order -->
<!-- tabindex="-1": reachable by JS but not keyboard tab -->
<!-- tabindex="1", "2"...: explicit order (avoid — fragile) -->
<button tabindex="0">First</button>
<button tabindex="-1">Not tabbable, but focusable via JS</button>

<!-- Skip to main content link — keyboard users skip repetitive nav -->
<a href="#main-content" class="skip-link">Skip to main content</a>
<nav>...</nav>
<main id="main-content">...</main>
```

### Accessible Form — Full Example

```html
<form action="/api/contact" method="POST" novalidate>
  <h2>Contact Us</h2>

  <!-- fieldset + legend for grouped inputs -->
  <fieldset>
    <legend>Your Information</legend>

    <div class="form-group">
      <!-- Label connected to input via 'for' and 'id' -->
      <label for="contact-name">
        Full Name
        <span aria-hidden="true" class="required">*</span>
        <span class="sr-only">(required)</span>
      </label>
      <input
        type="text"
        id="contact-name"
        name="name"
        autocomplete="name"
        required
        aria-required="true"
        aria-describedby="name-error"
      />
      <span id="name-error" role="alert" class="field-error"></span>
    </div>

    <div class="form-group">
      <label for="contact-email">
        Email
        <span aria-hidden="true" class="required">*</span>
      </label>
      <input
        type="email"
        id="contact-email"
        name="email"
        autocomplete="email"
        required
        aria-required="true"
      />
    </div>
  </fieldset>

  <fieldset>
    <legend>Preferred Contact Method</legend>
    <div role="radiogroup" aria-labelledby="contact-method-label">
      <p id="contact-method-label" class="sr-only">Choose how you prefer to be contacted</p>
      <label>
        <input type="radio" name="contact_method" value="email" checked />
        Email
      </label>
      <label>
        <input type="radio" name="contact_method" value="phone" />
        Phone
      </label>
    </div>
  </fieldset>

  <div class="form-group">
    <label for="contact-message">Message <span aria-hidden="true">*</span></label>
    <textarea
      id="contact-message"
      name="message"
      rows="5"
      required
      minlength="20"
      aria-describedby="message-hint"
    ></textarea>
    <p id="message-hint" class="hint">Minimum 20 characters.</p>
  </div>

  <button type="submit">Send Message</button>
</form>

<style>
  /* Screen-reader only — visually hidden but announced by screen readers */
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border-width: 0;
  }
</style>
```

---

## 5. HTML Tables for Data Display

Tables are for **tabular data** — data that has a natural row/column structure. Never use tables for layout (that was a 1990s hack).

```html
<!-- Complete accessible table -->
<table>
  <!-- caption: table title for screen readers -->
  <caption>API Endpoints — User Service</caption>

  <!-- thead: header rows -->
  <thead>
    <tr>
      <th scope="col">Method</th>
      <th scope="col">Endpoint</th>
      <th scope="col">Description</th>
      <th scope="col">Auth Required</th>
    </tr>
  </thead>

  <!-- tbody: data rows -->
  <tbody>
    <tr>
      <td><code>GET</code></td>
      <td><code>/api/users</code></td>
      <td>List all users</td>
      <td>Yes (Admin)</td>
    </tr>
    <tr>
      <td><code>GET</code></td>
      <td><code>/api/users/{id}</code></td>
      <td>Get user by ID</td>
      <td>Yes</td>
    </tr>
    <tr>
      <td><code>POST</code></td>
      <td><code>/api/users</code></td>
      <td>Create new user</td>
      <td>No</td>
    </tr>
    <tr>
      <td><code>PUT</code></td>
      <td><code>/api/users/{id}</code></td>
      <td>Update user</td>
      <td>Yes (Owner)</td>
    </tr>
    <tr>
      <td><code>DELETE</code></td>
      <td><code>/api/users/{id}</code></td>
      <td>Delete user</td>
      <td>Yes (Admin)</td>
    </tr>
  </tbody>

  <!-- tfoot: summary/total rows -->
  <tfoot>
    <tr>
      <td colspan="3">Total Endpoints</td>
      <td>5</td>
    </tr>
  </tfoot>
</table>

<!-- colspan: cell spans multiple columns -->
<table>
  <thead>
    <tr>
      <th colspan="2">Name</th>
      <th>Score</th>
    </tr>
    <tr>
      <th>First</th>
      <th>Last</th>
      <th>Points</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Jane</td>
      <td>Doe</td>
      <td>98</td>
    </tr>
  </tbody>
</table>

<!-- rowspan: cell spans multiple rows -->
<table>
  <tbody>
    <tr>
      <td rowspan="3">Q1 2024</td>
      <td>January</td>
      <td>$10,000</td>
    </tr>
    <tr>
      <td>February</td>
      <td>$12,500</td>
    </tr>
    <tr>
      <td>March</td>
      <td>$11,000</td>
    </tr>
  </tbody>
</table>
```

---

## 6. HTML5 Data Attributes

Data attributes (`data-*`) let you store custom data inside HTML elements. JavaScript and CSS can then read this data.

```html
<!-- Store arbitrary data on any element -->
<button
  data-user-id="usr_12345"
  data-action="delete"
  data-confirm="Are you sure?"
  class="delete-btn"
>
  Delete User
</button>

<!-- Store product data for a cart -->
<div
  class="product-card"
  data-product-id="prod_789"
  data-price="29.99"
  data-stock="15"
  data-category="software"
>
  <h3>ProductName Pro</h3>
  <p>$29.99/month</p>
  <button class="add-to-cart">Add to Cart</button>
</div>

<!-- Store configuration for a chart -->
<div
  id="revenue-chart"
  data-chart-type="bar"
  data-time-period="monthly"
  data-endpoint="/api/analytics/revenue"
>
  Loading chart...
</div>
```

**Reading data attributes with JavaScript:**

```javascript
const button = document.querySelector('.delete-btn');

// Method 1: getAttribute
const userId = button.getAttribute('data-user-id');  // "usr_12345"

// Method 2: dataset (camelCase conversion)
// data-user-id → dataset.userId
// data-product-id → dataset.productId
const userId2 = button.dataset.userId;    // "usr_12345"
const action = button.dataset.action;     // "delete"
const confirm = button.dataset.confirm;   // "Are you sure?"

// Setting data attributes via JS
button.dataset.status = 'processing';
// Result: data-status="processing" added to element
```

**Event delegation with data attributes (very common pattern):**

```javascript
// Instead of adding a listener to every delete button,
// add one listener to the parent container
document.getElementById('user-list').addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action="delete"]');
  if (!btn) return;

  const userId = btn.dataset.userId;
  const confirmed = window.confirm(btn.dataset.confirm);

  if (confirmed) {
    fetch(`/api/users/${userId}`, { method: 'DELETE' })
      .then(r => r.json())
      .then(data => console.log('Deleted:', data));
  }
});
```

**Data attributes in CSS:**

```css
/* Target elements by data attribute */
[data-category="software"] {
  border-left: 3px solid blue;
}

[data-stock="0"] {
  opacity: 0.5;
}

/* Display the value with CSS (read-only) */
.product-card::after {
  content: 'Stock: ' attr(data-stock);
}
```

---

## 7. Multi-page App HTML Structure

When building a traditional server-rendered multi-page app (MPA), HTML structure is critical for consistency.

### Shared Layout Pattern

Most pages share a common `<header>` and `<footer>`. In a templating system (Jinja2, Django templates, etc.) you'd use **template inheritance**:

**base.html (Jinja2 template):**
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{% block title %}MyApp{% endblock %}</title>
  <meta name="description" content="{% block description %}MyApp - Build amazing things{% endblock %}" />
  <link rel="stylesheet" href="/static/css/main.css" />
  {% block extra_head %}{% endblock %}
</head>
<body>
  <header>
    <nav class="main-nav" aria-label="Main navigation">
      <a href="/" class="logo">MyApp</a>
      <ul>
        <li><a href="/dashboard" {% if active_page == 'dashboard' %}aria-current="page"{% endif %}>Dashboard</a></li>
        <li><a href="/projects">Projects</a></li>
        <li><a href="/settings">Settings</a></li>
      </ul>
      {% if user %}
        <div class="user-menu">
          <img src="{{ user.avatar_url }}" alt="{{ user.name }}'s avatar" width="32" height="32" />
          <a href="/logout">Log out</a>
        </div>
      {% else %}
        <a href="/login" class="btn-primary">Log in</a>
      {% endif %}
    </nav>
  </header>

  {% if flash_messages %}
    <div class="flash-messages" aria-live="polite">
      {% for message in flash_messages %}
        <div class="flash flash-{{ message.type }}" role="alert">
          {{ message.text }}
        </div>
      {% endfor %}
    </div>
  {% endif %}

  <main id="main-content">
    {% block content %}{% endblock %}
  </main>

  <footer>
    <p>&copy; 2024 MyApp Inc.</p>
    <nav aria-label="Footer">
      <a href="/privacy">Privacy</a>
      <a href="/terms">Terms</a>
      <a href="/status">Status</a>
    </nav>
  </footer>

  <script src="/static/js/main.js"></script>
  {% block extra_scripts %}{% endblock %}
</body>
</html>
```

**dashboard.html:**
```html
{% extends "base.html" %}

{% block title %}Dashboard — MyApp{% endblock %}
{% block description %}Your project dashboard{% endblock %}

{% block content %}
<div class="dashboard">
  <h1>Welcome back, {{ user.first_name }}!</h1>

  <section class="stats-grid">
    <article class="stat-card" data-metric="projects">
      <h2 class="stat-value">{{ stats.project_count }}</h2>
      <p class="stat-label">Active Projects</p>
    </article>
    <article class="stat-card" data-metric="tasks">
      <h2 class="stat-value">{{ stats.task_count }}</h2>
      <p class="stat-label">Pending Tasks</p>
    </article>
  </section>

  <section class="recent-projects">
    <h2>Recent Projects</h2>
    <ul>
      {% for project in recent_projects %}
        <li>
          <a href="/projects/{{ project.id }}">{{ project.name }}</a>
          <time datetime="{{ project.updated_at.isoformat() }}">
            {{ project.updated_at | humanize }}
          </time>
        </li>
      {% else %}
        <li>No projects yet. <a href="/projects/new">Create one?</a></li>
      {% endfor %}
    </ul>
  </section>
</div>
{% endblock %}
```

---

## 8. What the Backend Receives

This is the section that ties everything together. Let's trace exactly what happens when different forms submit.

### Case 1: Simple Login (URL-encoded)

**HTML:**
```html
<form action="/api/login" method="POST">
  <input type="email" name="email" value="jane@example.com" />
  <input type="password" name="password" value="p@ssw0rd!" />
  <input type="checkbox" name="remember_me" value="1" /><!-- checked -->
  <input type="hidden" name="source" value="homepage" />
</form>
```

**HTTP Request:**
```
POST /api/login HTTP/1.1
Host: myapp.com
Content-Type: application/x-www-form-urlencoded
Content-Length: 63

email=jane%40example.com&password=p%40ssw0rd%21&remember_me=1&source=homepage
```

**What backend receives after URL-decoding:**
```python
{
    "email": "jane@example.com",
    "password": "p@ssw0rd!",
    "remember_me": "1",    # Note: string, not boolean
    "source": "homepage"
}
# Note: if remember_me checkbox was NOT checked, it's not in the request at all
```

### Case 2: File Upload (multipart)

**HTML:**
```html
<form action="/api/profile" method="POST" enctype="multipart/form-data">
  <input type="text" name="display_name" value="Jane Doe" />
  <input type="file" name="avatar" /><!-- file selected: photo.jpg, 1.2MB -->
</form>
```

**HTTP Request (simplified):**
```
POST /api/profile HTTP/1.1
Content-Type: multipart/form-data; boundary=----FormBoundary7MA4YWxk

------FormBoundary7MA4YWxk
Content-Disposition: form-data; name="display_name"

Jane Doe
------FormBoundary7MA4YWxk
Content-Disposition: form-data; name="avatar"; filename="photo.jpg"
Content-Type: image/jpeg

<1.2MB of JPEG binary data>
------FormBoundary7MA4YWxk--
```

**FastAPI handler:**
```python
@app.post("/api/profile")
async def update_profile(
    display_name: str = Form(...),
    avatar: UploadFile = File(None)  # None = optional
):
    if avatar:
        # Validate file type
        if avatar.content_type not in ["image/jpeg", "image/png", "image/webp"]:
            raise HTTPException(400, "Invalid file type")
        # Validate file size
        contents = await avatar.read()
        if len(contents) > 5 * 1024 * 1024:  # 5MB
            raise HTTPException(400, "File too large")
        # Process/save file...
```

### Case 3: Multiple Checkboxes with Same Name

```html
<form action="/api/preferences" method="POST">
  <input type="checkbox" name="interests" value="frontend" checked />
  <input type="checkbox" name="interests" value="backend" checked />
  <input type="checkbox" name="interests" value="devops" /><!-- not checked -->
  <input type="checkbox" name="interests" value="ml" checked />
</form>
```

**Request body:** `interests=frontend&interests=backend&interests=ml`

**FastAPI handler (List type):**
```python
from typing import List

@app.post("/api/preferences")
async def update_preferences(
    interests: List[str] = Form(default=[])
):
    # interests = ["frontend", "backend", "ml"]
    ...
```

---

## 9. Try It Yourself Exercises

### Exercise 1 — Spot the Validation Bug
This form has 5 accessibility/validation problems. Find them all:
```html
<form>
  <input type="text" placeholder="Name" />
  <input type="text" placeholder="Email" />
  <input type="password" />
  <div onclick="submitForm()">Submit</div>
</form>
```

<details>
<summary>Answers</summary>

1. No `action` or `method` — form submission behavior undefined
2. Email field uses `type="text"` instead of `type="email"` — no email validation
3. No `<label>` elements — screen readers can't identify fields
4. No `required` attributes — form can submit empty
5. Submit "button" is a `<div>` — not keyboard accessible, not a real button

</details>

### Exercise 2 — Build a File Upload Form
Build a form that:
- Accepts multiple image files (JPEG/PNG only)
- Has a title field (text, required)
- Has a description (textarea, max 1000 chars)
- Shows how the backend would handle it in FastAPI

### Exercise 3 — Accessibility Audit
Use a screen reader (Windows: Narrator, Mac: VoiceOver, or install NVDA for Windows) and navigate a form using **only the keyboard**. Tab through fields — can you tell what each field is for without looking at the screen?

### Exercise 4 — Data Attributes in Action
Create a table of users with Delete buttons. Each row should have a `data-user-id`. Write JavaScript that:
- Reads the user ID when delete is clicked
- Shows a confirmation: "Delete user #12345?"
- (Pretend to) sends a DELETE request to `/api/users/12345`

---

*Next: [03-advanced.md — HTML Performance & SEO](./03-advanced.md)*
