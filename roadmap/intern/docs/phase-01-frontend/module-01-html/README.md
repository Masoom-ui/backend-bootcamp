# Module 01 — HTML

## What This Module Covers

This module introduces **HyperText Markup Language (HTML)** — the skeleton of every webpage on the internet. By the end of this module you will be able to read, write, and understand the purpose of any HTML document you encounter.

---

## Why Does a Backend Engineer Need to Know HTML?

You might be thinking: *"I write Python / Go / Java — why do I need to learn HTML?"*

Here's the honest answer: **you will encounter HTML constantly**, even as a backend engineer.

| Scenario | Why HTML matters |
|---|---|
| Debugging a form submission | You need to read the HTML `<form>` to understand what field names are being sent to your endpoint |
| Writing API documentation | Tools like Swagger UI render HTML; email templates are HTML |
| Reviewing a bug report | A frontend engineer pastes HTML and you need to understand it |
| Building internal tools | Quick dashboards, admin panels, status pages — often just HTML + a bit of CSS |
| Understanding CORS errors | You need to know what the browser is doing when it sends a request |
| Writing Jinja2/Django templates | Python backends often render HTML server-side |
| SEO and Open Graph for your product | Meta tags live in HTML `<head>` |

---

## Learning Path

```
01-easy.md      → HTML fundamentals, DOM, forms, semantic HTML
02-intermediate.md → Form validation, encoding, accessibility, tables, data attributes
03-advanced.md  → Performance, SEO, structured data, Web Components, Shadow DOM
```

Work through the files **in order**. Each level builds on the previous one.

---

## Module Goals

By the end of this module you will:

- [ ] Understand the structure of any HTML document
- [ ] Know what the DOM is and how browsers use it
- [ ] Read and write HTML forms — and understand exactly what data gets sent to a backend
- [ ] Understand the difference between `GET` and `POST` form submissions
- [ ] Know what `multipart/form-data` is and why it exists
- [ ] Write semantic, accessible HTML
- [ ] Understand meta tags, viewport settings, and Open Graph
- [ ] Know how to optimize HTML for performance and SEO

---

## Prerequisites

None. Seriously — start here even if you have never written a line of HTML.

---

## Tools You Need

- Any text editor (VS Code is fine)
- A modern web browser (Chrome, Firefox, Edge)
- Open the browser **Developer Tools** (`F12` or `Ctrl+Shift+I`) — you will use this constantly

---

## Quick Reference

The browser renders HTML from top to bottom. Every HTML element has:

```
<tagname attribute="value">content</tagname>
```

Some elements are **self-closing** (no content inside):

```html
<img src="photo.jpg" alt="A photo" />
<input type="text" name="username" />
<br />
```

That's the core mental model. Everything else is details.

---

*Next: [01-easy.md — HTML Fundamentals](./01-easy.md)*
