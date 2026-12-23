# Multi-Tenant SaaS E-Commerce Platform

A production-ready "Shopify-style" platform with:
- **Frontend**: Next.js 14 (App Router) + TypeScript + Tailwind CSS
- **Backend**: Python FastAPI + Pydantic v2 + SQLAlchemy (async)
- **Database**: PostgreSQL (Supabase) with Row Level Security
- **Payments**: Razorpay integration
- **Auth**: JWT-based with role separation (super_admin / store_admin)

## Monorepo Structure

```
saas-platform/
├── frontend/                 # Next.js App Router application
│   ├── src/
│   │   ├── app/              # App Router pages
│   │   │   ├── (main)/       # Website 1: Main SaaS Platform
│   │   │   ├── (dashboard)/  # User/Store Admin Panel
│   │   │   ├── (super-admin)/# Super Admin Panel
│   │   │   └── [subdomain]/  # Website 2: Tenant Storefronts
│   │   ├── components/       # Shared UI components
│   │   ├── lib/              # Utilities, API clients, auth
│   │   ├── hooks/            # Custom React hooks
│   │   ├── types/            # TypeScript types
│   │   └── styles/           # Global styles, Tailwind config
│   ├── middleware.ts         # Subdomain routing
│   ├── next.config.js
│   ├── tailwind.config.ts
│   └── package.json
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/v1/           # API version 1 routers
│   │   ├── core/             # Config, security, database
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── main.py           # FastAPI app entry
│   ├── alembic/              # Database migrations
│   ├── requirements.txt
│   └── pyproject.toml
├── database/                 # SQL schema & migrations
│   ├── schema.sql
│   └── seed.sql
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick Start

### Prerequisites
- Node.js 20+
- Python 3.11+
- PostgreSQL 15+ (or Supabase account)
- Redis (for caching)

### Environment Setup
```bash
cp .env.example .env
# Edit .env with your credentials
```

### Database Setup
```bash
# Run schema
psql -d your_db -f database/schema.sql

# Or with Supabase: run migrations in Supabase dashboard
```

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Access Points
- Main Platform: http://localhost:3000
- API Docs: http://localhost:8000/docs
- Tenant Storefront: http://storename.localhost:3000 (configure hosts file)

## Key Features Implemented

### Two-Website Architecture
- **Website 1** (`yourdomain.com`): Landing, pricing, auth, dashboards
- **Website 2** (`*.yourdomain.com`): Auto-provisioned tenant storefronts
- **Middleware** (`middleware.ts`): Zero-latency subdomain routing

### Role-Based Access Control
- **Super Admin**: Platform analytics, plan management, user governance, global settings
- **Store Admin**: Live store editor, product/inventory management, order processing

### Automated Provisioning
1. User signs up → selects plan → pays via Razorpay
2. FastAPI verifies webhook → activates subscription
3. Auto-creates store with subdomain, default theme, categories
4. Storefront goes live instantly

### Database Design
- Strict tenant isolation with `store_id` on all tenant tables
- Composite indexes for query performance
- Row Level Security policies
- Reserved slug protection

## API Testing Mode (No PostgreSQL / Docker Required)

The backend can run and be tested end-to-end on any machine using SQLite in
"API testing mode". Production keeps the native PostgreSQL types (UUID, JSONB,
INET, ARRAY); the portable variants are only selected for the SQLite dialect.

What is mocked/relaxed in testing mode:
- Database: `sqlite+aiosqlite` file/in-memory database (run via `DATABASE_URL`)
- Razorpay: order/intent/refund calls are simulated when `DEV_MOCK_PAYMENTS=true`
  (or when the key is missing / placeholder), while webhook HMAC verification is real
- Email: verification/reset emails are printed to the log instead of sent via SMTP

### Environment variables

```bash
DATABASE_URL=sqlite+aiosqlite:///./dev.db
JWT_SECRET=dev-secret-key-at-least-32-characters-long
RAZORPAY_KEY_ID=rzp_test_xxx
RAZORPAY_KEY_SECRET=test_secret
RAZORPAY_WEBHOOK_SECRET=whsec_test_secret
DEV_MOCK_PAYMENTS=true
ENVIRONMENT=development
DEBUG=false
```

### Run the API tests

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest
```

The test suite (`backend/tests/test_api.py`) creates a temporary SQLite database,
runs the FastAPI app in-process via `httpx.ASGITransport`, and covers:

1. Health, root and OpenAPI docs
2. Auth lifecycle: register, email verification, login, `/me`, refresh, forgot/reset password
3. Super-admin seed, dashboard metrics and role access control
4. Plans CRUD, duplicate, archive/soft-delete and public active plan list
5. Stores: subdomain claim, reserved slugs, store settings, activation, custom domain request/verify/revoke, staff, super-admin store moderation and impersonation
6. Subscriptions, Razorpay mock orders, payment intents, HMAC webhook processing, coupon CRUD and validation
7. Categories (including hierarchy constraints) and products (variants, images, inventory, public listing)
8. Orders: creation, stock decrement, listing/filtering, stats, status transitions, cancellation/restock, soft-delete of ordered products
9. Super-admin user/store management, settings, maintenance mode, audit-log filtering
10. Portable analytics upserts and final dashboard MRR/ARR verification

All 10 end-to-end API tests pass with SQLite + mocked Razorpay.

### Run the API server in testing mode

```bash
# after setting the environment variables above
uvicorn app.main:app --reload --port 8000
```

Then open http://localhost:8000/docs for Swagger UI.

## Deployment

### Docker (Recommended)
```bash
docker-compose up -d
```

### Manual
- Frontend: Vercel / Netlify / Docker
- Backend: Railway / Render / Fly.io / Docker
- Database: Supabase / Neon / RDS
- Redis: Upstash / Redis Cloud

## License
MIT