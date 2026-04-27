**package.json**
```json
{
  "name": "microservice-app",
  "version": "1.0.0",
  "description": "A generic REST API microservice",
  "main": "dist/index.js",
  "scripts": {
    "build": "tsc",
    "start": "node dist/index.js",
    "dev": "ts-node src/index.ts",
    "test": "jest --coverage"
  },
  "dependencies": {
    "express": "4.18.2",
    "cors": "2.8.5",
    "helmet": "7.1.0",
    "morgan": "1.10.0",
    "dotenv": "16.3.1",
    "uuid": "9.0.0"
  },
  "devDependencies": {
    "@types/express": "4.17.21",
    "@types/cors": "2.8.17",
    "@types/morgan": "1.9.9",
    "@types/uuid": "9.0.7",
    "@types/node": "20.10.0",
    "@types/jest": "29.5.10",
    "@types/supertest": "2.0.16",
    "typescript": "5.3.2",
    "ts-node": "10.9.2",
    "jest": "29.7.0",
    "ts-jest": "29.1.1",
    "supertest": "6.3.3"
  }
}
```

**tsconfig.json**
```json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "commonjs",
    "lib": ["ES2020"],
    "outDir": "./dist",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist", "**/*.test.ts"]
}
```

**.env**
```env
PORT=8080
NODE_ENV=development
APP_NAME=microservice-app
LOG_LEVEL=info
```

**src/index.ts**
```typescript
import dotenv from "dotenv";
dotenv.config();

import app from "./app";

const PORT = parseInt(process.env.PORT || "8080", 10);
const APP_NAME = process.env.APP_NAME || "microservice-app";

const server = app.listen(PORT, () => {
  console.log(`[${APP_NAME}] Server running on port ${PORT}`);
  console.log(`[${APP_NAME}] Environment: ${process.env.NODE_ENV || "development"}`);
  console.log(`[${APP_NAME}] Health check: http://localhost:${PORT}/health`);
});

server.on("error", (error: NodeJS.ErrnoException) => {
  if (error.code === "EADDRINUSE") {
    console.error(`[${APP_NAME}] Port ${PORT} is already in use.`);
  } else {
    console.error(`[${APP_NAME}] Server error:`, error.message);
  }
  process.exit(1);
});

process.on("SIGTERM", () => {
  console.log(`[${APP_NAME}] SIGTERM received. Shutting down gracefully...`);
  server.close(() => {
    console.log(`[${APP_NAME}] Server closed.`);
    process.exit(0);
  });
});

process.on("SIGINT", () => {
  console.log(`[${APP_NAME}] SIGINT received. Shutting down gracefully...`);
  server.close(() => {
    console.log(`[${APP_NAME}] Server closed.`);
    process.exit(0);
  });
});

export default server;
```

**src/app.ts**
```typescript
import express, { Application, Request, Response, NextFunction } from "express";
import cors from "cors";
import helmet from "helmet";
import morgan from "morgan";

import { healthRouter } from "./routes/health.route";
import { itemsRouter } from "./routes/items.route";
import { errorHandler } from "./middleware/errorHandler";
import { notFoundHandler } from "./middleware/notFoundHandler";

const app: Application = express();

app.use(helmet());
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

if (process.env.NODE_ENV !== "test") {
  app.use(morgan("combined"));
}

app.use("/health", healthRouter);
app.use("/api/v1/items", itemsRouter);

app.use(notFoundHandler);
app.use(errorHandler);

export default app;
```

**src/routes/health.route.ts**
```typescript
import { Router, Request, Response } from "express";

export const healthRouter = Router();

healthRouter.get("/", (_req: Request, res: Response) => {
  res.status(200).json({
    status: "ok",
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    environment: process.env.NODE_ENV || "development",
    service: process.env.APP_NAME || "microservice-app",
  });
});

healthRouter.get("/ready", (_req: Request, res: Response) => {
  res.status(200).json({
    status: "ready",
    timestamp: new Date().toISOString(),
  });
});

healthRouter.get("/live", (_req: Request, res: Response) => {
  res.status(200).json({
    status: "alive",
    timestamp: new Date().toISOString(),
  });
});
```

**src/routes/items.route.ts**
```typescript
import { Router } from "express";
import { ItemsController } from "../controllers/items.controller";
import { validateItem } from "../middleware/validateItem";

export const itemsRouter = Router();
const controller = new ItemsController();

itemsRouter.get("/", (req, res, next) => controller.getAll(req, res, next));
itemsRouter.get("/:id", (req, res, next) => controller.getById(req, res, next));
itemsRouter.post("/", validateItem, (req, res, next) => controller.create(req, res, next));
itemsRouter.put("/:id", validateItem, (req, res, next) => controller.update(req, res, next));
itemsRouter.delete("/:id", (req, res, next) => controller.remove(req, res, next));
```

**src/controllers/items.controller.ts**
```typescript
import { Request, Response, NextFunction } from "express";
import { ItemsService } from "../services/items.service";
import { AppError } from "../utils/AppError";

export class ItemsController {
  private service: ItemsService;

  constructor() {
    this.service = new ItemsService();
  }

  public getAll = async (_req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const items = await this.service.findAll();
      res.status(200).json({
        success: true,
        count: items.length,
        data: items,
      });
    } catch (error) {
      next(error);
    }
  };

  public getById = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const item = await this.service.findById(req.params.id);
      if (!item) {
        throw new AppError(`Item with id '${req.params.id}' not found`, 404);
      }
      res.status(200).json({
        success: true,
        data: item,
      });
    } catch (error) {
      next(error);
    }
  };

  public create = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const item = await this.service.create(req.body);
      res.status(201).json({
        success: true,
        data: item,
      });
    } catch (error) {
      next(error);
    }
  };

  public update = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const item = await this.service.update(req.params.id, req.body);
      if (!item) {
        throw new AppError(`Item with id '${req.params.id}' not found`, 404);
      }
      res.status(200).json({
        success: true,
        data: item,
      });
    } catch (error) {
      next(error);
    }
  };

  public remove = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const deleted = await this.service.delete(req.params.id);
      if (!deleted) {
        throw new AppError(`Item with id '${req.params.id}' not found`, 404);
      }
      res.status(200).json({
        success: true,
        message: `Item '${req.params.id}' deleted successfully`,
      });
    } catch (error) {
      next(error);
    }
  };
}
```

**src/services/items.service.ts**
```typescript
import { v4 as uuidv4 } from "uuid";
import { Item, CreateItemDto, UpdateItemDto } from "../models/item.model";

export class ItemsService {
  private store: Map<string, Item>;

  constructor() {
    this.store = new Map<string, Item>();
    this.seed();
  }

  private seed(): void {
    const seedItems: Item[] = [
      {
        id: uuidv4(),
        name: "Sample Item One",
        description: "This is the first sample item",
        price: 19.99,
        quantity: 100,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
      {
        id: uuidv4(),
        name: "Sample Item Two",
        description: "This is the second sample item",
        price: 49.99,
        quantity: 50,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
    ];
    seedItems.forEach((item) => this.store.set(item.id, item));
  }

  public async findAll(): Promise<Item[]> {
    return Array.from(this.store.values());
  }

  public async findById(id: string): Promise<Item | null> {
    return this.store.get(id) || null;
  }

  public async create(dto: CreateItemDto): Promise<Item> {
    const now = new Date().toISOString();
    const item: Item = {
      id: uuidv4(),
      name: dto.name,
      description: dto.description || "",
      price: dto.price,
      quantity: dto.quantity ?? 0,
      createdAt: now,
      updatedAt: now,
    };
    this.store.set(item.id, item);
    return item;
  }

  public async update(id: string, dto: UpdateItemDto): Promise<Item | null> {
    const existing = this.store.get(id);
    if (!existing) return null;

    const updated: Item = {
      ...existing,
      name: dto.name !== undefined ? dto.name : existing.name,
      description: dto.description !== undefined ? dto.description : existing.description,
      price: dto.price !== undefined ? dto.price : existing.price,
      quantity: dto.quantity !== undefined ? dto.quantity : existing.quantity,
      updatedAt: new Date().toISOString(),
    };

    this.store.set(id, updated);
    return updated;
  }

  public async delete(id: string): Promise<boolean> {
    if (!this.store.has(id)) return false;
    this.store.delete(id);
    return true;
  }
}
```

**src/models/item.model.ts**
```typescript
export interface Item {
  id: string;
  name: string;
  description: string;
  price: number;
  quantity: number;
  createdAt: string;
  updatedAt: string;
}

export interface CreateItemDto {
  name: string;
  description?: string;
  price: number;
  quantity?: number;
}

export interface UpdateItemDto {
  name?: string;
  description?: string;
  price?: number;
  quantity?: number;
}
```

**src/middleware/errorHandler.ts**
```typescript
import { Request, Response, NextFunction } from "express";
import { AppError } from "../utils/AppError";

export const errorHandler = (
  err: Error,
  _req: Request,
  res: Response,
  _next: NextFunction
): void => {
  if (err instanceof AppError) {
    res.status(err.statusCode).json({
      success: false,
      error: {
        status: err.statusCode,
        message: err.message,
      },
    });
    return;
  }

  console.error("[ErrorHandler] Unhandled error:", err);

  res.status(500).json({
    success: false,
    error: {
      status: 500,
      message: "Internal Server Error",
    },
  });
};
```

**src/middleware/notFoundHandler.ts**
```typescript
import { Request, Response } from "express";

export const notFoundHandler = (req: Request, res: Response): void => {
  res.status(404).json({
    success: false,
    error: {
      status: 404,
      message: `Route '${req.method} ${req.originalUrl}' not found`,
    },
  });
};
```

**src/middleware/validateItem.ts**
```typescript
import { Request, Response, NextFunction } from "express";
import { AppError } from "../utils/AppError";

export const validateItem = (req: Request, _res: Response, next: NextFunction): void => {
  const { name, price } = req.body;
  const errors: string[] = [];

  if (req.method === "POST") {
    if (!name || typeof name !== "string" || name.trim().length === 0) {
      errors.push("Field 'name' is required and must be a non-empty string");
    }
    if (price === undefined || price === null) {
      errors.push("Field 'price' is required");
    }
  }

  if (name !== undefined && (typeof name !== "string" || name.trim().length === 0)) {
    errors.push("Field 'name' must be a non-empty string");
  }

  if (price !== undefined && (typeof price !== "number" || price < 0)) {
    errors.push("Field 'price' must be a non-negative number");
  }

  if (req.body.quantity !== undefined && (typeof req.body.quantity !== "number" || req.body.quantity < 0)) {
    errors.push("Field 'quantity' must be a non-negative number");
  }

  if (errors.length > 0) {
    return next(new AppError(errors.join("; "), 400));
  }

  next();
};
```

**src/utils/AppError.ts**
```typescript
export class AppError extends Error {
  public readonly statusCode: number;
  public readonly isOperational: boolean;

  constructor(message: string, statusCode: number, isOperational = true) {
    super(message);
    this.name = "AppError";
    this.statusCode = statusCode;
    this.isOperational = isOperational;

    if (Error.captureStackTrace) {
      Error.captureStackTrace(this, AppError);
    }
  }
}
```

**src/tests/health.test.ts**
```typescript
import request from "supertest";
import app from "../app";

describe("Health Routes", () => {
  it("GET /health should return 200 with status ok", async () => {
    const res = await request(app).get("/health");
    expect(res.status).toBe(200);
    expect(res.body.status).toBe("ok");
    expect(res.body.timestamp).toBeDefined();
    expect(res.body.uptime).toBeDefined();
  });

  it("GET /health/ready should return 200 with status ready", async () => {
    const res = await request(app).get("/health/ready");
    expect(res.status).toBe(200);
    expect(res.body.status).toBe("ready");
  });

  it("GET /health/live should return 200 with status alive", async () => {
    const res = await request(app).get("/health/live");
    expect(res.status).toBe(200);
    expect(res.body.status).toBe("alive");
  });
});
```

**src/tests/items.test.ts**
```typescript
import request from "supertest";
import app from "../app";

describe("Items API", () => {
  let createdItemId: string;

  it("GET /api/v1/items should return 200 with items array", async () => {
    const res = await request(app).get("/api/v1/items");
    expect(res.status).toBe(200);
    expect(res.body.success).toBe(true);
    expect(Array.isArray(res.body.data)).toBe(true);
    expect(res.body.count).toBeGreaterThanOrEqual(2);
  });

  it("POST /api/v1/items should create a new item", async () => {
    const payload = {
      name: "Test Item",
      description: "Created in test",
      price: 9.99,
      quantity: 10,
    };
    const res = await request(app).post("/api/v1/items").send(payload);
    expect(res.status).toBe(201);
    expect(res.body.success).toBe(true);
    expect(res.body.data.name).toBe("Test Item");
    expect(res.body.data.id).toBeDefined();
    createdItemId = res.body.data.id;
  });

  it("POST /api/v1/items should return 400 when name is missing", async () => {
    const res = await request(app).post("/api/v1/items").send({ price: 5.0 });
    expect(res.status).toBe(400);
    expect(res.body.success).toBe(false);
  });

  it("POST /api/v1/items should return 400 when price is missing", async () => {
    const res = await request(app).post("/api/v1/items").send({ name: "No Price" });
    expect(res.status).toBe(400);
    expect(res.body.success).toBe(false);
  });

  it("GET /api/v1/items/:id should return the created item", async () => {
    const res = await request(app).get(`/api/v1/items/${createdItemId}`);
    expect(res.status).toBe(200);
    expect(res.body.data.id).toBe(createdItemId);
  });

  it("GET /api/v1/items/:id should return 404 for unknown id", async () => {
    const res = await request(app).get("/api/v1/items/non-existent-id-12345");
    expect(res.status).toBe(404);
    expect(res.body.success).toBe(false);
  });

  it("PUT /api/v1/items/:id should update the item", async () => {
    const res = await request(app)
      .put(`/api/v1/items/${createdItemId}`)
      .send({ name: "Updated Test Item", price: 14.99 });
    expect(res.status).toBe(200);
    expect(res.body.data.name).toBe("Updated Test Item");
    expect(res.body.data.price).toBe(14.99);
  });

  it("PUT /api/v1/items/:id should return 404 for unknown id", async () => {
    const res = await request(app)
      .put("/api/v1/items/non-existent-id-12345")
      .send({ name: "Ghost", price: 1.0 });
    expect(res.status).toBe(404);
  });

  it("DELETE /api/v1/items/:id should delete the item", async () => {
    const res = await request(app).delete(`/api/v1/items/${createdItemId}`);
    expect(res.status).toBe(200);
    expect(res.body.success).toBe(true);
  });

  it("DELETE /api/v1/items/:id should return 404 after deletion", async () => {
    const res = await request(app).delete(`/api/v1/items/${createdItemId}`);
    expect(res.status).toBe(404);
  });

  it("GET unknown route should return 404", async () => {
    const res = await request(app).get("/api/v1/unknown-route");
    expect(res.status).toBe(404);
    expect(res.body.success).toBe(false);
  });
});
```

**jest.config.js**
```javascript
/** @type {import('jest').Config} */
module.exports = {
  preset: "ts-jest",
  testEnvironment: "node",
  roots: ["<rootDir>/src/tests"],
  testMatch: ["**/*.test.ts"],
  collectCoverageFrom: [
    "src/**/*.ts",
    "!src/index.ts",
    "!src/**/*.d.ts",
  ],
  coverageDirectory: "coverage",
  verbose: true,
};
```