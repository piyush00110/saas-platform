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