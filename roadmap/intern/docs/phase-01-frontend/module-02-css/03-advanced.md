# 🔴 Advanced — CSS Architecture & Animation

> **Difficulty:** Advanced | **Time:** 2–3 hours | **Goal:** Write maintainable CSS at scale, understand specificity, implement animations, and optimize performance

---

## Table of Contents

1. [BEM Naming Convention](#1-bem-naming-convention)
2. [CSS Specificity — How It Works](#2-css-specificity--how-it-works)
3. [CSS Animations and Transitions](#3-css-animations-and-transitions)
4. [CSS Preprocessors Overview — SASS/SCSS](#4-css-preprocessors-overview--sassscss)
5. [CSS-in-JS Concept Overview](#5-css-in-js-concept-overview)
6. [Performance — will-change and contain](#6-performance--will-change-and-contain)
7. [Dark Mode with prefers-color-scheme](#7-dark-mode-with-prefers-color-scheme)
8. [Try It Yourself Exercises](#9-try-it-yourself-exercises)

---

## 1. BEM Naming Convention

**BEM** stands for **Block, Element, Modifier**. It's a naming convention for CSS classes that makes your code more readable and prevents naming collisions.

### The Problem BEM Solves

```css
/* ❌ Generic, collision-prone naming */
.header { }
.title { }
.button { }
.active { }

/* What if you have a button in a card AND a button in a modal? */
/* What does .active mean? */
```

### BEM Syntax

```
.block                 /* Standalone component */
.block__element        /* Part of the block */
.block--modifier       /* Variation of the block or element */
.block__element--modifier  /* Variation of an element */
```

### Real Examples

```html
<!-- Block: card -->
<article class="card card--featured">

  <!-- Element: card's image -->
  <div class="card__image">
    <img src="..." alt="..." />
    <!-- Modifier: sold-out badge variant -->
    <span class="card__badge card__badge--sold-out">Sold Out</span>
  </div>

  <!-- Element: card's body -->
  <div class="card__body">
    <!-- Element: card's title -->
    <h2 class="card__title">Product Name</h2>
    <!-- Element: card's description -->
    <p class="card__description">...</p>
  </div>

  <!-- Element: card's footer -->
  <div class="card__footer">
    <!-- Element: card's price -->
    <span class="card__price card__price--discounted">$19.99</span>
    <!-- Element: card's button — also a Block (btn) -->
    <button class="card__action btn btn--primary btn--small">Add to Cart</button>
  </div>

</article>
```

```css
/* ===== BLOCK ===== */
.card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  overflow: hidden;
}

/* ===== BLOCK MODIFIER ===== */
.card--featured {
  border-color: #4a90e2;
  box-shadow: 0 0 0 3px rgba(74,144,226,0.2);
}

/* ===== ELEMENTS ===== */
.card__image { aspect-ratio: 16/9; }
.card__body  { padding: 1.25rem; }
.card__title { font-size: 1.1rem; font-weight: 600; margin-bottom: 0.5rem; }
.card__description { color: #6b7280; font-size: 0.875rem; }
.card__footer { display: flex; align-items: center; justify-content: space-between; padding: 1rem 1.25rem; border-top: 1px solid #f3f4f6; }
.card__price { font-weight: 700; color: #111827; }
.card__action { } /* Can be empty — just marks the element */

/* ===== ELEMENT MODIFIERS ===== */
.card__badge {
  position: absolute;
  top: 8px;
  right: 8px;
  padding: 0.25rem 0.5rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
}

.card__badge--sold-out { background: #ef4444; color: white; }
.card__badge--new      { background: #22c55e; color: white; }
.card__badge--sale     { background: #f59e0b; color: white; }

.card__price--discounted { color: #ef4444; }
.card__price--original   { text-decoration: line-through; color: #9ca3af; }

/* ===== SEPARATE BLOCK: btn ===== */
.btn { /* base button styles */ }
.btn--primary   { background: #4a90e2; color: white; }
.btn--secondary { background: transparent; border: 1px solid #4a90e2; color: #4a90e2; }
.btn--danger    { background: #ef4444; color: white; }
.btn--small     { padding: 0.375rem 0.75rem; font-size: 0.8rem; }
.btn--large     { padding: 0.75rem 1.5rem; font-size: 1.1rem; }
```

### BEM Rules

1. **Blocks are independent** — they can be placed anywhere on the page
2. **Elements only exist within their block** — `.card__title` only makes sense inside `.card`
3. **Modifiers change appearance/behavior** — they never stand alone
4. **No IDs in CSS** — only classes
5. **Never go deeper than Block__Element** — there's no `.block__element__sub-element`

```css
/* ✅ Correct BEM depth */
.nav__item { }
.nav__item--active { }

/* ❌ Too deep — restructure your HTML instead */
.nav__list__item__link { }
```

---

## 2. CSS Specificity — How It Works

**Specificity** determines which CSS rule wins when multiple rules target the same element.

### The Specificity Score

Think of specificity as a 4-digit number: `[A, B, C, D]`

| Category | Selector type | Score |
|---|---|---|
| A | Inline styles (`style=""`) | `1, 0, 0, 0` |
| B | ID selectors (`#id`) | `0, 1, 0, 0` |
| C | Class `.class`, attribute `[attr]`, pseudo-class `:hover` | `0, 0, 1, 0` |
| D | Element `div`, pseudo-element `::before` | `0, 0, 0, 1` |

Higher score = wins. Compare from left to right.

### Calculating Specificity

```css
/* Score: 0-0-0-1 */
p { color: blue; }

/* Score: 0-0-1-0 */
.text { color: green; }

/* Score: 0-0-1-1 */
p.text { color: red; }

/* Score: 0-1-0-0 */
#main { color: purple; }

/* Score: 0-0-2-1 */
.container .text { }

/* Score: 0-0-3-0 */
.nav.primary.active { }

/* Score: 0-1-1-1 */
#header .nav a { }

/* WINNER: ID (0-1-0-0) beats class (0-0-1-0) */
/* So even 1000 classes can't beat one ID */
```

```html
<!-- What color is this paragraph? -->
<p class="text" id="main">
  What color am I?
</p>

<style>
  p { color: blue; }        /* 0-0-0-1 */
  .text { color: green; }   /* 0-0-1-0 */
  #main { color: purple; }  /* 0-1-0-0 */

  /* Answer: purple — #main wins (highest specificity) */
</style>
```

### Common Gotchas

```css
/* ❌ Gotcha 1: Inline styles beat everything (except !important) */
/* Even this can't override inline style: */
#my-element.fancy { color: red !important; }
/* But the inline style is still overridden by !important */

/* ❌ Gotcha 2: !important — the nuclear option */
.btn { background: blue !important; } /* Wins over everything */
/* Avoid unless you absolutely can't change the specificity */
/* Common legitimate use: utility classes */
.hidden { display: none !important; }

/* ❌ Gotcha 3: ID selectors in CSS are too specific */
/* Hard to override without adding more IDs or using !important */
#submit-button { background: blue; } /* Very hard to override */

/* ✅ Better: use classes only */
.btn-submit { background: blue; }    /* Easy to override with more classes */

/* ❌ Gotcha 4: Nesting increases specificity accidentally */
.sidebar .nav .nav__item .nav__link { color: blue; }
/* Score: 0-0-4-0 — now hard to override without matching nesting */

/* ✅ Better: flat BEM selectors */
.nav__link { color: blue; }  /* Score: 0-0-1-0 — easy to override */
```

### Specificity with :is(), :not(), :has()

```css
/* :is() and :not() take the specificity of their most specific argument */
:is(#id, .class) { }   /* Score: 0-1-0-0 (highest argument) */
:not(#id) { }           /* Score: 0-1-0-0 */
:not(.class) { }        /* Score: 0-0-1-0 */

/* :where() always has 0 specificity — great for base styles */
:where(h1, h2, h3, h4) {
  font-family: var(--font-heading);
  /* Can be overridden by even a single class */
}
```

---

## 3. CSS Animations and Transitions

### Transitions — Smooth Property Changes

Transitions animate a property when it changes value (on hover, focus, class toggle, etc.).

```css
/* ===== TRANSITION SYNTAX ===== */
/* transition: property duration timing-function delay */

.btn {
  background: #4a90e2;
  transform: translateY(0);
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);

  /* Transition specific properties */
  transition: background-color 0.2s ease, transform 0.1s ease, box-shadow 0.2s ease;

  /* Or transition all properties (less performant) */
  /* transition: all 0.2s ease; */
}

.btn:hover {
  background: #357abd;          /* Smoothly transitions */
  transform: translateY(-2px);   /* Smoothly moves up */
  box-shadow: 0 6px 12px rgba(0,0,0,0.15); /* Shadow grows */
}

.btn:active {
  transform: translateY(1px);   /* Click: moves down slightly */
  box-shadow: 0 1px 2px rgba(0,0,0,0.1);
}
```

### Timing Functions

```css
/* ===== EASING FUNCTIONS ===== */
transition-timing-function: ease;         /* Default: slow-fast-slow */
transition-timing-function: linear;       /* Constant speed */
transition-timing-function: ease-in;      /* Starts slow, ends fast */
transition-timing-function: ease-out;     /* Starts fast, ends slow */
transition-timing-function: ease-in-out;  /* Slow-fast-slow (more dramatic) */

/* Custom cubic-bezier — go to cubic-bezier.com to visualize */
transition-timing-function: cubic-bezier(0.34, 1.56, 0.64, 1); /* Bouncy */
transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);      /* Material Design */

/* Steps — jump animations */
transition-timing-function: steps(4, end);   /* 4 distinct steps */
```

### @keyframes — Full Animations

```css
/* ===== DEFINING ANIMATIONS ===== */

/* Fade in */
@keyframes fadeIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}

/* Slide in from bottom */
@keyframes slideInUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* Pulse */
@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50%       { transform: scale(1.05); }
}

/* Spin */
@keyframes spin {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}

/* Skeleton shimmer */
@keyframes shimmer {
  0%   { background-position: -1000px 0; }
  100% { background-position: 1000px 0; }
}

/* ===== APPLYING ANIMATIONS ===== */
/* animation: name duration timing-function delay iteration-count direction fill-mode */

.fade-in {
  animation: fadeIn 0.3s ease-out;
}

.slide-in {
  animation: slideInUp 0.4s ease-out;
  /* Only run once, keep final state */
  animation-fill-mode: both;
}

.spinner {
  animation: spin 0.8s linear infinite;
}

.pulse-ring {
  animation: pulse 2s ease-in-out infinite;
}

.skeleton {
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}

/* Staggered animations for lists */
.list-item { opacity: 0; animation: fadeIn 0.3s ease-out forwards; }
.list-item:nth-child(1) { animation-delay: 0.0s; }
.list-item:nth-child(2) { animation-delay: 0.05s; }
.list-item:nth-child(3) { animation-delay: 0.1s; }
.list-item:nth-child(4) { animation-delay: 0.15s; }
.list-item:nth-child(5) { animation-delay: 0.2s; }
```

### Toast Notification with Animation

```css
/* Toast notification that slides in and out */
.toast {
  position: fixed;
  bottom: 2rem;
  right: 2rem;
  padding: 0.875rem 1.25rem;
  background: #1e293b;
  color: white;
  border-radius: 8px;
  box-shadow: 0 10px 25px rgba(0,0,0,0.2);
  max-width: 350px;
  display: flex;
  align-items: center;
  gap: 0.75rem;

  /* Enter animation */
  animation: toastSlideIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes toastSlideIn {
  from {
    opacity: 0;
    transform: translateX(calc(100% + 2rem));
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

.toast.is-leaving {
  animation: toastSlideOut 0.25s ease-in forwards;
}

@keyframes toastSlideOut {
  to {
    opacity: 0;
    transform: translateX(calc(100% + 2rem));
  }
}

/* Progress bar */
.toast__progress {
  position: absolute;
  bottom: 0;
  left: 0;
  height: 3px;
  background: rgba(255,255,255,0.4);
  border-radius: 0 0 8px 8px;
  animation: toastTimer 4s linear forwards;
}

@keyframes toastTimer {
  from { width: 100%; }
  to   { width: 0%; }
}
```

### Respect User Preferences

```css
/* ✅ Always wrap animations in this check */
@media (prefers-reduced-motion: no-preference) {
  .animated { animation: fadeIn 0.3s ease; }
  .transition { transition: transform 0.2s ease; }
}

/* Or use this approach for full control */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

---

## 4. CSS Preprocessors Overview — SASS/SCSS

**SASS** (Syntactically Awesome Style Sheets) is a CSS preprocessor — it extends CSS with programming features and compiles to regular CSS.

**SCSS** is the "Sassy CSS" syntax — it's a superset of CSS (all valid CSS is valid SCSS). This is the recommended syntax.

> 📌 **Note:** You don't need to install SCSS right now. This is an overview of concepts you'll see in real projects. Tools like Vite, webpack, and Create React App handle SCSS compilation automatically.

### Variables

```scss
// SCSS variables (use CSS custom properties instead for new projects)
$color-primary: #4a90e2;
$font-size-base: 1rem;
$border-radius: 8px;

.btn {
  background: $color-primary;
  font-size: $font-size-base;
  border-radius: $border-radius;
}
```

### Nesting

```scss
// SCSS: nested selectors
.card {
  background: white;
  border-radius: 8px;

  // Generates: .card__image
  &__image {
    aspect-ratio: 16/9;
    overflow: hidden;
  }

  // Generates: .card__title
  &__title {
    font-size: 1.1rem;

    // Generates: .card__title a
    a {
      color: inherit;
      text-decoration: none;

      // Generates: .card__title a:hover
      &:hover {
        color: $color-primary;
      }
    }
  }

  // Generates: .card--featured
  &--featured {
    border-color: $color-primary;
    box-shadow: 0 0 0 3px rgba($color-primary, 0.2);
  }
}
```

### Mixins

```scss
// Reusable blocks of CSS
@mixin flex-center {
  display: flex;
  align-items: center;
  justify-content: center;
}

@mixin button-variant($bg, $text: white) {
  background: $bg;
  color: $text;

  &:hover {
    background: darken($bg, 10%);
  }

  &:active {
    background: darken($bg, 20%);
  }
}

@mixin responsive($breakpoint) {
  @if $breakpoint == sm  { @media (min-width: 640px) { @content; } }
  @if $breakpoint == md  { @media (min-width: 768px) { @content; } }
  @if $breakpoint == lg  { @media (min-width: 1024px) { @content; } }
  @if $breakpoint == xl  { @media (min-width: 1280px) { @content; } }
}

// Using mixins
.modal {
  @include flex-center;
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.5);
}

.btn-primary   { @include button-variant(#4a90e2); }
.btn-danger    { @include button-variant(#ef4444); }
.btn-success   { @include button-variant(#22c55e); }
.btn-dark      { @include button-variant(#1e293b); }

.card-grid {
  grid-template-columns: 1fr;

  @include responsive(md) {
    grid-template-columns: repeat(2, 1fr);
  }

  @include responsive(lg) {
    grid-template-columns: repeat(3, 1fr);
  }
}
```

### Functions and Partials

```scss
// _colors.scss (partial — underscore means don't compile directly)
$colors: (
  "primary": #4a90e2,
  "success": #22c55e,
  "error": #ef4444,
);

@function color($name) {
  @return map-get($colors, $name);
}

// main.scss
@use 'colors';

.btn { background: color("primary"); }
```

---

## 5. CSS-in-JS Concept Overview

**CSS-in-JS** is a pattern where CSS styles are written inside JavaScript files, rather than separate `.css` files. This is popular in React ecosystems.

### Why It Exists

| Problem in large apps | CSS-in-JS solution |
|---|---|
| Global CSS scope — any rule can affect any element | Styles are scoped to specific components |
| Dead code accumulation | Only styles for rendered components are included |
| Hard to know what CSS is safe to delete | Remove the component → styles are removed too |
| No dynamic styling without JavaScript | Styles can use JavaScript variables directly |

### Styled Components (most popular CSS-in-JS library)

```jsx
// Concept: CSS is written as template literals inside JS
import styled from 'styled-components';

const Button = styled.button`
  padding: 0.625rem 1.25rem;
  background: ${props => props.variant === 'danger' ? '#ef4444' : '#4a90e2'};
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.15s;

  &:hover { opacity: 0.9; }
  &:disabled { opacity: 0.5; cursor: not-allowed; }
`;

// Usage in React:
<Button>Default</Button>
<Button variant="danger">Delete</Button>
```

### CSS Modules (commonly used with Next.js)

```css
/* Button.module.css */
.button {
  padding: 0.625rem 1.25rem;
  background: #4a90e2;
  color: white;
  border-radius: 6px;
}

.button:hover { opacity: 0.9; }
.buttonDanger { background: #ef4444; }
```

```jsx
// Button.jsx
import styles from './Button.module.css';

function Button({ danger, children }) {
  return (
    <button className={danger ? styles.buttonDanger : styles.button}>
      {children}
    </button>
  );
}

// At build time, class names are transformed to unique hashes:
// .button → ._button_1a2b3c (scoped, no collisions)
```

### Tailwind CSS (utility-first, not CSS-in-JS but worth knowing)

```html
<!-- Tailwind: compose styles with utility classes directly in HTML -->
<button class="px-5 py-2.5 bg-blue-500 hover:bg-blue-600 text-white font-semibold
               rounded-md transition-colors duration-150 disabled:opacity-50">
  Click me
</button>

<!-- Equivalent custom CSS: -->
<style>
  .btn {
    padding: 0.625rem 1.25rem;
    background: #3b82f6;
    color: white;
    font-weight: 600;
    border-radius: 6px;
    transition: background-color 0.15s;
  }
  .btn:hover { background: #2563eb; }
  .btn:disabled { opacity: 0.5; }
</style>
```

---

## 6. Performance — will-change and contain

### will-change

Tells the browser that a property is about to animate, so it can optimize in advance (usually by moving the element to its own GPU layer).

```css
/* ===== WILL-CHANGE ===== */

/* ✅ Use when element WILL animate (applied before animation) */
.animated-element {
  will-change: transform, opacity;
}

/* Applying to the hover parent, not the element itself: */
.card:hover .card-image {
  transform: scale(1.05);
}
.card:hover .card-image {
  will-change: transform; /* Set before hover */
}

/* ⚠️ Don't apply to everything — creates too many GPU layers → MORE memory */
/* ❌ BAD */
* { will-change: transform; }

/* ✅ Apply dynamically with JavaScript just before animation: */
```

```javascript
// Better: apply will-change just before and remove after
button.addEventListener('mouseenter', () => {
  element.style.willChange = 'transform';
});

button.addEventListener('animationend', () => {
  element.style.willChange = 'auto'; // Release GPU layer
});
```

### contain

The `contain` property tells the browser that changes to an element are contained — they won't affect anything outside it. Enables aggressive rendering optimizations.

```css
/* ===== CONTAIN ===== */

/* layout: element's layout doesn't affect external layout */
.widget {
  contain: layout;
}

/* paint: don't paint outside element bounds */
.card {
  contain: paint; /* Implies overflow: hidden behavior for painting */
}

/* strict: enable all containment (layout, paint, style) */
.isolated-component {
  contain: strict; /* Most aggressive optimization */
}

/* content: layout + paint (no size) */
.content-section {
  contain: content;
}

/* Practical example: a list of posts */
/* If one post changes, browser only needs to re-render that post */
.post {
  contain: content;
}
```

### GPU-Accelerated Properties

Always animate these (they use GPU):
- `transform` (translate, scale, rotate)
- `opacity`
- `filter`

Never animate these (they cause full layout recalculation — expensive):
- `width`, `height`
- `margin`, `padding`
- `top`, `left`, `right`, `bottom` (use `transform: translate()` instead)
- `font-size`

```css
/* ❌ Slow — triggers layout recalculation on every frame */
@keyframes badAnimation {
  from { left: 0; }
  to   { left: 100px; }
}

/* ✅ Fast — GPU-accelerated transform */
@keyframes goodAnimation {
  from { transform: translateX(0); }
  to   { transform: translateX(100px); }
}
```

---

## 7. Dark Mode with prefers-color-scheme

### System-Level Dark Mode

```css
/* ===== APPROACH 1: CSS ONLY (pure media query) ===== */

:root {
  /* Light mode variables (default) */
  --bg: #ffffff;
  --bg-secondary: #f9fafb;
  --text: #111827;
  --text-muted: #6b7280;
  --border: #e5e7eb;
  --card-bg: #ffffff;
  --shadow: rgba(0, 0, 0, 0.1);
  --input-bg: #ffffff;
}

@media (prefers-color-scheme: dark) {
  :root {
    /* Dark mode variables */
    --bg: #0f172a;
    --bg-secondary: #1e293b;
    --text: #f1f5f9;
    --text-muted: #94a3b8;
    --border: #334155;
    --card-bg: #1e293b;
    --shadow: rgba(0, 0, 0, 0.5);
    --input-bg: #0f172a;
  }
}

/* All components just use variables — they auto-switch */
body {
  background: var(--bg);
  color: var(--text);
}

.card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  box-shadow: 0 2px 8px var(--shadow);
}

input {
  background: var(--input-bg);
  border: 1px solid var(--border);
  color: var(--text);
}
```

### User-Controlled Dark Mode Toggle

```html
<button id="theme-toggle" aria-label="Toggle dark mode">
  <span class="theme-icon">🌙</span>
</button>
```

```css
/* ===== APPROACH 2: CLASS-BASED (allows user override) ===== */

:root {
  --bg: #ffffff;
  --text: #111827;
  /* ...all variables... */
}

/* Activated when user manually enables dark mode */
:root[data-theme="dark"],
.dark-mode {
  --bg: #0f172a;
  --text: #f1f5f9;
  /* ...dark values... */
}

/* ALSO respect system preference unless user has made a choice */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #0f172a;
    --text: #f1f5f9;
  }
}
```

```javascript
// Dark mode toggle implementation
const toggle = document.getElementById('theme-toggle');
const icon = toggle.querySelector('.theme-icon');
const root = document.documentElement;

// Load saved preference
const savedTheme = localStorage.getItem('theme');
if (savedTheme) {
  root.setAttribute('data-theme', savedTheme);
  icon.textContent = savedTheme === 'dark' ? '☀️' : '🌙';
}

toggle.addEventListener('click', () => {
  const current = root.getAttribute('data-theme') || 'light';
  const next = current === 'dark' ? 'light' : 'dark';

  root.setAttribute('data-theme', next);
  icon.textContent = next === 'dark' ? '☀️' : '🌙';

  // Save preference
  localStorage.setItem('theme', next);
});
```

### Complete Dark Mode Implementation

```css
:root {
  /* Color palette */
  --blue-50: #eff6ff;
  --blue-500: #3b82f6;
  --blue-600: #2563eb;

  /* Semantic tokens */
  --color-bg-page: #ffffff;
  --color-bg-surface: #f9fafb;
  --color-bg-elevated: #ffffff;
  --color-text-primary: #111827;
  --color-text-secondary: #6b7280;
  --color-text-disabled: #9ca3af;
  --color-border-default: #e5e7eb;
  --color-border-strong: #d1d5db;
  --color-focus: var(--blue-500);
  --color-link: var(--blue-600);
}

@media (prefers-color-scheme: dark) {
  :root {
    --color-bg-page: #030712;
    --color-bg-surface: #111827;
    --color-bg-elevated: #1f2937;
    --color-text-primary: #f9fafb;
    --color-text-secondary: #9ca3af;
    --color-text-disabled: #6b7280;
    --color-border-default: #374151;
    --color-border-strong: #4b5563;
    --color-focus: #60a5fa;
    --color-link: #60a5fa;
  }
}

/* Images: slightly dimmer in dark mode */
@media (prefers-color-scheme: dark) {
  img:not([data-no-dim]) {
    filter: brightness(0.85);
  }
}

/* Code blocks */
@media (prefers-color-scheme: dark) {
  pre, code {
    background: #1e293b;
    color: #e2e8f0;
  }
}
```

---

## 8. Try It Yourself Exercises

### Exercise 1 — BEM Refactor
Take this CSS and HTML, identify the blocks, elements, and modifiers, then rewrite using BEM naming:

```html
<div class="widget special">
  <div class="widget-header active">
    <h2 class="title">Stats</h2>
    <button class="close-btn">×</button>
  </div>
  <div class="widget-body">
    <div class="stat big">42</div>
    <div class="stat small">Users Online</div>
  </div>
</div>
```

### Exercise 2 — Specificity Battle
For each case, which rule wins and why?

```css
/* Case 1 */
#app .btn { color: red; }      /* Score: ? */
.app-wrapper .btn-primary { color: blue; } /* Score: ? */

/* Case 2 */
button { color: green; }           /* Score: ? */
.btn.btn.btn.btn.btn { color: purple; } /* Score: ? */

/* Case 3 — same selector twice */
.card .title { font-size: 1.5rem; }
.card .title { font-size: 2rem; }   /* Which wins? */
```

### Exercise 3 — Loading States with Animation
Build a card skeleton loading state with the shimmer animation. The skeleton should:
- Show a gray rectangle where the image goes
- Show lines where text goes
- Animate a shimmer effect from left to right
- Fade out and be replaced by real content after 2 seconds

### Exercise 4 — Dark Mode Component
Build a "Stats Card" component that works in both light and dark mode:
- Uses CSS variables for all colors
- Has a sun/moon button to toggle
- Saves preference to localStorage
- Respects `prefers-color-scheme` as the default

### Exercise 5 — Performance Audit
Open Chrome DevTools → Performance → Record while hovering over buttons and animating elements on a page you build. Find any animations that trigger Layout or Paint (shown in the flame chart). Refactor them to use only `transform` and `opacity`.

---

*This completes the CSS module. Continue to [Module 03 — JavaScript](../module-03-javascript/README.md)*
