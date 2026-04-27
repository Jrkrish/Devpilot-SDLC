**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Professional Portfolio</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <nav>
        <ul>
            <li><a href="#home">Home</a></li>
            <li><a href="#about">About</a></li>
            <li><a href="#projects">Projects</a></li>
            <li><a href="#contact">Contact</a></li>
        </ul>
    </nav>
    <section id="home">
        <h1>Welcome to my portfolio!</h1>
        <img src="hero.jpg" alt="Hero Image">
    </section>
    <section id="about">
        <h2>About me</h2>
        <p>I'm a professional web developer with a passion for creating responsive and accessible websites.</p>
    </section>
    <section id="projects">
        <h2>My projects</h2>
        <div class="project-cards">
            <div class="project-card">
                <h3>Project 1</h3>
                <img src="project1.jpg" alt="Project 1 Image">
                <p>This is a brief description of project 1.</p>
                <a href="https://github.com/project1">View on GitHub</a>
            </div>
            <div class="project-card">
                <h3>Project 2</h3>
                <img src="project2.jpg" alt="Project 2 Image">
                <p>This is a brief description of project 2.</p>
                <a href="https://github.com/project2">View on GitHub</a>
            </div>
            <div class="project-card">
                <h3>Project 3</h3>
                <img src="project3.jpg" alt="Project 3 Image">
                <p>This is a brief description of project 3.</p>
                <a href="https://github.com/project3">View on GitHub</a>
            </div>
        </div>
    </section>
    <section id="contact">
        <h2>Get in touch</h2>
        <form>
            <label for="name">Name:</label>
            <input type="text" id="name" name="name"><br><br>
            <label for="email">Email:</label>
            <input type="email" id="email" name="email"><br><br>
            <label for="message">Message:</label>
            <textarea id="message" name="message"></textarea><br><br>
            <input type="submit" value="Send">
        </form>
    </section>
    <footer>
        <p>&copy; 2024 My Portfolio</p>
        <ul>
            <li><a href="https://github.com">GitHub</a></li>
            <li><a href="https://linkedin.com">LinkedIn</a></li>
            <li><a href="https://twitter.com">Twitter</a></li>
        </ul>
    </footer>
    <script src="script.js"></script>
</body>
</html>
```

**style.css**
```css
body {
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 0;
}

nav {
    background-color: #333;
    color: #fff;
    padding: 1em;
    text-align: center;
}

nav ul {
    list-style: none;
    margin: 0;
    padding: 0;
}

nav li {
    display: inline-block;
    margin-right: 20px;
}

nav a {
    color: #fff;
    text-decoration: none;
}

nav a:hover {
    color: #ccc;
}

#home {
    background-image: url("hero.jpg");
    background-size: cover;
    height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    color: #fff;
}

#about {
    padding: 2em;
}

#projects {
    padding: 2em;
}

.project-cards {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
}

.project-card {
    margin: 20px;
    width: 200px;
    background-color: #f7f7f7;
    padding: 20px;
    border: 1px solid #ddd;
    border-radius: 10px;
    box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
}

.project-card img {
    width: 100%;
    height: 150px;
    object-fit: cover;
    border-radius: 10px 10px 0 0;
}

#contact {
    padding: 2em;
}

form {
    max-width: 500px;
    margin: 40px auto;
    padding: 20px;
    background-color: #f7f7f7;
    border: 1px solid #ddd;
    border-radius: 10px;
    box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
}

label {
    display: block;
    margin-bottom: 10px;
}

input, textarea {
    width: 100%;
    padding: 10px;
    margin-bottom: 20px;
    border: 1px solid #ccc;
}

input[type="submit"] {
    background-color: #333;
    color: #fff;
    padding: 10px 20px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
}

input[type="submit"]:hover {
    background-color: #444;
}

footer {
    background-color: #333;
    color: #fff;
    padding: 1em;
    text-align: center;
    clear: both;
}

footer ul {
    list-style: none;
    margin: 0;
    padding: 0;
}

footer li {
    display: inline-block;
    margin-right: 20px;
}

footer a {
    color: #fff;
    text-decoration: none;
}

footer a:hover {
    color: #ccc;
}
```

**script.js**
```javascript
// Add event listener to the contact form submit button
document.querySelector('input[type="submit"]').addEventListener('click', (e) => {
    e.preventDefault();
    const name = document.querySelector('input[name="name"]').value;
    const email = document.querySelector('input[name="email"]').value;
    const message = document.querySelector('textarea[name="message"]').value;
    // Send the form data to the server or handle it locally
    console.log(`Name: ${name}, Email: ${email}, Message: ${message}`);
});
```

**package.json**
```json
{
    "name": "professional-portfolio",
    "version": "1.0.0",
    "description": "A professional portfolio website",
    "main": "index.html",
    "scripts": {
        "start": "live-server"
    },
    "keywords": [],
    "author": "",
    "license": "ISC",
    "dependencies": {
        "live-server": "^1.2.1"
    }
}
```