**package.json**
```json
{
  "name": "app",
  "version": "1.0.0",
  "description": "Minimal web server",
  "main": "dist/index.js",
  "scripts": {
    "build": "tsc",
    "start": "node dist/index.js"
  },
  "dependencies": {
    "express": "4.18.2"
  },
  "devDependencies": {
    "@types/express": "4.17.17",
    "@types/node": "20.5.0",
    "typescript": "5.1.6"
  }
}
```

**tsconfig.json**
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "CommonJS",
    "rootDir": "./src",
    "outDir": "./dist",
    "esModuleInterop": true,
    "forceConsistentCasingInFileNames": true,
    "strict": true,
    "skipLibCheck": true
  },
  "include": ["src/**/*"]
}
```

**src/index.ts**
```typescript
import express, { Request, Response } from 'express';

const app = express();
const PORT = 8080;

app.use(express.json());

app.get('/health', (req: Request, res: Response) => {
    res.status(200).json({ status: 'ok', timestamp: new Date().toISOString() });
});

app.use((req: Request, res: Response) => {
    res.status(404).json({ error: 'Not Found' });
});

app.listen(PORT, () => {
    console.log(String.fromCharCode(83, 101, 114, 118, 101, 114, 32, 115, 116, 97, 114, 116, 101, 100, 32, 111, 110, 32, 112, 111, 114, 116, 32) + PORT);
});
```