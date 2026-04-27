**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Professional Portfolio</title>
    <meta name="description" content="Professional portfolio showcasing projects, skills, and background.">
    <link rel="stylesheet" href="styles.css">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <header>
        <nav class="navbar">
            <div class="logo">Portfolio</div>
            <ul class="nav-links">
                <li><a href="#home">Home</a></li>
                <li><a href="#about">About</a></li>
                <li><a href="#projects">Projects</a></li>
                <li><a href="#contact">Contact</a></li>
            </ul>
        </nav>
    </header>

    <main>
        <section id="home" class="hero">
            <div class="hero-content">
                <h1>Welcome to My Portfolio</h1>
                <p>Senior Software Developer crafting elegant digital solutions.</p>
                <a href="#projects" class="btn">View My Work</a>
            </div>
        </section>

        <section id="about" class="about">
            <div class="section-container">
                <h2>About Me</h2>
                <div class="about-content">
                    <div class="about-text">
                        <p>I am a passionate software developer with a strong background in building scalable web applications. I specialize in front-end and back-end technologies, creating seamless user experiences and robust architectures.</p>
                        <h3>Skills</h3>
                        <ul class="skills-list">
                            <li>HTML5 / CSS3</li>
                            <li>JavaScript / TypeScript</li>
                            <li>React / Vue.js</li>
                            <li>Node.js / Python</li>
                            <li>SQL / NoSQL Databases</li>
                            <li>Git / CI/CD</li>
                        </ul>
                    </div>
                </div>
            </div>
        </section>

        <section id="projects" class="projects">
            <div class="section-container">
                <h2>My Projects</h2>
                <div class="projects-grid">
                    <!-- Project 1 -->
                    <article class="project-card">
                        <img src="https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&fit=crop&w=600&q=80" alt="E-Commerce Platform Thumbnail" class="project-img">
                        <div class="project-info">
                            <h3>E-Commerce Platform</h3>
                            <p>A full-stack e-commerce solution with real-time inventory management and secure payment processing.</p>
                            <div class="tech-stack">
                                <span>React</span>
                                <span>Node.js</span>
                                <span>MongoDB</span>
                            </div>
                            <div class="project-links">
                                <a href="#" class="btn-sm"><i class="fab fa-github"></i> GitHub</a>
                                <a href="#" class="btn-sm btn-outline"><i class="fas fa-external-link-alt"></i> Live Demo</a>
                            </div>
                        </div>
                    </article>

                    <!-- Project 2 -->
                    <article class="project-card">
                        <img src="https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=600&q=80" alt="Data Analytics Dashboard Thumbnail" class="project-img">
                        <div class="project-info">
                            <h3>Data Analytics Dashboard</h3>
                            <p>Interactive dashboard for visualizing complex business metrics with customizable widgets.</p>
                            <div class="tech-stack">
                                <span>Vue.js</span>
                                <span>Python</span>
                                <span>PostgreSQL</span>
                            </div>
                            <div class="project-links">
                                <a href="#" class="btn-sm"><i class="fab fa-github"></i> GitHub</a>
                                <a href="#" class="btn-sm btn-outline"><i class="fas fa-external-link-alt"></i> Live Demo</a>
                            </div>
                        </div>
                    </article>

                    <!-- Project 3 -->
                    <article class="project-card">
                        <img src="https://images.unsplash.com/photo-1526498460520-4c246339dccb?auto=format&fit=crop&w=600&q=80" alt="Task Management App Thumbnail" class="project-img">
                        <div class="project-info">
                            <h3>Task Management App</h3>
                            <p>A collaborative project management tool featuring drag-and-drop boards and real-time updates.</p>
                            <div class="tech-stack">
                                <span>TypeScript</span>
                                <span>React</span>
                                <span>Firebase</span>
                            </div>
                            <div class="project-links">
                                <a href="#" class="btn-sm"><i class="fab fa-github"></i> GitHub</a>
                                <a href="#" class="btn-sm btn-outline"><i class="fas fa-external-link-alt"></i> Live Demo</a>
                            </div>
                        </div>
                    </article>
                </div>
            </div>
        </section>

        <section id="contact" class="contact">
            <div class="section-container">
                <h2>Get in Touch</h2>
                <form class="contact-form" action="#" method="POST" onsubmit="event.preventDefault(); alert('Message sent successfully!');">
                    <div class="form-group">
                        <label for="name">Name</label>
                        <input type="text" id="name" name="name" required placeholder="Your Name">
                    </div>
                    <div class="form-group">
                        <label for="email">Email</label>
                        <input type="email" id="email" name="email" required placeholder="your.email@example.com">
                    </div>
                    <div class="form-group">
                        <label for="message">Message</label>
                        <textarea id="message" name="message" rows="5" required placeholder="Your message here..."></textarea>
                    </div>
                    <button type="submit" class="btn">Send Message</button>
                </form>
            </div>
        </section>
    </main>

    <footer>
        <div class="footer-content">
            <div class="social-links">
                <a href="#" aria-label="LinkedIn"><i class="fab fa-linkedin"></i></a>
                <a href="#" aria-label="GitHub"><i class="fab fa-github"></i></a>
                <a href="#" aria-label="Twitter"><i class="fab fa-twitter"></i></a>
            </div>
            <p>&copy; 2024 Professional Portfolio. All rights reserved.</p>
        </div>
    </footer>
</body>
</html>
```

**styles.css**
```css
:root {
    --primary-color: #2563eb;
    --primary-hover: #1d4ed8;
    --text-main: #1f2937;
    --text-muted: #6b7280;
    --bg-main: #ffffff;
    --bg-secondary: #f3f4f6;
    --border-color: #e5e7eb;
    --font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
}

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
    line-height: 1.6;
    background-color: var(--bg-main);
}

/* Typography elements */
h1, h2, h3 {
    margin-bottom: 1rem;
    color: var(--text-main);
}

h2 {
    text-align: center;
    font-size: 2.5rem;
    margin-bottom: 3rem;
}

p {
    margin-bottom: 1rem;
    color: var(--text-muted);
}

/* Layout containers */
.section-container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 5rem 2rem;
}

/* Navbar */
header {
    position: fixed;
    top: 0;
    width: 100%;
    background-color: var(--bg-main);
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    z-index: 1000;
}

.navbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1.5rem 2rem;
    max-width: 1200px;
    margin: 0 auto;
}

.logo {
    font-size: 1.5rem;
    font-weight: bold;
    color: var(--primary-color);
}

.nav-links {
    list-style: none;
    display: flex;
    gap: 2rem;
}

.nav-links a {
    text-decoration: none;
    color: var(--text-main);
    font-weight: 500;
    transition: color 0.3s;
}

.nav-links a:hover {
    color: var(--primary-color);
}

/* Buttons */
.btn {
    display: inline-block;
    padding: 0.8rem 1.5rem;
    background-color: var(--primary-color);
    color: white;
    text-decoration: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 600;
    transition: background-color 0.3s;
}

.btn:hover {
    background-color: var(--primary-hover);
}

.btn-sm {
    padding: 0.5rem 1rem;
    font-size: 0.875rem;
    text-decoration: none;
    border-radius: 4px;
    background-color: var(--bg-secondary);
    color: var(--text-main);
    transition: all 0.3s;
}

.btn-sm:hover {
    background-color: var(--border-color);
}

/* Hero Section */
.hero {
    height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    background: linear-gradient(rgba(31, 41, 55, 0.7), rgba(31, 41, 55, 0.7)), url('https://images.unsplash.com/photo-1517694712202-14dd9538aa97?auto=format&fit=crop&w=1920&q=80') center/cover no-repeat;
    color: white;
    padding: 0 2rem;
}

.hero h1 {
    color: white;
    font-size: 3.5rem;
    margin-bottom: 1rem;
}

.hero p {
    color: #f3f4f6;
    font-size: 1.25rem;
    margin-bottom: 2rem;
}

/* About Section */
.about {
    background-color: var(--bg-secondary);
}

.about-content {
    max-width: 800px;
    margin: 0 auto;
    text-align: center;
}

.skills-list {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 1rem;
    margin-top: 1.5rem;
}

.skills-list li {
    background-color: var(--bg-main);
    padding: 0.5rem 1.5rem;
    border-radius: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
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
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    transition: transform 0.3s, box-shadow 0.3s;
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

.tech-stack {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin: 1rem 0;
}

.tech-stack span {
    font-size: 0.75rem;
    padding: 0.25rem 0.75rem;
    background-color: var(--bg-secondary);
    color: var(--text-main);
    border-radius: 4px;
}

.project-links {
    display: flex;
    gap: 1rem;
    margin-top: 1.5rem;
}

/* Contact Section */
.contact {
    background-color: var(--bg-secondary);
}

.contact-form {
    max-width: 600px;
    margin: 0 auto;
    background: var(--bg-main);
    padding: 2rem;
    border-radius: 8px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.05);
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
    border: 1px solid var(--border-color);
    border-radius: 4px;
    font-family: var(--font-family);
}

.form-group input:focus,
.form-group textarea:focus {
    outline: none;
    border-color: var(--primary-color);
    box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.2);
}

/* Footer */
footer {
    background-color: #1f2937;
    color: white;
    text-align: center;
    padding: 3rem 2rem;
}

.social-links {
    margin-bottom: 1.5rem;
}

.social-links a {
    color: white;
    font-size: 1.5rem;
    margin: 0 1rem;
    transition: color 0.3s;
}

.social-links a:hover {
    color: var(--primary-color);
}

footer p {
    color: #9ca3af;
    margin: 0;
}

/* Responsive Design */
@media screen and (max-width: 768px) {
    .nav-links {
        display: none; /* A real app would have a hamburger menu here */
    }
    
    .hero h1 {
        font-size: 2.5rem;
    }
    
    .section-container {
        padding: 3rem 1.5rem;
    }
}
```