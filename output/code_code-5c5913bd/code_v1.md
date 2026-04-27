**package.json**
```json
{
  "name": "jk-manufacturing-contacts",
  "version": "1.0.0",
  "dependencies": {
    "express": "4.17.1",
    "nodemailer": "6.7.2",
    "googlemaps": "4.1.1",
    "axios": "0.27.2"
  },
  "scripts": {
    "start": "node index.js"
  }
}
```

**index.js**
```javascript
const express = require('express');
const nodemailer = require('nodemailer');
const googleMaps = require('googlemaps');
const axios = require('axios');

const app = express();
const port = 8080;

app.use(express.json());
app.use(express.urlencoded({ extended: true }));

app.get('/', (req, res) => {
  res.sendFile(__dirname + '/index.html');
});

app.post('/submit-inquiry', (req, res) => {
  const { name, email, phone, subject, message } = req.body;
  const transporter = nodemailer.createTransport({
    host: 'smtp.gmail.com',
    port: 587,
    secure: false,
    auth: {
      user: 'your-email@gmail.com',
      pass: 'your-password'
    }
  });

  const mailOptions = {
    from: email,
    to: 'your-email@gmail.com',
    subject: subject,
    text: `Name: ${name}\nEmail: ${email}\nPhone: ${phone}\nMessage: ${message}`
  };

  transporter.sendMail(mailOptions, (error, info) => {
    if (error) {
      console.log(error);
      res.status(500).send('Error sending email');
    } else {
      console.log('Email sent: ' + info.response);
      res.send('Inquiry submitted successfully');
    }
  });
});

app.get('/get-directions', (req, res) => {
  const origin = req.query.origin;
  const destination = req.query.destination;
  const apikey = 'YOUR_GOOGLE_MAPS_API_KEY';
  const url = `https://maps.googleapis.com/maps/api/directions/json?origin=${origin}&destination=${destination}&key=${apikey}`;

  axios.get(url)
    .then(response => {
      const directions = response.data;
      res.json(directions);
    })
    .catch(error => {
      console.log(error);
      res.status(500).send('Error getting directions');
    });
});

app.listen(port, () => {
  console.log(`Server started on port ${port}`);
});
```

**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>JK Manufacturing Contacts</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header>
    <nav>
      <ul>
        <li><a href="#">Home</a></li>
        <li><a href="#">Contacts</a></li>
      </ul>
    </nav>
  </header>
  <main>
    <section id="contact-info">
      <h2>Contact Information</h2>
      <p>Email: <a href="mailto:info@jkmanufacturing.com">info@jkmanufacturing.com</a></p>
      <p>Phone: <a href="tel:123-456-7890">123-456-7890</a></p>
      <p>Address: 123 Main St, Anytown, USA</p>
    </section>
    <section id="contact-form">
      <h2>Submit an Inquiry</h2>
      <form id="inquiry-form">
        <label for="name">Name:</label>
        <input type="text" id="name" name="name" required>
        <label for="email">Email:</label>
        <input type="email" id="email" name="email" required>
        <label for="phone">Phone:</label>
        <input type="tel" id="phone" name="phone" required>
        <label for="subject">Subject:</label>
        <input type="text" id="subject" name="subject" required>
        <label for="message">Message:</label>
        <textarea id="message" name="message" required></textarea>
        <button type="submit">Submit</button>
      </form>
    </section>
    <section id="location-map">
      <h2>Location Map</h2>
      <div id="map"></div>
      <button id="get-directions">Get Directions</button>
    </section>
  </main>
  <script src="script.js"></script>
</body>
</html>
```

**script.js**
```javascript
const form = document.getElementById('inquiry-form');
const getDirectionsButton = document.getElementById('get-directions');

form.addEventListener('submit', (e) => {
  e.preventDefault();
  const formData = new FormData(form);
  fetch('/submit-inquiry', {
    method: 'POST',
    body: formData
  })
    .then(response => response.text())
    .then(message => console.log(message))
    .catch(error => console.log(error));
});

getDirectionsButton.addEventListener('click', () => {
  const origin = 'Anytown, USA';
  const destination = '123 Main St, Anytown, USA';
  const url = `/get-directions?origin=${origin}&destination=${destination}`;
  fetch(url)
    .then(response => response.json())
    .then(directions => console.log(directions))
    .catch(error => console.log(error));
});
```

**styles.css**
```css
body {
  font-family: Arial, sans-serif;
  margin: 0;
  padding: 0;
}

header {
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

main {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 2em;
}

section {
  background-color: #f7f7f7;
  padding: 1em;
  margin-bottom: 20px;
  box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
}

h2 {
  margin-top: 0;
}

#contact-info {
  text-align: center;
}

#contact-form {
  text-align: center;
}

#location-map {
  text-align: center;
}

#map {
  width: 100%;
  height: 400px;
  border: 1px solid #ccc;
}

#get-directions {
  background-color: #333;
  color: #fff;
  border: none;
  padding: 10px 20px;
  font-size: 16px;
  cursor: pointer;
}

#get-directions:hover {
  background-color: #444;
}
```