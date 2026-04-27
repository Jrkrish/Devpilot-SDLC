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
    "dev": "ts-node src/index.ts"
  },
  "dependencies": {
    "express": "4.18.2",
    "cors": "2.8.5",
    "helmet": "7.1.0",
    "morgan": "1.10.0",
    "uuid": "9.0.0"
  },
  "devDependencies": {
    "@types/express": "4.17.21",
    "@types/cors": "2.8.17",
    "@types/morgan": "1.9.9",
    "@types/uuid": "9.0.7",
    "@types/node": "20.10.0",
    "typescript": "5.3.2",
    "ts-node": "10.9.2"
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
  "exclude": ["node_modules", "dist"]
}
```

**src/types/index.ts**
```typescript
export interface Item {
  id: string;
  name: string;
  description: string;
  createdAt: string;
  updatedAt: string;
}

export interface CreateItemRequest {
  name: string;
  description: string;
}

export interface UpdateItemRequest {
  name?: string;
  description?: string;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  message?: string;
  error?: string;
}

export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  total: number;
  page: number;
  pageSize: number;
}
```

**src/store/itemStore.ts**
```typescript
import { v4 as uuidv4 } from "uuid";
import { Item, CreateItemRequest, UpdateItemRequest } from "../types";

class ItemStore {
  private items: Map<string, Item> = new Map();

  getAll(page: number = 1, pageSize: number = 10): { items: Item[]; total: number } {
    const allItems = Array.from(this.items.values());
    const total = allItems.length;
    const start = (page - 1) * pageSize;
    const end = start + pageSize;
    const items = allItems.slice(start, end);
    return { items, total };
  }

  getById(id: string): Item | undefined {
    return this.items.get(id);
  }

  create(payload: CreateItemRequest): Item {
    const now = new Date().toISOString();
    const item: Item = {
      id: uuidv4(),
      name: payload.name,
      description: payload.description,
      createdAt: now,
      updatedAt: now,
    };
    this.items.set(item.id, item);
    return item;
  }

  update(id: string, payload: UpdateItemRequest): Item | undefined {
    const existing = this.items.get(id);
    if (!existing) return undefined;

    const updated: Item = {
      ...existing,
      ...(payload.name !== undefined && { name: payload.name }),
      ...(payload.description !== undefined && { description: payload.description }),
      updatedAt: new Date().toISOString(),
    };
    this.items.set(id, updated);
    return updated;
  }

  delete(id: string): boolean {
    return this.items.delete(id);
  }
}

export const itemStore = new ItemStore();
```

**src/controllers/itemController.ts**
```typescript
import { Request, Response } from "express";
import { itemStore } from "../store/itemStore";
import { CreateItemRequest, UpdateItemRequest, ApiResponse, PaginatedResponse } from "../types";
import { Item } from "../types";

export const getAllItems = (req: Request, res: Response): void => {
  try {
    const page = Math.max(1, parseInt(req.query["page"] as string) || 1);
    const pageSize = Math.min(100, Math.max(1, parseInt(req.query["pageSize"] as string) || 10));
    const { items, total } = itemStore.getAll(page, pageSize);

    const response: PaginatedResponse<Item> = {
      success: true,
      data: items,
      total,
      page,
      pageSize,
    };
    res.status(200).json(response);
  } catch (err) {
    const response: ApiResponse<null> = { success: false, error: "Failed to retrieve items" };
    res.status(500).json(response);
  }
};

export const getItemById = (req: Request, res: Response): void => {
  try {
    const { id } = req.params;
    const item = itemStore.getById(id);

    if (!item) {
      const response: ApiResponse<null> = { success: false, error: "Item not found" };
      res.status(404).json(response);
      return;
    }

    const response: ApiResponse<Item> = { success: true, data: item };
    res.status(200).json(response);
  } catch (err) {
    const response: ApiResponse<null> = { success: false, error: "Failed to retrieve item" };
    res.status(500).json(response);
  }
};

export const createItem = (req: Request, res: Response): void => {
  try {
    const body = req.body as CreateItemRequest;

    if (!body.name || typeof body.name !== "string" || body.name.trim() === "") {
      const response: ApiResponse<null> = { success: false, error: "Field 'name' is required and must be a non-empty string" };
      res.status(400).json(response);
      return;
    }

    if (body.description === undefined || body.description === null) {
      const response: ApiResponse<null> = { success: false, error: "Field 'description' is required" };
      res.status(400).json(response);
      return;
    }

    const item = itemStore.create({ name: body.name.trim(), description: String(body.description) });
    const response: ApiResponse<Item> = { success: true, data: item, message: "Item created successfully" };
    res.status(201).json(response);
  } catch (err) {
    const response: ApiResponse<null> = { success: false, error: "Failed to create item" };
    res.status(500).json(response);
  }
};

export const updateItem = (req: Request, res: Response): void => {
  try {
    const { id } = req.params;
    const body = req.body as UpdateItemRequest;

    if (body.name !== undefined && (typeof body.name !== "string" || body.name.trim() === "")) {
      const response: ApiResponse<null> = { success: false, error: "Field 'name' must be a non-empty string" };
      res.status(400).json(response);
      return;
    }

    const payload: UpdateItemRequest = {};
    if (body.name !== undefined) payload.name = body.name.trim();
    if (body.description !== undefined) payload.description = String(body.description);

    if (Object.keys(payload).length === 0) {
      const response: ApiResponse<null> = { success: false, error: "At least one field ('name' or 'description') must be provided" };
      res.status(400).json(response);
      return;
    }

    const updated = itemStore.update(id, payload);
    if (!updated) {
      const response: ApiResponse<null> = { success: false, error: "Item not found" };
      res.status(404).json(response);
      return;
    }

    const response: ApiResponse<Item> = { success: true, data: updated, message: "Item updated successfully" };
    res.status(200).json(response);
  } catch (err) {
    const response: ApiResponse<null> = { success: false, error: "Failed to update item" };
    res.status(500).json(response);
  }
};

export const deleteItem = (req: Request, res: Response): void => {
  try {
    const { id } = req.params;
    const deleted = itemStore.delete(id);

    if (!deleted) {
      const response: ApiResponse<null> = { success: false, error: "Item not found" };
      res.status(404).json(response);
      return;
    }

    const response: ApiResponse<null> = { success: true, message: "Item deleted successfully" };
    res.status(200).json(response);
  } catch (err) {
    const response: ApiResponse<null> = { success: false, error: "Failed to delete item" };
    res.status(500).json(response);
  }
};
```

**src/routes/itemRoutes.ts**
```typescript
import { Router } from "express";
import {
  getAllItems,
  getItemById,
  createItem,
  updateItem,
  deleteItem,
} from "../controllers/itemController";

const router = Router();

router.get("/", getAllItems);
router.get("/:id", getItemById);
router.post("/", createItem);
router.put("/:id", updateItem);
router.delete("/:id", deleteItem);

export default router;
```

**src/routes/healthRoutes.ts**
```typescript
import { Router, Request, Response } from "express";

const router = Router();

router.get("/", (_req: Request, res: Response): void => {
  res.status(200).json({
    status: "healthy",
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
  });
});

router.get("/ready", (_req: Request, res: Response): void => {
  res.status(200).json({
    status: "ready",
    timestamp: new Date().toISOString(),
  });
});

export default router;
```

**src/middleware/errorHandler.ts**
```typescript
import { Request, Response, NextFunction } from "express";

export interface AppError extends Error {
  statusCode?: number;
}

export const notFoundHandler = (_req: Request, res: Response): void => {
  res.status(404).json({
    success: false,
    error: "Route not found",
  });
};

export const globalErrorHandler = (
  err: AppError,
  _req: Request,
  res: Response,
  _next: NextFunction
): void => {
  const statusCode = err.statusCode || 500;
  const message = err.message || "Internal Server Error";

  res.status(statusCode).json({
    success: false,
    error: message,
  });
};
```

**src/app.ts**
```typescript
import express, { Application } from "express";
import cors from "cors";
import helmet from "helmet";
import morgan from "morgan";
import itemRoutes from "./routes/itemRoutes";
import healthRoutes from "./routes/healthRoutes";
import { notFoundHandler, globalErrorHandler } from "./middleware/errorHandler";

const createApp = (): Application => {
  const app: Application = express();

  app.use(helmet());
  app.use(cors());
  app.use(express.json());
  app.use(express.urlencoded({ extended: true }));
  app.use(morgan("combined"));

  app.use("/health", healthRoutes);
  app.use("/api/v1/items", itemRoutes);

  app.use(notFoundHandler);
  app.use(globalErrorHandler);

  return app;
};

export default createApp;
```

**src/index.ts**
```typescript
import createApp from "./app";

const PORT = parseInt(process.env["PORT"] || "8080", 10);

const app = createApp();

const server = app.listen(PORT, () => {
  console.log(`Server is running on http://localhost:${PORT}`);
  console.log(`Health check: http://localhost:${PORT}/health`);
  console.log(`Items API:    http://localhost:${PORT}/api/v1/items`);
});

server.on("error", (err: NodeJS.ErrnoException) => {
  if (err.code === "EADDRINUSE") {
    console.error(`Port ${PORT} is already in use.`);
  } else {
    console.error("Server error:", err.message);
  }
  process.exit(1);
});

process.on("SIGTERM", () => {
  console.log("SIGTERM received. Shutting down gracefully...");
  server.close(() => {
    console.log("Server closed.");
    process.exit(0);
  });
});

process.on("SIGINT", () => {
  console.log("SIGINT received. Shutting down gracefully...");
  server.close(() => {
    console.log("Server closed.");
    process.exit(0);
  });
});

export default app;
```