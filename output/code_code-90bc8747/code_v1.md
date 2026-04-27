**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Professional Portfolio of a Senior Software Developer">
    <title>Portfolio | Software Developer</title>
    <link rel="stylesheet" href="css/styles.css">
</head>
<body>
    <header class="header">
        <div class="container nav-container">
            <a href="#home" class="logo" aria-label="Home">DevPortfolio</a>
            <button class="menu-toggle" aria-label="Toggle navigation menu" aria-expanded="false" aria-controls="main-nav">
                <span class="hamburger"></span>
            </button>
            <nav id="main-nav" class="nav-menu">
                <ul>
                    <li><a href="#home">Home</a></li>
                    <li><a href="#about">About</a></li>
                    <li><a href="#projects">Projects</a></li>
                    <li><a href="#contact">Contact</a></li>
                </ul>
            </nav>
        </div>
    </header>

    <main>
        <section id="home" class="hero">
            <div class="hero-overlay"></div>
            <div class="container hero-content">
                <h1>Hi, I'm a Software Developer</h1>
                <p>Building accessible, high-performance web applications.</p>
                <a href="#projects" class="btn btn-primary">View My Work</a>
            </div>
        </section>

        <section id="about" class="about section">
            <div class="container">
                <h2 class="section-title">About Me</h2>
                <div class="about-content">
                    <div class="about-text">
                        <p>I am a passionate software developer with experience in creating robust, scalable, and intuitive digital experiences. I specialize in the full development lifecycle, from conceptualization to deployment, ensuring that every project adheres to modern web standards and accessibility guidelines.</p>
                    </div>
                    <div class="about-skills">
                        <h3>Technical Skills</h3>
                        <ul class="skills-list">
                            <li>HTML5 / CSS3</li>
                            <li>JavaScript (ES6+)</li>
                            <li>React / Next.js</li>
                            <li>Node.js / Express</li>
                            <li>Python</li>
                            <li>Git / GitHub</li>
                            <li>Web Accessibility (WCAG)</li>
                            <li>Performance Optimization</li>
                        </ul>
                    </div>
                </div>
            </div>
        </section>

        <section id="projects" class="projects section bg-light">
            <div class="container">
                <h2 class="section-title">Projects</h2>
                <div class="projects-grid">
                    <article class="project-card">
                        <img src="https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&fit=crop&w=400&q=80" alt="E-commerce Dashboard Thumbnail" loading="lazy" class="project-img">
                        <div class="project-info">
                            <h3>E-commerce Dashboard</h3>
                            <p>A comprehensive dashboard for merchants to manage inventory, track sales, and visualize data analytics effectively.</p>
                            <p class="tech-stack"><strong>Tech:</strong> React, Node.js, PostgreSQL</p>
                            <div class="project-links">
                                <a href="https://github.com/example/ecommerce-dashboard" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">GitHub</a>
                                <a href="https://example.com/demo1" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Live Demo</a>
                            </div>
                        </div>
                    </article>

                    <article class="project-card">
                        <img src="https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=400&q=80" alt="Task Management System Thumbnail" loading="lazy" class="project-img">
                        <div class="project-info">
                            <h3>Task Management API</h3>
                            <p>A scalable RESTful API designed to handle complex workflows, task delegation, and real-time status updates.</p>
                            <p class="tech-stack"><strong>Tech:</strong> Python, FastAPI, Docker</p>
                            <div class="project-links">
                                <a href="https://github.com/example/task-api" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">GitHub</a>
                                <a href="https://example.com/demo2" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Live Demo</a>
                            </div>
                        </div>
                    </article>

                    <article class="project-card">
                        <img src="https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&fit=crop&w=400&q=80" alt="Weather Application Thumbnail" loading="lazy" class="project-img">
                        <div class="project-info">
                            <h3>Real-time Weather App</h3>
                            <p>A responsive web application pulling data from global meteorological APIs to provide real-time forecasting and radar imagery.</p>
                            <p class="tech-stack"><strong>Tech:</strong> HTML/CSS, Vanilla JS, OpenWeatherMap API</p>
                            <div class="project-links">
                                <a href="https://github.com/example/weather-app" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">GitHub</a>
                                <a href="https://example.com/demo3" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Live Demo</a>
                            </div>
                        </div>
                    </article>
                </div>
            </div>
        </section>

        <section id="contact" class="contact section">
            <div class="container">
                <h2 class="section-title">Contact Me</h2>
                <div class="contact-wrapper">
                    <p class="contact-desc">Interested in working together or have a question? Fill out the form below and I will get back to you shortly.</p>
                    <form id="contact-form" action="https://formspree.io/f/placeholder" method="POST" class="contact-form">
                        <div class="form-group">
                            <label for="name">Name</label>
                            <input type="text" id="name" name="name" required placeholder="Jane Doe" autocomplete="name">
                        </div>
                        <div class="form-group">
                            <label for="email">Email</label>
                            <input type="email" id="email" name="email" required placeholder="jane@example.com" autocomplete="email">
                        </div>
                        <div class="form-group">
                            <label for="message">Message</label>
                            <textarea id="message" name="message" rows="5" required placeholder="Let's build something great..."></textarea>
                        </div>
                        <button type="submit" class="btn btn-primary btn-block">Send Message</button>
                        <div id="form-status" class="form-status" aria-live="polite"></div>
                    </form>
                </div>
            </div>
        </section>
    </main>

    <footer class="footer">
        <div class="container footer-container">
            <div class="social-links">
                <a href="https://github.com" target="_blank" rel="noopener noreferrer" aria-label="GitHub">GitHub</a>
                <a href="https://linkedin.com" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn">LinkedIn</a>
                <a href="https://twitter.com" target="_blank" rel="noopener noreferrer" aria-label="Twitter">Twitter</a>
            </div>
            <p class="copyright">&copy; <span id="year"></span> DevPortfolio. All rights reserved.</p>
        </div>
    </footer>

    <script src="js/main.js"></script>
</body>
</html>
```

**css/styles.css**
```css
:root {
    --primary-color: #2563eb;
    --primary-hover: #1d4ed8;
    --text-primary: #1f2937;
    --text-secondary: #4b5563;
    --bg-main: #ffffff;
    --bg-light: #f3f4f6;
    --bg-dark: #111827;
    --font-main: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --transition: all 0.3s ease;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

html {
    scroll-behavior: smooth;
    font-family: var(--font-main);
    color: var(--text-primary);
    line-height: 1.6;
}

body {
    background-color: var(--bg-main);
}

.container {
    width: 90%;
    max-width: 1200px;
    margin: 0 auto;
}

.section {
    padding: 5rem 0;
}

.section-title {
    text-align: center;
    font-size: 2.5rem;
    margin-bottom: 3rem;
    color: var(--text-primary);
}

.bg-light {
    background-color: var(--bg-light);
}

.btn {
    display: inline-block;
    padding: 0.75rem 1.5rem;
    border-radius: 0.375rem;
    text-decoration: none;
    font-weight: 600;
    transition: var(--transition);
    cursor: pointer;
    border: none;
    text-align: center;
}

.btn-primary {
    background-color: var(--primary-color);
    color: #fff;
}

.btn-primary:hover, .btn-primary:focus {
    background-color: var(--primary-hover);
}

.btn-secondary {
    background-color: var(--bg-light);
    color: var(--text-primary);
    border: 1px solid #d1d5db;
}

.btn-secondary:hover, .btn-secondary:focus {
    background-color: #e5e7eb;
}

.btn-block {
    display: block;
    width: 100%;
}

/* Header & Navigation */
.header {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    background-color: rgba(255, 255, 255, 0.95);
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    z-index: 1000;
    backdrop-filter: blur(5px);
}

.nav-container {
    display: flex;
    justify-content: space-between;
    align-items: center;
    height: 4rem;
}

.logo {
    font-size: 1.5rem;
    font-weight: bold;
    text-decoration: none;
    color: var(--primary-color);
}

.nav-menu ul {
    display: flex;
    list-style: none;
    gap: 2rem;
}

.nav-menu a {
    text-decoration: none;
    color: var(--text-primary);
    font-weight: 500;
    transition: var(--transition);
}

.nav-menu a:hover, .nav-menu a:focus {
    color: var(--primary-color);
}

.menu-toggle {
    display: none;
    background: none;
    border: none;
    cursor: pointer;
    padding: 0.5rem;
}

.hamburger {
    display: block;
    width: 25px;
    height: 3px;
    background-color: var(--text-primary);
    position: relative;
    transition: var(--transition);
}

.hamburger::before, .hamburger::after {
    content: '';
    position: absolute;
    width: 25px;
    height: 3px;
    background-color: var(--text-primary);
    left: 0;
    transition: var(--transition);
}

.hamburger::before { top: -8px; }
.hamburger::after { top: 8px; }

/* Hero Section */
.hero {
    height: 100vh;
    display: flex;
    align-items: center;
    position: relative;
    background: url('https://images.unsplash.com/photo-1517694712202-14dd9538aa97?auto=format&fit=crop&w=1920&q=80') center/cover no-repeat;
    margin-top: 4rem;
}

.hero-overlay {
    position: absolute;
    top: 0; left: 0; width: 100%; height: 100%;
    background-color: rgba(17, 24, 39, 0.7);
}

.hero-content {
    position: relative;
    z-index: 1;
    color: #fff;
    max-width: 800px;
}

.hero-content h1 {
    font-size: 3.5rem;
    margin-bottom: 1rem;
}

.hero-content p {
    font-size: 1.25rem;
    margin-bottom: 2rem;
    color: #e5e7eb;
}

/* About Section */
.about-content {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4rem;
}

.about-text p {
    margin-bottom: 1.5rem;
    font-size: 1.1rem;
    color: var(--text-secondary);
}

.skills-list {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: 1rem;
    margin-top: 1rem;
}

.skills-list li {
    background-color: var(--bg-light);
    padding: 0.5rem 1rem;
    border-radius: 9999px;
    font-size: 0.9rem;
    font-weight: 500;
}

/* Projects Section */
.projects-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 2rem;
}

.project-card {
    background-color: var(--bg-main);
    border-radius: 0.5rem;
    overflow: hidden;
    box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    transition: var(--transition);
}

.project-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 10px 15px rgba(0,0,0,0.1);
}

.project-img {
    width: 100%;
    height: 200px;
    object-fit: cover;
}

.project-info {
    padding: 1.5rem;
}

.project-info h3 {
    margin-bottom: 0.5rem;
}

.project-info p {
    color: var(--text-secondary);
    margin-bottom: 1rem;
}

.tech-stack {
    font-size: 0.875rem;
    margin-bottom: 1.5rem;
}

.project-links {
    display: flex;
    gap: 1rem;
}

/* Contact Section */
.contact-wrapper {
    max-width: 600px;
    margin: 0 auto;
}

.contact-desc {
    text-align: center;
    margin-bottom: 2rem;
    color: var(--text-secondary);
}

.form-group {
    margin-bottom: 1.5rem;
}

.form-group label {
    display: block;
    margin-bottom: 0.5rem;
    font-weight: 500;
}

.form-group input,
.form-group textarea {
    width: 100%;
    padding: 0.75rem;
    border: 1px solid #d1d5db;
    border-radius: 0.375rem;
    font-family: inherit;
    font-size: 1rem;
}

.form-group input:focus,
.form-group textarea:focus {
    outline: none;
    border-color: var(--primary-color);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.2);
}

.form-status {
    margin-top: 1rem;
    text-align: center;
    font-weight: 500;
}

.status-success { color: #10b981; }
.status-error { color: #ef4444; }

/* Footer */
.footer {
    background-color: var(--bg-dark);
    color: #fff;
    padding: 3rem 0;
    text-align: center;
}

.social-links {
    margin-bottom: 1.5rem;
    display: flex;
    justify-content: center;
    gap: 1.5rem;
}

.social-links a {
    color: #9ca3af;
    text-decoration: none;
    transition: var(--transition);
}

.social-links a:hover, .social-links a:focus {
    color: #fff;
}

.copyright {
    color: #9ca3af;
    font-size: 0.875rem;
}

/* Responsive Design */
@media (max-width: 768px) {
    .menu-toggle {
        display: block;
    }

    .nav-menu {
        position: absolute;
        top: 4rem;
        left: 0;
        width: 100%;
        background-color: var(--bg-main);
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        display: none;
        flex-direction: column;
        padding: 1rem 0;
    }

    .nav-menu.active {
        display: flex;
    }

    .nav-menu ul {
        flex-direction: column;
        align-items: center;
        gap: 1.5rem;
    }

    .hero-content h1 {
        font-size: 2.5rem;
    }

    .about-content {
        grid-template-columns: 1fr;
        gap: 2rem;
    }
}
```

**js/main.js**
```javascript
document.addEventListener('DOMContentLoaded', () => {
    // Set current year in footer
    const yearSpan = document.getElementById('year');
    if (yearSpan) {
        yearSpan.textContent = new Date().getFullYear().toString();
    }

    // Mobile menu toggle
    const menuToggle = document.querySelector('.menu-toggle');
    const navMenu = document.getElementById('main-nav');

    if (menuToggle && navMenu) {
        menuToggle.addEventListener('click', () => {
            const isExpanded = menuToggle.getAttribute('aria-expanded') === 'true';
            menuToggle.setAttribute('aria-expanded', !isExpanded);
            navMenu.classList.toggle('active');
        });
    }

    // Close mobile menu on link click
    const navLinks = document.querySelectorAll('.nav-menu a');
    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            if (navMenu.classList.contains('active')) {
                menuToggle.setAttribute('aria-expanded', 'false');
                navMenu.classList.remove('active');
            }
        });
    });

    // Form submission handling
    const contactForm = document.getElementById('contact-form');
    const formStatus = document.getElementById('form-status');

    if (contactForm) {
        contactForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            // Basic custom validation boundary
            const name = document.getElementById('name').value.trim();
            const email = document.getElementById('email').value.trim();
            const message = document.getElementById('message').value.trim();
            
            if (!name || !email || !message) {
                formStatus.textContent = 'Please fill out all fields.';
                formStatus.className = 'form-status status-error';
                return;
            }

            const formData = new FormData(contactForm);
            const actionUrl = contactForm.getAttribute('action');

            try {
                const response = await fetch(actionUrl, {
                    method: 'POST',
                    body: formData,
                    headers: {
                        'Accept': 'application/json'
                    }
                });

                if (response.ok) {
                    formStatus.textContent = 'Thank you! Your message has been sent.';
                    formStatus.className = 'form-status status-success';
                    contactForm.reset();
                } else {
                    formStatus.textContent = 'Oops! There was a problem submitting your form.';
                    formStatus.className = 'form-status status-error';
                }
            } catch (error) {
                formStatus.textContent = 'Oops! There was a network error. Please try again later.';
                formStatus.className = 'form-status status-error';
            }
        });
    }
});
```