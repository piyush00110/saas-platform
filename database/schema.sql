-- =============================================================================
-- Multi-Tenant SaaS E-Commerce Platform - Database Schema
-- PostgreSQL 15+ / Supabase Compatible
-- =============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "citext";

-- =============================================================================
-- ENUMS
-- =============================================================================

CREATE TYPE user_role AS ENUM ('super_admin', 'store_admin', 'customer');
CREATE TYPE user_status AS ENUM ('active', 'suspended', 'banned', 'pending_verification');
CREATE TYPE plan_billing_cycle AS ENUM ('monthly', 'yearly');
CREATE TYPE subscription_status AS ENUM ('active', 'past_due', 'cancelled', 'expired', 'trialing', 'paused');
CREATE TYPE order_status AS ENUM ('pending', 'confirmed', 'processing', 'packed', 'shipped', 'delivered', 'cancelled', 'returned', 'refunded');
CREATE TYPE payment_status AS ENUM ('pending', 'paid', 'failed', 'refunded', 'partially_refunded');
CREATE TYPE payment_mode AS ENUM ('razorpay', 'cod', 'bank_transfer');
CREATE TYPE domain_status AS ENUM ('pending', 'active', 'failed', 'revoked');

-- =============================================================================
-- CORE TABLES
-- =============================================================================

-- Users table (platform-level users)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email CITEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    role user_role NOT NULL DEFAULT 'customer',
    status user_status NOT NULL DEFAULT 'pending_verification',
    email_verified_at TIMESTAMPTZ,
    avatar_url TEXT,
    phone TEXT,
    timezone TEXT DEFAULT 'Asia/Kolkata',
    locale TEXT DEFAULT 'en-IN',
    last_login_at TIMESTAMPTZ,
    failed_login_attempts INT DEFAULT 0,
    locked_until TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_status ON users(status);

-- Plans table (subscription plans)
CREATE TABLE plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    description TEXT,
    price_inr INT NOT NULL, -- Price in paise (INR)
    billing_cycle plan_billing_cycle NOT NULL DEFAULT 'monthly',
    -- Limits
    max_products INT NOT NULL DEFAULT 100,
    max_storage_mb INT NOT NULL DEFAULT 1024,
    max_orders_per_month INT NOT NULL DEFAULT 1000,
    max_staff_accounts INT NOT NULL DEFAULT 5,
    -- Features
    features_json JSONB NOT NULL DEFAULT '{}',
    -- Custom domain, advanced analytics, priority support, etc.
    is_active BOOLEAN NOT NULL DEFAULT true,
    is_popular BOOLEAN NOT NULL DEFAULT false,
    sort_order INT NOT NULL DEFAULT 0,
    trial_days INT NOT NULL DEFAULT 14,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_plans_active ON plans(is_active) WHERE is_active = true;

-- Subscriptions table (user-plan relationships)
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE RESTRICT,
    status subscription_status NOT NULL DEFAULT 'trialing',
    current_period_start TIMESTAMPTZ NOT NULL,
    current_period_end TIMESTAMPTZ NOT NULL,
    trial_end TIMESTAMPTZ,
    cancelled_at TIMESTAMPTZ,
    cancel_at_period_end BOOLEAN NOT NULL DEFAULT false,
    -- Payment provider reference
    provider_subscription_id TEXT,
    provider_customer_id TEXT,
    -- Usage tracking
    products_used INT NOT NULL DEFAULT 0,
    storage_used_mb INT NOT NULL DEFAULT 0,
    orders_this_month INT NOT NULL DEFAULT 0,
    staff_count INT NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX idx_subscriptions_status ON subscriptions(status);
CREATE INDEX idx_subscriptions_period_end ON subscriptions(current_period_end);

-- Stores table (tenant stores)
CREATE TABLE stores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subscription_id UUID REFERENCES subscriptions(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE, -- subdomain slug
    -- Custom domain
    custom_domain TEXT UNIQUE,
    domain_status domain_status NOT NULL DEFAULT 'pending',
    domain_verified_at TIMESTAMPTZ,
    domain_ssl_enabled BOOLEAN NOT NULL DEFAULT false,
    -- Theme & Branding
    theme_config_json JSONB NOT NULL DEFAULT '{
        "colors": {"primary": "#2563eb", "secondary": "#64748b", "accent": "#f59e0b"},
        "typography": {"heading": "Inter", "body": "Inter"},
        "border_radius": "md",
        "button_style": "rounded"
    }',
    -- SEO
    seo_json JSONB NOT NULL DEFAULT '{}',
    -- Store configuration
    currency TEXT NOT NULL DEFAULT 'INR',
    timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
    locale TEXT NOT NULL DEFAULT 'en-IN',
    -- Status
    is_live BOOLEAN NOT NULL DEFAULT false,
    maintenance_mode BOOLEAN NOT NULL DEFAULT false,
    -- Analytics
    total_orders INT NOT NULL DEFAULT 0,
    total_revenue BIGINT NOT NULL DEFAULT 0, -- in paise
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_stores_slug ON stores(slug);
CREATE UNIQUE INDEX idx_stores_custom_domain ON stores(custom_domain) WHERE custom_domain IS NOT NULL;
CREATE INDEX idx_stores_owner ON stores(owner_id);
CREATE INDEX idx_stores_live ON stores(is_live) WHERE is_live = true;

-- Store staff (team members for a store)
CREATE TABLE store_staff (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    store_id UUID NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'staff', -- admin, manager, staff
    permissions JSONB NOT NULL DEFAULT '{}',
    invited_by UUID REFERENCES users(id),
    invited_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    accepted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_store_staff_unique ON store_staff(store_id, user_id);
CREATE INDEX idx_store_staff_store ON store_staff(store_id);
CREATE INDEX idx_store_staff_user ON store_staff(user_id);

-- =============================================================================
-- PRODUCT CATALOG (Tenant-scoped)
-- =============================================================================

-- Categories
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    store_id UUID NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,
    description TEXT,
    image_url TEXT,
    sort_order INT NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT true,
    seo_json JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_categories_store_slug ON categories(store_id, slug);
CREATE INDEX idx_categories_store_parent ON categories(store_id, parent_id);

-- Products
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    store_id UUID NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,
    description TEXT,
    short_description TEXT,
    -- Pricing (in paise)
    price INT NOT NULL,
    compare_at_price INT,
    cost_price INT,
    -- Inventory
    sku TEXT,
    barcode TEXT,
    track_inventory BOOLEAN NOT NULL DEFAULT true,
    quantity INT NOT NULL DEFAULT 0,
    low_stock_threshold INT NOT NULL DEFAULT 10,
    allow_backorder BOOLEAN NOT NULL DEFAULT false,
    -- Variants (JSON for flexible attributes)
    variants_json JSONB NOT NULL DEFAULT '[]',
    -- SEO
    seo_json JSONB NOT NULL DEFAULT '{}',
    -- Media
    images_json JSONB NOT NULL DEFAULT '[]',
    -- Status
    is_active BOOLEAN NOT NULL DEFAULT true,
    is_featured BOOLEAN NOT NULL DEFAULT false,
    published_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_products_store_slug ON products(store_id, slug);
CREATE INDEX idx_products_store_category ON products(store_id, category_id);
CREATE INDEX idx_products_store_active ON products(store_id, is_active) WHERE is_active = true;
CREATE INDEX idx_products_store_featured ON products(store_id, is_featured) WHERE is_featured = true;

-- Product images (separate table for better management)
CREATE TABLE product_images (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    alt_text TEXT,
    sort_order INT NOT NULL DEFAULT 0,
    is_primary BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_product_images_product ON product_images(product_id);

-- =============================================================================
-- ORDERS & PAYMENTS
-- =============================================================================

-- Orders
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    store_id UUID NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    -- Order number (human-readable)
    order_number TEXT NOT NULL,
    -- Customer info (snapshot at order time)
    customer_email CITEXT NOT NULL,
    customer_name TEXT NOT NULL,
    customer_phone TEXT,
    -- Addresses (JSON)
    billing_address JSONB NOT NULL,
    shipping_address JSONB NOT NULL,
    -- Line items (snapshot)
    items_json JSONB NOT NULL,
    -- Pricing (in paise)
    subtotal INT NOT NULL,
    discount_amount INT NOT NULL DEFAULT 0,
    shipping_amount INT NOT NULL DEFAULT 0,
    tax_amount INT NOT NULL DEFAULT 0,
    total_amount INT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    -- Status
    order_status order_status NOT NULL DEFAULT 'pending',
    payment_status payment_status NOT NULL DEFAULT 'pending',
    payment_mode payment_mode,
    -- Payment reference
    payment_id TEXT,
    razorpay_order_id TEXT,
    razorpay_payment_id TEXT,
    razorpay_signature TEXT,
    -- Coupon
    coupon_code TEXT,
    coupon_discount INT NOT NULL DEFAULT 0,
    -- Notes
    customer_note TEXT,
    internal_note TEXT,
    -- Tracking
    tracking_number TEXT,
    tracking_url TEXT,
    shipped_at TIMESTAMPTZ,
    delivered_at TIMESTAMPTZ,
    cancelled_at TIMESTAMPTZ,
    cancellation_reason TEXT,
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_orders_store_number ON orders(store_id, order_number);
CREATE INDEX idx_orders_store_status ON orders(store_id, order_status);
CREATE INDEX idx_orders_store_created ON orders(store_id, created_at DESC);
CREATE INDEX idx_orders_customer_email ON orders(customer_email);
CREATE INDEX idx_orders_payment_id ON orders(payment_id) WHERE payment_id IS NOT NULL;

-- Order status history
CREATE TABLE order_status_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    from_status order_status,
    to_status order_status NOT NULL,
    changed_by UUID REFERENCES users(id),
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_order_status_history_order ON order_status_history(order_id);

-- Payments (platform-level payment tracking)
CREATE TABLE platform_payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subscription_id UUID REFERENCES subscriptions(id) ON DELETE SET NULL,
    order_id UUID REFERENCES orders(id) ON DELETE SET NULL,
    amount INT NOT NULL, -- in paise
    currency TEXT NOT NULL DEFAULT 'INR',
    provider TEXT NOT NULL DEFAULT 'razorpay',
    provider_payment_id TEXT,
    provider_order_id TEXT,
    status payment_status NOT NULL DEFAULT 'pending',
    payload_json JSONB NOT NULL DEFAULT '{}',
    processed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_platform_payments_user ON platform_payments(user_id);
CREATE INDEX idx_platform_payments_subscription ON platform_payments(subscription_id);
CREATE INDEX idx_platform_payments_provider_id ON platform_payments(provider_payment_id);

-- Coupons
CREATE TABLE coupons (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    store_id UUID REFERENCES stores(id) ON DELETE CASCADE, -- NULL = platform-wide
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    discount_type TEXT NOT NULL, -- percentage, fixed_amount
    discount_value INT NOT NULL, -- percentage (1-100) or amount in paise
    min_order_amount INT NOT NULL DEFAULT 0,
    max_discount_amount INT,
    usage_limit INT,
    usage_count INT NOT NULL DEFAULT 0,
    per_customer_limit INT NOT NULL DEFAULT 1,
    starts_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT true,
    applicable_products UUID[],
    applicable_categories UUID[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_coupons_store_code ON coupons(store_id, code);
CREATE INDEX idx_coupons_active ON coupons(is_active, starts_at, expires_at) WHERE is_active = true;

-- Coupon usages
CREATE TABLE coupon_usages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    coupon_id UUID NOT NULL REFERENCES coupons(id) ON DELETE CASCADE,
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    customer_email CITEXT NOT NULL,
    discount_amount INT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_coupon_usages_coupon ON coupon_usages(coupon_id);
CREATE INDEX idx_coupon_usages_customer ON coupon_usages(customer_email);

-- =============================================================================
-- AUDIT & ANALYTICS
-- =============================================================================

-- Audit logs
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_role user_role,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id UUID,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_actor ON audit_logs(actor_id);
CREATE INDEX idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);

-- Store analytics (daily aggregates)
CREATE TABLE store_analytics_daily (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    store_id UUID NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    visitors INT NOT NULL DEFAULT 0,
    sessions INT NOT NULL DEFAULT 0,
    pageviews INT NOT NULL DEFAULT 0,
    orders_count INT NOT NULL DEFAULT 0,
    revenue BIGINT NOT NULL DEFAULT 0, -- in paise
    conversion_rate NUMERIC(5,4),
    avg_order_value BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_store_analytics_daily_unique ON store_analytics_daily(store_id, date);
CREATE INDEX idx_store_analytics_daily_store_date ON store_analytics_daily(store_id, date DESC);

-- Platform analytics (daily aggregates)
CREATE TABLE platform_analytics_daily (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    date DATE NOT NULL UNIQUE,
    total_users INT NOT NULL DEFAULT 0,
    new_users INT NOT NULL DEFAULT 0,
    active_stores INT NOT NULL DEFAULT 0,
    new_stores INT NOT NULL DEFAULT 0,
    total_orders INT NOT NULL DEFAULT 0,
    total_revenue BIGINT NOT NULL DEFAULT 0, -- in paise
    mrr BIGINT NOT NULL DEFAULT 0, -- in paise
    arr BIGINT NOT NULL DEFAULT 0, -- in paise
    churned_stores INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- SETTINGS & CONFIGURATION
-- =============================================================================

-- Platform settings (global)
CREATE TABLE platform_settings (
    id INT PRIMARY KEY DEFAULT 1,
    site_name TEXT NOT NULL DEFAULT 'ShopFlow',
    site_description TEXT,
    logo_url TEXT,
    favicon_url TEXT,
    default_currency TEXT NOT NULL DEFAULT 'INR',
    supported_currencies JSONB NOT NULL DEFAULT '["INR"]',
    maintenance_mode BOOLEAN NOT NULL DEFAULT false,
    maintenance_message TEXT,
    razorpay_key_id TEXT,
    razorpay_key_secret TEXT,
    razorpay_webhook_secret TEXT,
    smtp_config JSONB,
    social_links JSONB NOT NULL DEFAULT '{}',
    seo_global JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT single_row CHECK (id = 1)
);

-- Reserved slugs (cannot be used as subdomains)
CREATE TABLE reserved_slugs (
    slug TEXT PRIMARY KEY,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO reserved_slugs (slug, reason) VALUES
    ('www', 'Standard subdomain'),
    ('admin', 'Admin panel'),
    ('super-admin', 'Super admin panel'),
    ('api', 'API endpoint'),
    ('app', 'Application'),
    ('mail', 'Email service'),
    ('ftp', 'FTP service'),
    ('ssh', 'SSH service'),
    ('cdn', 'CDN'),
    ('static', 'Static assets'),
    ('assets', 'Asset pipeline'),
    ('media', 'Media files'),
    ('img', 'Images'),
    ('images', 'Images'),
    ('js', 'JavaScript'),
    ('css', 'Stylesheets'),
    ('fonts', 'Fonts'),
    ('webhooks', 'Webhooks'),
    ('callback', 'OAuth callback'),
    ('auth', 'Authentication'),
    ('login', 'Login page'),
    ('signup', 'Signup page'),
    ('register', 'Registration'),
    ('password', 'Password reset'),
    ('verify', 'Email verification'),
    ('reset', 'Password reset'),
    ('dashboard', 'User dashboard'),
    ('store', 'Store prefix'),
    ('shop', 'Shop prefix'),
    ('buy', 'Buy page'),
    ('cart', 'Shopping cart'),
    ('checkout', 'Checkout'),
    ('payment', 'Payment'),
    ('pay', 'Payment'),
    ('order', 'Order'),
    ('orders', 'Orders'),
    ('account', 'Account'),
    ('profile', 'Profile'),
    ('settings', 'Settings'),
    ('billing', 'Billing'),
    ('subscription', 'Subscription'),
    ('plan', 'Plans'),
    ('pricing', 'Pricing'),
    ('help', 'Help center'),
    ('support', 'Support'),
    ('contact', 'Contact'),
    ('about', 'About'),
    ('terms', 'Terms of service'),
    ('privacy', 'Privacy policy'),
    ('cookies', 'Cookie policy'),
    ('legal', 'Legal'),
    ('status', 'Status page'),
    ('health', 'Health check'),
    ('ping', 'Ping endpoint'),
    ('robots', 'Robots.txt'),
    ('sitemap', 'Sitemap'),
    ('rss', 'RSS feed'),
    ('feed', 'Feed'),
    ('blog', 'Blog'),
    ('news', 'News'),
    ('docs', 'Documentation'),
    ('guide', 'Guides'),
    ('tutorial', 'Tutorials'),
    ('learn', 'Learning'),
    ('academy', 'Academy'),
    ('community', 'Community'),
    ('forum', 'Forum'),
    ('chat', 'Chat'),
    ('search', 'Search'),
    ('find', 'Find'),
    ('explore', 'Explore'),
    ('discover', 'Discover'),
    ('marketplace', 'Marketplace'),
    ('partners', 'Partners'),
    ('affiliates', 'Affiliates'),
    ('referral', 'Referral'),
    ('invite', 'Invite'),
    ('join', 'Join'),
    ('start', 'Getting started'),
    ('get-started', 'Getting started'),
    ('onboarding', 'Onboarding'),
    ('welcome', 'Welcome'),
    ('home', 'Homepage'),
    ('index', 'Index'),
    ('default', 'Default'),
    ('test', 'Test'),
    ('staging', 'Staging'),
    ('dev', 'Development'),
    ('prod', 'Production'),
    ('demo', 'Demo'),
    ('example', 'Example'),
    ('sample', 'Sample'),
    ('template', 'Template'),
    ('preview', 'Preview'),
    ('beta', 'Beta'),
    ('alpha', 'Alpha'),
    ('canary', 'Canary'),
    ('internal', 'Internal'),
    ('private', 'Private'),
    ('secure', 'Secure'),
    ('ssl', 'SSL'),
    ('tls', 'TLS'),
    ('vpn', 'VPN'),
    ('proxy', 'Proxy'),
    ('gateway', 'Gateway'),
    ('load', 'Load balancer'),
    ('lb', 'Load balancer'),
    ('monitor', 'Monitoring'),
    ('metrics', 'Metrics'),
    ('logs', 'Logs'),
    ('debug', 'Debug'),
    ('trace', 'Tracing'),
    ('sentry', 'Sentry'),
    ('datadog', 'Datadog'),
    ('newrelic', 'New Relic'),
    ('grafana', 'Grafana'),
    ('prometheus', 'Prometheus');

-- =============================================================================
-- ROW LEVEL SECURITY POLICIES (for Supabase)
-- =============================================================================

-- Enable RLS on all tenant tables
ALTER TABLE stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE product_images ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_status_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE coupons ENABLE ROW LEVEL SECURITY;
ALTER TABLE coupon_usages ENABLE ROW LEVEL SECURITY;
ALTER TABLE store_analytics_daily ENABLE ROW LEVEL SECURITY;
ALTER TABLE store_staff ENABLE ROW LEVEL SECURITY;

-- Store policies
CREATE POLICY store_owner_access ON stores
    FOR ALL USING (owner_id = auth.uid())
    WITH CHECK (owner_id = auth.uid());

CREATE POLICY store_staff_access ON stores
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM store_staff
            WHERE store_staff.store_id = stores.id
            AND store_staff.user_id = auth.uid()
            AND store_staff.accepted_at IS NOT NULL
        )
    );

-- Categories policies
CREATE POLICY category_store_access ON categories
    FOR ALL USING (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    )
    WITH CHECK (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    );

-- Products policies
CREATE POLICY product_store_access ON products
    FOR ALL USING (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    )
    WITH CHECK (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    );

-- Product images policies
CREATE POLICY product_image_store_access ON product_images
    FOR ALL USING (
        product_id IN (
            SELECT id FROM products WHERE store_id IN (
                SELECT id FROM stores WHERE owner_id = auth.uid()
                UNION
                SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
            )
        )
    )
    WITH CHECK (
        product_id IN (
            SELECT id FROM products WHERE store_id IN (
                SELECT id FROM stores WHERE owner_id = auth.uid()
                UNION
                SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
            )
        )
    );

-- Orders policies
CREATE POLICY order_store_access ON orders
    FOR ALL USING (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    )
    WITH CHECK (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    );

-- Order status history policies
CREATE POLICY order_history_store_access ON order_status_history
    FOR ALL USING (
        order_id IN (
            SELECT id FROM orders WHERE store_id IN (
                SELECT id FROM stores WHERE owner_id = auth.uid()
                UNION
                SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
            )
        )
    )
    WITH CHECK (
        order_id IN (
            SELECT id FROM orders WHERE store_id IN (
                SELECT id FROM stores WHERE owner_id = auth.uid()
                UNION
                SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
            )
        )
    );

-- Coupons policies
CREATE POLICY coupon_store_access ON coupons
    FOR ALL USING (
        store_id IS NULL OR store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    )
    WITH CHECK (
        store_id IS NULL OR store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    );

-- Coupon usages policies
CREATE POLICY coupon_usage_store_access ON coupon_usages
    FOR ALL USING (
        coupon_id IN (
            SELECT id FROM coupons WHERE store_id IS NULL OR store_id IN (
                SELECT id FROM stores WHERE owner_id = auth.uid()
                UNION
                SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
            )
        )
    )
    WITH CHECK (
        coupon_id IN (
            SELECT id FROM coupons WHERE store_id IS NULL OR store_id IN (
                SELECT id FROM stores WHERE owner_id = auth.uid()
                UNION
                SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
            )
        )
    );

-- Analytics policies
CREATE POLICY analytics_store_access ON store_analytics_daily
    FOR ALL USING (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    )
    WITH CHECK (
        store_id IN (
            SELECT id FROM stores WHERE owner_id = auth.uid()
            UNION
            SELECT store_id FROM store_staff WHERE user_id = auth.uid() AND accepted_at IS NOT NULL
        )
    );

-- Store staff policies
CREATE POLICY staff_store_owner ON store_staff
    FOR ALL USING (
        store_id IN (SELECT id FROM stores WHERE owner_id = auth.uid())
    )
    WITH CHECK (
        store_id IN (SELECT id FROM stores WHERE owner_id = auth.uid())
    );

CREATE POLICY staff_self_access ON store_staff
    FOR SELECT USING (user_id = auth.uid());

-- =============================================================================
-- TRIGGERS FOR UPDATED_AT
-- =============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to all tables with updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_plans_updated_at BEFORE UPDATE ON plans
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subscriptions_updated_at BEFORE UPDATE ON subscriptions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_stores_updated_at BEFORE UPDATE ON stores
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_categories_updated_at BEFORE UPDATE ON categories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_products_updated_at BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_orders_updated_at BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_coupons_updated_at BEFORE UPDATE ON coupons
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_platform_settings_updated_at BEFORE UPDATE ON platform_settings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- HELPER FUNCTIONS
-- =============================================================================

-- Generate order number
CREATE OR REPLACE FUNCTION generate_order_number(store_id UUID)
RETURNS TEXT AS $$
DECLARE
    prefix TEXT;
    seq INT;
    order_num TEXT;
BEGIN
    SELECT substr(name, 1, 3) INTO prefix FROM stores WHERE id = store_id;
    prefix = upper(prefix);
    
    SELECT COALESCE(MAX(
        CAST(substr(order_number, length(prefix) + 2) AS INT)
    ), 0) + 1 INTO seq
    FROM orders WHERE store_id = generate_order_number.store_id;
    
    order_num := prefix || '-' || to_char(NOW(), 'YYMMDD') || '-' || lpad(seq::TEXT, 5, '0');
    RETURN order_num;
END;
$$ LANGUAGE plpgsql;

-- Update store analytics (called from order webhook)
CREATE OR REPLACE FUNCTION update_store_analytics_on_order(
    p_store_id UUID,
    p_order_total BIGINT,
    p_is_new_order BOOLEAN DEFAULT true
)
RETURNS VOID AS $$
BEGIN
    INSERT INTO store_analytics_daily (store_id, date, orders_count, revenue)
    VALUES (p_store_id, CURRENT_DATE, 
        CASE WHEN p_is_new_order THEN 1 ELSE 0 END,
        p_order_total)
    ON CONFLICT (store_id, date) DO UPDATE SET
        orders_count = store_analytics_daily.orders_count + CASE WHEN p_is_new_order THEN 1 ELSE 0 END,
        revenue = store_analytics_daily.revenue + p_order_total,
        updated_at = NOW();
END;
$$ LANGUAGE plpgsql;

-- Check subdomain availability
CREATE OR REPLACE FUNCTION is_slug_available(p_slug TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM stores WHERE slug = p_slug) THEN
        RETURN FALSE;
    END IF;
    IF EXISTS (SELECT 1 FROM reserved_slugs WHERE slug = p_slug) THEN
        RETURN FALSE;
    END IF;
    RETURN TRUE;
END;
$$ LANGUAGE plpgsql;

-- Verify custom domain ownership (check DNS)
-- This would be called from a background job or edge function
CREATE OR REPLACE FUNCTION verify_custom_domain(p_store_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
    v_domain TEXT;
    v_txt_record TEXT;
BEGIN
    SELECT custom_domain INTO v_domain FROM stores WHERE id = p_store_id;
    IF v_domain IS NULL THEN
        RETURN FALSE;
    END IF;
    
    -- In production, this would check DNS TXT/CNAME records
    -- For now, return true (manual verification)
    UPDATE stores SET 
        domain_status = 'active',
        domain_verified_at = NOW()
    WHERE id = p_store_id;
    
    RETURN TRUE;
END;
$$ LANGUAGE plpgsql;