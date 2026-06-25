# FlavorVault — Backend API

A FastAPI backend for the FlavorVault recipe management application.

## Prerequisites

- Python 3.10 or later

## Getting Started

### 1. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

- **Linux / macOS:** `source venv/bin/activate`
- **Windows:** `venv\Scripts\activate`

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set a strong `SECRET_KEY` for production use. The defaults are suitable for local development.

### 4. Run the development server

```bash
uvicorn app.main:app --reload
```

The API will be available at **http://127.0.0.1:8000**.

Interactive API docs are served at **http://127.0.0.1:8000/docs**.

## Seeded Admin Credentials

When `SEED_ON_STARTUP=true` (the default), the database is seeded with a demo admin account on first launch:

| Field    | Value        |
|----------|--------------|
| Email    | admin@example.com |
| Password | admin123     |

> **Warning:** Change these credentials immediately in any non-development environment.

## Project Structure

```
backend/
├── app/
│   ├── core/          # Config, database, security, seed
│   ├── models/        # SQLAlchemy ORM models
│   ├── schemas/       # Pydantic request/response schemas
│   ├── services/      # Business logic
│   ├── routers/       # API route handlers
│   ├── middleware/     # Custom middleware
│   └── main.py        # Application entry point
├── alembic/            # Database migrations
├── requirements.txt
├── .env.example
└── README.md
```

## License

This project is **private and proprietary**. All rights reserved. Unauthorized copying, distribution, or modification is strictly prohibited.
