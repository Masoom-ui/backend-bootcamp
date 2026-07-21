# 🟢 Easy — HTML Fundamentals

> **Difficulty:** Easy | **Time:** 2–3 hours | **Goal:** Understand what HTML is, how the DOM works, and how to write a complete form

---

## Table of Contents

1. [What is HTML?](#1-what-is-html)
2. [Basic Page Structure](#2-basic-page-structure)
3. [What is the DOM?](#3-what-is-the-dom)
4. [Common HTML Elements](#4-common-html-elements)
5. [HTML Forms](#5-html-forms)
6. [Input Types Reference](#6-input-types-reference)
7. [Semantic HTML](#7-semantic-html)
8. [Complete Login Form Example](#8-complete-login-form-example)
9. [Complete Registration Form Example](#9-complete-registration-form-example)
10. [Meta Tags](#10-meta-tags)
11. [Try It Yourself Exercises](#11-try-it-yourself-exercises)

---

## 1. What is HTML?

**HTML** stands for **HyperText Markup Language**.

- **HyperText** = text that can link to other text (hyperlinks)
- **Markup** = annotating plain text with tags that give it meaning
- **Language** = a set of rules and syntax

HTML is **not a programming language** — it has no logic, no loops, no variables. It is a **description language**. You describe what content exists on a page and what it means.

Think of HTML as the **skeleton** of a webpage:

```
Website = HTML (skeleton) + CSS (skin/style) + JavaScript (muscles/behavior)
```

Every website you have ever visited is built on HTML. When your browser fetches a URL, the server returns an HTML document, and the browser renders it.

---

## 2. Basic Page Structure

Every valid HTML document follows this structure:

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>My First Page</title>
  </head>
  <body>
    <h1>Hello, World!</h1>
    <p>This is my first webpage.</p>
  </body>
</html>
```

Let's break this down **line by line**:

| Line | What it does |
|---|---|
| `<!DOCTYPE html>` | Tells the browser this is an HTML5 document. Always the first line. |
| `<html lang="en">` | Root element of the entire page. `lang="en"` helps screen readers and SEO. |
| `<head>` | Container for **metadata** — info about the page, not visible to users. |
| `<meta charset="UTF-8">` | Sets character encoding to UTF-8 (supports all languages and emoji ✅). |
| `<meta name="viewport" ...>` | Makes the page work on mobile devices. Without this, mobile browsers zoom out. |
| `<title>` | The text shown in the browser tab. |
| `</head>` | Closes the head section. |
| `<body>` | Everything **visible** to the user goes here. |
| `<h1>` | A top-level heading. |
| `<p>` | A paragraph of text. |
| `</body>` | Closes body. |
| `</html>` | Closes the root element. |

> 💡 **Rule to remember:** Tags that open must close. `<p>text</p>`. The closing tag has a `/`.

---

## 3. What is the DOM?

The **DOM** (Document Object Model) is how the browser understands your HTML.

When the browser reads your HTML file, it doesn't store it as plain text. It builds a **tree structure** in memory where every HTML element becomes a **node** (an object).

### The Tree Analogy

Think of your HTML as a family tree:

```
document
└── html
    ├── head
    │   ├── meta (charset)
    │   ├── meta (viewport)
    │   └── title
    └── body
        ├── h1
        ├── p
        └── div
            ├── span
            └── a
```

Each box in this tree is a **DOM node**. JavaScript can:
- Read any node: `document.getElementById('my-form')`
- Change any node: `element.textContent = 'New text'`
- Add new nodes: `document.createElement('div')`
- Delete nodes: `element.remove()`

### Why Backend Engineers Care About the DOM

When JavaScript on the frontend reads form inputs and sends data to your API, it does it by:
1. Reading DOM nodes to get user input values
2. Building a request payload from those values
3. Sending the payload to your backend endpoint

Understanding the DOM helps you debug mismatches between "what the frontend sends" and "what your backend expects."

---

## 4. Common HTML Elements

### Headings

There are 6 levels of headings. Use them for **hierarchy**, not size.

```html
<h1>Main Title — One per page</h1>
<h2>Major Section</h2>
<h3>Sub-section</h3>
<h4>Sub-sub-section</h4>
<h5>Rarely used</h5>
<h6>Almost never used</h6>
```

> ⚠️ **Rule:** Only one `<h1>` per page. It tells search engines and screen readers what the page is about.

### Paragraphs and Text

```html
<p>This is a paragraph. It creates a block of text with spacing above and below.</p>

<p>
  You can have text that is <strong>bold (important)</strong>,
  <em>italic (emphasis)</em>, or
  <u>underlined</u> (avoid this — it looks like a link).
</p>

<!-- Line break inside a paragraph -->
<p>First line.<br />Second line (same paragraph).</p>

<!-- Horizontal rule - a thematic break -->
<hr />
```

### Links

```html
<!-- External link — opens current tab -->
<a href="https://www.google.com">Go to Google</a>

<!-- External link — opens new tab -->
<a href="https://www.google.com" target="_blank" rel="noopener noreferrer">
  Open in new tab
</a>

<!-- Internal link — same website -->
<a href="/about">About Us</a>

<!-- Anchor link — jumps to same page section -->
<a href="#contact">Go to Contact Section</a>

<!-- Email link -->
<a href="mailto:hello@example.com">Email Us</a>

<!-- Phone link -->
<a href="tel:+15551234567">Call Us</a>
```

> 🔒 **Security note:** Always use `rel="noopener noreferrer"` with `target="_blank"`. Without it, the opened page can access your page via `window.opener`.

### Images

```html
<!-- Basic image -->
<img src="photo.jpg" alt="A mountain landscape" />

<!-- Image from the web -->
<img src="https://example.com/logo.png" alt="Company logo" />

<!-- Image with fixed dimensions -->
<img src="avatar.jpg" alt="User avatar" width="100" height="100" />

<!-- Lazy loading (browser only loads image when it scrolls into view) -->
<img src="large-photo.jpg" alt="Team photo" loading="lazy" />
```

> ⚠️ **Always include `alt` text.** Screen readers read it aloud. Search engines index it. If an image fails to load, alt text is shown.

### Divs and Spans

```html
<!-- div = block-level container (takes full width, starts on new line) -->
<div class="card">
  <h2>Card Title</h2>
  <p>Card content goes here.</p>
</div>

<!-- span = inline container (sits within text flow) -->
<p>
  The price is <span class="price">$29.99</span> per month.
</p>

<!-- Divs are used to group elements for styling -->
<div class="container">
  <div class="left-column">
    <p>Left side content</p>
  </div>
  <div class="right-column">
    <p>Right side content</p>
  </div>
</div>
```

### Lists

```html
<!-- Unordered list (bullet points) -->
<ul>
  <li>Apples</li>
  <li>Bananas</li>
  <li>Oranges</li>
</ul>

<!-- Ordered list (numbered) -->
<ol>
  <li>Preheat oven to 350°F</li>
  <li>Mix ingredients</li>
  <li>Bake for 30 minutes</li>
</ol>

<!-- Nested list -->
<ul>
  <li>Frontend
    <ul>
      <li>HTML</li>
      <li>CSS</li>
      <li>JavaScript</li>
    </ul>
  </li>
  <li>Backend
    <ul>
      <li>Python</li>
      <li>FastAPI</li>
    </ul>
  </li>
</ul>

<!-- Definition list -->
<dl>
  <dt>API</dt>
  <dd>Application Programming Interface — a way for software to communicate.</dd>
  <dt>REST</dt>
  <dd>Representational State Transfer — an architectural style for APIs.</dd>
</dl>
```

---

## 5. HTML Forms

Forms are **the most important HTML feature for backend engineers**.

Every time a user logs in, signs up, searches, or submits data on a website — a form is involved. Forms collect user input and send it to a backend server.

### Basic Form Structure

```html
<form action="/api/login" method="POST">
  <label for="email">Email Address</label>
  <input type="email" id="email" name="email" placeholder="you@example.com" required />

  <label for="password">Password</label>
  <input type="password" id="password" name="password" required />

  <button type="submit">Log In</button>
</form>
```

### Breaking Down the Form Attributes

| Attribute | Value | What it does |
|---|---|---|
| `action` | `/api/login` | Where to send the form data (the URL) |
| `method` | `GET` or `POST` | How to send the data |
| `name` | `email` | The **key** name that appears in the request body |
| `id` | `email` | Used by `<label for="">` to connect label to input |
| `placeholder` | Text | Ghost text shown when field is empty |
| `required` | (no value) | Browser won't submit if this field is empty |

### GET vs POST

```html
<!-- GET: data appears in URL as query parameters -->
<!-- e.g., /search?q=python&page=1 -->
<form action="/search" method="GET">
  <input type="text" name="q" placeholder="Search..." />
  <button type="submit">Search</button>
</form>

<!-- POST: data is hidden in request body -->
<!-- Used for sensitive data like passwords, or large data -->
<form action="/api/login" method="POST">
  <input type="email" name="email" />
  <input type="password" name="password" />
  <button type="submit">Login</button>
</form>
```

> 📌 **Backend connection:** When a form submits with `method="POST"`, your FastAPI endpoint receives the data in the **request body**. The `name` attribute of each `<input>` becomes the **key** in the form data dictionary.
>
> In FastAPI: `email: str = Form(...)` — this `email` must match the `name="email"` on the input.

---

## 6. Input Types Reference

HTML5 introduced many specialized input types. Each type:
- Validates input automatically in the browser
- Shows appropriate keyboard on mobile (e.g., number pad for `type="number"`)
- Communicates intent to screen readers

```html
<form>
  <!-- Text input — generic single line -->
  <label for="username">Username</label>
  <input type="text" id="username" name="username" placeholder="Enter username" />

  <!-- Email — validates email format -->
  <label for="email">Email</label>
  <input type="email" id="email" name="email" placeholder="you@example.com" />

  <!-- Password — hides characters -->
  <label for="password">Password</label>
  <input type="password" id="password" name="password" />

  <!-- Number — shows up/down arrows, numeric keyboard on mobile -->
  <label for="age">Age</label>
  <input type="number" id="age" name="age" min="0" max="120" />

  <!-- Date — date picker UI -->
  <label for="birthday">Date of Birth</label>
  <input type="date" id="birthday" name="birthday" />

  <!-- Date and time -->
  <label for="appointment">Appointment Time</label>
  <input type="datetime-local" id="appointment" name="appointment" />

  <!-- Checkbox — boolean, check = included in submission -->
  <label>
    <input type="checkbox" name="newsletter" value="yes" />
    Subscribe to newsletter
  </label>

  <!-- Radio buttons — mutually exclusive options -->
  <fieldset>
    <legend>Preferred contact method</legend>
    <label>
      <input type="radio" name="contact" value="email" /> Email
    </label>
    <label>
      <input type="radio" name="contact" value="phone" /> Phone
    </label>
    <label>
      <input type="radio" name="contact" value="sms" /> SMS
    </label>
  </fieldset>

  <!-- File upload -->
  <label for="avatar">Profile Picture</label>
  <input type="file" id="avatar" name="avatar" accept="image/*" />

  <!-- Multiple file upload -->
  <label for="documents">Upload Documents</label>
  <input type="file" id="documents" name="documents" multiple accept=".pdf,.doc,.docx" />

  <!-- Range slider -->
  <label for="volume">Volume: <span id="volumeValue">50</span></label>
  <input type="range" id="volume" name="volume" min="0" max="100" value="50" />

  <!-- Color picker -->
  <label for="theme-color">Theme Color</label>
  <input type="color" id="theme-color" name="theme_color" value="#4a90e2" />

  <!-- URL input -->
  <label for="website">Website</label>
  <input type="url" id="website" name="website" placeholder="https://yoursite.com" />

  <!-- Search input (shows × to clear) -->
  <label for="search">Search</label>
  <input type="search" id="search" name="search" placeholder="Search..." />

  <!-- Tel — numeric keyboard on mobile -->
  <label for="phone">Phone Number</label>
  <input type="tel" id="phone" name="phone" placeholder="+1 (555) 000-0000" />

  <!-- Textarea — multi-line text -->
  <label for="message">Message</label>
  <textarea id="message" name="message" rows="4" cols="50"
    placeholder="Write your message here..."></textarea>

  <!-- Select dropdown -->
  <label for="country">Country</label>
  <select id="country" name="country">
    <option value="">-- Select Country --</option>
    <option value="us">United States</option>
    <option value="uk">United Kingdom</option>
    <option value="in">India</option>
    <option value="ca">Canada</option>
  </select>

  <!-- Multi-select -->
  <label for="skills">Skills (hold Ctrl to select multiple)</label>
  <select id="skills" name="skills" multiple size="4">
    <option value="python">Python</option>
    <option value="javascript">JavaScript</option>
    <option value="sql">SQL</option>
    <option value="docker">Docker</option>
  </select>

  <!-- Hidden field — sent with form but not shown to user -->
  <input type="hidden" name="csrf_token" value="abc123xyz" />
  <input type="hidden" name="source" value="homepage" />

  <!-- Submit button -->
  <button type="submit">Submit Form</button>

  <!-- Reset button (clears the form) -->
  <button type="reset">Clear Form</button>

  <!-- Button that does nothing by default (controlled by JavaScript) -->
  <button type="button" id="preview-btn">Preview</button>
</form>
```

> 📌 **Backend connection:** When a form with `method="POST"` and `enctype="application/x-www-form-urlencoded"` (the default) is submitted, each input's `name=value` pair is sent. Only inputs with a `name` attribute are included. **Unchecked checkboxes are NOT included in the submission.**

---

## 7. Semantic HTML

**Semantic HTML** means using the right element for the right purpose — not just `<div>` for everything.

### Why Semantics Matter

1. **Accessibility** — Screen readers understand `<nav>` is navigation, `<main>` is the main content
2. **SEO** — Search engines give more weight to content in `<main>` and `<article>` than in generic `<div>`s
3. **Readability** — Other developers can read your HTML and immediately understand the layout

### Semantic Elements

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Blog Post - My Website</title>
</head>
<body>

  <!-- Header: site branding, navigation -->
  <header>
    <a href="/" class="logo">MyBlog</a>
    <!-- Nav: the primary navigation links -->
    <nav>
      <ul>
        <li><a href="/">Home</a></li>
        <li><a href="/articles">Articles</a></li>
        <li><a href="/about">About</a></li>
        <li><a href="/contact">Contact</a></li>
      </ul>
    </nav>
  </header>

  <!-- Main: the primary content of this page -->
  <main>

    <!-- Article: a self-contained piece of content (could stand alone) -->
    <article>
      <header>
        <h1>Understanding REST APIs</h1>
        <p>Published on <time datetime="2024-01-15">January 15, 2024</time></p>
        <address>By <a href="/authors/jane">Jane Doe</a></address>
      </header>

      <!-- Section: a thematic grouping within the article -->
      <section>
        <h2>What is a REST API?</h2>
        <p>A REST API is an architectural style for building web services...</p>
        <figure>
          <img src="rest-diagram.png" alt="Diagram showing client-server communication" />
          <figcaption>Figure 1: Client-Server architecture in REST</figcaption>
        </figure>
      </section>

      <section>
        <h2>HTTP Methods</h2>
        <p>REST uses HTTP methods to perform operations...</p>
      </section>

      <footer>
        <p>Tags: <a href="/tag/api">API</a>, <a href="/tag/rest">REST</a></p>
      </footer>
    </article>

    <!-- Aside: related content, sidebar, ads -->
    <aside>
      <h2>Related Articles</h2>
      <ul>
        <li><a href="/graphql-vs-rest">GraphQL vs REST</a></li>
        <li><a href="/http-status-codes">HTTP Status Codes Guide</a></li>
      </ul>
    </aside>

  </main>

  <!-- Footer: copyright, links, secondary nav -->
  <footer>
    <p>&copy; 2024 MyBlog. All rights reserved.</p>
    <nav aria-label="Footer navigation">
      <a href="/privacy">Privacy Policy</a>
      <a href="/terms">Terms of Service</a>
    </nav>
  </footer>

</body>
</html>
```

### Semantic vs Non-Semantic (The Wrong Way)

```html
<!-- ❌ Non-semantic — everything is a div, no meaning -->
<div class="header">
  <div class="nav">
    <div class="nav-item"><a href="/">Home</a></div>
  </div>
</div>
<div class="main">
  <div class="article">
    <div class="article-title">Understanding REST APIs</div>
    <div class="article-body">...</div>
  </div>
</div>

<!-- ✅ Semantic — elements describe their purpose -->
<header>
  <nav>
    <ul>
      <li><a href="/">Home</a></li>
    </ul>
  </nav>
</header>
<main>
  <article>
    <h1>Understanding REST APIs</h1>
    <p>...</p>
  </article>
</main>
```

---

## 8. Complete Login Form Example

Here is a production-quality login form with all best practices:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Login — MyApp</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: #f0f2f5;
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
    }
    .login-card {
      background: white;
      padding: 2rem;
      border-radius: 8px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.1);
      width: 100%;
      max-width: 400px;
    }
    h1 { margin-bottom: 1.5rem; font-size: 1.5rem; }
    label { display: block; margin-bottom: 0.25rem; font-weight: 500; font-size: 0.875rem; }
    input[type="email"], input[type="password"] {
      width: 100%;
      padding: 0.625rem 0.75rem;
      border: 1px solid #ccc;
      border-radius: 4px;
      font-size: 1rem;
      margin-bottom: 1rem;
    }
    input:focus { outline: 2px solid #4a90e2; border-color: transparent; }
    .form-footer { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
    button[type="submit"] {
      width: 100%;
      padding: 0.75rem;
      background: #4a90e2;
      color: white;
      border: none;
      border-radius: 4px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
    }
    button[type="submit"]:hover { background: #357abd; }
    .divider { text-align: center; margin: 1rem 0; color: #888; }
    .register-link { text-align: center; font-size: 0.875rem; }
  </style>
</head>
<body>

  <main>
    <div class="login-card">
      <h1>Welcome back</h1>

      <!--
        action="/api/auth/login" → your FastAPI endpoint
        method="POST"           → data goes in request body, not URL
        novalidate              → remove to enable browser validation (added here for demo)
      -->
      <form action="/api/auth/login" method="POST" id="login-form">

        <!-- CSRF token - IMPORTANT security measure -->
        <!-- In a real app this value comes from the server -->
        <input type="hidden" name="csrf_token" value="{{ csrf_token }}" />

        <div class="form-group">
          <label for="email">Email address</label>
          <input
            type="email"
            id="email"
            name="email"
            placeholder="you@example.com"
            autocomplete="email"
            required
            autofocus
          />
        </div>

        <div class="form-group">
          <label for="password">Password</label>
          <input
            type="password"
            id="password"
            name="password"
            placeholder="Enter your password"
            autocomplete="current-password"
            required
            minlength="8"
          />
        </div>

        <div class="form-footer">
          <label class="checkbox-label">
            <input type="checkbox" name="remember_me" value="true" />
            Remember me
          </label>
          <a href="/forgot-password">Forgot password?</a>
        </div>

        <button type="submit">Sign in</button>

      </form>

      <p class="divider">or</p>
      <p class="register-link">
        Don't have an account? <a href="/register">Create one</a>
      </p>
    </div>
  </main>

</body>
</html>
```

**What the backend receives** (as `application/x-www-form-urlencoded`):
```
csrf_token=abc123&email=user%40example.com&password=mypassword123&remember_me=true
```

In FastAPI:
```python
from fastapi import FastAPI, Form, Request
from fastapi.responses import JSONResponse

app = FastAPI()

@app.post("/api/auth/login")
async def login(
    email: str = Form(...),
    password: str = Form(...),
    remember_me: bool = Form(False),
    csrf_token: str = Form(...),
):
    # email = "user@example.com"
    # password = "mypassword123"
    # remember_me = True (because checkbox was checked)
    ...
```

---

## 9. Complete Registration Form Example

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Create Account — MyApp</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: #f0f2f5;
      padding: 2rem 1rem;
    }
    .register-card {
      background: white;
      padding: 2rem;
      border-radius: 8px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.1);
      width: 100%;
      max-width: 500px;
      margin: 0 auto;
    }
    h1 { margin-bottom: 0.5rem; }
    .subtitle { color: #666; margin-bottom: 1.5rem; font-size: 0.9rem; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { margin-bottom: 1rem; }
    label { display: block; margin-bottom: 0.25rem; font-weight: 500; font-size: 0.875rem; }
    input, select, textarea {
      width: 100%;
      padding: 0.625rem 0.75rem;
      border: 1px solid #ccc;
      border-radius: 4px;
      font-size: 1rem;
    }
    .hint { font-size: 0.75rem; color: #666; margin-top: 0.25rem; }
    .terms { display: flex; gap: 0.5rem; align-items: flex-start; margin-bottom: 1rem; }
    .terms input { width: auto; margin-top: 2px; }
    button[type="submit"] {
      width: 100%;
      padding: 0.75rem;
      background: #22c55e;
      color: white;
      border: none;
      border-radius: 4px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <main>
    <div class="register-card">
      <h1>Create your account</h1>
      <p class="subtitle">Join thousands of developers learning frontend.</p>

      <!--
        enctype="multipart/form-data" is REQUIRED when uploading files.
        Without it, the file binary data won't be sent.
      -->
      <form
        action="/api/auth/register"
        method="POST"
        enctype="multipart/form-data"
        id="register-form"
      >

        <input type="hidden" name="csrf_token" value="{{ csrf_token }}" />

        <div class="form-row">
          <div class="form-group">
            <label for="first-name">First Name *</label>
            <input
              type="text"
              id="first-name"
              name="first_name"
              placeholder="Jane"
              required
              minlength="2"
              maxlength="50"
              autocomplete="given-name"
            />
          </div>
          <div class="form-group">
            <label for="last-name">Last Name *</label>
            <input
              type="text"
              id="last-name"
              name="last_name"
              placeholder="Doe"
              required
              minlength="2"
              maxlength="50"
              autocomplete="family-name"
            />
          </div>
        </div>

        <div class="form-group">
          <label for="reg-email">Email Address *</label>
          <input
            type="email"
            id="reg-email"
            name="email"
            placeholder="jane@example.com"
            required
            autocomplete="email"
          />
        </div>

        <div class="form-group">
          <label for="username">Username *</label>
          <input
            type="text"
            id="username"
            name="username"
            placeholder="jane_doe"
            required
            minlength="3"
            maxlength="20"
            pattern="[a-zA-Z0-9_]+"
          />
          <small class="hint">3–20 characters. Letters, numbers, underscores only.</small>
        </div>

        <div class="form-group">
          <label for="reg-password">Password *</label>
          <input
            type="password"
            id="reg-password"
            name="password"
            required
            minlength="8"
            autocomplete="new-password"
          />
          <small class="hint">At least 8 characters.</small>
        </div>

        <div class="form-group">
          <label for="confirm-password">Confirm Password *</label>
          <input
            type="password"
            id="confirm-password"
            name="confirm_password"
            required
            minlength="8"
            autocomplete="new-password"
          />
        </div>

        <div class="form-group">
          <label for="role">I am a... *</label>
          <select id="role" name="role" required>
            <option value="">-- Select your role --</option>
            <option value="student">Student</option>
            <option value="developer">Developer</option>
            <option value="designer">Designer</option>
            <option value="manager">Engineering Manager</option>
            <option value="other">Other</option>
          </select>
        </div>

        <div class="form-group">
          <label for="bio">Short Bio (optional)</label>
          <textarea
            id="bio"
            name="bio"
            rows="3"
            maxlength="500"
            placeholder="Tell us a bit about yourself..."
          ></textarea>
          <small class="hint">Max 500 characters.</small>
        </div>

        <div class="form-group">
          <label for="avatar">Profile Picture (optional)</label>
          <input
            type="file"
            id="avatar"
            name="avatar"
            accept="image/jpeg,image/png,image/webp"
          />
          <small class="hint">JPG, PNG, or WebP. Max 5MB.</small>
        </div>

        <div class="form-group">
          <label>Interests (select all that apply)</label>
          <label><input type="checkbox" name="interests" value="frontend" /> Frontend Dev</label>
          <label><input type="checkbox" name="interests" value="backend" /> Backend Dev</label>
          <label><input type="checkbox" name="interests" value="devops" /> DevOps</label>
          <label><input type="checkbox" name="interests" value="ml" /> Machine Learning</label>
        </div>

        <div class="terms">
          <input type="checkbox" id="terms" name="agreed_to_terms" value="true" required />
          <label for="terms">
            I agree to the <a href="/terms">Terms of Service</a> and
            <a href="/privacy">Privacy Policy</a> *
          </label>
        </div>

        <button type="submit">Create Account</button>

      </form>
    </div>
  </main>
</body>
</html>
```

---

## 10. Meta Tags

Meta tags live in `<head>` and provide information **about** the page — not content shown to users, but data for browsers, search engines, and social media platforms.

```html
<head>
  <!-- ===== ESSENTIAL META TAGS ===== -->

  <!-- Character encoding — always UTF-8 -->
  <meta charset="UTF-8" />

  <!-- Responsive design — critical for mobile -->
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <!-- Page title — shown in browser tab and Google results -->
  <title>FastAPI Tutorial: Build Your First REST API | MyBlog</title>

  <!-- Page description — shown in Google search results snippet -->
  <meta name="description" content="Learn how to build a REST API with FastAPI in Python. Step-by-step tutorial covering routes, Pydantic models, and database integration." />

  <!-- ===== SEO META TAGS ===== -->

  <!-- Tell search engines to index this page and follow links -->
  <meta name="robots" content="index, follow" />

  <!-- Canonical URL — prevents duplicate content issues -->
  <link rel="canonical" href="https://myblog.com/fastapi-tutorial" />

  <!-- Keywords (less important now, but still used) -->
  <meta name="keywords" content="fastapi, python, rest api, tutorial" />

  <!-- Author -->
  <meta name="author" content="Jane Doe" />

  <!-- ===== OPEN GRAPH (Facebook, LinkedIn, Slack previews) ===== -->

  <meta property="og:type" content="article" />
  <meta property="og:title" content="FastAPI Tutorial: Build Your First REST API" />
  <meta property="og:description" content="Learn how to build a REST API with FastAPI in Python." />
  <meta property="og:image" content="https://myblog.com/images/fastapi-tutorial-og.jpg" />
  <meta property="og:url" content="https://myblog.com/fastapi-tutorial" />
  <meta property="og:site_name" content="MyBlog" />

  <!-- ===== TWITTER CARD ===== -->

  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="FastAPI Tutorial: Build Your First REST API" />
  <meta name="twitter:description" content="Learn how to build a REST API with FastAPI in Python." />
  <meta name="twitter:image" content="https://myblog.com/images/fastapi-tutorial-twitter.jpg" />
  <meta name="twitter:creator" content="@janedoe" />

  <!-- ===== FAVICON ===== -->

  <link rel="icon" type="image/png" href="/favicon-32x32.png" sizes="32x32" />
  <link rel="apple-touch-icon" href="/apple-touch-icon.png" />

  <!-- ===== CSS ===== -->
  <link rel="stylesheet" href="/styles/main.css" />
</head>
```

> 📌 **Backend connection:** When you build APIs that return data, that data might eventually be displayed on a page with these meta tags. Backend engineers often generate dynamic meta tags using templating engines (Jinja2, etc.) so each page has unique SEO-relevant content.

---

## 11. Try It Yourself Exercises

### Exercise 1 — Your First HTML Page
Create a file called `index.html` and build a personal profile page with:
- Your name as an `<h1>`
- A short bio in a `<p>`
- A list of 3 technologies you're learning
- A link to your GitHub

### Exercise 2 — Dissect a Form
Go to any website (Google, GitHub, etc.) and open DevTools (`F12`). Find a form on the page. Answer:
- What is the `action` attribute?
- What is the `method`?
- What are the `name` attributes of each input?
- What does your backend receive when this form is submitted?

### Exercise 3 — Build a Contact Form
Create a contact form with:
- Name (text, required)
- Email (email, required)
- Subject (select with at least 4 options)
- Message (textarea, required, minlength 20)
- File attachment (file, optional, only accept .pdf)
- Agree to respond within 48 hours (checkbox, required)
- Submit button

### Exercise 4 — Semantic Makeover
Take this non-semantic HTML and rewrite it using proper semantic elements:
```html
<div class="header">
  <div class="logo">MyBlog</div>
  <div class="nav">
    <div class="nav-link"><a href="/">Home</a></div>
    <div class="nav-link"><a href="/about">About</a></div>
  </div>
</div>
<div class="content">
  <div class="post">
    <div class="post-title">Hello World</div>
    <div class="post-date">January 1, 2024</div>
    <div class="post-body">This is my first post.</div>
  </div>
</div>
<div class="footer">© 2024 MyBlog</div>
```

### Exercise 5 — Meta Tag Audit
Pick any webpage. View source (`Ctrl+U`). Find and list:
- The `<title>` tag
- The `<meta name="description">` tag
- Any Open Graph tags (`og:`)
- The `<link rel="canonical">` if present

---

*Next: [02-intermediate.md — Forms, Accessibility & Data](./02-intermediate.md)*
