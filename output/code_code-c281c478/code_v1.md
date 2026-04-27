**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>John Doe - Professional Developer Portfolio</title>
    <meta name="description" content="Portfolio of John Doe, a Senior Software Developer specializing in web applications and serverless architecture.">
    <link rel="stylesheet" href="styles.css">
    <!-- FontAwesome for Social Icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" integrity="sha512-iecdLmaskl7CVkqkXNQ/ZH/XLlvWZOJyj7Yy7tcenmpD1ypASozpmT/E0iPtmFIB46ZmdtAc9eNBvH0H/ZpiBw==" crossorigin="anonymous" referrerpolicy="no-referrer" />
</head>
<body>
    <header class="header">
        <div class="container header-container">
            <a href="#home" class="logo" aria-label="Home">JohnDoe.dev</a>
            <nav class="navbar" aria-label="Main Navigation">
                <ul class="nav-list">
                    <li><a href="#home" class="nav-link">Home</a></li>
                    <li><a href="#about" class="nav-link">About</a></li>
                    <li><a href="#projects" class="nav-link">Projects</a></li>
                    <li><a href="#contact" class="nav-link">Contact</a></li>
                </ul>
            </nav>
        </div>
    </header>

    <main>
        <!-- Hero Section -->
        <section id="home" class="hero" aria-label="Introduction">
            <div class="hero-overlay"></div>
            <div class="container hero-content">
                <h1 class="hero-title">Hi, I'm John Doe</h1>
                <p class="hero-subtitle">Senior Software Developer building accessible, high-performance web experiences.</p>
                <a href="#projects" class="btn btn-primary">View My Work</a>
            </div>
        </section>

        <!-- About Section -->
        <section id="about" class="about section" aria-labelledby="about-title">
            <div class="container">
                <h2 id="about-title" class="section-title">About Me</h2>
                <div class="about-grid">
                    <div class="about-text">
                        <h3>Professional Background</h3>
                        <p>I am a passionate software engineer with over 8 years of experience in designing and developing scalable web applications. My focus is on creating elegant, efficient, and accessible solutions that leverage serverless architectures and modern frontend paradigms.</p>
                        <p>Throughout my career, I have collaborated with cross-functional teams to deliver impactful products, always strictly adhering to web standards, performance optimization, and inclusive design principles.</p>
                    </div>
                    <div class="about-skills">
                        <h3>Key Skills</h3>
                        <ul class="skills-list">
                            <li class="skill-item">HTML5 & Semantic Web</li>
                            <li class="skill-item">CSS3 (Grid, Flexbox)</li>
                            <li class="skill-item">JavaScript (ES6+)</li>
                            <li class="skill-item">TypeScript</li>
                            <li class="skill-item">React & Next.js</li>
                            <li class="skill-item">Node.js & Serverless</li>
                            <li class="skill-item">Web Accessibility (WCAG 2.1 AA)</li>
                            <li class="skill-item">CI/CD & GitHub Actions</li>
                        </ul>
                    </div>
                </div>
            </div>
        </section>

        <!-- Projects Section -->
        <section id="projects" class="projects section bg-light" aria-labelledby="projects-title">
            <div class="container">
                <h2 id="projects-title" class="section-title">Featured Projects</h2>
                <div class="projects-grid">
                    <!-- Project 1 -->
                    <article class="project-card">
                        <div class="project-image-wrapper">
                            <img src="https://images.unsplash.com/photo-1551288049-bebda4e38f71?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80" alt="E-commerce Analytics Dashboard Interface" class="project-img" width="600" height="400" loading="lazy">
                        </div>
                        <div class="project-content">
                            <h3 class="project-title">Cloud Analytics Dashboard</h3>
                            <p class="project-description">A high-performance analytics dashboard for e-commerce platforms, providing real-time sales metrics and customer behavior insights.</p>
                            <div class="project-tech">
                                <span class="tech-tag">React</span>
                                <span class="tech-tag">TypeScript</span>
                                <span class="tech-tag">AWS Lambda</span>
                            </div>
                            <div class="project-links">
                                <a href="https://github.com" target="_blank" rel="noopener noreferrer" class="btn btn-outline" aria-label="GitHub Repository for Cloud Analytics Dashboard"><i class="fab fa-github"></i> Code</a>
                                <a href="https://example.com" target="_blank" rel="noopener noreferrer" class="btn btn-primary" aria-label="Live Demo for Cloud Analytics Dashboard"><i class="fas fa-external-link-alt"></i> Live Demo</a>
                            </div>
                        </div>
                    </article>

                    <!-- Project 2 -->
                    <article class="project-card">
                        <div class="project-image-wrapper">
                            <img src="https://images.unsplash.com/photo-1522542550221-31fd19575a2d?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80" alt="Task Management Application Interface" class="project-img" width="600" height="400" loading="lazy">
                        </div>
                        <div class="project-content">
                            <h3 class="project-title">TaskFlow Pro</h3>
                            <p class="project-description">An accessible, offline-first task management application tailored for remote teams. Implements PWA standards for seamless cross-device synchronization.</p>
                            <div class="project-tech">
                                <span class="tech-tag">HTML5</span>
                                <span class="tech-tag">CSS Grid</span>
                                <span class="tech-tag">Vanilla JS</span>
                            </div>
                            <div class="project-links">
                                <a href="https://github.com" target="_blank" rel="noopener noreferrer" class="btn btn-outline" aria-label="GitHub Repository for TaskFlow Pro"><i class="fab fa-github"></i> Code</a>
                                <a href="https://example.com" target="_blank" rel="noopener noreferrer" class="btn btn-primary" aria-label="Live Demo for TaskFlow Pro"><i class="fas fa-external-link-alt"></i> Live Demo</a>
                            </div>
                        </div>
                    </article>

                    <!-- Project 3 -->
                    <article class="project-card">
                        <div class="project-image-wrapper">
                            <img src="https://images.unsplash.com/photo-1498050108023-c5249f4df085?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80" alt="Code Editor and Terminal interface" class="project-img" width="600" height="400" loading="lazy">
                        </div>
                        <div class="project-content">
                            <h3 class="project-title">Serverless API Gateway</h3>
                            <p class="project-description">A robust middleware service routing thousands of requests per second with built-in rate limiting, implemented strictly using serverless functions.</p>
                            <div class="project-tech">
                                <span class="tech-tag">Node.js</span>
                                <span class="tech-tag">Express</span>
                                <span class="tech-tag">Netlify Functions</span>
                            </div>
                            <div class="project-links">
                                <a href="https://github.com" target="_blank" rel="noopener noreferrer" class="btn btn-outline" aria-label="GitHub Repository for Serverless API Gateway"><i class="fab fa-github"></i> Code</a>
                                <a href="https://example.com" target="_blank" rel="noopener noreferrer" class="btn btn-primary" aria-label="Live Documentation for Serverless API Gateway"><i class="fas fa-external-link-alt"></i> Docs</a>
                            </div>
                        </div>
                    </article>
                </div>
            </div>
        </section>

        <!-- Contact Section -->
        <section id="contact" class="contact section" aria-labelledby="contact-title">
            <div class="container">
                <h2 id="contact-title" class="section-title">Get In Touch</h2>
                <div class="contact-wrapper">
                    <div class="contact-info">
                        <h3>Let's Connect</h3>
                        <p>I'm currently open for new opportunities. Whether you have a question, a project proposal, or just want to say hi, I'll try my best to get back to you!</p>
                        <p>Alternatively, you can reach out via my social links below.</p>
                    </div>
                    <div class="contact-form-container">
                        <!-- Using Formspree endpoint as per HLD -->
                        <form action="https://formspree.io/f/xbjvqgqj" method="POST" class="contact-form">
                            <div class="form-group">
                                <label for="name">Name</label>
                                <input type="text" id="name" name="name" required placeholder="Jane Doe" autocomplete="name">
                            </div>
                            <div class="form-group">
                                <label for="email">Email</label>
                                <input type="email" id="email" name="_replyto" required placeholder="jane@example.com" autocomplete="email">
                            </div>
                            <div class="form-group">
                                <label for="message">Message</label>
                                <textarea id="message" name="message" rows="5" required placeholder="How can I help you?"></textarea>
                            </div>
                            <!-- Formspree anti-spam honeypot -->
                            <input type="text" name="_gotcha" style="display:none" tabindex="-1" autocomplete="off">
                            <button type="submit" class="btn btn-primary btn-block">Send Message</button>
                        </form>
                    </div>
                </div>
            </div>
        </section>
    </main>

    <footer class="footer">
        <div class="container footer-container">
            <div class="social-links" aria-label="Social Media Links">
                <a href="https://github.com" target="_blank" rel="noopener noreferrer" aria-label="GitHub Profile"><i class="fab fa-github"></i></a>
                <a href="https://linkedin.com" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn Profile"><i class="fab fa-linkedin-in"></i></a>
                <a href="https://twitter.com" target="_blank" rel="noopener noreferrer" aria-label="Twitter Profile"><i class="fab fa-twitter"></i></a>
            </div>
            <p class="copyright">&copy; 2023 John Doe. All rights reserved.</p>
        </div>
    </footer>
</body>
</html>
```

**styles.css**
```css
/* Custom Properties for Consistent Theme */
:root {
    --primary-color: #2563eb;
    --primary-hover: #1d4ed8;
    --text-main: #1f2937;
    --text-muted: #4b5563;
    --bg-main: #ffffff;
    --bg-light: #f3f4f6;
    --bg-dark: #111827;
    --white: #ffffff;
    --border-color: #e5e7eb;
    
    --font-sans: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif;
    
    --transition-speed: 0.3s;
    --border-radius: 8px;
    --box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
}

/* Reset & Base Styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

html {
    scroll-behavior: smooth;
    font-size: 16px;
}

body {
    font-family: var(--font-sans);
    line-height: 1.6;
    color: var(--text-main);
    background-color: var(--bg-main);
}

a {
    text-decoration: none;
    color: var(--primary-color);
    transition: color var(--transition-speed) ease;
}

img {
    max-width: 100%;
    height: auto;
    display: block;
}

ul {
    list-style: none;
}

/* Utility Classes */
.container {
    width: 90%;
    max-width: 1200px;
    margin: 0 auto;
}

.section {
    padding: 5rem 0;
}

.section-title {
    font-size: 2.5rem;
    margin-bottom: 3rem;
    text-align: center;
    color: var(--text-main);
    position: relative;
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

.btn {
    display: inline-block;
    padding: 0.75rem 1.5rem;
    border-radius: var(--border-radius);
    font-weight: 600;
    text-align: center;
    cursor: pointer;
    transition: all var(--transition-speed) ease;
    border: 2px solid transparent;
}

.btn-primary {
    background-color: var(--primary-color);
    color: var(--white);
}

.btn-primary:hover, .btn-primary:focus {
    background-color: var(--primary-hover);
    color: var(--white);
}

.btn-outline {
    background-color: transparent;
    color: var(--text-main);
    border-color: var(--border-color);
}

.btn-outline:hover, .btn-outline:focus {
    border-color: var(--primary-hover);
    color: var(--primary-hover);
}

.btn-block {
    display: block;
    width: 100%;
}

/* Navigation */
.header {
    background-color: var(--white);
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    position: sticky;
    top: 0;
    z-index: 1000;
}

.header-container {
    display: flex;
    justify-content: space-between;
    align-items: center;
    height: 70px;
}

.logo {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--text-main);
}

.nav-list {
    display: flex;
    gap: 2rem;
}

.nav-link {
    color: var(--text-muted);
    font-weight: 500;
}

.nav-link:hover, .nav-link:focus {
    color: var(--primary-color);
}

/* Hero Section */
.hero {
    height: calc(100vh - 70px);
    min-height: 500px;
    background-image: url('https://images.unsplash.com/photo-1517694712202-14dd9538aa97?ixlib=rb-4.0.3&auto=format&fit=crop&w=1920&q=80');
    background-size: cover;
    background-position: center;
    position: relative;
    display: flex;
    align-items: center;
}

.hero-overlay {
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    background: rgba(17, 24, 39, 0.7);
    z-index: 1;
}

.hero-content {
    position: relative;
    z-index: 2;
    text-align: center;
    color: var(--white);
    max-width: 800px;
}

.hero-title {
    font-size: 3.5rem;
    font-weight: 800;
    margin-bottom: 1rem;
    line-height: 1.2;
}

.hero-subtitle {
    font-size: 1.25rem;
    margin-bottom: 2rem;
    color: #d1d5db;
}

/* About Section */
.about-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 3rem;
}

@media (min-width: 768px) {
    .about-grid {
        grid-template-columns: 3fr 2fr;
    }
}

.about-text h3, .about-skills h3 {
    margin-bottom: 1rem;
    font-size: 1.5rem;
}

.about-text p {
    margin-bottom: 1rem;
    color: var(--text-muted);
}

.skills-list {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
}

.skill-item {
    background-color: var(--bg-light);
    color: var(--text-main);
    padding: 0.5rem 1rem;
    border-radius: 9999px;
    font-size: 0.875rem;
    font-weight: 500;
    border: 1px solid var(--border-color);
}

/* Projects Section */
.projects-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 2rem;
}

@media (min-width: 768px) {
    .projects-grid {
        grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    }
}

.project-card {
    background-color: var(--white);
    border-radius: var(--border-radius);
    overflow: hidden;
    box-shadow: var(--box-shadow);
    transition: transform var(--transition-speed) ease;
    display: flex;
    flex-direction: column;
}

.project-card:hover {
    transform: translateY(-5px);
}

.project-image-wrapper {
    width: 100%;
    height: 200px;
    overflow: hidden;
}

.project-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform 0.5s ease;
}

.project-card:hover .project-img {
    transform: scale(1.05);
}

.project-content {
    padding: 1.5rem;
    display: flex;
    flex-direction: column;
    flex-grow: 1;
}

.project-title {
    font-size: 1.25rem;
    margin-bottom: 0.5rem;
}

.project-description {
    color: var(--text-muted);
    font-size: 0.95rem;
    margin-bottom: 1.5rem;
    flex-grow: 1;
}

.project-tech {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 1.5rem;
}

.tech-tag {
    font-size: 0.75rem;
    background-color: var(--bg-light);
    color: var(--text-muted);
    padding: 0.25rem 0.5rem;
    border-radius: 4px;
}

.project-links {
    display: flex;
    gap: 1rem;
}

.project-links .btn {
    flex: 1;
    padding: 0.5rem;
    font-size: 0.875rem;
}

/* Contact Section */
.contact-wrapper {
    display: grid;
    grid-template-columns: 1fr;
    gap: 3rem;
}

@media (min-width: 768px) {
    .contact-wrapper {
        grid-template-columns: 1fr 1fr;
    }
}

.contact-info h3 {
    margin-bottom: 1rem;
    font-size: 1.5rem;
}

.contact-info p {
    color: var(--text-muted);
    margin-bottom: 1rem;
}

.contact-form {
    background-color: var(--white);
    padding: 2rem;
    border-radius: var(--border-radius);
    box-shadow: var(--box-shadow);
    border: 1px solid var(--border-color);
}

.form-group {
    margin-bottom: 1.5rem;
}

.form-group label {
    display: block;
    margin-bottom: 0.5rem;
    font-weight: 500;
    color: var(--text-main);
}

.form-group input,
.form-group textarea {
    width: 100%;
    padding: 0.75rem;
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius);
    font-family: inherit;
    font-size: 1rem;
    transition: border-color var(--transition-speed);
}

.form-group input:focus,
.form-group textarea:focus {
    outline: none;
    border-color: var(--primary-color);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

/* Footer */
.footer {
    background-color: var(--bg-dark);
    color: var(--white);
    padding: 3rem 0;
    text-align: center;
}

.social-links {
    display: flex;
    justify-content: center;
    gap: 1.5rem;
    margin-bottom: 1.5rem;
}

.social-links a {
    color: rgba(255, 255, 255, 0.7);
    font-size: 1.5rem;
    transition: color var(--transition-speed);
}

.social-links a:hover, .social-links a:focus {
    color: var(--white);
}

.copyright {
    color: rgba(255, 255, 255, 0.5);
    font-size: 0.875rem;
}

/* Responsive Overrides */
@media (max-width: 767px) {
    .nav-list {
        display: none; /* In a real app, implement a hamburger menu here */
    }
    
    .hero-title {
        font-size: 2.5rem;
    }
    
    .section {
        padding: 3rem 0;
    }
}
```

**package.json**
```json
{
  "name": "developer-portfolio",
  "version": "1.0.0",
  "description": "Static HTML/CSS Developer Portfolio Serverless deployment ready.",
  "main": "index.html",
  "scripts": {
    "start": "serve .",
    "lint": "npx markuplint index.html && npx stylelint styles.css"
  },
  "dependencies": {
    "serve": "^14.2.0"
  },
  "devDependencies": {
    "markuplint": "^3.12.0",
    "stylelint": "^15.10.1",
    "stylelint-config-standard": "^34.0.0"
  }
}
```