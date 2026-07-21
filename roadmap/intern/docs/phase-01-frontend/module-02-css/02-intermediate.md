# 🟡 Intermediate — Flexbox & Grid

> **Difficulty:** Intermediate | **Time:** 3–4 hours | **Goal:** Master Flexbox and CSS Grid, build responsive layouts, and understand media queries

---

## Table of Contents

1. [Flexbox — Complete Guide](#1-flexbox--complete-guide)
2. [CSS Grid — Complete Guide](#2-css-grid--complete-guide)
3. [Flexbox vs Grid — When to Use Which](#3-flexbox-vs-grid--when-to-use-which)
4. [Responsive Design — Why It Matters](#4-responsive-design--why-it-matters)
5. [Media Queries](#5-media-queries)
6. [CSS Variables (Custom Properties)](#6-css-variables-custom-properties)
7. [Responsive Navigation Bar](#7-responsive-navigation-bar)
8. [Responsive Card Grid](#8-responsive-card-grid)
9. [Try It Yourself Exercises](#9-try-it-yourself-exercises)

---

## 1. Flexbox — Complete Guide

**Flexbox** (Flexible Box Layout) is a one-dimensional layout system. It lays out items in a row OR a column.

### Mental Model

```
FLEX CONTAINER (parent)
┌──────────────────────────────────────────────┐
│                                              │
│   ┌────────┐  ┌────────┐  ┌────────┐        │
│   │ Item 1 │  │ Item 2 │  │ Item 3 │        │
│   └────────┘  └────────┘  └────────┘        │
│                                              │
│   ◄────────── Main Axis (row) ─────────────► │
│                                              │
│   ▲                                          │
│   │ Cross Axis (column)                      │
│   ▼                                          │
└──────────────────────────────────────────────┘
```

### Container Properties

```css
.flex-container {
  display: flex; /* or inline-flex */

  /* ===== DIRECTION ===== */
  flex-direction: row;            /* → default: left to right */
  flex-direction: row-reverse;    /* ← right to left */
  flex-direction: column;         /* ↓ top to bottom */
  flex-direction: column-reverse; /* ↑ bottom to top */

  /* ===== WRAPPING ===== */
  flex-wrap: nowrap;      /* default: all items on one line */
  flex-wrap: wrap;        /* items wrap to next line when needed */
  flex-wrap: wrap-reverse;

  /* Shorthand for flex-direction + flex-wrap */
  flex-flow: row wrap;

  /* ===== JUSTIFY-CONTENT (main axis alignment) ===== */
  /* For row direction: horizontal alignment */
  /* For column direction: vertical alignment */
  justify-content: flex-start;    /* ● ● ●            (default) */
  justify-content: flex-end;      /*            ● ● ● */
  justify-content: center;        /*     ● ● ●        */
  justify-content: space-between; /* ●     ●     ●    */
  justify-content: space-around;  /*  ●   ●   ●  */
  justify-content: space-evenly;  /*   ●   ●   ●   */

  /* ===== ALIGN-ITEMS (cross axis alignment for current line) ===== */
  /* For row direction: vertical alignment */
  /* For column direction: horizontal alignment */
  align-items: stretch;     /* default: fill cross-axis */
  align-items: flex-start;  /* items at start of cross axis */
  align-items: flex-end;    /* items at end of cross axis */
  align-items: center;      /* items centered on cross axis */
  align-items: baseline;    /* items aligned by text baseline */

  /* ===== ALIGN-CONTENT (cross axis alignment for multiple lines) ===== */
  /* Only applies when flex-wrap: wrap AND there are multiple lines */
  align-content: flex-start;
  align-content: flex-end;
  align-content: center;
  align-content: space-between;
  align-content: space-around;
  align-content: stretch;  /* default */

  /* ===== GAP ===== */
  gap: 1rem;           /* Gap between all items */
  gap: 1rem 2rem;      /* row-gap | column-gap */
  row-gap: 1rem;
  column-gap: 2rem;
}
```

### Item Properties

```css
.flex-item {
  /* ===== FLEX SIZING ===== */

  /* flex-grow: how much item grows relative to others */
  flex-grow: 0;  /* default: don't grow */
  flex-grow: 1;  /* grow to fill available space equally with other grow:1 items */
  flex-grow: 2;  /* grow twice as much as flex-grow: 1 items */

  /* flex-shrink: how much item shrinks when space is tight */
  flex-shrink: 1;  /* default: shrink proportionally */
  flex-shrink: 0;  /* never shrink (useful for fixed-width sidebars) */

  /* flex-basis: starting size before grow/shrink applies */
  flex-basis: auto;   /* default: use width/height */
  flex-basis: 200px;  /* start at 200px */
  flex-basis: 0;      /* start at 0 (then grow from there) */

  /* Shorthand: flex: grow shrink basis */
  flex: 0 1 auto;   /* default */
  flex: 1;          /* flex: 1 1 0 — grow and shrink equally */
  flex: none;       /* flex: 0 0 auto — fixed size, no grow/shrink */
  flex: auto;       /* flex: 1 1 auto — grow and shrink based on content */

  /* ===== ALIGNMENT OVERRIDES ===== */
  align-self: auto;        /* inherit from container */
  align-self: flex-start;  /* override this item's cross-axis alignment */
  align-self: flex-end;
  align-self: center;
  align-self: stretch;

  /* ===== ORDER ===== */
  order: 0;  /* default: source order */
  order: 1;  /* appears after order: 0 items */
  order: -1; /* appears before order: 0 items */
  /* Note: affects visual order only, not accessibility/tab order */
}
```

### Visual Reference

```
justify-content:
flex-start  │ [A][B][C]                │
center      │      [A][B][C]           │
flex-end    │               [A][B][C]  │
space-btwn  │ [A]       [B]       [C]  │
space-evenly│   [A]     [B]     [C]    │

align-items (in a container taller than items):
flex-start  │ [A][B][C]  │
            │            │
center      │            │
            │ [A][B][C]  │
flex-end    │            │
            │ [A][B][C]  │
stretch     │ [A][B][C]  │ (items fill height)
```

### Real-World Flexbox Examples

```css
/* 1. Navigation bar */
nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1rem;
  height: 60px;
  background: white;
  border-bottom: 1px solid #eee;
}

/* 2. Center a single element */
.card-centered {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 200px;
}

/* 3. Sidebar + main layout */
.layout {
  display: flex;
  gap: 2rem;
  min-height: 100vh;
}
.sidebar {
  flex: 0 0 250px; /* Fixed width, don't grow/shrink */
}
.main {
  flex: 1; /* Take remaining space */
}

/* 4. Equal columns */
.columns {
  display: flex;
  gap: 1rem;
}
.column {
  flex: 1; /* All columns equal width */
}

/* 5. Push last item to the end (common for buttons in card footers) */
.card-footer {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.card-footer .spacer {
  flex: 1; /* Push next item to the right */
}

/* 6. Sticky footer layout */
body {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}
main {
  flex: 1; /* Main content expands to fill space */
}
footer {
  /* Footer always at bottom */
}
```

---

## 2. CSS Grid — Complete Guide

**CSS Grid** is a two-dimensional layout system. It lays out items in rows AND columns simultaneously.

### Mental Model

```
GRID CONTAINER
┌────────┬────────┬────────┐
│ Cell   │ Cell   │ Cell   │  Row 1
├────────┼────────┼────────┤
│ Cell   │ Cell   │ Cell   │  Row 2
├────────┼────────┼────────┤
│ Cell   │ Cell   │ Cell   │  Row 3
└────────┴────────┴────────┘
 Col 1    Col 2    Col 3
```

### Container Properties

```css
.grid-container {
  display: grid; /* or inline-grid */

  /* ===== DEFINING COLUMNS ===== */
  grid-template-columns: 200px 1fr 1fr;    /* fixed | equal | equal */
  grid-template-columns: 1fr 2fr 1fr;       /* 25% | 50% | 25% */
  grid-template-columns: repeat(3, 1fr);    /* 3 equal columns */
  grid-template-columns: repeat(4, minmax(200px, 1fr)); /* min 200px, max equal */
  grid-template-columns: auto auto auto;    /* as wide as content */
  grid-template-columns: 250px auto;        /* fixed sidebar, flexible main */

  /* ===== DEFINING ROWS ===== */
  grid-template-rows: 60px 1fr auto;     /* header | content | footer */
  grid-template-rows: repeat(3, 200px);  /* 3 rows each 200px */
  grid-auto-rows: minmax(100px, auto);   /* implicit rows: min 100px, auto height */
  grid-auto-rows: 200px;                 /* all auto-created rows = 200px */

  /* ===== NAMED TEMPLATE AREAS ===== */
  grid-template-areas:
    "header  header  header"
    "sidebar content content"
    "footer  footer  footer";

  /* ===== GAP ===== */
  gap: 1rem;             /* Between rows and columns */
  gap: 1rem 2rem;        /* Row gap | Column gap */
  row-gap: 1rem;
  column-gap: 2rem;

  /* ===== ALIGNMENT ===== */
  /* justify-items: align all items horizontally within their cell */
  justify-items: stretch; /* default */
  justify-items: start;
  justify-items: end;
  justify-items: center;

  /* align-items: align all items vertically within their cell */
  align-items: stretch;   /* default */
  align-items: start;
  align-items: end;
  align-items: center;

  /* place-items: shorthand for align-items + justify-items */
  place-items: center;          /* center both */
  place-items: start end;       /* align-items: start, justify-items: end */

  /* justify-content: align the entire grid horizontally within container */
  justify-content: start;       /* default */
  justify-content: end;
  justify-content: center;
  justify-content: space-between;
  justify-content: space-around;
  justify-content: space-evenly;

  /* align-content: align the entire grid vertically within container */
  align-content: start;
  align-content: center;

  /* place-content: shorthand for align-content + justify-content */
  place-content: center;
}
```

### Item Properties

```css
.grid-item {
  /* ===== COLUMN PLACEMENT ===== */
  /* grid-column: start / end (line numbers, 1-indexed) */
  grid-column: 1 / 2;       /* From line 1 to line 2 (1 column wide) */
  grid-column: 1 / 3;       /* From line 1 to line 3 (2 columns wide) */
  grid-column: 1 / -1;      /* From first to last line (full width) */
  grid-column: span 2;       /* Span 2 columns (from current position) */
  grid-column: 2 / span 3;   /* Start at col 2, span 3 columns */

  /* ===== ROW PLACEMENT ===== */
  grid-row: 1 / 2;
  grid-row: 1 / 3;
  grid-row: span 2;

  /* ===== NAMED AREA PLACEMENT ===== */
  grid-area: header;    /* Place in named "header" area */
  grid-area: sidebar;
  grid-area: content;
  grid-area: footer;

  /* ===== SELF ALIGNMENT ===== */
  justify-self: start;  /* Override horizontal alignment for this item */
  align-self: center;   /* Override vertical alignment for this item */
  place-self: center;   /* Both */
}
```

### Named Areas Example (Classic Page Layout)

```html
<div class="page-layout">
  <header class="page-header">Header</header>
  <nav class="page-sidebar">Sidebar</nav>
  <main class="page-content">Main Content</main>
  <footer class="page-footer">Footer</footer>
</div>
```

```css
.page-layout {
  display: grid;
  grid-template-columns: 250px 1fr;
  grid-template-rows: 60px 1fr auto;
  grid-template-areas:
    "header  header"
    "sidebar content"
    "footer  footer";
  min-height: 100vh;
  gap: 0;
}

.page-header  { grid-area: header;  background: #1e293b; color: white; }
.page-sidebar { grid-area: sidebar; background: #f8fafc; padding: 1rem; }
.page-content { grid-area: content; padding: 2rem; }
.page-footer  { grid-area: footer;  background: #1e293b; color: white; }
```

### Auto-fill / Auto-fit for Responsive Grids

```css
/* auto-fill: create as many columns as fit, even if no items fill them */
.photo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 1rem;
}

/* auto-fit: like auto-fill but collapses empty tracks */
/* Items stretch to fill remaining space */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 1.5rem;
}

/*
  minmax(250px, 1fr) means:
  - Each column is at least 250px wide
  - But can grow to fill available space equally
  - Browser automatically calculates how many fit per row
  - On mobile (320px screen): 1 column
  - On tablet (768px): 2 columns
  - On desktop (1200px): 4 columns
  NO MEDIA QUERIES NEEDED
*/
```

---

## 3. Flexbox vs Grid — When to Use Which

| Use Flexbox when... | Use Grid when... |
|---|---|
| One dimension (row OR column) | Two dimensions (rows AND columns) |
| Items should wrap naturally | You want precise control over both axes |
| Content-driven sizing | Layout-driven sizing |
| Navigation bars | Page layouts |
| Button groups, tag lists | Photo galleries, card grids |
| Aligning items inside a component | Positioning components on the page |
| Small UI components | Large layout sections |

```css
/* ✅ Flexbox: navigation (one dimension) */
.nav { display: flex; align-items: center; gap: 1rem; }

/* ✅ Grid: page layout (two dimensions) */
.page { display: grid; grid-template-columns: 250px 1fr; }

/* ✅ Flexbox: button group */
.btn-group { display: flex; gap: 0.5rem; }

/* ✅ Grid: card grid */
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; }

/* ✅ Flexbox: centering a single item */
.modal { display: flex; align-items: center; justify-content: center; }

/* ✅ Grid: 12-column layout system */
.grid-12 { display: grid; grid-template-columns: repeat(12, 1fr); gap: 1rem; }
.col-6   { grid-column: span 6; }  /* Half width */
.col-4   { grid-column: span 4; }  /* One third */
.col-3   { grid-column: span 3; }  /* One quarter */
```

---

## 4. Responsive Design — Why It Matters

**Responsive design** means your website works well on any screen size — from a 320px wide phone to a 4K monitor.

### Why It Matters for Backend Engineers

- Backend APIs often return data that's displayed in responsive layouts
- Server-rendered templates need responsive HTML/CSS
- Email templates need responsive design (notoriously difficult)
- Internal dashboards are often used on tablets
- Google uses mobile-first indexing — non-responsive sites rank lower

### The Viewport Meta Tag

```html
<!-- CRITICAL: Without this, mobile browsers zoom out to show the "full" desktop site -->
<meta name="viewport" content="width=device-width, initial-scale=1.0" />

<!-- Options: -->
<!-- width=device-width: set viewport width to device's screen width -->
<!-- initial-scale=1.0: don't zoom in or out initially -->
<!-- user-scalable=no: prevent user from zooming (AVOID — accessibility issue) -->
```

### Mobile-First vs Desktop-First

```css
/* ===== MOBILE-FIRST (recommended) ===== */
/* Start with mobile styles, add complexity for larger screens */

.card-grid {
  /* Mobile: 1 column */
  display: grid;
  grid-template-columns: 1fr;
  gap: 1rem;
}

@media (min-width: 768px) {
  .card-grid {
    /* Tablet: 2 columns */
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 1024px) {
  .card-grid {
    /* Desktop: 3 columns */
    grid-template-columns: repeat(3, 1fr);
  }
}

/* ===== DESKTOP-FIRST (older approach) ===== */
/* Start with desktop, override for smaller screens */

.card-grid {
  /* Desktop: 3 columns */
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
}

@media (max-width: 1023px) {
  .card-grid { grid-template-columns: repeat(2, 1fr); }
}

@media (max-width: 767px) {
  .card-grid { grid-template-columns: 1fr; }
}
```

---

## 5. Media Queries

Media queries apply CSS rules only when certain conditions are met (screen width, orientation, color scheme, etc.)

### Syntax

```css
@media media-type and (condition) {
  /* CSS rules that apply when condition is true */
}
```

### Standard Breakpoints

These match common device sizes (inspired by Tailwind CSS breakpoints):

```css
/* Mobile first — default styles (no media query) apply to all screens */

/* sm: Small devices (landscape phones, 640px+) */
@media (min-width: 640px) { }

/* md: Medium devices (tablets, 768px+) */
@media (min-width: 768px) { }

/* lg: Large devices (desktops, 1024px+) */
@media (min-width: 1024px) { }

/* xl: Extra large devices (large desktops, 1280px+) */
@media (min-width: 1280px) { }

/* 2xl: Ultra-wide (1536px+) */
@media (min-width: 1536px) { }
```

### Full Media Query Reference

```css
/* ===== WIDTH ===== */
@media (min-width: 768px) { }    /* Screen width >= 768px */
@media (max-width: 767px) { }    /* Screen width < 768px (mobile) */
@media (min-width: 768px) and (max-width: 1023px) { } /* Tablet only */

/* ===== HEIGHT ===== */
@media (min-height: 600px) { }  /* Taller screens */

/* ===== ORIENTATION ===== */
@media (orientation: landscape) { }  /* Wider than tall */
@media (orientation: portrait) { }   /* Taller than wide */

/* ===== RESOLUTION (for retina/HiDPI displays) ===== */
@media (-webkit-min-device-pixel-ratio: 2), (min-resolution: 192dpi) {
  /* Use 2x images for retina displays */
  .logo { background-image: url('/logo@2x.png'); }
}

/* ===== COLOR SCHEME ===== */
@media (prefers-color-scheme: dark) {
  body { background: #1a1a2e; color: #e2e8f0; }
}
@media (prefers-color-scheme: light) {
  body { background: white; color: #1a1a2e; }
}

/* ===== REDUCED MOTION (accessibility) ===== */
@media (prefers-reduced-motion: reduce) {
  /* Remove or simplify animations for users with motion sensitivity */
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}

/* ===== HOVER (touch vs mouse) ===== */
@media (hover: none) {
  /* Touch device — no hover */
  .tooltip { display: none; } /* Don't show hover-only tooltips on touch */
}
@media (hover: hover) {
  /* Mouse device — hover available */
  .btn:hover { background: darken; }
}

/* ===== PRINT ===== */
@media print {
  nav, footer, .no-print { display: none; }
  body { font-size: 12pt; color: black; }
  a::after { content: ' (' attr(href) ')'; } /* Show URLs in print */
}
```

---

## 6. CSS Variables (Custom Properties)

CSS Variables (officially "Custom Properties") let you define reusable values in CSS. They're like variables in programming but native to CSS.

```css
/* ===== DEFINING VARIABLES ===== */

/* Global scope — available everywhere */
:root {
  /* Colors */
  --color-primary: #4a90e2;
  --color-primary-dark: #357abd;
  --color-primary-light: #7ab4f5;
  --color-secondary: #7c3aed;
  --color-success: #22c55e;
  --color-warning: #f59e0b;
  --color-error: #ef4444;
  --color-text: #1a1a2e;
  --color-text-muted: #6b7280;
  --color-border: #e5e7eb;
  --color-bg: #f9fafb;
  --color-card: #ffffff;

  /* Typography */
  --font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'SF Mono', Consolas, 'Courier New', monospace;
  --font-size-xs: 0.75rem;
  --font-size-sm: 0.875rem;
  --font-size-base: 1rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.25rem;
  --font-size-2xl: 1.5rem;
  --font-size-3xl: 1.875rem;

  /* Spacing */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-12: 3rem;
  --space-16: 4rem;

  /* Borders */
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-full: 9999px;
  --border-width: 1px;

  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0,0,0,0.05);
  --shadow-md: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);
  --shadow-lg: 0 10px 15px -3px rgba(0,0,0,0.1), 0 4px 6px -2px rgba(0,0,0,0.05);

  /* Transitions */
  --transition-fast: 0.15s ease;
  --transition-base: 0.2s ease;
  --transition-slow: 0.3s ease;

  /* Layout */
  --container-max: 1200px;
  --sidebar-width: 260px;
  --header-height: 64px;
}

/* ===== USING VARIABLES ===== */

.btn-primary {
  background: var(--color-primary);
  color: white;
  border-radius: var(--radius-sm);
  padding: var(--space-3) var(--space-4);
  transition: background-color var(--transition-fast);
}

.btn-primary:hover {
  background: var(--color-primary-dark);
}

.card {
  background: var(--color-card);
  border: var(--border-width) solid var(--color-border);
  border-radius: var(--radius-md);
  padding: var(--space-6);
  box-shadow: var(--shadow-md);
}

/* ===== DARK MODE WITH VARIABLES ===== */

:root {
  --bg: #ffffff;
  --text: #1a1a2e;
  --card-bg: #f9fafb;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0f172a;
    --text: #e2e8f0;
    --card-bg: #1e293b;
  }
}

body {
  background: var(--bg);
  color: var(--text);
}

.card {
  background: var(--card-bg);
}

/* ===== COMPONENT-SCOPED VARIABLES ===== */

.btn {
  /* Default values for a "button theme" */
  --btn-bg: var(--color-primary);
  --btn-color: white;
  --btn-bg-hover: var(--color-primary-dark);

  background: var(--btn-bg);
  color: var(--btn-color);
}

.btn:hover { background: var(--btn-bg-hover); }

/* Override theme for specific variants */
.btn-danger {
  --btn-bg: var(--color-error);
  --btn-bg-hover: #dc2626;
}

.btn-success {
  --btn-bg: var(--color-success);
  --btn-bg-hover: #16a34a;
}

/* ===== FALLBACK VALUES ===== */
color: var(--color-primary, #4a90e2); /* Use #4a90e2 if variable is not defined */
```

---

## 7. Responsive Navigation Bar

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Responsive Navigation</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --nav-height: 64px;
      --nav-bg: #1e293b;
      --nav-text: #e2e8f0;
      --nav-text-muted: #94a3b8;
      --nav-hover: #334155;
      --nav-active: #4a90e2;
      --sidebar-width: 280px;
      --transition: 0.2s ease;
    }

    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      min-height: 100vh;
    }

    /* ===== NAV CONTAINER ===== */
    .nav {
      position: fixed;
      top: 0; left: 0; right: 0;
      height: var(--nav-height);
      background: var(--nav-bg);
      display: flex;
      align-items: center;
      padding: 0 1.5rem;
      z-index: 100;
      box-shadow: 0 1px 3px rgba(0,0,0,0.3);
    }

    /* ===== LOGO ===== */
    .nav-logo {
      color: white;
      font-size: 1.25rem;
      font-weight: 700;
      text-decoration: none;
      margin-right: auto; /* Push everything else right */
    }

    /* ===== DESKTOP NAVIGATION LINKS ===== */
    .nav-links {
      display: flex;
      align-items: center;
      gap: 0.25rem;
      list-style: none;
    }

    .nav-links a {
      display: block;
      padding: 0.5rem 0.75rem;
      color: var(--nav-text-muted);
      text-decoration: none;
      border-radius: 6px;
      font-size: 0.9rem;
      font-weight: 500;
      transition: color var(--transition), background var(--transition);
    }

    .nav-links a:hover {
      color: var(--nav-text);
      background: var(--nav-hover);
    }

    .nav-links a.active {
      color: white;
      background: var(--nav-active);
    }

    /* ===== RIGHT SIDE ===== */
    .nav-actions {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      margin-left: 1.5rem;
    }

    .btn-nav {
      padding: 0.5rem 1rem;
      border-radius: 6px;
      font-size: 0.875rem;
      font-weight: 500;
      cursor: pointer;
      border: none;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
    }

    .btn-nav-ghost {
      background: transparent;
      color: var(--nav-text-muted);
      border: 1px solid #334155;
    }

    .btn-nav-ghost:hover {
      color: var(--nav-text);
      border-color: var(--nav-text-muted);
    }

    .btn-nav-primary {
      background: var(--nav-active);
      color: white;
    }

    .btn-nav-primary:hover {
      background: #357abd;
    }

    /* ===== HAMBURGER BUTTON (mobile only) ===== */
    .hamburger {
      display: none; /* Hidden on desktop */
      background: none;
      border: none;
      cursor: pointer;
      padding: 0.5rem;
      margin-left: 1rem;
      color: var(--nav-text);
    }

    .hamburger-icon {
      display: flex;
      flex-direction: column;
      gap: 5px;
      width: 22px;
    }

    .hamburger-icon span {
      display: block;
      height: 2px;
      background: currentColor;
      border-radius: 2px;
      transition: transform var(--transition), opacity var(--transition);
    }

    /* Hamburger animation when menu is open */
    .hamburger[aria-expanded="true"] .hamburger-icon span:nth-child(1) {
      transform: translateY(7px) rotate(45deg);
    }
    .hamburger[aria-expanded="true"] .hamburger-icon span:nth-child(2) {
      opacity: 0;
    }
    .hamburger[aria-expanded="true"] .hamburger-icon span:nth-child(3) {
      transform: translateY(-7px) rotate(-45deg);
    }

    /* ===== MOBILE MENU ===== */
    .mobile-menu {
      display: none;
      position: fixed;
      top: var(--nav-height);
      left: 0; right: 0;
      background: var(--nav-bg);
      padding: 1rem;
      border-top: 1px solid #334155;
      flex-direction: column;
      gap: 0.25rem;
    }

    .mobile-menu.is-open {
      display: flex;
    }

    .mobile-menu a {
      display: block;
      padding: 0.75rem 1rem;
      color: var(--nav-text-muted);
      text-decoration: none;
      border-radius: 6px;
      font-weight: 500;
      transition: color var(--transition), background var(--transition);
    }

    .mobile-menu a:hover,
    .mobile-menu a.active {
      color: white;
      background: var(--nav-hover);
    }

    .mobile-menu-actions {
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
      padding-top: 1rem;
      border-top: 1px solid #334155;
      margin-top: 0.5rem;
    }

    .mobile-menu-actions .btn-nav {
      justify-content: center;
      padding: 0.75rem;
    }

    /* ===== RESPONSIVE BREAKPOINTS ===== */
    @media (max-width: 767px) {
      .nav-links { display: none; } /* Hide desktop nav */
      .nav-actions { display: none; } /* Hide desktop actions */
      .hamburger { display: flex; } /* Show hamburger */
    }

    /* ===== PAGE CONTENT ===== */
    .page-content {
      margin-top: var(--nav-height);
      padding: 2rem;
    }
  </style>
</head>
<body>

  <nav class="nav" role="navigation" aria-label="Main navigation">
    <a href="/" class="nav-logo">MyApp</a>

    <!-- Desktop navigation -->
    <ul class="nav-links">
      <li><a href="/dashboard" class="active">Dashboard</a></li>
      <li><a href="/projects">Projects</a></li>
      <li><a href="/team">Team</a></li>
      <li><a href="/reports">Reports</a></li>
      <li><a href="/settings">Settings</a></li>
    </ul>

    <!-- Desktop action buttons -->
    <div class="nav-actions">
      <a href="/notifications" class="btn-nav btn-nav-ghost">🔔 Notifications</a>
      <a href="/profile" class="btn-nav btn-nav-primary">My Account</a>
    </div>

    <!-- Hamburger button for mobile -->
    <button
      class="hamburger"
      aria-expanded="false"
      aria-controls="mobile-menu"
      aria-label="Toggle navigation menu"
      id="hamburger-btn"
    >
      <div class="hamburger-icon" aria-hidden="true">
        <span></span>
        <span></span>
        <span></span>
      </div>
    </button>
  </nav>

  <!-- Mobile menu -->
  <div id="mobile-menu" class="mobile-menu" role="dialog" aria-label="Mobile navigation">
    <a href="/dashboard" class="active">Dashboard</a>
    <a href="/projects">Projects</a>
    <a href="/team">Team</a>
    <a href="/reports">Reports</a>
    <a href="/settings">Settings</a>
    <div class="mobile-menu-actions">
      <a href="/notifications" class="btn-nav btn-nav-ghost">🔔 Notifications</a>
      <a href="/profile" class="btn-nav btn-nav-primary">My Account</a>
    </div>
  </div>

  <main class="page-content">
    <h1>Dashboard</h1>
    <p>Resize the browser to see the responsive navigation in action.</p>
  </main>

  <script>
    const hamburger = document.getElementById('hamburger-btn');
    const mobileMenu = document.getElementById('mobile-menu');

    hamburger.addEventListener('click', () => {
      const isOpen = hamburger.getAttribute('aria-expanded') === 'true';
      hamburger.setAttribute('aria-expanded', String(!isOpen));
      mobileMenu.classList.toggle('is-open');
    });

    // Close menu when clicking a link
    mobileMenu.querySelectorAll('a').forEach(link => {
      link.addEventListener('click', () => {
        hamburger.setAttribute('aria-expanded', 'false');
        mobileMenu.classList.remove('is-open');
      });
    });
  </script>

</body>
</html>
```

---

## 8. Responsive Card Grid

```html
<style>
  .cards-section {
    padding: 2rem;
    max-width: 1200px;
    margin: 0 auto;
  }

  .section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 1.5rem;
    flex-wrap: wrap;
    gap: 1rem;
  }

  /* ===== CARD GRID ===== */
  .card-grid {
    display: grid;
    /* Auto-responsive: no media queries needed */
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 1.5rem;
  }

  /* ===== INDIVIDUAL CARD ===== */
  .card {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    display: flex;
    flex-direction: column;
  }

  .card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 16px rgba(0,0,0,0.1);
  }

  .card-image {
    aspect-ratio: 16 / 9;  /* Modern aspect ratio property */
    overflow: hidden;
    background: #f3f4f6;
  }

  .card-image img {
    width: 100%;
    height: 100%;
    object-fit: cover;     /* Crop to fill without distortion */
    transition: transform 0.3s ease;
  }

  .card:hover .card-image img {
    transform: scale(1.05);
  }

  .card-body {
    padding: 1.25rem;
    flex: 1;
    display: flex;
    flex-direction: column;
  }

  .card-meta {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.75rem;
    color: #6b7280;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-weight: 600;
    margin-bottom: 0.5rem;
  }

  .card-meta .dot {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #d1d5db;
  }

  .card-title {
    font-size: 1.125rem;
    font-weight: 600;
    line-height: 1.4;
    color: #111827;
    margin-bottom: 0.5rem;
    text-decoration: none;
    display: block;
  }

  .card-title:hover {
    color: #4a90e2;
  }

  .card-description {
    font-size: 0.875rem;
    color: #6b7280;
    line-height: 1.5;
    flex: 1;
    /* Clamp to 3 lines */
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    margin-bottom: 1rem;
  }

  .card-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-top: 1rem;
    border-top: 1px solid #f3f4f6;
    margin-top: auto;
  }

  .card-author {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.875rem;
    color: #374151;
  }

  .avatar {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    object-fit: cover;
    background: #e5e7eb;
  }

  .card-tag {
    font-size: 0.75rem;
    font-weight: 500;
    padding: 0.25rem 0.5rem;
    border-radius: 9999px;
    background: #eff6ff;
    color: #2563eb;
  }

  /* Skeleton loading state */
  .card.is-loading .card-image,
  .card.is-loading .card-title,
  .card.is-loading .card-description {
    background: #f3f4f6;
    color: transparent;
    animation: skeleton 1.5s ease-in-out infinite alternate;
    border-radius: 4px;
  }

  @keyframes skeleton {
    from { background: #f3f4f6; }
    to { background: #e5e7eb; }
  }

  /* Responsive overrides for very small screens */
  @media (max-width: 400px) {
    .card-grid { grid-template-columns: 1fr; }
    .cards-section { padding: 1rem; }
  }
</style>

<section class="cards-section">
  <div class="section-header">
    <h2>Latest Articles</h2>
    <a href="/articles" class="btn-primary">View all →</a>
  </div>

  <div class="card-grid">
    <!-- Card 1 -->
    <article class="card">
      <div class="card-image">
        <img src="https://picsum.photos/seed/1/600/338" alt="FastAPI article cover" loading="lazy" />
      </div>
      <div class="card-body">
        <div class="card-meta">
          <span>Backend</span>
          <span class="dot"></span>
          <span>5 min read</span>
        </div>
        <a href="/articles/fastapi-guide" class="card-title">
          Building REST APIs with FastAPI: A Complete Guide
        </a>
        <p class="card-description">
          Learn how to build production-ready REST APIs with FastAPI, including
          authentication, database integration, and deployment.
        </p>
        <div class="card-footer">
          <div class="card-author">
            <img src="https://i.pravatar.cc/28?img=1" alt="Jane Doe" class="avatar" />
            Jane Doe
          </div>
          <span class="card-tag">Python</span>
        </div>
      </div>
    </article>

    <!-- More cards would follow the same structure -->
  </div>
</section>
```

---

## 9. Try It Yourself Exercises

### Exercise 1 — Flexbox Playground
Implement these layouts using Flexbox (no Grid allowed):
1. A navigation bar with logo left, links center, button right
2. A 3-column pricing card layout
3. A centered fullscreen hero section

### Exercise 2 — Grid Layout
Build a photo gallery using CSS Grid with `auto-fill` and `minmax`. Make it work beautifully on all screen sizes without a single media query.

### Exercise 3 — CSS Variables Theme Switcher
Build a button that switches between Light and Dark mode by toggling a class on `<body>` and using CSS variables that update based on the class.

### Exercise 4 — Responsive Dashboard
Build a dashboard layout with:
- Fixed header
- Collapsible sidebar (hidden below 768px)
- Main content area
- Footer
Use Grid for the overall layout, Flexbox for components within.

### Exercise 5 — Mobile-First Card
Take the card from this page. Make it fully responsive:
- Mobile: full width, smaller text
- Tablet: 2 columns
- Desktop: 3 columns

---

*Next: [03-advanced.md — CSS Architecture & Animation](./03-advanced.md)*
