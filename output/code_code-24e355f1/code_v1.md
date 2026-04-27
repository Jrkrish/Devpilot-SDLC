Based on the provided requirements, I'll generate a complete codebase for the JK Manufacturing Contacts application.

### Project Structure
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
│   │   │   │   └── Navigation/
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

### Core Implementation Files

#### contacts-ui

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
      <p>Email: {companyEmail}</p>
      <p>Phone: {companyPhone}</p>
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
import { schemas } from '../schemas';
import axios from 'axios';

interface ContactFormProps {
  onFormSubmit: (data: any) => void;
}

const ContactForm: React.FC<ContactFormProps> = ({ onFormSubmit }) => {
  const { register, handleSubmit, errors } = useForm({
    resolver: zodResolver(schemas.inquirySchema),
  });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const onSubmit = async (data: any) => {
    setIsSubmitting(true);
    try {
      const response = await axios.post('/api/inquiries', data);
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

#### inquiry-api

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

interface InquiryRequest {
  fullName: string;
  email: string;
  message: string;
}

const createInquiry = async (req: Request, res: Response) => {
  const { fullName, email, message } = req.body as InquiryRequest;

  try {
    const inquiry = await prisma.inquiry.create({
      data: {
        fullName,
        email,
        message,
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

const app = express();

app.use(express.json());
app.use('/api', inquiryRoutes);

export default app;
```

### Database & Data Layer

**prisma/schema.prisma**
```prisma
model Inquiry {
  id       String   @id @default(cuid())
  fullName String
  email    String
  message  String
  createdAt DateTime @default(now())
}
```

### Integration & Communication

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

### Setup Instructions

1. Clone the repository and navigate to the project directory.
2. Create a `.env` file in the root directory and add the following environment variables:
```makefile
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=jk-manufacturing
```
3. Run `docker-compose up -d` to start the containers in detached mode.
4. Navigate to `http://localhost:3000` to access the Contacts application.
5. Fill out the contact form and submit it to create a new inquiry.

### Test Scripts

**tests/ContactForm.test.tsx**
```typescript
import React from 'react';
import { render, fireEvent, waitFor } from '@testing-library/react';
import { ContactForm } from '../src/components/ContactForm/ContactForm';

describe('ContactForm', () => {
  it('should submit the form and create a new inquiry', async () => {
    const onFormSubmit = jest.fn();
    const { getByPlaceholderText, getByText } = render(
      <ContactForm onFormSubmit={onFormSubmit} />
    );

    const fullNameInput = getByPlaceholderText('Full Name');
    const emailInput = getByPlaceholderText('Email');
    const messageInput = getByPlaceholderText('Message');
    const submitButton = getByText('Submit');

    fireEvent.change(fullNameInput, { target: { value: 'John Doe' } });
    fireEvent.change(emailInput, { target: { value: 'john.doe@example.com' } });
    fireEvent.change(messageInput, { target: { value: 'Hello World!' } });
    fireEvent.click(submitButton);

    await waitFor(() => expect(onFormSubmit).toHaveBeenCalledTimes(1));
  });
});
```

This is just the beginning of the codebase, and there's still much to be implemented. However, this should give you a good starting point for building the JK Manufacturing Contacts application.