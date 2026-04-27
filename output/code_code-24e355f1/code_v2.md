**Project Structure:**

```markdown
jk-manufacturing-contacts/
├── apps/
│   ├── contacts-ui/
│   │   ├── public/
│   │   ├── src/
│   │   │   ├── components/
│   │   │   │   ├── ContactInfo/
│   │   │   │   ├── ContactForm/
│   │   │   │   ├── LocationMap/
│   │   │   │   ├── ContactsPage/
│   │   │   │   ├── Navigation/
│   │   │   ├── hooks/
│   │   │   ├── schemas/
│   │   │   ├── types/
│   │   │   ├── utils/
│   │   │   ├── constants/
│   │   │   ├── styles/
│   │   │   ├── App.tsx
│   │   │   └── main.tsx
│   │   ├── Dockerfile
│   │   ├── package.json
│   │   └── tsconfig.json
│   └── inquiry-api/
│       ├── src/
│       │   ├── config/
│       │   ├── controllers/
│       │   ├── services/
│       │   ├── repositories/
│       │   ├── middleware/
│       │   ├── routes/
│       │   ├── validators/
│       │   ├── types/
│       │   ├── utils/
│       │   ├── templates/
│       │   ├── app.ts
│       │   └── server.ts
│       ├── prisma/
│       │   └── schema.prisma
│       ├── Dockerfile
│       └── package.json
├── docker-compose.yml
├── docker-compose.dev.yml
├── .env.example
└── README.md
```

**Core Implementation Files:**

### contacts-ui

**src/components/ContactInfo/ContactInfo.tsx**
```typescript
import React from 'react';

interface ContactInfoProps {
  companyEmail: string;
  companyPhone: string;
  companyAddress: string;
}

const ContactInfo: React.FC<ContactInfoProps> = ({
  companyEmail,
  companyPhone,
  companyAddress,
}) => {
  return (
    <div>
      <h2>Contact Us</h2>
      <p>
        Email: <a href={`mailto:${companyEmail}`}>{companyEmail}</a>
      </p>
      <p>
        Phone: <a href={`tel:${companyPhone}`}>{companyPhone}</a>
      </p>
      <p>Address: {companyAddress}</p>
    </div>
  );
};

export default ContactInfo;
```

**src/components/ContactForm/ContactForm.tsx**
```typescript
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { inquirySchema } from '../schemas';
import axios from 'axios';
import DOMPurify from 'isomorphic-dompurify';

interface ContactFormProps {
  onFormSubmit: (data: any) => void;
}

const ContactForm: React.FC<ContactFormProps> = ({ onFormSubmit }) => {
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: zodResolver(inquirySchema),
  });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const onSubmit = async (data: any) => {
    setIsSubmitting(true);
    try {
      const sanitizedData = {
        fullName: DOMPurify.sanitize(data.fullName),
        email: DOMPurify.sanitize(data.email),
        phone: DOMPurify.sanitize(data.phone),
        subject: DOMPurify.sanitize(data.subject),
        message: DOMPurify.sanitize(data.message),
      };
      const response = await axios.post('/api/inquiries', sanitizedData);
      onFormSubmit(response.data);
    } catch (error) {
      console.error(error);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input
        type="text"
        {...register('fullName')}
        placeholder="Full Name"
      />
      {errors.fullName && <div>{errors.fullName.message}</div>}
      <input
        type="email"
        {...register('email')}
        placeholder="Email"
      />
      {errors.email && <div>{errors.email.message}</div>}
      <input
        type="text"
        {...register('phone')}
        placeholder="Phone Number"
      />
      {errors.phone && <div>{errors.phone.message}</div>}
      <input
        type="text"
        {...register('subject')}
        placeholder="Subject"
      />
      {errors.subject && <div>{errors.subject.message}</div>}
      <textarea
        {...register('message')}
        placeholder="Message"
      />
      {errors.message && <div>{errors.message.message}</div>}
      <button type="submit" disabled={isSubmitting}>
        Submit
      </button>
    </form>
  );
};

export default ContactForm;
```

**src/App.tsx**
```typescript
import React from 'react';
import ContactInfo from './components/ContactInfo/ContactInfo';
import ContactForm from './components/ContactForm/ContactForm';
import LocationMap from './components/LocationMap/LocationMap';

const App: React.FC = () => {
  const companyEmail = 'info@jkmanufacturing.com';
  const companyPhone = '+1-XXX-XXX-XXXX';
  const companyAddress = '123 Industrial Ave, City, State, 00000';

  const onFormSubmit = (data: any) => {
    console.log(data);
  };

  return (
    <div>
      <ContactInfo
        companyEmail={companyEmail}
        companyPhone={companyPhone}
        companyAddress={companyAddress}
      />
      <ContactForm onFormSubmit={onFormSubmit} />
      <LocationMap />
    </div>
  );
};

export default App;
```

### inquiry-api

**src/config/database.ts**
```typescript
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

export default prisma;
```

**src/controllers/InquiryController.ts**
```typescript
import { Request, Response } from 'express';
import { prisma } from '../config/database';
import { inquirySchema } from '../validators';
import { z } from 'zod';

interface InquiryRequest {
  fullName: string;
  email: string;
  phone: string;
  subject: string;
  message: string;
}

const createInquiry = async (req: Request, res: Response) => {
  try {
    const validatedData = inquirySchema.parse(req.body);
    const inquiry = await prisma.inquiry.create({
      data: {
        fullName: validatedData.fullName,
        email: validatedData.email,
        phone: validatedData.phone,
        subject: validatedData.subject,
        message: validatedData.message,
      },
    });
    res.status(201).json(inquiry);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Error creating inquiry' });
  }
};

export default createInquiry;
```

**src/routes/inquiry.routes.ts**
```typescript
import express from 'express';
import createInquiry from '../controllers/InquiryController';

const router = express.Router();

router.post('/inquiries', createInquiry);

export default router;
```

**src/app.ts**
```typescript
import express from 'express';
import inquiryRoutes from './routes/inquiry.routes';
import helmet from 'helmet';
import cors from 'cors';

const app = express();

app.use(helmet());
app.use(cors());
app.use(express.json());
app.use('/api', inquiryRoutes);

export default app;
```

**src/server.ts**
```typescript
import app from './app';
import { prisma } from './config/database';

const port = 4000;

process.on('SIGTERM', async () => {
  await prisma.$disconnect();
  process.exit(0);
});

app.listen(port, () => {
  console.log(`Inquiry API listening on port ${port}`);
});
```

**prisma/schema.prisma**
```prisma
model Inquiry {
  id       String   @id @default(cuid())
  fullName String
  email    String
  phone    String
  subject  String
  message  String
  createdAt DateTime @default(now())
}
```

**docker-compose.yml**
```yml
version: '3'
services:
  contacts-ui:
    build: ./apps/contacts-ui
    ports:
      - "3000:3000"
    depends_on:
      - inquiry-api

  inquiry-api:
    build: ./apps/inquiry-api
    ports:
      - "4000:4000"
    depends_on:
      - postgres

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
      POSTGRES_DB: jk-manufacturing
    volumes:
      - postgres-data:/var/lib/postgresql/data

volumes:
  postgres-data:
```

**.env.example**
```makefile
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=jk-manufacturing
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=user
SMTP_PASS=password
SMTP_FROM=info@jkmanufacturing.com
ADMIN_EMAIL=admin@example.com
VITE_API_BASE_URL=http://localhost:4000
ALLOWED_ORIGIN=http://localhost:3000
REACT_APP_MAPS_KEY=YOUR_MAPS_API_KEY
```

**Dockerfile (contacts-ui)**
```dockerfile
FROM node:16-alpine

WORKDIR /app

COPY package*.json ./

RUN npm install

COPY . .

RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
```

**Dockerfile (inquiry-api)**
```dockerfile
FROM node:16-alpine

WORKDIR /app

COPY package*.json ./

RUN npm install

COPY . .

EXPOSE 4000

CMD ["npm", "start"]
```

**README.md**
```markdown
# JK Manufacturing Contacts Application

This is a contacts application for JK Manufacturing. It includes a contact form, location map, and inquiry submission functionality.

## Getting Started

1. Clone the repository.
2. Create a `.env` file in the root directory with the required environment variables.
3. Run `docker-compose up -d` to start the containers.
4. Navigate to `http://localhost:3000` to access the contacts application.
```

**src/validators/inquiry.validator.ts**
```typescript
import { z } from 'zod';

export const inquirySchema = z.object({
  fullName: z.string().min(2).max(100).trim(),
  email: z.string().email().max(254),
  phone: z.string().regex(/^\+?[\d\s\-().]{7,20}$/).optional(),
  subject: z.string().min(3).max(150).trim(),
  message: z.string().min(20).max(1000).trim(),
});
```

**src/services/EmailService.ts**
```typescript
import nodemailer from 'nodemailer';

export class EmailService {
  private transporter = nodemailer.createTransport({
    host: process.env.SMTP_HOST,
    port: Number(process.env.SMTP_PORT),
    secure: true,
    auth: {
      user: process.env.SMTP_USER,
      pass: process.env.SMTP_PASS,
    },
  });

  async sendAdminNotification(inquiry: any): Promise<void> {
    await this.transporter.sendMail({
      from: process.env.SMTP_FROM,
      to: process.env.ADMIN_EMAIL,
      subject: `New Inquiry [${inquiry.id}]: ${inquiry.subject}`,
      html: `<p>Full Name: ${inquiry.fullName}</p><p>Email: ${inquiry.email}</p><p>Phone: ${inquiry.phone}</p><p>Subject: ${inquiry.subject}</p><p>Message: ${inquiry.message}</p>`,
    });
  }

  async sendCustomerConfirmation(inquiry: any): Promise<void> {
    await this.transporter.sendMail({
      from: process.env.SMTP_FROM,
      to: inquiry.email,
      subject: 'We received your inquiry — JK Manufacturing',
      html: `<p>Dear ${inquiry.fullName},</p><p>Thank you for your inquiry. We will respond as soon as possible.</p>`,
    });
  }
}
```

**src/components/LocationMap/LocationMap.tsx**
```typescript
import React, { useState } from 'react';

const LocationMap: React.FC = () => {
  const [mapError, setMapError] = useState(false);
  const mapsUrl = `https://www.google.com/maps/embed/v1/place?key=${process.env.REACT_APP_MAPS_KEY}&q=123+Industrial+Ave,+City,+State,+00000`;

  return (
    <section aria-label="JK Manufacturing office location map">
      {!mapError ? (
        <iframe
          src={mapsUrl}
          title="JK Manufacturing office location"
          aria-label="Interactive map showing JK Manufacturing office location"
          onError={() => setMapError(true)}
          allowFullScreen
        />
      ) : (
        <img
          src="/static/map-fallback.png"
          alt="Static map showing JK Manufacturing office location at 123 Industrial Ave"
        />
      )}
      <a
        href={`https://www.google.com/maps/dir/?api=1&destination=123+Industrial+Ave,+City,+State,+00000`}
        target="_blank"
        rel="noopener noreferrer"
        aria-label="Get directions to JK Manufacturing office"
      >
        Get Directions
      </a>
    </section>
  );
};

export default LocationMap;
```

**src/Navigation/Navigation.tsx**
```typescript
import React from 'react';
import { Link } from 'react-router-dom';

const Navigation: React.FC = () => {
  return (
    <nav>
      <Link to="/contacts">Contacts</Link>
    </nav>
  );
};

export default Navigation;
```