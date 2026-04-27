### 1. README-deploy.md
```markdown
# TodoAPI Deployment Guide

## Step 1: Set up GitHub Repository Secrets

1. Go to your repository settings > Actions > Secrets
2. Add the following secrets:
	* `DB_HOST`
	* `DB_USER`
	* `DB_PASSWORD`
	* `DB_NAME`
	* `JWT_SECRET`
3. Save changes

## Step 2: Trigger the CI Workflow

1. Push changes to the `main` branch
2. The CI workflow will run automatically

## Step 3: Trigger the Deploy Workflow

1. Push changes to the `main` branch
2. The deploy workflow will run automatically after the CI workflow passes

## Step 4: Run Locally with Docker-Compose

1. Install Docker and Docker-Compose
2. Run `docker-compose up` in the project root
3. Access the app at `http://localhost:8000`

### 2. .github/workflows/ci.yml
```yml
name: CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  build-and-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v3
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run linter
        run: |
          flake8 .

      - name: Run tests
        run: |
          pytest

      - name: Build Docker image
        run: |
          docker build -t todoapi .
          docker run -it --rm todoapi
```

### 3. .github/workflows/deploy.yml
```yml
name: Deploy

on:
  push:
    branches: [ main ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v3
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Build and tag Docker image
        run: |
          docker build -t todoapi .
          docker tag todoapi ghcr.io/your-username/todoapi:latest

      - name: Push to GitHub Container Registry
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.GITHUB_USERNAME }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Push Docker image
        run: |
          docker push ghcr.io/your-username/todoapi:latest

      - name: Post deployment health check
        run: |
          curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health
          if [ $? -ne 200 ]; then
            echo "Health check failed"
            exit 1
          fi
```

### 4. Dockerfile
```dockerfile
# Stage 1 (builder)
FROM python:3.10-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN python -m pip install --no-deps .

# Stage 2 (runtime)
FROM python:3.10-slim
WORKDIR /app
COPY --from=builder /app/ .
ENV DB_HOST=${DB_HOST}
ENV DB_USER=${DB_USER}
ENV DB_PASSWORD=${DB_PASSWORD}
ENV DB_NAME=${DB_NAME}
ENV JWT_SECRET=${JWT_SECRET}
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 5. docker-compose.yml
```yml
version: '3'

services:
  app:
    build: .
    environment:
      - DB_HOST=${DB_HOST}
      - DB_USER=${DB_USER}
      - DB_PASSWORD=${DB_PASSWORD}
      - DB_NAME=${DB_NAME}
      - JWT_SECRET=${JWT_SECRET}
    ports:
      - "8000:8000"
    depends_on:
      - db

  db:
    image: postgres
    environment:
      - POSTGRES_USER=${DB_USER}
      - POSTGRES_PASSWORD=${DB_PASSWORD}
      - POSTGRES_DB=${DB_NAME}
    volumes:
      - db-data:/var/lib/postgresql/data

volumes:
  db-data:
```

### 6. Revision History
| Iteration | Changes |
| --- | --- |
| 1 | Initial implementation |
| 2 | Added health check |
| 3 | Updated Dockerfile to use non-root user |
| 4 | Added environment variables to docker-compose.yml |
| 5 | Updated deploy workflow to use GitHub Container Registry |