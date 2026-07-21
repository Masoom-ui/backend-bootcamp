# Module 02 — CSS

## What This Module Covers

**CSS** (Cascading Style Sheets) controls the visual presentation of HTML. This module takes you from the absolute basics through layout systems (Flexbox and Grid) to advanced architecture patterns.

---

## Why Does a Backend Engineer Need to Know CSS?

| Scenario | Why CSS matters |
|---|---|
| Building internal tools / admin dashboards | You need to make them usable, not just functional |
| Reviewing pull requests | You'll see CSS changes and need to understand them |
| Debugging frontend bugs | "Why is this element hidden?" often involves `display: none` or `visibility: hidden` |
| Writing email templates | Email HTML/CSS is notoriously difficult — you need to know the basics |
| Building server-rendered apps | Django/Jinja2 templates need you to write some CSS |
| Working with the frontend team | Shared vocabulary (flexbox, breakpoints, z-index) avoids confusion |

---

## Learning Path

```
01-easy.md         → Selectors, box model, colors, typography, positioning, units
02-intermediate.md → Flexbox, Grid, responsive design, media queries, CSS variables
03-advanced.md     → BEM, specificity, animations, architecture patterns
```

---

## Module Goals

By the end of this module you will:

- [ ] Understand the CSS box model and how spacing works
- [ ] Know the most common CSS properties and what they do
- [ ] Be able to center elements (the eternal struggle)
- [ ] Understand Flexbox — the most widely used layout system
- [ ] Understand CSS Grid — the most powerful layout system
- [ ] Write responsive CSS with media queries
- [ ] Read and understand any CSS codebase you encounter
- [ ] Know naming conventions (BEM) and why they exist

---

## Prerequisites

Module 01 — HTML (you need to understand HTML elements and structure first)

---

## Tools

- VS Code with the **Live Server** extension (auto-reloads browser when you save)
- Chrome DevTools → **Elements** panel → **Styles** tab (you will use this constantly)
  - You can edit CSS live in DevTools — try it!

---

## Quick Reference

Every CSS rule has this structure:

```css
selector {
  property: value;
  property: value;
}
```

Examples:
```css
/* Select all h1 elements */
h1 {
  color: #333;
  font-size: 2rem;
}

/* Select element with id="submit-btn" */
#submit-btn {
  background: #4a90e2;
  color: white;
}

/* Select all elements with class="card" */
.card {
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 1rem;
}
```

---

*Next: [01-easy.md — CSS Fundamentals](./01-easy.md)*
