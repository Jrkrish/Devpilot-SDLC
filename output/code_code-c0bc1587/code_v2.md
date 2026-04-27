## Project Overview
The project is a microservices-based application with four main services: Contact Form Service, Customer Inquiry Service, Location Map Service, and Security Service. The application uses Node.js with Express.js for backend API development, MySQL for storing customer inquiries and contact information, Redis for caching frequently accessed data, and RabbitMQ for handling email notifications and customer inquiries.

## Project Structure
```markdown
project/
config/
database.js
environment.js
index.js
contact-form-service/
models/
ContactForm.js
index.js
routes/
contactForm.js
index.js
services/
ContactFormService.js
index.js
app.js
customer-inquiry-service/
models/
CustomerInquiry.js
index.js
routes/
customerInquiry.js
index.js
services/
CustomerInquiryService.js
index.js
app.js
location-map-service/
models/
LocationMap.js
index.js
routes/
locationMap.js
index.js
services/
LocationMapService.js
index.js
app.js
security-service/
models/
Security.js
index.js
routes/
security.js
index.js
services/
SecurityService.js
index.js
app.js
package.json
README.md
```

## Core Implementation Files

### Contact Form Service
#### `contact-form-service/models/ContactForm.js`
```javascript
// contact-form-service/models/ContactForm.js
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const contactFormSchema = new Schema({
  name: {
    type: String,
    required: true
  },
  email: {
    type: String,
    required: true,
    validate: {
      validator: (email) => {
        const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
        return emailRegex.test(email);
      },
      message: 'Invalid email format'
    }
  },
  phoneNumber: {
    type: String,
    required: true,
    validate: {
      validator: (phoneNumber) => {
        const phoneNumberRegex = /^\(?([0-9]{3})\)?[-. ]?([0-9]{3})[-. ]?([0-9]{4})$/;
        return phoneNumberRegex.test(phoneNumber);
      },
      message: 'Invalid phone number format'
    }
  },
  message: {
    type: String,
    required: true
  }
});

module.exports = mongoose.model('ContactForm', contactFormSchema);
```

#### `contact-form-service/routes/contactForm.js`
```javascript
// contact-form-service/routes/contactForm.js
const express = require('express');
const router = express.Router();
const ContactFormService = require('../services/ContactFormService');
const SecurityService = require('../../security-service/services/SecurityService');

router.post('/', async (req, res) => {
  try {
    const securityService = new SecurityService();
    const captcha = req.body.captcha;
    const isValidCaptcha = await securityService.validateCaptcha(captcha);
    if (!isValidCaptcha) {
      return res.status(400).json({ message: 'Invalid CAPTCHA' });
    }

    const contactFormService = new ContactFormService();
    const result = await contactFormService.submitContactForm(req.body);
    res.status(201).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

module.exports = router;
```

#### `contact-form-service/services/ContactFormService.js`
```javascript
// contact-form-service/services/ContactFormService.js
const ContactForm = require('../models/ContactForm');
const nodemailer = require('nodemailer');
const CustomerInquiryService = require('../../customer-inquiry-service/services/CustomerInquiryService');

class ContactFormService {
  async submitContactForm(contactForm) {
    try {
      const contactFormModel = new ContactForm(contactForm);
      await contactFormModel.save();

      const customerInquiryService = new CustomerInquiryService();
      await customerInquiryService.createCustomerInquiry(contactForm);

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
        from: 'your-email@gmail.com',
        to: 'recipient-email@gmail.com',
        subject: 'Contact Form Submission',
        text: `Name: ${contactForm.name}\nEmail: ${contactForm.email}\nPhone Number: ${contactForm.phoneNumber}\nMessage: ${contactForm.message}`
      };

      await transporter.sendMail(mailOptions);

      return { message: 'Contact form submitted successfully' };
    } catch (error) {
      console.error(error);
      throw error;
    }
  }
}

module.exports = ContactFormService;
```

### Customer Inquiry Service
#### `customer-inquiry-service/models/CustomerInquiry.js`
```javascript
// customer-inquiry-service/models/CustomerInquiry.js
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const customerInquirySchema = new Schema({
  name: {
    type: String,
    required: true
  },
  email: {
    type: String,
    required: true
  },
  phoneNumber: {
    type: String,
    required: true
  },
  message: {
    type: String,
    required: true
  },
  response: {
    type: String
  }
});

module.exports = mongoose.model('CustomerInquiry', customerInquirySchema);
```

#### `customer-inquiry-service/routes/customerInquiry.js`
```javascript
// customer-inquiry-service/routes/customerInquiry.js
const express = require('express');
const router = express.Router();
const CustomerInquiryService = require('../services/CustomerInquiryService');

router.get('/', async (req, res) => {
  try {
    const customerInquiryService = new CustomerInquiryService();
    const result = await customerInquiryService.getCustomerInquiries();
    res.status(200).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

router.post('/', async (req, res) => {
  try {
    const customerInquiryService = new CustomerInquiryService();
    const result = await customerInquiryService.createCustomerInquiry(req.body);
    res.status(201).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

router.put('/:id', async (req, res) => {
  try {
    const customerInquiryService = new CustomerInquiryService();
    const result = await customerInquiryService.respondToCustomerInquiry(req.params.id, req.body);
    res.status(200).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

module.exports = router;
```

#### `customer-inquiry-service/services/CustomerInquiryService.js`
```javascript
// customer-inquiry-service/services/CustomerInquiryService.js
const CustomerInquiry = require('../models/CustomerInquiry');

class CustomerInquiryService {
  async getCustomerInquiries() {
    try {
      const customerInquiries = await CustomerInquiry.find();
      return customerInquiries;
    } catch (error) {
      console.error(error);
      throw error;
    }
  }

  async createCustomerInquiry(customerInquiry) {
    try {
      const customerInquiryModel = new CustomerInquiry(customerInquiry);
      await customerInquiryModel.save();
      return customerInquiryModel;
    } catch (error) {
      console.error(error);
      throw error;
    }
  }

  async respondToCustomerInquiry(id, response) {
    try {
      const customerInquiry = await CustomerInquiry.findByIdAndUpdate(id, { response }, { new: true });
      return customerInquiry;
    } catch (error) {
      console.error(error);
      throw error;
    }
  }
}

module.exports = CustomerInquiryService;
```

### Location Map Service
#### `location-map-service/models/LocationMap.js`
```javascript
// location-map-service/models/LocationMap.js
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const locationMapSchema = new Schema({
  officeAddress: {
    type: String,
    required: true
  },
  latitude: {
    type: Number,
    required: true
  },
  longitude: {
    type: Number,
    required: true
  }
});

module.exports = mongoose.model('LocationMap', locationMapSchema);
```

#### `location-map-service/routes/locationMap.js`
```javascript
// location-map-service/routes/locationMap.js
const express = require('express');
const router = express.Router();
const LocationMapService = require('../services/LocationMapService');

router.get('/', async (req, res) => {
  try {
    const locationMapService = new LocationMapService();
    const result = await locationMapService.getLocationMap();
    res.status(200).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

module.exports = router;
```

#### `location-map-service/services/LocationMapService.js`
```javascript
// location-map-service/services/LocationMapService.js
const LocationMap = require('../models/LocationMap');

class LocationMapService {
  async getLocationMap() {
    try {
      const locationMap = await LocationMap.findOne();
      return locationMap;
    } catch (error) {
      console.error(error);
      throw error;
    }
  }
}

module.exports = LocationMapService;
```

### Security Service
#### `security-service/models/Security.js`
```javascript
// security-service/models/Security.js
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const securitySchema = new Schema({
  captcha: {
    type: String,
    required: true
  }
});

module.exports = mongoose.model('Security', securitySchema);
```

#### `security-service/routes/security.js`
```javascript
// security-service/routes/security.js
const express = require('express');
const router = express.Router();
const SecurityService = require('../services/SecurityService');

router.post('/captcha', async (req, res) => {
  try {
    const securityService = new SecurityService();
    const result = await securityService.generateCaptcha();
    res.status(201).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

router.post('/validate-captcha', async (req, res) => {
  try {
    const securityService = new SecurityService();
    const isValid = await securityService.validateCaptcha(req.body.captcha);
    res.status(200).json({ valid: isValid });
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});

module.exports = router;
```

#### `security-service/services/SecurityService.js`
```javascript
// security-service/services/SecurityService.js
const Security = require('../models/Security');
const crypto = require('crypto');

class SecurityService {
  async generateCaptcha() {
    try {
      const captcha = crypto.randomBytes(6).toString('hex');
      const securityModel = new Security({ captcha });
      await securityModel.save();
      return { captcha };
    } catch (error) {
      console.error(error);
      throw error;
    }
  }

  async validateCaptcha(captcha) {
    try {
      const securityModel = await Security.findOne({ captcha });
      return !!securityModel;
    } catch (error) {
      console.error(error);
      throw error;
    }
  }
}

module.exports = SecurityService;
```

## Database & Data Layer
#### `config/database.js`
```javascript
// config/database.js
const mongoose = require('mongoose');

mongoose.connect('mongodb://localhost:27017/contact-form', {
  useNewUrlParser: true,
  useUnifiedTopology: true
});

module.exports = mongoose;
```

## Integration & Communication
#### `contact-form-service/routes/contactForm.js` (updated)
```javascript
// contact-form-service/routes/contactForm.js
const express = require('express');
const router = express.Router();
const ContactFormService = require('../services/ContactFormService');
const CustomerInquiryService = require('../../customer-inquiry-service/services/CustomerInquiryService');
const SecurityService = require('../../security-service/services/SecurityService');

router.post('/', async (req, res) => {
  try {
    const securityService = new SecurityService();
    const captcha = req.body.captcha;
    const isValidCaptcha = await securityService.validateCaptcha(captcha);
    if (!isValidCaptcha) {
      return res.status(400).json({ message: 'Invalid CAPTCHA' });
    }

    const contactFormService = new ContactFormService();
    const customerInquiryService = new CustomerInquiryService();
    const result = await contactFormService.submitContactForm(req.body);
    await customerInquiryService.createCustomerInquiry(req.body);
    res.status(201).json(result);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Internal Server Error' });
  }
});
```

## Configuration Files
#### `package.json`
```json
{
  "name": "contact-form",
  "version": "1.0.0",
  "scripts": {
    "start": "node contact-form-service/app.js"
  },
  "dependencies": {
    "express": "^4.17.1",
    "mongoose": "^5.10.18",
    "nodemailer": "^6.4.11"
  }
}
```

## Setup Instructions
1. Clone the repository.
2. Install dependencies using `npm install`.
3. Start the application using `npm start`.
4. Access the contact form at `http://localhost:8080/contact-form`.
5. Submit the contact form to send an email notification and create a customer inquiry.

## Test Scripts
#### `contact-form-service/test/contactForm.test.js`
```javascript
// contact-form-service/test/contactForm.test.js
const request = require('supertest');
const app = require('../app');

describe('Contact Form API', () => {
  it('should submit a contact form', async () => {
    const response = await request(app).post('/contact-form').send({
      name: 'John Doe',
      email: 'john.doe@example.com',
      phoneNumber: '123-456-7890',
      message: 'Hello, world!',
      captcha: 'valid-captcha'
    });
    expect(response.status).toBe(201);
  });
});
```