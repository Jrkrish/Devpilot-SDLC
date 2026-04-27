index.html
```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src https://formspree.io; form-action https://formspree.io; base-uri 'self'; frame-ancestors 'none';" />
    <meta name="referrer" content="strict-origin-when-cross-origin" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Professional Portfolio</title>
    <meta name="description" content="Professional portfolio showcasing projects, skills, and contact information." />
    <link rel="preload" as="image" href="assets/img/hero@1x.svg" imagesrcset="assets/img/hero@1x.svg 1x, assets/img/hero@2x.svg 2x" />
    <link rel="stylesheet" href="styles.css" />
  </head>
  <body>
    <a class="skip-link" href="#main">Skip to content</a>

    <header class="site-header" id="home">
      <nav class="nav" aria-label="Primary">
        <div class="nav__brand">Alex Rivera</div>
        <button class="nav__toggle" aria-expanded="false" aria-controls="nav-menu">
          <span class="nav__toggle-bar"></span>
          <span class="nav__toggle-bar"></span>
          <span class="nav__toggle-bar"></span>
          <span class="sr-only">Toggle navigation</span>
        </button>
        <ul class="nav__menu" id="nav-menu">
          <li><a href="#home" class="nav__link">Home</a></li>
          <li><a href="#about" class="nav__link">About</a></li>
          <li><a href="#projects" class="nav__link">Projects</a></li>
          <li><a href="#contact" class="nav__link">Contact</a></li>
        </ul>
      </nav>
      <section class="hero" aria-labelledby="hero-title">
        <div class="hero__content">
          <p class="hero__eyebrow">Welcome</p>
          <h1 id="hero-title">Building thoughtful digital experiences.</h1>
          <p class="hero__summary">
            I am a software developer focused on accessible, performant web applications.
          </p>
          <div class="hero__actions">
            <a class="btn btn--primary" href="#projects">View Projects</a>
            <a class="btn btn--ghost" href="#contact">Contact Me</a>
          </div>
        </div>
      </section>
    </header>

    <main id="main">
      <section class="section about" id="about" aria-labelledby="about-title">
        <div class="container">
          <h2 id="about-title">About</h2>
          <div class="about__grid">
            <div>
              <p>
                I am a full-stack developer with experience delivering scalable products for
                startups and enterprise teams. I focus on clean architecture, accessibility,
                and measurable performance improvements.
              </p>
              <p>
                I enjoy collaborating cross-functionally and turning complex requirements into
                intuitive experiences.
              </p>
            </div>
            <div class="about__cards">
              <div class="card">
                <h3>Skills</h3>
                <ul>
                  <li>HTML5, CSS3, JavaScript</li>
                  <li>React, Node.js, REST APIs</li>
                  <li>Accessibility (WCAG), Performance</li>
                  <li>Design Systems, Documentation</li>
                </ul>
              </div>
              <div class="card">
                <h3>Background</h3>
                <p>
                  8+ years building web applications across fintech, healthcare, and e-commerce.
                  Experienced in leading front-end initiatives and mentoring teams.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="section projects" id="projects" aria-labelledby="projects-title">
        <div class="container">
          <h2 id="projects-title">Projects</h2>
          <div class="projects__grid">
            <article class="project-card">
              <img
                src="assets/img/project-1.svg"
                alt="Analytics dashboard project preview"
                loading="lazy"
                width="480"
                height="320"
              />
              <div class="project-card__body">
                <h3>Insight Dashboard</h3>
                <p>Interactive analytics dashboard with real-time KPIs and role-based access.</p>
                <p class="project-card__stack"><strong>Tech:</strong> React, D3.js, Node.js</p>
                <a class="project-card__link" href="https://github.com/example/insight-dashboard" target="_blank" rel="noopener noreferrer">
                  View on GitHub
                </a>
              </div>
            </article>

            <article class="project-card">
              <img
                src="assets/img/project-2.svg"
                alt="E-commerce storefront project preview"
                loading="lazy"
                width="480"
                height="320"
              />
              <div class="project-card__body">
                <h3>Modern Storefront</h3>
                <p>Mobile-first e-commerce experience optimized for conversion and speed.</p>
                <p class="project-card__stack"><strong>Tech:</strong> Next.js, Stripe, Tailwind</p>
                <a class="project-card__link" href="https://github.com/example/modern-storefront" target="_blank" rel="noopener noreferrer">
                  View on GitHub
                </a>
              </div>
            </article>

            <article class="project-card">
              <img
                src="assets/img/project-3.svg"
                alt="Collaboration workspace project preview"
                loading="lazy"
                width="480"
                height="320"
              />
              <div class="project-card__body">
                <h3>Team Workspace</h3>
                <p>Collaborative workspace with task management, messaging, and file sharing.</p>
                <p class="project-card__stack"><strong>Tech:</strong> Vue, Firebase, Cloud Functions</p>
                <a class="project-card__link" href="https://github.com/example/team-workspace" target="_blank" rel="noopener noreferrer">
                  View on GitHub
                </a>
              </div>
            </article>
          </div>
        </div>
      </section>

      <section class="section contact" id="contact" aria-labelledby="contact-title">
        <div class="container">
          <h2 id="contact-title">Contact</h2>
          <p>Have a project in mind? Send a message and I will respond within 48 hours.</p>
          <div class="form-status" role="status" aria-live="polite"></div>
          <form class="contact-form" action="https://formspree.io/f/xbjvqwkl" method="POST" novalidate>
            <div class="form-field">
              <label for="name">Name</label>
              <input id="name" name="name" type="text" autocomplete="name" required />
              <span class="form-error" data-error-for="name"></span>
            </div>
            <div class="form-field">
              <label for="email">Email</label>
              <input id="email" name="email" type="email" autocomplete="email" required />
              <span class="form-error" data-error-for="email"></span>
            </div>
            <div class="form-field">
              <label for="message">Message</label>
              <textarea id="message" name="message" rows="5" required></textarea>
              <span class="form-error" data-error-for="message"></span>
            </div>
            <input type="text" name="_gotcha" class="honeypot" tabindex="-1" autocomplete="off" aria-hidden="true" />
            <button class="btn btn--primary" type="submit">Send Message</button>
          </form>
        </div>
      </section>
    </main>

    <footer class="footer">
      <div class="container footer__content">
        <p>© 2025 Alex Rivera. All rights reserved.</p>
        <div class="footer__links" aria-label="Social links">
          <a href="https://github.com/example" aria-label="GitHub" target="_blank" rel="noopener noreferrer">
            <img src="assets/icons/github.svg" alt="" width="20" height="20" />
          </a>
          <a href="https://www.linkedin.com/in/example" aria-label="LinkedIn" target="_blank" rel="noopener noreferrer">
            <img src="assets/icons/linkedin.svg" alt="" width="20" height="20" />
          </a>
          <a href="https://twitter.com/example" aria-label="Twitter" target="_blank" rel="noopener noreferrer">
            <img src="assets/icons/twitter.svg" alt="" width="20" height="20" />
          </a>
        </div>
      </div>
    </footer>

    <script src="script.js" defer></script>
  </body>
</html>
```

styles.css
```css
:root {
  color-scheme: light;
  --bg: #0f172a;
  --bg-light: #111827;
  --surface: #ffffff;
  --text: #0f172a;
  --text-light: #e2e8f0;
  --accent: #2563eb;
  --accent-dark: #1d4ed8;
  --muted: #64748b;
  --border: #e2e8f0;
  --shadow: 0 12px 24px rgba(15, 23, 42, 0.08);
  --radius: 14px;
  --max-width: 1100px;
  font-size: 16px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
  line-height: 1.6;
  color: var(--text);
  background-color: #f8fafc;
}

img {
  display: block;
  max-width: 100%;
  height: auto;
}

a {
  color: inherit;
  text-decoration: none;
}

.skip-link {
  position: absolute;
  left: -999px;
  top: 0;
  background: var(--accent);
  color: white;
  padding: 0.5rem 1rem;
  z-index: 1000;
}

.skip-link:focus {
  left: 1rem;
  top: 1rem;
  border-radius: 8px;
}

.container {
  width: min(100% - 2rem, var(--max-width));
  margin: 0 auto;
}

.site-header {
  background-color: var(--bg);
  color: var(--text-light);
}

.nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.25rem 1.5rem;
  position: relative;
}

.nav__brand {
  font-weight: 700;
  letter-spacing: 0.4px;
}

.nav__toggle {
  display: inline-flex;
  flex-direction: column;
  gap: 4px;
  background: transparent;
  border: 1px solid rgba(226, 232, 240, 0.3);
  border-radius: 8px;
  padding: 0.5rem;
  cursor: pointer;
  color: var(--text-light);
}

.nav__toggle:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.nav__toggle-bar {
  width: 22px;
  height: 2px;
  background: var(--text-light);
}

.nav__menu {
  list-style: none;
  display: flex;
  align-items: center;
  gap: 1.5rem;
  margin: 0;
  padding: 0;
}

.nav__link {
  font-size: 0.95rem;
  color: var(--text-light);
}

.nav__link:focus-visible,
.nav__link:hover {
  color: #ffffff;
  text-decoration: underline;
}

.hero {
  padding: clamp(3rem, 5vw, 6rem) 1.5rem 5rem;
  background-image: image-set(url("assets/img/hero@1x.svg") 1x, url("assets/img/hero@2x.svg") 2x);
  background-size: cover;
  background-position: center;
}

.hero__content {
  max-width: 600px;
  background-color: rgba(15, 23, 42, 0.7);
  padding: 2.5rem;
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}

.hero__eyebrow {
  text-transform: uppercase;
  font-size: 0.85rem;
  letter-spacing: 2px;
  margin-bottom: 0.5rem;
  color: #cbd5f5;
}

.hero h1 {
  font-size: clamp(2rem, 4vw, 3rem);
  margin: 0 0 1rem;
}

.hero__summary {
  margin: 0 0 2rem;
  color: #e2e8f0;
}

.hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.75rem 1.5rem;
  border-radius: 999px;
  font-weight: 600;
  border: 2px solid transparent;
  transition: all 0.2s ease;
}

.btn--primary {
  background: var(--accent);
  color: white;
}

.btn--primary:hover,
.btn--primary:focus-visible {
  background: var(--accent-dark);
}

.btn--ghost {
  border-color: #e2e8f0;
  color: #e2e8f0;
}

.btn--ghost:hover,
.btn--ghost:focus-visible {
  background: rgba(226, 232, 240, 0.1);
}

.section {
  padding: clamp(3rem, 6vw, 5rem) 0;
}

.section h2 {
  font-size: clamp(1.6rem, 3vw, 2.2rem);
  margin-bottom: 1.5rem;
}

.about__grid {
  display: grid;
  gap: 2rem;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.about__cards {
  display: grid;
  gap: 1.5rem;
}

.card {
  background: var(--surface);
  padding: 1.5rem;
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.card h3 {
  margin-top: 0;
}

.projects__grid {
  display: grid;
  gap: 2rem;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.project-card {
  background: var(--surface);
  border-radius: var(--radius);
  overflow: hidden;
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
}

.project-card__body {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.project-card__stack {
  color: var(--muted);
  font-size: 0.95rem;
}

.project-card__link {
  color: var(--accent);
  font-weight: 600;
}

.project-card__link:focus-visible,
.project-card__link:hover {
  text-decoration: underline;
}

.contact p {
  max-width: 600px;
}

.contact-form {
  margin-top: 1.5rem;
  display: grid;
  gap: 1.25rem;
  max-width: 600px;
}

.form-field {
  display: grid;
  gap: 0.4rem;
}

input,
textarea {
  width: 100%;
  padding: 0.75rem 0.9rem;
  border-radius: 10px;
  border: 1px solid var(--border);
  font: inherit;
}

input:focus-visible,
textarea:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.form-error {
  color: #b91c1c;
  font-size: 0.9rem;
  min-height: 1.2em;
}

.form-status {
  margin-top: 1rem;
  font-weight: 600;
}

.honeypot {
  position: absolute;
  left: -9999px;
}

.footer {
  background: var(--bg-light);
  color: var(--text-light);
  padding: 2rem 0;
}

.footer__content {
  display: flex;
  flex-wrap: wrap;
  gap: 1.5rem;
  align-items: center;
  justify-content: space-between;
}

.footer__links {
  display: flex;
  gap: 1rem;
}

.footer__links a:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  border: 0;
}

@media (max-width: 768px) {
  .nav__menu {
    position: absolute;
    top: 64px;
    right: 1rem;
    background: var(--bg);
    padding: 1rem;
    border-radius: var(--radius);
    flex-direction: column;
    gap: 1rem;
    min-width: 180px;
    display: none;
    box-shadow: var(--shadow);
  }

  .nav__menu.is-open {
    display: flex;
  }
}

@media (min-width: 769px) {
  .nav__toggle {
    display: none;
  }
}
```

script.js
```javascript
"use strict";

const navToggle = document.querySelector(".nav__toggle");
const navMenu = document.querySelector(".nav__menu");
const navLinks = document.querySelectorAll(".nav__link");

if (navToggle && navMenu) {
  navToggle.addEventListener("click", () => {
    const isOpen = navMenu.classList.toggle("is-open");
    navToggle.setAttribute("aria-expanded", String(isOpen));
  });

  navLinks.forEach((link) => {
    link.addEventListener("click", () => {
      if (navMenu.classList.contains("is-open")) {
        navMenu.classList.remove("is-open");
        navToggle.setAttribute("aria-expanded", "false");
      }
    });
  });
}

const form = document.querySelector(".contact-form");
const statusEl = document.querySelector(".form-status");

const setFieldError = (name, message) => {
  const errorEl = document.querySelector(`[data-error-for="${name}"]`);
  if (errorEl) {
    errorEl.textContent = message;
  }
};

const clearErrors = () => {
  ["name", "email", "message"].forEach((field) => setFieldError(field, ""));
};

const validateForm = (formData) => {
  let valid = true;
  const name = formData.get("name");
  const email = formData.get("email");
  const message = formData.get("message");

  if (!name || String(name).trim().length < 2) {
    setFieldError("name", "Please enter your name.");
    valid = false;
  }

  const emailValue = String(email || "").trim();
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailValue || !emailPattern.test(emailValue)) {
    setFieldError("email", "Please enter a valid email address.");
    valid = false;
  }

  if (!message || String(message).trim().length < 10) {
    setFieldError("message", "Message should be at least 10 characters.");
    valid = false;
  }

  return valid;
};

const setStatus = (message, isError = false) => {
  if (!statusEl) return;
  statusEl.textContent = message;
  statusEl.style.color = isError ? "#b91c1c" : "#0f766e";
};

if (form) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors();
    setStatus("");

    const formData = new FormData(form);
    if (formData.get("_gotcha")) {
      setStatus("Unable to submit form.", true);
      return;
    }

    if (!validateForm(formData)) {
      setStatus("Please fix the highlighted fields.", true);
      return;
    }

    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: {
          Accept: "application/json"
        },
        body: formData
      });

      if (response.status === 429) {
        setStatus("Too many requests. Please wait a moment and try again.", true);
        return;
      }

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        const message = data && data.error ? data.error : "Submission failed. Please try again.";
        setStatus(message, true);
        return;
      }

      form.reset();
      setStatus("Thanks for your message. I will get back to you soon.");
    } catch (error) {
      setStatus("Network error. Please try again later.", true);
    }
  });
}
```

assets/img/hero@1x.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700" role="img" aria-label="Abstract hero background">
  <defs>
    <linearGradient id="g1" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="#1e293b" />
      <stop offset="100%" stop-color="#0f172a" />
    </linearGradient>
  </defs>
  <rect width="1200" height="700" fill="url(#g1)" />
  <circle cx="200" cy="150" r="120" fill="#2563eb" opacity="0.35" />
  <circle cx="980" cy="520" r="180" fill="#38bdf8" opacity="0.25" />
  <path d="M0 520 C200 450, 400 600, 600 540 S1000 450, 1200 560 V700 H0 Z" fill="#0b1120" opacity="0.7" />
</svg>
```

assets/img/hero@2x.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="1400" viewBox="0 0 2400 1400" role="img" aria-label="Abstract hero background high resolution">
  <defs>
    <linearGradient id="g2" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="#1e293b" />
      <stop offset="100%" stop-color="#0f172a" />
    </linearGradient>
  </defs>
  <rect width="2400" height="1400" fill="url(#g2)" />
  <circle cx="400" cy="300" r="220" fill="#2563eb" opacity="0.35" />
  <circle cx="1960" cy="1040" r="320" fill="#38bdf8" opacity="0.25" />
  <path d="M0 1040 C400 900, 800 1200, 1200 1080 S2000 900, 2400 1120 V1400 H0 Z" fill="#0b1120" opacity="0.7" />
</svg>
```

assets/img/project-1.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="480" height="320" viewBox="0 0 480 320" role="img" aria-label="Dashboard preview">
  <rect width="480" height="320" fill="#e2e8f0" />
  <rect x="40" y="40" width="400" height="60" rx="12" fill="#2563eb" opacity="0.9" />
  <rect x="40" y="120" width="180" height="140" rx="12" fill="#94a3b8" />
  <rect x="240" y="120" width="200" height="40" rx="10" fill="#38bdf8" />
  <rect x="240" y="175" width="200" height="85" rx="10" fill="#cbd5f5" />
</svg>
```

assets/img/project-2.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="480" height="320" viewBox="0 0 480 320" role="img" aria-label="Storefront preview">
  <rect width="480" height="320" fill="#f1f5f9" />
  <rect x="40" y="50" width="400" height="40" rx="8" fill="#1d4ed8" opacity="0.85" />
  <rect x="40" y="110" width="120" height="160" rx="10" fill="#a5b4fc" />
  <rect x="180" y="110" width="120" height="160" rx="10" fill="#60a5fa" />
  <rect x="320" y="110" width="120" height="160" rx="10" fill="#93c5fd" />
</svg>
```

assets/img/project-3.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="480" height="320" viewBox="0 0 480 320" role="img" aria-label="Workspace preview">
  <rect width="480" height="320" fill="#e2e8f0" />
  <rect x="60" y="60" width="360" height="200" rx="14" fill="#2563eb" opacity="0.2" />
  <circle cx="160" cy="160" r="50" fill="#1d4ed8" />
  <rect x="230" y="125" width="150" height="20" rx="6" fill="#64748b" />
  <rect x="230" y="160" width="120" height="20" rx="6" fill="#94a3b8" />
  <rect x="230" y="195" width="90" height="20" rx="6" fill="#cbd5f5" />
</svg>
```

assets/icons/github.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" fill="#e2e8f0" viewBox="0 0 24 24" role="img" aria-label="GitHub icon">
  <path d="M12 2c-5.52 0-10 4.64-10 10.36 0 4.58 2.87 8.46 6.84 9.83.5.1.68-.23.68-.5v-1.77c-2.78.63-3.36-1.23-3.36-1.23-.46-1.2-1.12-1.52-1.12-1.52-.92-.65.07-.64.07-.64 1.02.08 1.56 1.08 1.56 1.08.9 1.59 2.37 1.13 2.95.86.09-.67.35-1.13.63-1.39-2.22-.26-4.55-1.15-4.55-5.1 0-1.13.39-2.06 1.02-2.79-.1-.26-.44-1.33.1-2.77 0 0 .84-.27 2.75 1.06.8-.23 1.65-.34 2.5-.34.85 0 1.7.11 2.5.34 1.9-1.33 2.74-1.06 2.74-1.06.54 1.44.2 2.51.1 2.77.64.73 1.02 1.66 1.02 2.79 0 3.96-2.34 4.83-4.57 5.08.36.32.68.94.68 1.9v2.82c0 .27.18.6.69.5C19.13 20.81 22 16.93 22 12.36 22 6.64 17.52 2 12 2z" />
</svg>
```

assets/icons/linkedin.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" fill="#e2e8f0" viewBox="0 0 24 24" role="img" aria-label="LinkedIn icon">
  <path d="M4.98 3.5C4.98 4.88 3.9 6 2.5 6S0 4.88 0 3.5 1.08 1 2.5 1 4.98 2.12 4.98 3.5zM0 8.5h5V24H0V8.5zM8.5 8.5H13v2.1h.06c.63-1.2 2.18-2.46 4.49-2.46C22.1 8.14 24 10.1 24 14.48V24h-5v-8.25c0-1.97-.03-4.5-2.75-4.5-2.76 0-3.18 2.15-3.18 4.37V24h-5V8.5z" />
</svg>
```

assets/icons/twitter.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" fill="#e2e8f0" viewBox="0 0 24 24" role="img" aria-label="Twitter icon">
  <path d="M23.95 4.57c-.88.4-1.83.66-2.82.78a4.9 4.9 0 0 0 2.14-2.7 9.86 9.86 0 0 1-3.1 1.2 4.92 4.92 0 0 0-8.5 4.48A13.98 13.98 0 0 1 1.67 3.15a4.92 4.92 0 0 0 1.53 6.56 4.9 4.9 0 0 1-2.23-.64v.06a4.92 4.92 0 0 0 3.95 4.82 4.93 4.93 0 0 1-2.22.08 4.93 4.93 0 0 0 4.6 3.42A9.87 9.87 0 0 1 0 19.54 13.94 13.94 0 0 0 7.55 22c9.06 0 14.02-7.7 14.02-14.37 0-.22 0-.44-.02-.66a10.1 10.1 0 0 0 2.4-2.4z" />
</svg>
```

package.json
```json
{
  "name": "portfolio-site",
  "version": "1.0.0",
  "private": true,
  "description": "Static portfolio website",
  "license": "MIT",
  "dependencies": {}
}
```