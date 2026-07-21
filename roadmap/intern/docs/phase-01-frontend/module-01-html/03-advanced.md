# 🔴 Advanced — HTML Performance & SEO

> **Difficulty:** Advanced | **Time:** 2–3 hours | **Goal:** Optimize HTML for performance, SEO, and understand modern HTML APIs

---

## Table of Contents

1. [The Critical Rendering Path](#1-the-critical-rendering-path)
2. [Lazy Loading Images](#2-lazy-loading-images)
3. [Preload, Prefetch, Preconnect](#3-preload-prefetch-preconnect)
4. [SEO Fundamentals from HTML](#4-seo-fundamentals-from-html)
5. [Structured Data / JSON-LD](#5-structured-data--json-ld)
6. [Web Components Overview](#6-web-components-overview)
7. [The Template Element](#7-the-template-element)
8. [Shadow DOM Concept](#8-shadow-dom-concept)
9. [Try It Yourself Exercises](#9-try-it-yourself-exercises)

---

## 1. The Critical Rendering Path

The **Critical Rendering Path (CRP)** is the sequence of steps the browser takes to convert HTML, CSS, and JavaScript into pixels on screen. Understanding it helps you write HTML that loads fast.

### The Steps

```
1. Browser receives HTML bytes from server
2. Parses HTML → builds DOM tree
3. Encounters <link rel="stylesheet"> → fetches CSS → BLOCKS rendering
4. Builds CSSOM (CSS Object Model) from CSS
5. Combines DOM + CSSOM → Render Tree (only visible elements)
6. Layout: calculate size and position of each element
7. Paint: fill in pixels
8. Composite: layer everything together → display
```

### ASCII Diagram

```
HTML bytes
    │
    ▼
┌─────────────────┐
│   Parse HTML     │
│   Build DOM      │
└────────┬────────┘
         │
         │  Encounters <link rel="stylesheet">
         ▼
┌─────────────────┐    ┌─────────────────┐
│  Fetch CSS      │───►│  Build CSSOM    │
│  (BLOCKS render)│    └────────┬────────┘
└─────────────────┘             │
                                │
                    ┌───────────▼──────────┐
                    │  Render Tree         │
                    │  (DOM + CSSOM merge) │
                    └───────────┬──────────┘
                                │
                    ┌───────────▼──────────┐
                    │  Layout              │
                    │  (compute geometry)  │
                    └───────────┬──────────┘
                                │
                    ┌───────────▼──────────┐
                    │  Paint + Composite   │
                    │  (display to user)   │
                    └──────────────────────┘
```

### Render-Blocking Resources

**CSS is render-blocking** — the browser won't display anything until all CSS in `<head>` is loaded and parsed.

**JavaScript is parser-blocking by default** — when the parser hits a `<script>` tag, it stops parsing HTML, downloads the script, executes it, then resumes.

```html
<head>
  <!-- ❌ BAD: Render-blocking CSS from a slow CDN -->
  <link rel="stylesheet" href="https://slow-cdn.com/styles.css" />

  <!-- ✅ BETTER: Your critical CSS is small and fast -->
  <link rel="stylesheet" href="/css/critical.css" />

  <!-- ✅ Non-critical CSS: load asynchronously -->
  <link
    rel="preload"
    href="/css/non-critical.css"
    as="style"
    onload="this.onload=null;this.rel='stylesheet'"
  />
  <noscript>
    <link rel="stylesheet" href="/css/non-critical.css" />
  </noscript>
</head>

<body>
  ...content...

  <!-- ❌ BAD: Script in <head> — blocks parsing of entire body -->
  <!-- <script src="app.js"></script> -->

  <!-- ✅ Script at end of body — HTML is parsed first -->
  <script src="/js/app.js"></script>

  <!-- ✅ Even better: async — downloads in parallel, executes when ready -->
  <!-- Use for scripts that don't depend on DOM or other scripts -->
  <script src="/js/analytics.js" async></script>

  <!-- ✅ Defer: downloads in parallel, executes after HTML is parsed -->
  <!-- Maintains execution order. Best for most scripts. -->
  <script src="/js/main.js" defer></script>
</body>
```

### Script Loading Comparison

```
           HTML Parsing   Script Download   Script Execution
Normal:    ──────────▶ ⏸ ════════════════ ▶ ⏵ ──────────────►
async:     ────────────────────────────────►
                         ════════════════ ▶ (whenever ready, interrupts)
defer:     ────────────────────────────────►
                         ════════════════          ▶ (after parsing)
```

### Inline Critical CSS

For maximum performance, **inline critical CSS** directly in `<style>` tags in `<head>`. This avoids an extra network request for above-the-fold content:

```html
<head>
  <!-- Inline CSS for above-the-fold content (first screenful) -->
  <style>
    /* Only include styles needed for what's visible on first load */
    :root { --color-primary: #4a90e2; }
    body { margin: 0; font-family: system-ui; }
    header { background: var(--color-primary); padding: 1rem; }
    .hero { min-height: 100vh; display: flex; align-items: center; }
  </style>

  <!-- Load the rest asynchronously -->
  <link
    rel="preload"
    href="/css/styles.css"
    as="style"
    onload="this.onload=null;this.rel='stylesheet'"
  />
</head>
```

---

## 2. Lazy Loading Images

By default, the browser loads **all images** on the page as soon as possible, even those far below the fold that the user may never scroll to. **Lazy loading** defers loading until the image is about to enter the viewport.

### Native Lazy Loading

```html
<!-- ✅ Native lazy loading — zero JavaScript required -->
<img
  src="hero-photo.jpg"
  alt="Team photo"
  loading="lazy"
  width="800"
  height="600"
/>

<!-- Always eager-load above-the-fold images -->
<img
  src="hero-banner.jpg"
  alt="Hero banner"
  loading="eager"
  width="1200"
  height="600"
  fetchpriority="high"
/>
```

### Always Specify Width and Height

Without width/height, the browser doesn't know how much space to reserve for the image. When the image loads, the page layout shifts — this is called **Cumulative Layout Shift (CLS)** and it's a Core Web Vital that affects SEO.

```html
<!-- ❌ BAD: no dimensions — causes layout shift -->
<img src="photo.jpg" alt="Photo" loading="lazy" />

<!-- ✅ GOOD: dimensions reserved, no layout shift -->
<img src="photo.jpg" alt="Photo" loading="lazy" width="800" height="600" />
```

### Responsive Images

Serve different image sizes based on screen size:

```html
<!-- srcset: browser picks best size based on screen width -->
<img
  src="hero-800.jpg"
  srcset="
    hero-400.jpg  400w,
    hero-800.jpg  800w,
    hero-1200.jpg 1200w,
    hero-1600.jpg 1600w
  "
  sizes="
    (max-width: 600px)  100vw,
    (max-width: 1200px) 80vw,
    1200px
  "
  alt="Hero image"
  loading="lazy"
  width="800"
  height="600"
/>

<!-- <picture>: different images for different conditions -->
<picture>
  <!-- WebP for browsers that support it (smaller file size) -->
  <source
    type="image/webp"
    srcset="hero.webp 1x, hero@2x.webp 2x"
  />
  <!-- AVIF for even better compression -->
  <source
    type="image/avif"
    srcset="hero.avif 1x, hero@2x.avif 2x"
  />
  <!-- Art direction: different crop for mobile -->
  <source
    media="(max-width: 600px)"
    srcset="hero-mobile.jpg"
  />
  <!-- Fallback for browsers that don't support <picture> -->
  <img
    src="hero.jpg"
    alt="Hero image"
    width="1200"
    height="600"
    loading="eager"
  />
</picture>
```

---

## 3. Preload, Prefetch, Preconnect

These `<link>` hints tell the browser about resources it will need, so it can start fetching them earlier.

### preload — "I need this resource very soon"

```html
<head>
  <!-- Preload critical font — browser starts download immediately -->
  <link
    rel="preload"
    href="/fonts/Inter-Regular.woff2"
    as="font"
    type="font/woff2"
    crossorigin="anonymous"
  />

  <!-- Preload hero image -->
  <link
    rel="preload"
    href="/images/hero.webp"
    as="image"
    type="image/webp"
  />

  <!-- Preload critical JavaScript -->
  <link rel="preload" href="/js/app.js" as="script" />

  <!-- Preload CSS (load as style after download) -->
  <link
    rel="preload"
    href="/css/styles.css"
    as="style"
    onload="this.onload=null;this.rel='stylesheet'"
  />

  <!-- Preload API data for a Single Page App -->
  <link rel="preload" href="/api/user/me" as="fetch" crossorigin="anonymous" />
</head>
```

The `as` attribute values:

| `as` value | Resource type |
|---|---|
| `script` | JavaScript file |
| `style` | CSS file |
| `font` | Font file |
| `image` | Image |
| `fetch` | fetch() / XHR request |
| `document` | iframe |
| `video` | Video file |
| `audio` | Audio file |

### prefetch — "I might need this resource in the future"

```html
<head>
  <!-- Prefetch the next page user is likely to visit -->
  <!-- Lower priority than preload — uses idle time -->
  <link rel="prefetch" href="/dashboard" />

  <!-- Prefetch JavaScript for the next route -->
  <link rel="prefetch" href="/js/dashboard.chunk.js" as="script" />

  <!-- Prefetch an image shown after a user action -->
  <link rel="prefetch" href="/images/success-checkmark.svg" as="image" />
</head>
```

### preconnect — "I will make requests to this origin soon"

```html
<head>
  <!-- preconnect: establish TCP/TLS connection early -->
  <!-- Saves 100-500ms on first request to this origin -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="preconnect" href="https://api.myapp.com" />
  <link rel="preconnect" href="https://cdn.myapp.com" />

  <!-- dns-prefetch: lighter version — just resolve DNS -->
  <!-- Fallback for browsers that don't support preconnect -->
  <link rel="dns-prefetch" href="https://analytics.myapp.com" />
</head>
```

### Real-world head section combining all hints

```html
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <!-- Early connections -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="preconnect" href="https://api.myapp.com" />

  <!-- Critical resources -->
  <link rel="preload" href="/fonts/Inter.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="preload" href="/images/hero.webp" as="image" />

  <!-- Inline critical CSS -->
  <style>/* ... critical styles ... */</style>

  <!-- Non-critical CSS (async) -->
  <link rel="preload" href="/css/app.css" as="style" onload="this.onload=null;this.rel='stylesheet'" />
  <noscript><link rel="stylesheet" href="/css/app.css" /></noscript>

  <title>Fast App — MyApp</title>
  <meta name="description" content="..." />

  <!-- Prefetch likely next pages -->
  <link rel="prefetch" href="/dashboard" />
</head>
```

---

## 4. SEO Fundamentals from HTML

**Search Engine Optimization (SEO)** is about making your pages discoverable and rank well in search engines like Google.

### Title and Description

```html
<head>
  <!-- Title: 50-60 characters ideal. Shown in search results. -->
  <title>FastAPI Authentication Guide — Build Secure APIs | MyBlog</title>

  <!-- Description: 150-160 characters. Shown as snippet in results. -->
  <meta
    name="description"
    content="Learn how to implement JWT authentication in FastAPI. Complete guide with code examples for login, refresh tokens, and protected routes."
  />
</head>
```

### Heading Hierarchy

```html
<main>
  <!-- One H1 per page — the main topic -->
  <h1>FastAPI Authentication Guide</h1>

  <!-- H2 for major sections -->
  <h2>Why JWT Authentication?</h2>
  <p>...</p>

  <h2>Setting Up FastAPI</h2>
  <h3>Installing Dependencies</h3>  <!-- H3 for sub-section of H2 -->
  <p>...</p>
  <h3>Creating the App</h3>
  <p>...</p>

  <h2>Building the Auth Endpoints</h2>
  <h3>Login Endpoint</h3>
  <h4>Validating Credentials</h4>  <!-- H4 for sub-section of H3 -->
  <h3>Refresh Token Endpoint</h3>
</main>
```

### Canonical URLs

Prevents duplicate content when the same page is accessible at multiple URLs:

```html
<head>
  <!-- Always point to the "official" URL for this content -->
  <link rel="canonical" href="https://myblog.com/fastapi-authentication-guide" />
</head>
```

Situations where you need canonicals:
- `https://myblog.com/page` vs `http://myblog.com/page`
- `https://myblog.com/page` vs `https://myblog.com/page?ref=twitter`
- `https://myblog.com/page/` (trailing slash) vs `https://myblog.com/page`

### Sitemap and Robots

In a `<head>` tag, not HTML per se, but related:

```html
<!-- robots.txt (separate file, not HTML) controls crawler access -->
<!-- robots meta tag controls indexing of THIS page -->
<meta name="robots" content="index, follow" />        <!-- Default -->
<meta name="robots" content="noindex, nofollow" />    <!-- Don't index, don't follow links -->
<meta name="robots" content="index, nofollow" />      <!-- Index page, but don't follow links -->
<meta name="robots" content="noindex, follow" />      <!-- Don't index, but follow links -->
```

### Open Graph (Social Sharing)

```html
<head>
  <!-- Open Graph — how content appears when shared on Facebook, LinkedIn, Slack -->
  <meta property="og:type" content="article" />
  <meta property="og:title" content="FastAPI Authentication Guide" />
  <meta property="og:description" content="Complete guide with JWT examples" />
  <meta property="og:image" content="https://myblog.com/og/fastapi-auth.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:url" content="https://myblog.com/fastapi-authentication-guide" />
  <meta property="og:site_name" content="MyBlog" />
  <meta property="og:locale" content="en_US" />

  <!-- Article-specific Open Graph -->
  <meta property="article:author" content="https://myblog.com/authors/jane" />
  <meta property="article:published_time" content="2024-01-15T10:00:00Z" />
  <meta property="article:modified_time" content="2024-02-20T14:30:00Z" />
  <meta property="article:section" content="Backend Development" />
  <meta property="article:tag" content="FastAPI" />
  <meta property="article:tag" content="Python" />
  <meta property="article:tag" content="Authentication" />

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="@myblog" />
  <meta name="twitter:creator" content="@janedoe" />
  <meta name="twitter:title" content="FastAPI Authentication Guide" />
  <meta name="twitter:description" content="Complete guide with JWT examples" />
  <meta name="twitter:image" content="https://myblog.com/og/fastapi-auth.jpg" />
</head>
```

---

## 5. Structured Data / JSON-LD

**Structured data** tells search engines exactly what your content is about — not just the text, but the type (article, product, recipe, event, etc.). Search engines use this to create **Rich Results** in search (star ratings, FAQ dropdowns, recipe cards, etc.).

**JSON-LD** (JavaScript Object Notation for Linked Data) is the recommended format — it lives in a `<script type="application/ld+json">` tag.

### Article Schema

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": "FastAPI Authentication Guide",
  "description": "Complete guide for implementing JWT authentication in FastAPI",
  "image": {
    "@type": "ImageObject",
    "url": "https://myblog.com/og/fastapi-auth.jpg",
    "width": 1200,
    "height": 630
  },
  "author": {
    "@type": "Person",
    "name": "Jane Doe",
    "url": "https://myblog.com/authors/jane",
    "sameAs": [
      "https://twitter.com/janedoe",
      "https://github.com/janedoe"
    ]
  },
  "publisher": {
    "@type": "Organization",
    "name": "MyBlog",
    "logo": {
      "@type": "ImageObject",
      "url": "https://myblog.com/logo.png"
    }
  },
  "datePublished": "2024-01-15T10:00:00Z",
  "dateModified": "2024-02-20T14:30:00Z",
  "mainEntityOfPage": {
    "@type": "WebPage",
    "@id": "https://myblog.com/fastapi-authentication-guide"
  }
}
</script>
```

### FAQ Schema (creates expandable FAQ in Google results)

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is JWT authentication?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "JWT (JSON Web Token) is a compact, URL-safe way to represent claims between two parties. It's used to authenticate API requests by passing a signed token in the Authorization header."
      }
    },
    {
      "@type": "Question",
      "name": "How long should JWT tokens last?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Access tokens typically expire in 15-60 minutes. Refresh tokens can last days to weeks. Short-lived access tokens reduce the risk if a token is compromised."
      }
    }
  ]
}
</script>
```

### Product Schema

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "API Mastery Course",
  "description": "Complete course on building production APIs with FastAPI",
  "image": "https://myapp.com/course-thumbnail.jpg",
  "brand": {
    "@type": "Brand",
    "name": "MyApp"
  },
  "offers": {
    "@type": "Offer",
    "url": "https://myapp.com/courses/api-mastery",
    "priceCurrency": "USD",
    "price": "49.99",
    "availability": "https://schema.org/InStock",
    "priceValidUntil": "2024-12-31"
  },
  "aggregateRating": {
    "@type": "AggregateRating",
    "ratingValue": "4.8",
    "reviewCount": "342"
  }
}
</script>
```

### BreadcrumbList (shows path in Google results)

```html
<nav aria-label="Breadcrumb">
  <ol>
    <li><a href="/">Home</a></li>
    <li><a href="/courses">Courses</a></li>
    <li aria-current="page">API Mastery</li>
  </ol>
</nav>

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "BreadcrumbList",
  "itemListElement": [
    {
      "@type": "ListItem",
      "position": 1,
      "name": "Home",
      "item": "https://myapp.com"
    },
    {
      "@type": "ListItem",
      "position": 2,
      "name": "Courses",
      "item": "https://myapp.com/courses"
    },
    {
      "@type": "ListItem",
      "position": 3,
      "name": "API Mastery",
      "item": "https://myapp.com/courses/api-mastery"
    }
  ]
}
</script>
```

---

## 6. Web Components Overview

**Web Components** are a set of browser APIs that let you create custom HTML elements with encapsulated behavior — without any framework.

Web Components consist of three technologies:
1. **Custom Elements** — Define your own HTML tags
2. **Shadow DOM** — Encapsulated DOM and styles
3. **HTML Templates** — Reusable HTML chunks

### Custom Elements

```html
<!DOCTYPE html>
<html>
<body>

  <!-- Using our custom element (before it's defined — that's fine) -->
  <user-card
    name="Jane Doe"
    role="Engineer"
    avatar="https://i.pravatar.cc/100"
  ></user-card>

  <user-card
    name="Bob Smith"
    role="Designer"
    avatar="https://i.pravatar.cc/101"
  ></user-card>

  <script>
    class UserCard extends HTMLElement {
      // Called when element is created
      constructor() {
        super();
      }

      // Called when element is added to the DOM
      connectedCallback() {
        const name = this.getAttribute('name') || 'Unknown';
        const role = this.getAttribute('role') || 'Member';
        const avatar = this.getAttribute('avatar') || '';

        this.innerHTML = `
          <div class="user-card">
            <img src="${avatar}" alt="${name}'s avatar" width="48" height="48" />
            <div class="user-info">
              <strong>${name}</strong>
              <span>${role}</span>
            </div>
          </div>
        `;
      }

      // Called when observed attributes change
      attributeChangedCallback(name, oldValue, newValue) {
        if (oldValue !== newValue) {
          this.connectedCallback(); // Re-render
        }
      }

      // Which attributes to watch
      static get observedAttributes() {
        return ['name', 'role', 'avatar'];
      }

      // Called when element is removed from DOM (cleanup)
      disconnectedCallback() {
        // Remove event listeners, cancel timers, etc.
      }
    }

    // Register the custom element
    customElements.define('user-card', UserCard);
  </script>

</body>
</html>
```

---

## 7. The Template Element

The `<template>` element holds HTML that is **not rendered** until you clone and insert it with JavaScript. It's a reusable stamp.

```html
<!DOCTYPE html>
<html>
<body>

  <!-- Template: parsed but not rendered -->
  <template id="notification-template">
    <div class="notification" role="alert">
      <span class="notification-icon"></span>
      <span class="notification-message"></span>
      <button class="notification-close" aria-label="Close notification">✕</button>
    </div>
  </template>

  <!-- Notifications will be inserted here -->
  <div id="notification-container"></div>

  <button id="show-success">Show Success</button>
  <button id="show-error">Show Error</button>

  <script>
    function showNotification(message, type = 'info') {
      const template = document.getElementById('notification-template');
      const container = document.getElementById('notification-container');

      // Clone the template content (true = deep clone)
      const clone = template.content.cloneNode(true);

      // Customize the clone
      const notification = clone.querySelector('.notification');
      notification.dataset.type = type;
      notification.classList.add(`notification-${type}`);

      clone.querySelector('.notification-icon').textContent =
        type === 'success' ? '✅' : type === 'error' ? '❌' : 'ℹ️';
      clone.querySelector('.notification-message').textContent = message;

      // Add close behavior
      clone.querySelector('.notification-close').addEventListener('click', (e) => {
        e.target.closest('.notification').remove();
      });

      container.appendChild(clone);

      // Auto-dismiss after 5 seconds
      setTimeout(() => {
        const notif = container.querySelector(`.notification[data-type="${type}"]`);
        if (notif) notif.remove();
      }, 5000);
    }

    document.getElementById('show-success').addEventListener('click', () => {
      showNotification('Profile updated successfully!', 'success');
    });

    document.getElementById('show-error').addEventListener('click', () => {
      showNotification('Failed to connect to server.', 'error');
    });
  </script>

</body>
</html>
```

### Template with Slots (for use with Shadow DOM)

```html
<template id="card-template">
  <style>
    :host { display: block; border: 1px solid #ddd; border-radius: 8px; padding: 1rem; }
    .card-header { font-weight: bold; margin-bottom: 0.5rem; }
  </style>
  <div class="card-header">
    <!-- Named slot: content projected here from outside -->
    <slot name="title">Default Title</slot>
  </div>
  <div class="card-body">
    <!-- Default slot: everything not assigned to a named slot -->
    <slot></slot>
  </div>
</template>
```

---

## 8. Shadow DOM Concept

The **Shadow DOM** is a separate, encapsulated DOM tree attached to an element. Styles inside a Shadow DOM don't leak out, and external styles don't leak in.

```
Regular DOM:
document
  └── body
      ├── header
      ├── main
      │   └── my-widget ← custom element
      │       └── [Shadow Root]  ← styles here don't affect the rest of the page
      │           ├── style (scoped)
      │           └── div.widget-content
      └── footer
```

### Why Shadow DOM Matters

| Problem Without Shadow DOM | Solution With Shadow DOM |
|---|---|
| CSS from your page breaks third-party widget styles | Widget's styles are encapsulated |
| Third-party widget CSS pollutes your page | Widget CSS can't escape the shadow root |
| ID collisions between page and component | IDs are scoped to shadow root |

### Creating a Shadow DOM

```javascript
class StyledCard extends HTMLElement {
  constructor() {
    super();

    // Attach a shadow root
    // mode: 'open' = accessible via element.shadowRoot in JS
    // mode: 'closed' = no external access (more encapsulated)
    const shadow = this.attachShadow({ mode: 'open' });

    shadow.innerHTML = `
      <style>
        /* These styles ONLY apply inside this component */
        :host {
          display: block;
          border-radius: 8px;
          overflow: hidden;
          box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .card-header {
          background: #4a90e2;
          color: white;
          padding: 1rem;
        }
        .card-body {
          padding: 1rem;
          background: white;
        }
        /* ::slotted selects slotted content from Light DOM */
        ::slotted(p) {
          margin: 0 0 1rem;
        }
      </style>

      <div class="card-header">
        <slot name="title">Untitled Card</slot>
      </div>
      <div class="card-body">
        <slot></slot>
      </div>
    `;
  }
}

customElements.define('styled-card', StyledCard);
```

**Usage in HTML:**
```html
<styled-card>
  <span slot="title">User Profile</span>
  <p>Name: Jane Doe</p>
  <p>Role: Senior Engineer</p>
  <button>Edit Profile</button>
</styled-card>
```

### CSS Custom Properties Cross Shadow DOM

CSS variables DO pierce the Shadow DOM boundary — this is how you theme Web Components:

```css
/* In your global CSS — sets theme variables */
:root {
  --card-primary-color: #4a90e2;
  --card-border-radius: 8px;
}
```

```javascript
// Inside the Shadow DOM — reads from the host document's variables
shadow.innerHTML = `
  <style>
    :host {
      border-radius: var(--card-border-radius, 4px);
    }
    .card-header {
      background: var(--card-primary-color, #333);
    }
  </style>
`;
```

---

## 9. Try It Yourself Exercises

### Exercise 1 — CRP Analysis
Open Chrome DevTools → Performance tab → Record a page load of any website. Find:
- The "First Contentful Paint" (FCP) time
- Which CSS files are render-blocking
- Which scripts use `async` or `defer`

### Exercise 2 — Rich Results Test
Go to https://search.google.com/test/rich-results and test any page. Then add JSON-LD Article schema to a sample HTML file and test again.

### Exercise 3 — Build a Web Component
Build a `<star-rating>` custom element that:
- Accepts `value` attribute (1-5) and `max` attribute
- Renders colored stars (★ for filled, ☆ for empty)
- Updates when `value` attribute changes
- Emits a custom event `rating-changed` when clicked

### Exercise 4 — Responsive Images
Take any image on your machine. Create three versions at different widths (use an online tool or ImageMagick). Build an `<img>` with `srcset` that serves the appropriate size based on viewport width.

### Exercise 5 — Template Reuse
Create an HTML page with a `<template>` for a "product card" with image, title, price, and "Add to Cart" button. Write JavaScript that:
1. Creates an array of 5 product objects
2. Loops through them and clones the template for each
3. Populates data from the array into the clone
4. Appends all clones to a grid container

---

*This completes the HTML module. Continue to [Module 02 — CSS](../module-02-css/README.md)*
