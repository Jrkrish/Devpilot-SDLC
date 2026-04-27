**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Professional Portfolio</title>
    <meta name="description" content="Personal portfolio showcasing web development skills, projects, and professional background.">
    <link rel="stylesheet" href="assets/css/main.css">
    <!-- Google Fonts for typography -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
</head>
<body>
    <header class="site-header">
        <div class="container nav-container">
            <div class="logo">
                <a href="#home">DevPortfolio</a>
            </div>
            <nav class="main-nav" aria-label="Main Navigation">
                <ul class="nav-links">
                    <li><a href="#home">Home</a></li>
                    <li><a href="#about">About</a></li>
                    <li><a href="#projects">Projects</a></li>
                    <li><a href="#contact">Contact</a></li>
                </ul>
            </nav>
        </div>
    </header>

    <main>
        <!-- Hero Section -->
        <section id="home" class="hero">
            <div class="hero-overlay"></div>
            <div class="container hero-content">
                <h1>Hello, I'm a Senior Web Developer</h1>
                <p>Building high-performance, accessible, and modern web applications.</p>
                <div class="hero-cta">
                    <a href="#projects" class="btn btn-primary">View My Work</a>
                    <a href="#contact" class="btn btn-secondary">Get In Touch</a>
                </div>
            </div>
        </section>

        <!-- About Section -->
        <section id="about" class="about section">
            <div class="container">
                <h2 class="section-title">About Me</h2>
                <div class="about-grid">
                    <div class="about-text">
                        <h3>Professional Background</h3>
                        <p>I am a passionate software developer with extensive experience in creating engaging and user-friendly web experiences. My background spans both front-end and back-end development, focusing on delivering scalable and accessible solutions using modern architecture.</p>
                        <p>When I'm not coding, I contribute to open-source projects, write technical articles, and constantly explore new paradigms in the fast-paced world of web technologies.</p>
                    </div>
                    <div class="about-skills">
                        <h3>Technical Skills</h3>
                        <ul class="skills-list" aria-label="List of technical skills">
                            <li>HTML5</li>
                            <li>CSS3 / Sass</li>
                            <li>JavaScript (ES6+)</li>
                            <li>TypeScript</li>
                            <li>React / Next.js</li>
                            <li>Node.js</li>
                            <li>Git & CI/CD</li>
                            <li>Web Accessibility (WCAG)</li>
                        </ul>
                    </div>
                </div>
            </div>
        </section>

        <!-- Projects Section -->
        <section id="projects" class="projects section bg-light">
            <div class="container">
                <h2 class="section-title">Featured Projects</h2>
                <div class="projects-grid">
                    <!-- Project 1 -->
                    <article class="project-card">
                        <div class="project-image">
                            <img src="https://images.unsplash.com/photo-1498050108023-c5249f4df085?ixlib=rb-1.2.1&auto=format&fit=crop&w=600&q=80" alt="E-commerce Dashboard Thumbnail" loading="lazy">
                        </div>
                        <div class="project-content">
                            <h3>E-Commerce Dashboard</h3>
                            <p>A comprehensive analytics dashboard for modern online retailers, featuring real-time data visualization and inventory management.</p>
                            <div class="tech-stack">
                                <span>React</span>
                                <span>TypeScript</span>
                                <span>Chart.js</span>
                            </div>
                            <div class="project-links">
                                <a href="#" class="btn btn-outline" target="_blank" rel="noopener noreferrer">Live Demo</a>
                                <a href="#" class="btn btn-outline" target="_blank" rel="noopener noreferrer">GitHub</a>
                            </div>
                        </div>
                    </article>

                    <!-- Project 2 -->
                    <article class="project-card">
                        <div class="project-image">
                            <img src="https://images.unsplash.com/photo-1551288049-bebda4e38f71?ixlib=rb-1.2.1&auto=format&fit=crop&w=600&q=80" alt="Task Management API Thumbnail" loading="lazy">
                        </div>
                        <div class="project-content">
                            <h3>Task Management API</h3>
                            <p>A robust RESTful API built for a task management application, including JWT authentication, rate limiting, and automated testing.</p>
                            <div class="tech-stack">
                                <span>Node.js</span>
                                <span>Express</span>
                                <span>MongoDB</span>
                            </div>
                            <div class="project-links">
                                <a href="#" class="btn btn-outline" target="_blank" rel="noopener noreferrer">Documentation</a>
                                <a href="#" class="btn btn-outline" target="_blank" rel="noopener noreferrer">GitHub</a>
                            </div>
                        </div>
                    </article>

                    <!-- Project 3 -->
                    <article class="project-card">
                        <div class="project-image">
                            <img src="https://images.unsplash.com/photo-1460925895917-afdab827c52f?ixlib=rb-1.2.1&auto=format&fit=crop&w=600&q=80" alt="Static Site Generator Thumbnail" loading="lazy">
                        </div>
                        <div class="project-content">
                            <h3>Static Site Engine</h3>
                            <p>A lightweight, lightning-fast static site generator designed for documentation sites. Converts Markdown to highly optimized HTML.</p>
                            <div class="tech-stack">
                                <span>Go</span>
                                <span>Markdown</span>
                                <span>HTML/CSS</span>
                            </div>
                            <div class="project-links">
                                <a href="#" class="btn btn-outline" target="_blank" rel="noopener noreferrer">Live Demo</a>
                                <a href="#" class="btn btn-outline" target="_blank" rel="noopener noreferrer">GitHub</a>
                            </div>
                        </div>
                    </article>
                </div>
            </div>
        </section>

        <!-- Contact Section -->
        <section id="contact" class="contact section">
            <div class="container">
                <h2 class="section-title">Get In Touch</h2>
                <div class="contact-wrapper">
                    <p class="contact-desc">Interested in working together or have a question? Fill out the form below and I'll get back to you as soon as possible.</p>
                    
                    <!-- Formspree Integration mapped from HLD -->
                    <form action="https://formspree.io/f/placeholder_form_id" method="POST" class="contact-form">
                        <div class="form-group">
                            <label for="name">Name</label>
                            <input type="text" id="name" name="name" required placeholder="Your Full Name">
                        </div>
                        <div class="form-group">
                            <label for="email">Email</label>
                            <input type="email" id="email" name="email" required placeholder="your.email@example.com">
                        </div>
                        <div class="form-group">
                            <label for="message">Message</label>
                            <textarea id="message" name="message" rows="5" required placeholder="How can I help you?"></textarea>
                        </div>
                        <button type="submit" class="btn btn-primary btn-block">Send Message</button>
                    </form>
                </div>
            </div>
        </section>
    </main>

    <footer class="site-footer">
        <div class="container footer-content">
            <div class="social-links" aria-label="Social Media Links">
                <a href="https://github.com/" target="_blank" rel="noopener noreferrer">GitHub</a>
                <a href="https://linkedin.com/" target="_blank" rel="noopener noreferrer">LinkedIn</a>
                <a href="https://twitter.com/" target="_blank" rel="noopener noreferrer">Twitter</a>
            </div>
            <p class="copyright">&copy; 2023 Professional Portfolio. All rights reserved.</p>
        </div>
    </footer>
</body>
</html>
```

**assets/css/main.css**
```css
/* Custom Properties */
:root {
    --primary-color: #2563eb;
    --primary-hover: #1d4ed8;
    --secondary-color: #475569;
    --text-main: #0f172a;
    --text-light: #64748b;
    --bg-main: #ffffff;
    --bg-light: #f8fafc;
    --border-color: #e2e8f0;
    --transition-speed: 0.3s;
    --font-family: 'Inter', system-ui, -apple-system, sans-serif;
}

/* Reset and Base Styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

html {
    scroll-behavior: smooth;
}

body {
    font-family: var(--font-family);
    color: var(--text-main);
    background-color: var(--bg-main);
    line-height: 1.6;
    font-size: 16px;
}

a {
    text-decoration: none;
    color: var(--primary-color);
    transition: color var(--transition-speed) ease;
}

a:hover {
    color: var(--primary-hover);
}

ul {
    list-style: none;
}

img {
    max-width: 100%;
    height: auto;
    display: block;
}

/* Layout Container */
.container {
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 1.5rem;
}

.section {
    padding: 5rem 0;
}

.section-title {
    text-align: center;
    font-size: 2.25rem;
    margin-bottom: 3rem;
    color: var(--text-main);
    POSITION: relative;
}

.section-title::after {
    content: '';
    display: block;
    width: 60px;
    height: 4px;
    background-color: var(--primary-color);
    margin: 0.5rem auto 0;
    border-radius: 2px;
}

.bg-light {
    background-color: var(--bg-light);
}

/* Typography */
h1, h2, h3, h4 {
    font-weight: 700;
    line-height: 1.2;
}

p {
    margin-bottom: 1rem;
    color: var(--text-light);
}

/* Buttons */
.btn {
    display: inline-block;
    padding: 0.75rem 1.5rem;
    border-radius: 0.375rem;
    font-weight: 600;
    text-align: center;
    cursor: pointer;
    transition: all var(--transition-speed) ease;
    border: 2px solid transparent;
}

.btn-primary {
    background-color: var(--primary-color);
    color: #fff;
}

.btn-primary:hover {
    background-color: var(--primary-hover);
    color: #fff;
}

.btn-secondary {
    background-color: var(--bg-main);
    color: var(--text-main);
}

.btn-secondary:hover {
    background-color: var(--bg-light);
}

.btn-outline {
    background-color: transparent;
    border-color: var(--primary-color);
    color: var(--primary-color);
    padding: 0.5rem 1rem;
    font-size: 0.875rem;
}

.btn-outline:hover {
    background-color: var(--primary-color);
    color: #fff;
}

.btn-block {
    display: block;
    width: 100%;
}

/* Header & Navigation */
.site-header {
    background-color: var(--bg-main);
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    position: sticky;
    top: 0;
    z-index: 1000;
}

.nav-container {
    display: flex;
    justify-content: space-between;
    align-items: center;
    height: 4rem;
}

.logo a {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--text-main);
}

.nav-links {
    display: flex;
    gap: 2rem;
}

.nav-links a {
    color: var(--secondary-color);
    font-weight: 600;
}

.nav-links a:hover {
    color: var(--primary-color);
}

/* Hero Section */
.hero {
    position: relative;
    height: 100vh;
    min-height: 600px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: url('https://images.unsplash.com/photo-1517694712202-14dd9538aa97?ixlib=rb-1.2.1&auto=format&fit=crop&w=2000&q=80') center/cover no-repeat;
    text-align: center;
    color: #fff;
}

.hero-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(rgba(15, 23, 42, 0.8), rgba(15, 23, 42, 0.9));
}

.hero-content {
    position: relative;
    z-index: 1;
    max-width: 800px;
}

.hero h1 {
    font-size: 3.5rem;
    margin-bottom: 1rem;
    color: #fff;
}

.hero p {
    font-size: 1.25rem;
    margin-bottom: 2rem;
    color: #cbd5e1;
}

.hero-cta {
    display: flex;
    gap: 1rem;
    justify-content: center;
}

/* About Section */
.about-grid {
    display: grid;
    grid-template-columns: 3fr 2fr;
    gap: 3rem;
}

.about-text h3, .about-skills h3 {
    margin-bottom: 1.5rem;
    color: var(--text-main);
}

.skills-list {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
}

.skills-list li {
    background-color: var(--bg-light);
    border: 1px solid var(--border-color);
    padding: 0.5rem 1rem;
    border-radius: 9999px;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--secondary-color);
}

/* Projects Section */
.projects-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 2rem;
}

.project-card {
    background-color: var(--bg-main);
    border-radius: 0.5rem;
    overflow: hidden;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    transition: transform var(--transition-speed) ease;
    display: flex;
    flex-direction: column;
}

.project-card:hover {
    transform: translateY(-5px);
}

.project-image img {
    width: 100%;
    height: 200px;
    object-fit: cover;
}

.project-content {
    padding: 1.5rem;
    flex-grow: 1;
    display: flex;
    flex-direction: column;
}

.project-content h3 {
    margin-bottom: 0.75rem;
}

.project-content p {
    flex-grow: 1;
    font-size: 0.95rem;
}

.tech-stack {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 1.5rem;
    margin-top: 1rem;
}

.tech-stack span {
    font-size: 0.75rem;
    background-color: var(--bg-light);
    padding: 0.25rem 0.5rem;
    border-radius: 0.25rem;
    font-weight: 600;
    color: var(--primary-color);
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
}

.contact-form {
    background-color: var(--bg-main);
    padding: 2rem;
    border-radius: 0.5rem;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.form-group {
    margin-bottom: 1.5rem;
}

.form-group label {
    display: block;
    margin-bottom: 0.5rem;
    font-weight: 600;
    color: var(--text-main);
}

.form-group input,
.form-group textarea {
    width: 100%;
    padding: 0.75rem;
    border: 1px solid var(--border-color);
    border-radius: 0.375rem;
    font-family: inherit;
    font-size: 1rem;
    transition: border-color var(--transition-speed) ease;
}

.form-group input:focus,
.form-group textarea:focus {
    outline: none;
    border-color: var(--primary-color);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

/* Footer */
.site-footer {
    background-color: #0f172a;
    color: #94a3b8;
    padding: 3rem 0;
    text-align: center;
}

.footer-content {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 1.5rem;
}

.social-links {
    display: flex;
    gap: 1.5rem;
}

.social-links a {
    color: #f8fafc;
    font-weight: 600;
}

.social-links a:hover {
    color: var(--primary-color);
}

.copyright {
    font-size: 0.875rem;
    margin: 0;
}

/* Responsive Design */
@media (max-width: 768px) {
    .nav-container {
        flex-direction: column;
        justify-content: center;
        gap: 1rem;
        height: auto;
        padding: 1rem;
    }

    .nav-links {
        flex-wrap: wrap;
        justify-content: center;
        gap: 1rem;
    }

    .hero h1 {
        font-size: 2.5rem;
    }

    .hero-cta {
        flex-direction: column;
    }

    .about-grid {
        grid-template-columns: 1fr;
    }
}
```