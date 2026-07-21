# 🟢 Easy — CSS Fundamentals

> **Difficulty:** Easy | **Time:** 2–3 hours | **Goal:** Understand selectors, box model, colors, typography, positioning, and how to style a login form

---

## Table of Contents

1. [What is CSS?](#1-what-is-css)
2. [Selectors](#2-selectors)
3. [The Box Model](#3-the-box-model)
4. [Colors](#4-colors)
5. [Typography](#5-typography)
6. [The Display Property](#6-the-display-property)
7. [Positioning](#7-positioning)
8. [How to Center Things](#8-how-to-center-things)
9. [Units — px, em, rem, %, vh, vw](#9-units)
10. [Styled Login Form — Complete Example](#10-styled-login-form--complete-example)
11. [Try It Yourself Exercises](#11-try-it-yourself-exercises)

---

## 1. What is CSS?

CSS (Cascading Style Sheets) is the language that controls how HTML elements look.

**"Cascading"** means styles flow down from parent to child elements, and multiple stylesheets can apply to the same element — with a defined priority order (specificity) to resolve conflicts.

### Three Ways to Add CSS

```html
<!-- Method 1: Inline styles — directly on the element -->
<!-- ❌ Avoid for anything except quick overrides -->
<p style="color: red; font-size: 18px;">Red text</p>

<!-- Method 2: Internal stylesheet — inside <style> in <head> -->
<!-- ✅ Good for single-page demos or critical CSS -->
<head>
  <style>
    p { color: blue; }
    h1 { font-size: 2rem; }
  </style>
</head>

<!-- Method 3: External stylesheet — separate .css file -->
<!-- ✅ Best for production — cacheable, reusable across pages -->
<head>
  <link rel="stylesheet" href="/css/styles.css" />
</head>
```

### Priority (Specificity cascade — more on this in 03-advanced.md)

When multiple rules target the same element:
1. `!important` (avoid — nuclear option)
2. Inline styles (`style="..."`)
3. ID selectors (`#my-element`)
4. Class / attribute / pseudo-class selectors (`.btn`, `[type="text"]`, `:hover`)
5. Element selectors (`p`, `h1`, `div`)

---

## 2. Selectors

Selectors tell CSS **which elements** to style.

```css
/* ===== BASIC SELECTORS ===== */

/* Element selector — all <p> elements */
p {
  line-height: 1.6;
}

/* Class selector — all elements with class="card" */
.card {
  border-radius: 8px;
}

/* ID selector — element with id="main-header" (should be unique per page) */
#main-header {
  position: sticky;
  top: 0;
}

/* Universal selector — ALL elements */
* {
  box-sizing: border-box;
}

/* ===== COMBINATION SELECTORS ===== */

/* Descendant — all .btn inside .card (any depth) */
.card .btn {
  display: block;
}

/* Direct child — only direct .item children of .list */
.list > .item {
  border-bottom: 1px solid #eee;
}

/* Adjacent sibling — .hint immediately after an input */
input + .hint {
  color: #666;
  font-size: 0.8rem;
}

/* General sibling — all .error after an input */
input ~ .error {
  color: red;
}

/* ===== ATTRIBUTE SELECTORS ===== */

/* Has this attribute */
[required] {
  border-left: 3px solid red;
}

/* Attribute equals value */
input[type="email"] {
  background: url('/icons/email.svg') no-repeat right 10px center;
}

/* Attribute starts with */
a[href^="https"] {
  color: green;
}

/* Attribute ends with */
a[href$=".pdf"] {
  background: url('/icons/pdf.svg') no-repeat left center;
  padding-left: 20px;
}

/* Attribute contains */
[class*="btn"] {
  cursor: pointer;
}

/* ===== PSEUDO-CLASSES ===== */

/* When hovering over element */
.btn:hover {
  background: #357abd;
  transform: translateY(-1px);
}

/* When element has keyboard focus */
.btn:focus {
  outline: 2px solid #4a90e2;
  outline-offset: 2px;
}

/* Active (during click) */
.btn:active {
  transform: translateY(1px);
}

/* First child */
li:first-child {
  border-top: none;
}

/* Last child */
li:last-child {
  border-bottom: none;
}

/* Every other row */
tr:nth-child(even) {
  background: #f9f9f9;
}

/* nth-child patterns */
li:nth-child(3)    { /* 3rd item */ }
li:nth-child(2n)   { /* every 2nd item (even) */ }
li:nth-child(2n+1) { /* every odd item */ }
li:nth-child(3n)   { /* every 3rd item */ }

/* Input states */
input:focus {
  border-color: #4a90e2;
}

input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

input:invalid {
  border-color: red;
}

input:valid {
  border-color: green;
}

input:placeholder-shown {
  border-color: #ccc;
}

:not(.active) {
  opacity: 0.5;
}

/* ===== PSEUDO-ELEMENTS ===== */

/* Content before/after element */
.required::after {
  content: ' *';
  color: red;
}

/* Style first line of text */
p::first-line {
  font-weight: bold;
}

/* Style first letter */
p::first-letter {
  font-size: 2em;
  float: left;
}

/* Style placeholder text */
input::placeholder {
  color: #aaa;
  font-style: italic;
}

/* Style selected text */
::selection {
  background: #4a90e2;
  color: white;
}
```

---

## 3. The Box Model

Every HTML element is a rectangular box. The box model describes the layers of space around content.

### ASCII Diagram

```
┌──────────────────────────────────────────────────────┐
│                    MARGIN                             │
│   ┌──────────────────────────────────────────────┐   │
│   │                  BORDER                      │   │
│   │   ┌──────────────────────────────────────┐   │   │
│   │   │               PADDING                │   │   │
│   │   │   ┌──────────────────────────────┐   │   │   │
│   │   │   │                              │   │   │   │
│   │   │   │          CONTENT             │   │   │   │
│   │   │   │   (width × height)           │   │   │   │
│   │   │   │                              │   │   │   │
│   │   │   └──────────────────────────────┘   │   │   │
│   │   │                                      │   │   │
│   │   └──────────────────────────────────────┘   │   │
│   │                                              │   │
│   └──────────────────────────────────────────────┘   │
│                                                       │
└──────────────────────────────────────────────────────┘
```

| Layer | What it is | Shorthand |
|---|---|---|
| `margin` | Space **outside** the border (pushes other elements away) | `margin: top right bottom left` |
| `border` | The border line | `border: width style color` |
| `padding` | Space **inside** the border (between border and content) | `padding: top right bottom left` |
| `content` | The actual content (text, images, etc.) | Sized by `width` / `height` |

### Box Sizing

By default (`box-sizing: content-box`), `width` applies to **content only** — padding and border are added on top.

```css
/* Content-box (default — confusing): */
/* element total width = width + padding-left + padding-right + border-left + border-right */
.box {
  width: 200px;
  padding: 20px;
  border: 2px solid black;
  /* Total visual width = 200 + 20 + 20 + 2 + 2 = 244px */
}

/* ✅ Border-box (recommended): */
/* width includes padding and border — much more intuitive */
.box {
  box-sizing: border-box;
  width: 200px;
  padding: 20px;
  border: 2px solid black;
  /* Total visual width = 200px (content = 200 - 40 - 4 = 156px) */
}

/* Apply border-box to everything — add this to every project */
*, *::before, *::after {
  box-sizing: border-box;
}
```

### Margin, Border, Padding Shorthand

```css
/* All four sides */
margin: 10px;              /* top=10, right=10, bottom=10, left=10 */

/* Vertical | Horizontal */
margin: 10px 20px;         /* top=10, right=20, bottom=10, left=20 */

/* Top | Horizontal | Bottom */
margin: 10px 20px 15px;    /* top=10, right=20, bottom=15, left=20 */

/* Top | Right | Bottom | Left (clockwise from top) */
margin: 10px 20px 15px 5px;

/* Individual sides */
margin-top: 10px;
margin-right: 20px;
margin-bottom: 10px;
margin-left: 5px;

/* Same pattern applies to padding */
padding: 1rem 2rem;

/* Border shorthand */
border: 1px solid #ccc;          /* width style color */
border: 2px dashed red;
border: none;                     /* Remove border */
border-top: 1px solid #eee;      /* Individual sides */
border-radius: 8px;              /* Rounded corners */
border-radius: 50%;              /* Circle (when width = height) */
border-radius: 4px 8px 4px 8px; /* Different corners */
```

### Margin Collapse

A quirk: when two vertical margins meet, they **collapse** to the larger of the two (they don't add up).

```css
h2 {
  margin-bottom: 20px;
}

p {
  margin-top: 15px;
}

/* The gap between h2 and p is 20px, NOT 35px */
/* The margins collapsed to max(20, 15) = 20px */
```

---

## 4. Colors

```css
/* ===== HEX ===== */
color: #ffffff;      /* White — 6 hex digits = RR GG BB */
color: #000000;      /* Black */
color: #ff0000;      /* Red */
color: #4a90e2;      /* A nice blue */
color: #fff;         /* Shorthand for #ffffff (3 digits = #RGB) */
color: #4a90e280;    /* With opacity — last 2 digits = alpha (80 hex = 50%) */

/* ===== RGB ===== */
color: rgb(255, 255, 255);      /* White — values 0-255 */
color: rgb(74, 144, 226);       /* Same blue as #4a90e2 */
color: rgba(74, 144, 226, 0.5); /* 50% transparent blue */
color: rgba(0, 0, 0, 0.8);      /* 80% transparent black — common overlay */

/* ===== HSL (Hue Saturation Lightness) ===== */
/* Hue: 0-360 (color wheel degrees) */
/* Saturation: 0-100% (gray to vivid) */
/* Lightness: 0-100% (black to white) */
color: hsl(210, 70%, 59%);      /* Same blue */
color: hsl(0, 100%, 50%);       /* Pure red */
color: hsl(120, 100%, 50%);     /* Pure green */
color: hsl(240, 100%, 50%);     /* Pure blue */
color: hsl(0, 0%, 50%);         /* Medium gray */

/* HSL with alpha */
color: hsla(210, 70%, 59%, 0.5);  /* 50% transparent */

/* ===== Modern syntax (CSS Level 4) ===== */
color: rgb(74 144 226);          /* No commas */
color: rgb(74 144 226 / 50%);    /* With alpha */
color: hsl(210 70% 59% / 0.5);   /* HSL with alpha */

/* Named colors */
color: red;
color: white;
color: black;
color: transparent;
color: currentColor;             /* Inherits from current color value */

/* ===== Common uses ===== */

/* Text color */
h1 { color: #1a1a1a; }

/* Background color */
.card { background-color: #ffffff; }
.overlay { background-color: rgba(0, 0, 0, 0.5); }

/* Border color */
.input { border-color: #cccccc; }
.input:focus { border-color: #4a90e2; }

/* Gradients */
.hero {
  background: linear-gradient(135deg, #4a90e2 0%, #7b68ee 100%);
}
.card {
  background: radial-gradient(circle at center, #fff 0%, #f0f2f5 100%);
}
```

---

## 5. Typography

```css
/* ===== FONT FAMILY ===== */

/* System fonts — fast, looks native, no download required */
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
               Oxygen, Ubuntu, Cantarell, sans-serif;
}

/* Serif fonts — good for long-form reading */
.article {
  font-family: Georgia, 'Times New Roman', Times, serif;
}

/* Monospace — for code */
code, pre {
  font-family: 'SF Mono', 'Fira Code', 'Fira Mono', 'Roboto Mono',
               Consolas, 'Courier New', monospace;
}

/* Google Font (requires <link> in HTML head) */
/* <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet"> */
body {
  font-family: 'Inter', sans-serif;
}

/* ===== FONT SIZE ===== */
p { font-size: 16px; }         /* Fixed pixel size */
p { font-size: 1rem; }         /* Relative to root (usually 16px) */
.small { font-size: 0.875rem; } /* 14px if root is 16px */
.large { font-size: 1.25rem; }  /* 20px if root is 16px */
h1 { font-size: clamp(1.5rem, 5vw, 3rem); } /* Fluid: min, preferred, max */

/* ===== FONT WEIGHT ===== */
.thin { font-weight: 100; }
.light { font-weight: 300; }
.regular { font-weight: 400; }  /* normal */
.medium { font-weight: 500; }
.semibold { font-weight: 600; }
.bold { font-weight: 700; }     /* bold */
.extrabold { font-weight: 800; }
.black { font-weight: 900; }

/* ===== LINE HEIGHT ===== */
p { line-height: 1.6; }     /* Unitless: 1.6× the font-size. Recommended for body text */
h1 { line-height: 1.2; }    /* Tighter for headings */

/* ===== TEXT PROPERTIES ===== */
.uppercase { text-transform: uppercase; }
.lowercase { text-transform: lowercase; }
.capitalize { text-transform: capitalize; }

.centered { text-align: center; }
.right { text-align: right; }
.justified { text-align: justify; }

.underline { text-decoration: underline; }
.no-underline { text-decoration: none; }    /* Remove link underlines */
.strikethrough { text-decoration: line-through; }

/* Letter spacing (tracking) */
.wide-tracking { letter-spacing: 0.1em; }
.tight-tracking { letter-spacing: -0.025em; }

/* Word spacing */
.word-spaced { word-spacing: 0.25em; }

/* Truncate text with ellipsis */
.truncate {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 200px; /* Required */
}

/* Multi-line truncation */
.line-clamp-3 {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* Font style */
.italic { font-style: italic; }
.normal-style { font-style: normal; }

/* Smooth font rendering */
body {
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
```

---

## 6. The Display Property

The `display` property is one of the most important in CSS. It controls how an element participates in the document layout.

```css
/* ===== BLOCK ===== */
/* Takes full width, starts on new line, accepts width/height/margin/padding */
/* Default for: div, p, h1-h6, ul, ol, form, section, article, header, footer, nav, main */
.block-example {
  display: block;
  width: 300px;    /* Works */
  height: 100px;   /* Works */
  margin: 10px;    /* Works (all sides) */
}

/* ===== INLINE ===== */
/* Sits within text flow, only as wide as content */
/* Default for: span, a, strong, em, img (mostly), button (mostly) */
/* ⚠️ width and height have NO effect on inline elements */
/* ⚠️ margin-top and margin-bottom have NO effect */
.inline-example {
  display: inline;
  width: 300px;   /* ❌ IGNORED */
  height: 100px;  /* ❌ IGNORED */
  margin: 10px;   /* ⚠️ Only left/right margins work */
  padding: 5px;   /* Padding works but may overlap other lines */
}

/* ===== INLINE-BLOCK ===== */
/* Best of both worlds: inline (stays in text flow) + accepts width/height */
/* Default for: button, input, select, textarea */
.inline-block-example {
  display: inline-block;
  width: 200px;   /* ✅ Works */
  height: 50px;   /* ✅ Works */
  margin: 10px;   /* ✅ Works (all sides) */
  vertical-align: middle; /* Align with text */
}

/* ===== NONE ===== */
/* Removes element from layout entirely (no space reserved) */
/* Different from visibility: hidden which hides but keeps space */
.hidden { display: none; }
.invisible { visibility: hidden; }  /* Hidden but space preserved */

/* ===== FLEX ===== */
/* Makes children flex items. Covered in detail in 02-intermediate.md */
.flex-container { display: flex; }

/* ===== GRID ===== */
/* Makes children grid items. Covered in detail in 02-intermediate.md */
.grid-container { display: grid; }

/* ===== TABLE ===== */
/* Makes elements behave like table cells */
/* Rarely needed now that we have flex/grid */
.table-layout { display: table; }
.table-cell { display: table-cell; }
```

### Practical Examples

```css
/* Make li items display horizontally (nav) */
nav ul {
  list-style: none;
  padding: 0;
  margin: 0;
}
nav li {
  display: inline-block;
  margin-right: 1rem;
}

/* Show/hide modal */
.modal { display: none; }
.modal.is-open { display: flex; }

/* Make an anchor look like a button */
a.button {
  display: inline-block;
  padding: 0.5rem 1rem;
  background: #4a90e2;
  color: white;
  text-decoration: none;
  border-radius: 4px;
}
```

---

## 7. Positioning

The `position` property controls how an element is placed in the document.

```
┌─────────────────────────────────────────────────┐
│  NORMAL DOCUMENT FLOW (position: static)        │
│  ┌──────────┐                                   │
│  │  Header  │  ← Stacks in order                │
│  └──────────┘                                   │
│  ┌──────────┐                                   │
│  │  Nav     │  ← Each block below previous      │
│  └──────────┘                                   │
│  ┌──────────┐                                   │
│  │  Content │                                   │
│  └──────────┘                                   │
└─────────────────────────────────────────────────┘
```

```css
/* ===== STATIC (default) ===== */
/* Normal document flow. top/left/right/bottom have no effect */
.static {
  position: static;
}

/* ===== RELATIVE ===== */
/* Stays in normal flow BUT can be offset from its original position */
/* Other elements act as if it's still in its original position */
.relative {
  position: relative;
  top: 10px;   /* Move 10px DOWN from original position */
  left: 20px;  /* Move 20px RIGHT from original position */
}

/* Very common use: create positioning context for absolute children */
.card {
  position: relative; /* This makes it the reference for child absolutes */
}

/* ===== ABSOLUTE ===== */
/* Removed from normal flow. Positioned relative to nearest positioned ancestor */
/* If no positioned ancestor, positioned relative to <html> */
.badge {
  position: absolute;
  top: 8px;
  right: 8px;
  /* Positioned relative to .card (which has position: relative) */
}

/* ===== FIXED ===== */
/* Like absolute but relative to viewport */
/* Stays in place when you scroll */
.sticky-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;      /* Stretch full width */
  z-index: 100;  /* Appear above other content */
}

.back-to-top {
  position: fixed;
  bottom: 2rem;
  right: 2rem;
}

/* ===== STICKY ===== */
/* Acts like relative until scroll reaches a threshold, then acts like fixed */
/* Great for sticky navigation bars and table headers */
.sticky-nav {
  position: sticky;
  top: 0;        /* Sticks to top when scrolled to this position */
  z-index: 50;
  background: white;
}

th {
  position: sticky;
  top: 0;        /* Table headers stick when scrolling long tables */
  background: white;
}

/* ===== Z-INDEX ===== */
/* Controls stacking order — higher number = on top */
/* Only works on positioned elements (not static) */
.modal-overlay { z-index: 1000; }
.modal { z-index: 1001; }
.tooltip { z-index: 2000; }
```

### Practical Positioning Example

```html
<!-- Product card with absolute positioned badge -->
<div class="product-card">
  <span class="badge badge-sale">SALE</span>
  <img src="product.jpg" alt="Product" />
  <h3>Product Name</h3>
  <p class="price">$29.99</p>
</div>

<style>
.product-card {
  position: relative;  /* Positioning context */
  border: 1px solid #eee;
  border-radius: 8px;
  overflow: hidden;
  width: 240px;
}

.badge {
  position: absolute;
  top: 10px;
  left: 10px;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  z-index: 1;
}

.badge-sale {
  background: #ef4444;
  color: white;
}
</style>
```

---

## 8. How to Center Things

Centering is the most-asked CSS question. Here are the modern solutions:

### Center Text (horizontal)

```css
p { text-align: center; }
```

### Center a Block Element Horizontally

```css
/* Classic: margin auto (requires explicit width) */
.container {
  width: 800px;
  max-width: 100%;
  margin-left: auto;
  margin-right: auto;
  /* Shorthand: */
  margin: 0 auto;
}
```

### Center with Flexbox (most common modern approach)

```css
/* Horizontally center flex children */
.parent {
  display: flex;
  justify-content: center;
}

/* Vertically center flex children */
.parent {
  display: flex;
  align-items: center;
}

/* ✅ PERFECT CENTER — horizontally AND vertically */
.centered-parent {
  display: flex;
  justify-content: center;  /* Horizontal */
  align-items: center;      /* Vertical */
  min-height: 100vh;        /* Full viewport height */
}
```

### Center with Grid

```css
/* ✅ Also perfect center — often even simpler */
.centered-parent {
  display: grid;
  place-items: center;  /* Shorthand for align-items + justify-items */
  min-height: 100vh;
}
```

### Center Position Absolute Element

```css
/* The classic transform trick */
.centered-absolute {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  /* transform moves element back by 50% of its OWN width/height */
}
```

### Full Page Loading Spinner Example

```css
.spinner-overlay {
  /* Full screen */
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;

  /* Dark overlay */
  background: rgba(0, 0, 0, 0.5);
  z-index: 9999;

  /* Center the spinner */
  display: flex;
  justify-content: center;
  align-items: center;
}

.spinner {
  width: 48px;
  height: 48px;
  border: 5px solid rgba(255,255,255,0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
```

---

## 9. Units

CSS has many units. Here's when to use each:

| Unit | What it is | Best for |
|---|---|---|
| `px` | Pixels — fixed, absolute | Borders, box shadows, specific icons |
| `rem` | Root EM — relative to `<html>` font-size | Font sizes, most spacing |
| `em` | EM — relative to current element's font-size | Padding/margin that should scale with text |
| `%` | Percentage of parent | Widths, heights relative to parent |
| `vw` | Viewport width — 1vw = 1% of browser width | Full-width sections, fluid typography |
| `vh` | Viewport height — 1vh = 1% of browser height | Full-height sections |
| `vmin` | Smaller of vw/vh | Square elements proportional to viewport |
| `vmax` | Larger of vw/vh | Rare |
| `ch` | Width of "0" character | Input width in characters |
| `fr` | Fraction unit (Grid only) | CSS Grid column/row sizes |

```css
/* ===== REAL-WORLD EXAMPLES ===== */

/* Root font size — sets the base for rem calculations */
:root {
  font-size: 16px; /* Default. 1rem = 16px */
}

/* Body text */
body {
  font-size: 1rem;      /* = 16px */
  line-height: 1.6;     /* Unitless — 25.6px */
}

/* Spacing with rem (recommended — scales with user preferences) */
.section {
  padding: 2rem;        /* = 32px */
  margin-bottom: 3rem;  /* = 48px */
}

/* Width in percentage */
.sidebar {
  width: 25%;           /* 25% of parent container */
  max-width: 300px;     /* Never wider than 300px */
}

/* Full viewport sections */
.hero {
  min-height: 100vh;    /* Full window height */
  width: 100%;          /* Full width */
}

/* Fluid font size (responsive without media queries) */
h1 {
  font-size: clamp(
    1.5rem,             /* Minimum: 24px */
    5vw,                /* Preferred: 5% of viewport width */
    3rem                /* Maximum: 48px */
  );
}

/* Input width in characters */
input[type="text"] {
  width: 30ch;          /* Exactly 30 characters wide */
}

/* Border in pixels (should always be pixels) */
.card {
  border: 1px solid #ddd;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

/* CSS Grid with fr units */
.grid {
  display: grid;
  grid-template-columns: 1fr 2fr 1fr; /* 25% | 50% | 25% */
}
```

---

## 10. Styled Login Form — Complete Example

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Login</title>
  <style>
    /* ===== RESET & BASE ===== */
    *, *::before, *::after {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    :root {
      --color-primary: #4a90e2;
      --color-primary-dark: #357abd;
      --color-error: #ef4444;
      --color-success: #22c55e;
      --color-text: #1a1a2e;
      --color-text-muted: #6b7280;
      --color-border: #d1d5db;
      --color-bg: #f3f4f6;
      --color-card: #ffffff;
      --radius-sm: 4px;
      --radius-md: 8px;
      --shadow-card: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);
    }

    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      font-size: 1rem;
      line-height: 1.5;
      color: var(--color-text);
      background-color: var(--color-bg);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 1rem;
    }

    /* ===== CARD ===== */
    .login-card {
      background: var(--color-card);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-card);
      padding: 2rem;
      width: 100%;
      max-width: 400px;
    }

    /* ===== LOGO / BRANDING ===== */
    .login-logo {
      text-align: center;
      margin-bottom: 2rem;
    }

    .login-logo .logo-icon {
      width: 48px;
      height: 48px;
      background: var(--color-primary);
      border-radius: 12px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: white;
      font-size: 1.5rem;
      margin-bottom: 0.75rem;
    }

    .login-logo h1 {
      font-size: 1.5rem;
      font-weight: 700;
      color: var(--color-text);
    }

    .login-logo p {
      color: var(--color-text-muted);
      font-size: 0.875rem;
      margin-top: 0.25rem;
    }

    /* ===== FORM ELEMENTS ===== */
    .form-group {
      margin-bottom: 1rem;
    }

    label {
      display: block;
      font-size: 0.875rem;
      font-weight: 500;
      color: var(--color-text);
      margin-bottom: 0.375rem;
    }

    input[type="email"],
    input[type="password"],
    input[type="text"] {
      display: block;
      width: 100%;
      padding: 0.625rem 0.75rem;
      font-size: 1rem;
      font-family: inherit;
      color: var(--color-text);
      background: white;
      border: 1px solid var(--color-border);
      border-radius: var(--radius-sm);
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }

    input::placeholder {
      color: #9ca3af;
    }

    input:focus {
      outline: none;
      border-color: var(--color-primary);
      box-shadow: 0 0 0 3px rgba(74, 144, 226, 0.15);
    }

    input:invalid:not(:placeholder-shown) {
      border-color: var(--color-error);
    }

    /* ===== FORM FOOTER ===== */
    .form-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 1.25rem;
    }

    .checkbox-label {
      display: flex;
      align-items: center;
      gap: 0.375rem;
      font-size: 0.875rem;
      color: var(--color-text-muted);
      cursor: pointer;
    }

    .checkbox-label input[type="checkbox"] {
      width: 1rem;
      height: 1rem;
      cursor: pointer;
      accent-color: var(--color-primary); /* Colors the checkbox itself */
    }

    .forgot-link {
      font-size: 0.875rem;
      color: var(--color-primary);
      text-decoration: none;
      font-weight: 500;
    }

    .forgot-link:hover {
      text-decoration: underline;
    }

    /* ===== SUBMIT BUTTON ===== */
    .btn-primary {
      display: block;
      width: 100%;
      padding: 0.75rem;
      font-size: 1rem;
      font-weight: 600;
      font-family: inherit;
      color: white;
      background: var(--color-primary);
      border: none;
      border-radius: var(--radius-sm);
      cursor: pointer;
      transition: background-color 0.15s ease, transform 0.1s ease;
    }

    .btn-primary:hover {
      background: var(--color-primary-dark);
    }

    .btn-primary:active {
      transform: translateY(1px);
    }

    .btn-primary:focus-visible {
      outline: 2px solid var(--color-primary);
      outline-offset: 2px;
    }

    /* Loading state */
    .btn-primary[aria-busy="true"] {
      opacity: 0.7;
      cursor: not-allowed;
      pointer-events: none;
    }

    /* ===== DIVIDER ===== */
    .divider {
      display: flex;
      align-items: center;
      gap: 1rem;
      margin: 1.5rem 0;
      color: var(--color-text-muted);
      font-size: 0.875rem;
    }

    .divider::before,
    .divider::after {
      content: '';
      flex: 1;
      height: 1px;
      background: var(--color-border);
    }

    /* ===== SOCIAL BUTTON ===== */
    .btn-social {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
      width: 100%;
      padding: 0.625rem;
      font-size: 0.875rem;
      font-weight: 500;
      font-family: inherit;
      color: var(--color-text);
      background: white;
      border: 1px solid var(--color-border);
      border-radius: var(--radius-sm);
      cursor: pointer;
      transition: background-color 0.15s;
      text-decoration: none;
    }

    .btn-social:hover {
      background: var(--color-bg);
    }

    /* ===== REGISTER LINK ===== */
    .register-cta {
      text-align: center;
      margin-top: 1.5rem;
      font-size: 0.875rem;
      color: var(--color-text-muted);
    }

    .register-cta a {
      color: var(--color-primary);
      font-weight: 500;
      text-decoration: none;
    }

    .register-cta a:hover {
      text-decoration: underline;
    }
  </style>
</head>
<body>

  <main>
    <div class="login-card">

      <div class="login-logo">
        <div class="logo-icon">🚀</div>
        <h1>Welcome back</h1>
        <p>Sign in to your account</p>
      </div>

      <form action="/api/auth/login" method="POST">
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
          />
        </div>

        <div class="form-footer">
          <label class="checkbox-label">
            <input type="checkbox" name="remember_me" value="true" />
            Remember me
          </label>
          <a href="/forgot-password" class="forgot-link">Forgot password?</a>
        </div>

        <button type="submit" class="btn-primary">Sign in</button>
      </form>

      <div class="divider">or continue with</div>

      <a href="/auth/google" class="btn-social">
        <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
          <path fill="#4285F4" d="M17.64 9.2a10.34 10.34 0 00-.16-1.84H9v3.48h4.84a4.14 4.14 0 01-1.8 2.72v2.26h2.92c1.71-1.57 2.68-3.88 2.68-6.62z"/>
          <path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.32-1.58-5.03-3.7H.96v2.34A9 9 0 009 18z"/>
          <path fill="#FBBC05" d="M3.97 10.72A5.41 5.41 0 013.69 9c0-.6.1-1.17.28-1.72V4.94H.96a9 9 0 000 8.12l3.01-2.34z"/>
          <path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.43 1.34l2.58-2.58C13.46.89 11.43 0 9 0A9 9 0 00.96 4.94L3.97 7.28C4.68 5.16 6.66 3.58 9 3.58z"/>
        </svg>
        Google
      </a>

      <p class="register-cta">
        Don't have an account? <a href="/register">Create one for free</a>
      </p>

    </div>
  </main>

</body>
</html>
```

---

## 11. Try It Yourself Exercises

### Exercise 1 — Box Model Inspector
Open Chrome DevTools, click any element on any webpage. In the **Computed** tab, find the Box Model diagram. What are the margin, border, and padding values?

### Exercise 2 — Color Converter
Convert these colors to all three formats (hex, rgb, hsl):
- Pure red
- The color `#2563eb`
- `rgb(16, 185, 129)`

### Exercise 3 — Center Everything
Create a page with a square 200×200px box and center it perfectly in the middle of the screen. Do it three ways:
1. Using `margin: 0 auto` (horizontal only)
2. Using Flexbox
3. Using CSS Grid

### Exercise 4 — Styled Card
Create a "user profile card" with:
- Avatar (circle image)
- Name and job title
- Stats row: Projects count, Followers count, Following count
- "Follow" button
Apply proper box model, typography, colors, and positioning.

### Exercise 5 — Position Practice
Build a card with:
- An "Online" green dot badge in the top-right corner using `position: absolute`
- A "Featured" ribbon in the top-left using `position: absolute` and `transform: rotate(-45deg)`

---

*Next: [02-intermediate.md — Flexbox & Grid](./02-intermediate.md)*
