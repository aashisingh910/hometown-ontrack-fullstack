# HomeTown Staff Backend

FastAPI backend for the Karmyogi Staff App.

## Quick Start

### Prerequisites
- Python 3.10+
- PostgreSQL 14+

### Setup

```bash
cd backend

# Copy environment file
cp .env.example .env

# Install dependencies
pip install -r requirements.txt

# Create the database
createdb hometown_staff  # or use pgAdmin

# Run migrations
alembic upgrade head

# Seed development data
python -m app.scripts.seed

# Start server
uvicorn app.main:app --reload
```

Server runs at: http://localhost:8000
Swagger docs: http://localhost:8000/docs

### Docker (recommended)

```bash
docker compose up --build
# Then seed:
docker compose exec backend python -m app.scripts.seed
```

## Development Login

- Staff mobile: `9876543210`
- Manager mobile: `9876543211`
- OTP (any): `123456`

## Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/auth/send-otp | Send OTP |
| POST | /api/v1/auth/verify-otp | Verify OTP, get tokens |
| GET | /api/v1/auth/me | Get current user |
| POST | /api/v1/attendance/check-in | Check in (geofence validated) |
| POST | /api/v1/attendance/check-out | Check out |
| GET | /api/v1/assignments/my | My assignments |
| GET | /api/v1/courses/my | My courses |
| GET | /api/v1/quizzes/my | My quizzes |
| POST | /api/v1/quizzes/{id}/submit | Submit quiz |
| POST | /api/v1/certificates/generate | Generate certificate PDF |
| POST | /api/v1/documents/upload | Upload file |
| GET | /api/v1/targets/my | All my targets |
| GET | /api/v1/notifications/my | My notifications |

## Environment Variables

See `.env.example` for all available settings.

## Alembic Commands

```bash
# Generate migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one
alembic downgrade -1
```
