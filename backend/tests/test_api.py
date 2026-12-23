"""End-to-end API tests for the multi-tenant SaaS e-commerce backend.

Run in "API testing mode" (SQLite + mocked Razorpay) with:

    .venv\\Scripts\\python.exe -m pytest

Tests are ordered and share state (registered users, store, etc.).
"""
import hashlib
import hmac
import json
from datetime import date
from uuid import UUID

import pytest
from sqlalchemy import select

from app.core.database import async_session_maker
from app.core.security import (
    create_email_verification_token,
    create_password_reset_token,
    get_password_hash,
)
from app.models.user import User, UserRole, UserStatus


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def register_and_verify(client, email: str, password: str, name: str) -> dict:
    """Register a user, verify the email with a real signed token and login."""
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "name": name},
    )
    assert resp.status_code == 201, resp.text
    user_id = resp.json()["user"]["id"]

    token = create_email_verification_token(user_id)
    verify = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify.status_code == 200, verify.text

    login = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login.status_code == 200, login.text
    return login.json()


# ---------------------------------------------------------------------------
# 1. Health / docs
# ---------------------------------------------------------------------------


async def test_health_root_and_openapi(client, state):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert resp.json()["database"] == "connected"

    root = await client.get("/")
    assert root.status_code == 200
    assert "name" in root.json()

    docs = await client.get("/openapi.json")
    assert docs.status_code == 200
    paths = docs.json()["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/super-admin/dashboard" in paths
    assert "/api/v1/webhooks/razorpay" in paths


# ---------------------------------------------------------------------------
# 2. Auth lifecycle
# ---------------------------------------------------------------------------


async def test_register_verify_login_me_refresh_reset(client, state):
    email = "owner@test.com"
    password = "Passw0rd!"
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "name": "Store Owner"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == email
    pending_token = data["access_token"]
    user_id = data["user"]["id"]
    state["owner_id"] = user_id

    # Pending user cannot access protected routes
    me_pending = await client.get("/api/v1/auth/me", headers=auth(pending_token))
    assert me_pending.status_code == 401, me_pending.text

    # Pending user cannot login yet
    login_pending = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login_pending.status_code in (401, 403), login_pending.text

    # Invalid password policy
    bad = await client.post(
        "/api/v1/auth/register",
        json={"email": "weak@test.com", "password": "weak", "name": "Weak"},
    )
    assert bad.status_code == 422

    # Duplicate email
    dup = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "name": "Duplicate"},
    )
    assert dup.status_code == 409, dup.text

    # Bad verification token
    bad_verify = await client.post(
        "/api/v1/auth/verify-email", json={"token": "not-a-token"}
    )
    assert bad_verify.status_code == 400

    # Verify email with valid token
    verify_token = create_email_verification_token(user_id)
    verify = await client.post(
        "/api/v1/auth/verify-email", json={"token": verify_token}
    )
    assert verify.status_code == 200, verify.text
    # Second verification fails (already active)
    verify_again = await client.post(
        "/api/v1/auth/verify-email", json={"token": verify_token}
    )
    assert verify_again.status_code == 400

    # Login
    login = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login.status_code == 200, login.text
    tokens = login.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["user"]["status"] == "active"
    token = tokens["access_token"]
    state["owner_token"] = token
    state["owner_refresh"] = tokens["refresh_token"]

    # Wrong password
    wrong = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "WrongPass1!"}
    )
    assert wrong.status_code == 401

    # /auth/me & /users/me
    me = await client.get("/api/v1/auth/me", headers=auth(token))
    assert me.status_code == 200, me.text
    assert me.json()["email"] == email
    users_me = await client.get("/api/v1/users/me", headers=auth(token))
    assert users_me.status_code == 200, users_me.text

    # Update profile (role/status must be ignored)
    upd = await client.patch(
        "/api/v1/users/me",
        headers=auth(token),
        json={"name": "Updated Owner", "role": "super_admin", "status": "banned"},
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["name"] == "Updated Owner"
    assert upd.json()["role"] == "customer"
    assert upd.json()["status"] == "active"

    # No token / invalid token
    assert (await client.get("/api/v1/users/me")).status_code == 401
    assert (
        await client.get("/api/v1/users/me", headers=auth("garbage"))
    ).status_code == 401

    # Refresh token
    refresh = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert refresh.status_code == 200, refresh.text
    assert refresh.json()["access_token"]

    # Forgot / reset password
    forgot = await client.post(
        "/api/v1/auth/forgot-password", json={"email": email}
    )
    assert forgot.status_code == 200
    reset_token = create_password_reset_token(user_id)
    new_password = "NewPassw0rd!"
    reset = await client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "password": new_password,
            "password_confirm": new_password,
        },
    )
    assert reset.status_code == 200, reset.text
    assert (
        await client.post(
            "/api/v1/auth/login", json={"email": email, "password": password}
        )
    ).status_code == 401
    relogin = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": new_password}
    )
    assert relogin.status_code == 200, relogin.text
    state["owner_token"] = relogin.json()["access_token"]

    # Logout clears cookie
    out = await client.post("/api/v1/auth/logout")
    assert out.status_code == 200


# ---------------------------------------------------------------------------
# 3. Super admin seed + guard
# ---------------------------------------------------------------------------


async def test_super_admin_dashboard_and_access_control(client, state):
    # Seed the first super admin directly (no bootstrap endpoint by design)
    async with async_session_maker() as db:
        super_admin = User(
            email="super@test.com",
            password_hash=get_password_hash("SuperPass1!"),
            name="Super Admin",
            role=UserRole.SUPER_ADMIN,
            status=UserStatus.ACTIVE,
        )
        db.add(super_admin)
        await db.commit()
        state["super_id"] = str(super_admin.id)

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "super@test.com", "password": "SuperPass1!"},
    )
    assert login.status_code == 200, login.text
    super_token = login.json()["access_token"]
    state["super_token"] = super_token

    # Regular user forbidden
    forbidden = await client.get(
        "/api/v1/super-admin/dashboard", headers=auth(state["owner_token"])
    )
    assert forbidden.status_code == 403

    # Dashboard returns full metrics schema
    dash = await client.get(
        "/api/v1/super-admin/dashboard", headers=auth(super_token)
    )
    assert dash.status_code == 200, dash.text
    data = dash.json()
    for key in (
        "total_users",
        "active_users",
        "new_users_today",
        "new_users_this_month",
        "total_stores",
        "active_stores",
        "new_stores_today",
        "total_orders",
        "orders_today",
        "total_revenue",
        "revenue_today",
        "mrr",
        "arr",
        "churned_stores",
        "conversion_rate",
    ):
        assert key in data, f"missing dashboard key {key}"
    assert data["total_users"] >= 2
    assert data["active_users"] >= 1


# ---------------------------------------------------------------------------
# 4. Plans CRUD
# ---------------------------------------------------------------------------


async def test_plans_crud_and_permissions(client, state):
    super_token = state["super_token"]
    owner_token = state["owner_token"]

    public_active = await client.get("/api/v1/plans/active")
    assert public_active.status_code == 200, public_active.text
    assert "plans" in public_active.json()

    payload = {
        "name": "Starter",
        "slug": "starter",
        "description": "For new stores",
        "price_inr": 49900,
        "billing_cycle": "monthly",
        "max_products": 100,
        "max_storage_mb": 1024,
        "max_orders_per_month": 1000,
        "max_staff_accounts": 3,
        "features_json": {"custom_domain": True},
        "is_active": True,
        "is_popular": True,
        "sort_order": 1,
        "trial_days": 14,
    }
    # Non super admin cannot create
    denied = await client.post(
        "/api/v1/plans/", headers=auth(owner_token), json=payload
    )
    assert denied.status_code == 403

    created = await client.post(
        "/api/v1/plans/", headers=auth(super_token), json=payload
    )
    assert created.status_code == 201, created.text
    plan = created.json()
    state["plan_id"] = plan["id"]
    assert plan["slug"] == "starter"
    assert plan["price_inr"] == 49900

    # Duplicate slug
    dup = await client.post(
        "/api/v1/plans/", headers=auth(super_token), json=payload
    )
    assert dup.status_code == 409, dup.text

    # List (auth required, paginated wrapper with `plans`)
    listed = await client.get("/api/v1/plans/", headers=auth(owner_token))
    assert listed.status_code == 200, listed.text
    body = listed.json()
    assert body["total"] == 1
    assert body["plans"][0]["id"] == plan["id"]

    # Public active list now has the plan
    active = await client.get("/api/v1/plans/active")
    assert active.status_code == 200
    assert any(p["id"] == plan["id"] for p in active.json()["plans"])

    # Get by id
    fetched = await client.get(f"/api/v1/plans/{plan['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Starter"

    # Update
    patched = await client.patch(
        f"/api/v1/plans/{plan['id']}",
        headers=auth(super_token),
        json={"price_inr": 59900, "is_popular": False, "features_json": {"custom_domain": True, "priority": True}},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["price_inr"] == 59900
    assert patched.json()["features_json"]["priority"] is True

    # Duplicate plan
    duplicated = await client.post(
        f"/api/v1/plans/{plan['id']}/duplicate", headers=auth(super_token)
    )
    assert duplicated.status_code == 200, duplicated.text
    state["duplicate_plan_id"] = duplicated.json()["id"]
    assert duplicated.json()["slug"] == "starter-copy"

    # Delete (soft) duplicate plan -> inactive
    deleted = await client.delete(
        f"/api/v1/plans/{state['duplicate_plan_id']}", headers=auth(super_token)
    )
    assert deleted.status_code == 204, deleted.text
    after_delete = await client.get(f"/api/v1/plans/{state['duplicate_plan_id']}")
    assert after_delete.status_code == 200
    assert after_delete.json()["is_active"] is False


# ---------------------------------------------------------------------------
# 5. Stores, subdomains, custom domains, staff
# ---------------------------------------------------------------------------


async def test_store_create_subdomain_custom_domain(client, state):
    super_token = state["super_token"]
    owner_token = state["owner_token"]

    # Reserved slug workflow
    reserved = await client.post(
        "/api/v1/super-admin/reserved-slugs",
        params={"slug": "admin", "reason": "system"},
        headers=auth(super_token),
    )
    assert reserved.status_code == 200, reserved.text
    dup_reserved = await client.post(
        "/api/v1/super-admin/reserved-slugs",
        params={"slug": "admin", "reason": "system"},
        headers=auth(super_token),
    )
    assert dup_reserved.status_code == 409
    reserved_list = await client.get(
        "/api/v1/super-admin/reserved-slugs", headers=auth(super_token)
    )
    assert reserved_list.status_code == 200
    assert any(s["slug"] == "admin" for s in reserved_list.json()["slugs"])

    # Reserved slug cannot be claimed
    reserved_store = await client.post(
        "/api/v1/stores/",
        headers=auth(owner_token),
        json={"name": "Admin Store", "slug": "admin"},
    )
    assert reserved_store.status_code == 409, reserved_store.text

    # Subdomain availability check
    check_free = await client.post(
        "/api/v1/stores/me/subdomain/check", params={"slug": "fresh-store"}
    )
    assert check_free.status_code == 200, check_free.text
    assert check_free.json()["available"] is True

    # Create store
    created = await client.post(
        "/api/v1/stores/",
        headers=auth(owner_token),
        json={
            "name": "Demo Store",
            "slug": "demo-store",
            "theme_config_json": {
                "colors": {"primary": "#111111", "secondary": "#222222", "accent": "#333333"},
                "typography": {"heading": "Inter", "body": "Inter"},
                "border_radius": "lg",
                "button_style": "pill",
            },
            "seo_json": {"meta_title": "Demo Store", "meta_description": "Best demo store"},
        },
    )
    assert created.status_code == 201, created.text
    store = created.json()
    state["store_id"] = store["id"]
    assert store["slug"] == "demo-store"
    assert store["domain_status"] == "pending"

    # Duplicate slug
    dup_store = await client.post(
        "/api/v1/stores/",
        headers=auth(owner_token),
        json={"name": "Another", "slug": "demo-store"},
    )
    assert dup_store.status_code == 409, dup_store.text

    # Slug now taken
    check_taken = await client.post(
        "/api/v1/stores/me/subdomain/check", params={"slug": "demo-store"}
    )
    assert check_taken.status_code == 200
    assert check_taken.json()["available"] is False

    # Remove reserved slug
    removed = await client.delete(
        "/api/v1/super-admin/reserved-slugs/admin", headers=auth(super_token)
    )
    assert removed.status_code == 200
    removed_again = await client.delete(
        "/api/v1/super-admin/reserved-slugs/admin", headers=auth(super_token)
    )
    assert removed_again.status_code == 404

    # Re-login so the JWT contains role=store_admin + store_id
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner@test.com", "password": "NewPassw0rd!"},
    )
    assert login.status_code == 200, login.text
    state["owner_token"] = login.json()["access_token"]
    state["owner_refresh"] = login.json()["refresh_token"]
    owner_token = state["owner_token"]
    assert login.json()["user"]["role"] == "store_admin"

    # Dashboard store endpoints
    me = await client.get("/api/v1/stores/me", headers=auth(owner_token))
    assert me.status_code == 200, me.text
    assert me.json()["name"] == "Demo Store"

    patched = await client.patch(
        "/api/v1/stores/me",
        headers=auth(owner_token),
        json={
            "name": "Demo Store Updated",
            "maintenance_mode": False,
            "seo_json": {"meta_title": "Updated SEO", "meta_description": "Updated description"},
        },
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["name"] == "Demo Store Updated"
    assert patched.json()["seo_json"]["meta_title"] == "Updated SEO"

    # Activate store
    activated = await client.post(
        "/api/v1/stores/me/activate", headers=auth(owner_token)
    )
    assert activated.status_code == 200, activated.text
    assert activated.json()["store_url"].endswith("demo-store.yourdomain.com")
    me_after = await client.get("/api/v1/stores/me", headers=auth(owner_token))
    assert me_after.json()["is_live"] is True

    # Custom domain request -> verify -> revoke
    cd = await client.post(
        "/api/v1/stores/me/custom-domain",
        headers=auth(owner_token),
        json={"domain": "Shop.Example.com"},
    )
    assert cd.status_code == 200, cd.text
    assert cd.json()["domain"] == "shop.example.com"
    assert cd.json()["status"] == "pending"

    verified = await client.post(
        "/api/v1/stores/me/custom-domain/verify", headers=auth(owner_token)
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "active"

    domains = await client.get(
        "/api/v1/super-admin/custom-domains", headers=auth(super_token)
    )
    assert domains.status_code == 200, domains.text
    assert any(d["domain"] == "shop.example.com" for d in domains.json()["domains"])

    revoked = await client.delete(
        "/api/v1/stores/me/custom-domain", headers=auth(owner_token)
    )
    assert revoked.status_code == 200, revoked.text
    me_revoked = await client.get("/api/v1/stores/me", headers=auth(owner_token))
    assert me_revoked.json()["custom_domain"] is None

    # Staff member
    staff_tokens = await register_and_verify(
        client, "staff@test.com", "StaffPass1!", "Staff Member"
    )
    state["staff_id"] = staff_tokens["user"]["id"]
    state["staff_password"] = "StaffPass1!"
    added = await client.post(
        "/api/v1/stores/me/staff",
        params={"user_email": "staff@test.com", "role": "staff"},
        headers=auth(owner_token),
    )
    assert added.status_code == 200, added.text
    dup_staff = await client.post(
        "/api/v1/stores/me/staff",
        params={"user_email": "staff@test.com", "role": "staff"},
        headers=auth(owner_token),
    )
    assert dup_staff.status_code == 409

    # Super admin store listing & moderation
    stores = await client.get("/api/v1/super-admin/stores", headers=auth(super_token))
    assert stores.status_code == 200, stores.text
    listed = stores.json()["stores"]
    assert any(s["id"] == store["id"] for s in listed)
    entry = next(s for s in listed if s["id"] == store["id"])
    assert entry["owner_email"] == "owner@test.com"

    typed_stores = await client.get("/api/v1/stores/", headers=auth(super_token))
    assert typed_stores.status_code == 200, typed_stores.text
    assert typed_stores.json()["total"] >= 1
    assert (
        await client.get("/api/v1/stores/", headers=auth(owner_token))
    ).status_code == 403

    fetched = await client.get(
        f"/api/v1/stores/{store['id']}", headers=auth(super_token)
    )
    assert fetched.status_code == 200

    suspended = await client.patch(
        f"/api/v1/stores/{store['id']}/suspend", headers=auth(super_token)
    )
    assert suspended.status_code == 200, suspended.text
    reactivated = await client.patch(
        f"/api/v1/stores/{store['id']}/activate", headers=auth(super_token)
    )
    assert reactivated.status_code == 200, reactivated.text

    # Super admin store admin impersonation
    imp = await client.get(
        f"/api/v1/super-admin/stores/{store['id']}/impersonate",
        headers=auth(super_token),
    )
    assert imp.status_code == 200, imp.text
    imp_me = await client.get(
        "/api/v1/users/me", headers=auth(imp.json()["access_token"])
    )
    assert imp_me.status_code == 200
    assert imp_me.json()["email"] == "owner@test.com"


# ---------------------------------------------------------------------------
# 6. Subscriptions, payments, Razorpay webhook, coupons
# ---------------------------------------------------------------------------


async def test_subscription_payment_webhook_coupons(client, state):
    super_token = state["super_token"]
    owner_token = state["owner_token"]
    plan_id = state["plan_id"]

    # Subscription
    sub_resp = await client.post(
        "/api/v1/payments/subscribe",
        headers=auth(owner_token),
        json={"plan_id": plan_id, "payment_method": "razorpay"},
    )
    assert sub_resp.status_code == 200, sub_resp.text
    subscription = sub_resp.json()
    state["subscription_id"] = subscription["id"]
    assert subscription["status"] == "trialing"
    assert subscription["plan_id"] == plan_id

    dup_sub = await client.post(
        "/api/v1/payments/subscribe",
        headers=auth(owner_token),
        json={"plan_id": plan_id},
    )
    assert dup_sub.status_code == 409

    my_sub = await client.get(
        "/api/v1/payments/subscription/me", headers=auth(owner_token)
    )
    assert my_sub.status_code == 200, my_sub.text
    assert my_sub.json()["id"] == subscription["id"]

    # Super admin extends subscription
    extended = await client.post(
        f"/api/v1/super-admin/users/{state['owner_id']}/extend-subscription",
        params={"days": 10},
        headers=auth(super_token),
    )
    assert extended.status_code == 200, extended.text

    # Razorpay order (mocked in API testing mode)
    rp_order = await client.post(
        "/api/v1/payments/razorpay/order",
        headers=auth(owner_token),
        json={"amount": 59900, "currency": "INR", "receipt": "rcpt-1"},
    )
    assert rp_order.status_code == 200, rp_order.text
    rp = rp_order.json()
    assert rp["id"].startswith("order_mock_")
    assert rp["amount"] == 59900

    # Payment intent linked to subscription
    intent = await client.post(
        "/api/v1/payments/intent",
        headers=auth(owner_token),
        json={
            "amount": 59900,
            "currency": "INR",
            "subscription_id": subscription["id"],
            "customer_email": "owner@test.com",
            "customer_name": "Store Owner",
        },
    )
    assert intent.status_code == 200, intent.text
    payment = intent.json()
    state["payment_id"] = payment["id"]
    assert payment["status"] == "pending"
    assert payment["provider_order_id"].startswith("order_mock_")

    # Webhook with invalid signature is rejected
    webhook_payload = {
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_mock_12345",
                    "order_id": payment["provider_order_id"],
                    "amount": 59900,
                    "status": "captured",
                }
            }
        },
    }
    body = json.dumps(webhook_payload).encode()
    bad_hook = await client.post(
        "/api/v1/webhooks/razorpay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": "invalid-signature",
        },
    )
    assert bad_hook.status_code == 400

    # Valid HMAC signature
    signature = hmac.new(
        b"whsec_test_secret", body, hashlib.sha256
    ).hexdigest()
    hook = await client.post(
        "/api/v1/webhooks/razorpay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": signature,
        },
    )
    assert hook.status_code == 200, hook.text
    assert hook.json()["status"] == "ok"

    # Subscription activated by webhook
    sub_after = await client.get(
        "/api/v1/payments/subscription/me", headers=auth(owner_token)
    )
    assert sub_after.status_code == 200, sub_after.text
    assert sub_after.json()["status"] == "active"

    # Active subscription contributes to platform MRR
    dash_active = await client.get(
        "/api/v1/super-admin/dashboard", headers=auth(super_token)
    )
    assert dash_active.status_code == 200, dash_active.text
    assert dash_active.json()["mrr"] >= 59900
    assert dash_active.json()["arr"] == dash_active.json()["mrr"] * 12

    # Coupons
    coupon_payload = {
        "code": "SAVE10",
        "name": "Save 10 percent",
        "discount_type": "percentage",
        "discount_value": 10,
        "min_order_amount": 1000,
        "max_discount_amount": 5000,
        "usage_limit": 100,
        "per_customer_limit": 1,
        "is_active": True,
    }
    created = await client.post(
        "/api/v1/payments/coupons",
        headers=auth(owner_token),
        json=coupon_payload,
    )
    assert created.status_code == 201, created.text
    coupon = created.json()
    state["coupon_id"] = coupon["id"]
    assert coupon["code"] == "SAVE10"
    assert coupon["usage_count"] == 0

    dup_coupon = await client.post(
        "/api/v1/payments/coupons",
        headers=auth(owner_token),
        json=coupon_payload,
    )
    assert dup_coupon.status_code == 409

    listed = await client.get(
        "/api/v1/payments/coupons", headers=auth(owner_token)
    )
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] >= 1
    assert any(c["id"] == coupon["id"] for c in listed.json()["coupons"])

    fetched = await client.get(
        f"/api/v1/payments/coupons/{coupon['id']}", headers=auth(owner_token)
    )
    assert fetched.status_code == 200

    patched = await client.patch(
        f"/api/v1/payments/coupons/{coupon['id']}",
        headers=auth(owner_token),
        json={"discount_value": 20},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["discount_value"] == 20

    valid = await client.post(
        "/api/v1/payments/coupons/validate",
        headers=auth(owner_token),
        json={"code": "SAVE10", "cart_total": 5000, "product_ids": []},
    )
    assert valid.status_code == 200, valid.text
    assert valid.json()["valid"] is True
    assert valid.json()["discount_amount"] == 1000

    invalid = await client.post(
        "/api/v1/payments/coupons/validate",
        headers=auth(owner_token),
        json={"code": "NOPE", "cart_total": 5000, "product_ids": []},
    )
    assert invalid.status_code == 200
    assert invalid.json()["valid"] is False

    below_min = await client.post(
        "/api/v1/payments/coupons/validate",
        headers=auth(owner_token),
        json={"code": "SAVE10", "cart_total": 500, "product_ids": []},
    )
    assert below_min.status_code == 200
    assert below_min.json()["valid"] is False

    # Platform-wide coupon (super admin)
    platform_coupon = await client.post(
        "/api/v1/payments/admin/coupons",
        headers=auth(super_token),
        json={
            "code": "PLAT5",
            "name": "Platform 5",
            "discount_type": "fixed_amount",
            "discount_value": 500,
        },
    )
    assert platform_coupon.status_code == 201, platform_coupon.text
    state["platform_coupon_id"] = platform_coupon.json()["id"]

    # Cleanup store coupon
    deleted = await client.delete(
        f"/api/v1/payments/coupons/{coupon['id']}", headers=auth(owner_token)
    )
    assert deleted.status_code == 204
    gone = await client.get(
        f"/api/v1/payments/coupons/{coupon['id']}", headers=auth(owner_token)
    )
    assert gone.status_code == 404

    # Cancel subscription now
    cancelled = await client.post(
        "/api/v1/payments/subscription/me/cancel",
        params={"at_period_end": "false"},
        headers=auth(owner_token),
    )
    assert cancelled.status_code == 200, cancelled.text
    after_cancel = await client.get(
        "/api/v1/payments/subscription/me", headers=auth(owner_token)
    )
    assert after_cancel.status_code == 404


# ---------------------------------------------------------------------------
# 7. Categories & products
# ---------------------------------------------------------------------------


async def test_categories_and_products(client, state):
    owner_token = state["owner_token"]
    store_id = state["store_id"]

    # Categories
    cat_payload = {"name": "Electronics", "slug": "electronics", "sort_order": 1}
    cat = await client.post(
        "/api/v1/categories/", headers=auth(owner_token), json=cat_payload
    )
    assert cat.status_code == 201, cat.text
    category = cat.json()
    state["category_id"] = category["id"]
    assert category["store_id"] == store_id

    dup_cat = await client.post(
        "/api/v1/categories/", headers=auth(owner_token), json=cat_payload
    )
    assert dup_cat.status_code == 409

    child = await client.post(
        "/api/v1/categories/",
        headers=auth(owner_token),
        json={"name": "Phones", "slug": "phones", "parent_id": category["id"], "sort_order": 2},
    )
    assert child.status_code == 201, child.text
    child_id = child.json()["id"]
    assert child.json()["parent_id"] == category["id"]

    cats = await client.get("/api/v1/categories/", headers=auth(owner_token))
    assert cats.status_code == 200, cats.text
    assert cats.json()["total"] == 2

    tree = await client.get("/api/v1/categories/tree", headers=auth(owner_token))
    assert tree.status_code == 200
    assert len(tree.json()["categories"]) >= 2

    fetched = await client.get(
        f"/api/v1/categories/{category['id']}", headers=auth(owner_token)
    )
    assert fetched.status_code == 200

    patched = await client.patch(
        f"/api/v1/categories/{category['id']}",
        headers=auth(owner_token),
        json={"description": "Gadgets"},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["description"] == "Gadgets"

    # Deleting a category with children is rejected
    blocked = await client.delete(
        f"/api/v1/categories/{category['id']}", headers=auth(owner_token)
    )
    assert blocked.status_code == 422, blocked.text

    # Products
    product_payload = {
        "name": "Smartphone X",
        "slug": "smartphone-x",
        "description": "A fast phone",
        "short_description": "Fast phone",
        "price": 10000,
        "compare_at_price": 12000,
        "sku": "PHONE-X",
        "track_inventory": True,
        "quantity": 5,
        "low_stock_threshold": 3,
        "variants_json": [
            {
                "name": "Black 128GB",
                "sku": "PHONE-X-BLK",
                "price": 10000,
                "quantity": 5,
                "attributes": {"color": "Black", "storage": "128GB"},
            }
        ],
        "images_json": ["https://example.com/phone.jpg"],
        "category_id": child_id,
        "is_active": True,
        "is_featured": False,
    }
    created = await client.post(
        "/api/v1/products/", headers=auth(owner_token), json=product_payload
    )
    assert created.status_code == 201, created.text
    product = created.json()
    state["product_id"] = product["id"]
    assert product["store_id"] == store_id
    assert product["price"] == 10000
    assert product["variants_json"][0]["sku"] == "PHONE-X-BLK"
    assert product["images_json"] == ["https://example.com/phone.jpg"]
    assert product["category_id"] == child_id

    dup_product = await client.post(
        "/api/v1/products/", headers=auth(owner_token), json=product_payload
    )
    assert dup_product.status_code == 409

    listed = await client.get("/api/v1/products/", headers=auth(owner_token))
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == product["id"]

    public = await client.get("/api/v1/products/public", headers=auth(owner_token))
    assert public.status_code == 200, public.text
    assert public.json()["total"] == 1

    by_id = await client.get(
        f"/api/v1/products/{product['id']}", headers=auth(owner_token)
    )
    assert by_id.status_code == 200

    by_slug = await client.get(
        "/api/v1/products/slug/smartphone-x", headers=auth(owner_token)
    )
    assert by_slug.status_code == 200
    assert by_slug.json()["id"] == product["id"]

    patched_product = await client.patch(
        f"/api/v1/products/{product['id']}",
        headers=auth(owner_token),
        json={"price": 12000, "is_featured": True},
    )
    assert patched_product.status_code == 200, patched_product.text
    assert patched_product.json()["price"] == 12000
    assert patched_product.json()["is_featured"] is True

    # Inventory
    inv = await client.post(
        f"/api/v1/products/{product['id']}/inventory",
        params={"quantity_change": 5},
        headers=auth(owner_token),
    )
    assert inv.status_code == 200, inv.text
    assert inv.json()["quantity"] == 10
    too_much = await client.post(
        f"/api/v1/products/{product['id']}/inventory",
        params={"quantity_change": -100},
        headers=auth(owner_token),
    )
    assert too_much.status_code == 422

    # Image
    image = await client.post(
        f"/api/v1/products/{product['id']}/images",
        params={"url": "https://example.com/phone-2.jpg", "is_primary": "true", "alt_text": "Front"},
        headers=auth(owner_token),
    )
    assert image.status_code == 200, image.text
    assert image.json()["is_primary"] is True
    assert image.json()["url"] == "https://example.com/phone-2.jpg"

    # Not found
    missing = await client.get(
        "/api/v1/products/00000000-0000-0000-0000-000000000000",
        headers=auth(owner_token),
    )
    assert missing.status_code == 404


# ---------------------------------------------------------------------------
# 8. Orders
# ---------------------------------------------------------------------------


async def test_orders_flow_and_inventory(client, state):
    owner_token = state["owner_token"]
    product_id = state["product_id"]
    store_id = state["store_id"]

    address = {
        "name": "Customer One",
        "phone": "+919876543210",
        "address_line1": "1 Main Street",
        "city": "Mumbai",
        "state": "Maharashtra",
        "postal_code": "400001",
        "country": "India",
    }
    order_payload = {
        "customer_email": "customer@test.com",
        "customer_name": "Customer One",
        "customer_phone": "+919876543210",
        "billing_address": address,
        "shipping_address": address,
        "items": [
            {
                "product_id": product_id,
                "product_name": "Smartphone X",
                "product_slug": "smartphone-x",
                "quantity": 2,
                "price": 12000,
                "total": 24000,
            }
        ],
        "subtotal": 24000,
        "discount_amount": 0,
        "shipping_amount": 0,
        "tax_amount": 0,
        "total_amount": 24000,
        "currency": "INR",
        "payment_mode": "cod",
        "customer_note": "Leave at door",
    }
    created = await client.post(
        "/api/v1/orders/", headers=auth(owner_token), json=order_payload
    )
    assert created.status_code == 201, created.text
    order = created.json()
    state["order_id"] = order["id"]
    state["order_number"] = order["order_number"]
    assert order["store_id"] == store_id
    assert order["order_status"] == "pending"
    assert order["total_amount"] == 24000
    assert order["items"][0]["product_id"] == product_id
    assert order["payment_mode"] == "cod"

    # Stock decremented 10 -> 8
    product = await client.get(
        f"/api/v1/products/{product_id}", headers=auth(owner_token)
    )
    assert product.json()["quantity"] == 8

    listed = await client.get("/api/v1/orders/", headers=auth(owner_token))
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == order["id"]

    filtered = await client.get(
        "/api/v1/orders/",
        params={"order_status": "pending", "customer_email": "customer@test.com"},
        headers=auth(owner_token),
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    stats = await client.get("/api/v1/orders/stats", headers=auth(owner_token))
    assert stats.status_code == 200, stats.text
    assert stats.json()["total_orders"] == 1
    assert stats.json()["total_revenue"] == 24000

    by_id = await client.get(
        f"/api/v1/orders/{order['id']}", headers=auth(owner_token)
    )
    assert by_id.status_code == 200

    by_number = await client.get(
        f"/api/v1/orders/number/{order['order_number']}", headers=auth(owner_token)
    )
    assert by_number.status_code == 200

    # Status transitions: pending -> packed -> shipped -> delivered
    packed = await client.patch(
        f"/api/v1/orders/{order['id']}/status",
        headers=auth(owner_token),
        json={"order_status": "packed", "note": "Packed in warehouse"},
    )
    assert packed.status_code == 200, packed.text
    assert packed.json()["order_status"] == "packed"

    shipped = await client.patch(
        f"/api/v1/orders/{order['id']}/status",
        headers=auth(owner_token),
        json={"order_status": "shipped", "note": "Handed to courier"},
    )
    assert shipped.status_code == 200, shipped.text
    assert shipped.json()["order_status"] == "shipped"
    assert shipped.json()["shipped_at"] is not None

    delivered = await client.patch(
        f"/api/v1/orders/{order['id']}/status",
        headers=auth(owner_token),
        json={"order_status": "delivered"},
    )
    assert delivered.status_code == 200, delivered.text
    assert delivered.json()["order_status"] == "delivered"
    assert delivered.json()["delivered_at"] is not None

    # Delivered order cannot be cancelled
    cancel_delivered = await client.post(
        f"/api/v1/orders/{order['id']}/cancel",
        params={"reason": "Too late"},
        headers=auth(owner_token),
    )
    assert cancel_delivered.status_code == 422

    # Second order -> cancel restores stock
    second = await client.post(
        "/api/v1/orders/", headers=auth(owner_token), json=order_payload
    )
    assert second.status_code == 201, second.text
    second_id = second.json()["id"]
    # stock 8 -> 6
    stock_mid = await client.get(
        f"/api/v1/products/{product_id}", headers=auth(owner_token)
    )
    assert stock_mid.json()["quantity"] == 6

    cancelled = await client.post(
        f"/api/v1/orders/{second_id}/cancel",
        params={"reason": "Customer changed mind"},
        headers=auth(owner_token),
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["order_status"] == "cancelled"
    assert cancelled.json()["cancellation_reason"] == "Customer changed mind"

    stock_after = await client.get(
        f"/api/v1/products/{product_id}", headers=auth(owner_token)
    )
    assert stock_after.json()["quantity"] == 8

    # Insufficient stock
    too_many = dict(order_payload)
    too_many["items"] = [dict(order_payload["items"][0], quantity=999)]
    stock_error = await client.post(
        "/api/v1/orders/", headers=auth(owner_token), json=too_many
    )
    assert stock_error.status_code == 422, stock_error.text

    # Product referenced by orders is soft-deleted (deactivated)
    deleted = await client.delete(
        f"/api/v1/products/{product_id}", headers=auth(owner_token)
    )
    assert deleted.status_code == 204, deleted.text
    after_delete = await client.get(
        f"/api/v1/products/{product_id}", headers=auth(owner_token)
    )
    assert after_delete.status_code == 200
    assert after_delete.json()["is_active"] is False


# ---------------------------------------------------------------------------
# 9. Super admin user/store management, settings, audit logs
# ---------------------------------------------------------------------------


async def test_super_admin_management(client, state):
    super_token = state["super_token"]
    staff_id = state["staff_id"]
    store_id = state["store_id"]

    # Users listing & filters
    users = await client.get("/api/v1/super-admin/users", headers=auth(super_token))
    assert users.status_code == 200, users.text
    data = users.json()
    assert data["total"] >= 3
    assert any(u["email"] == "owner@test.com" for u in data["users"])

    filtered_role = await client.get(
        "/api/v1/super-admin/users",
        params={"role": "store_admin", "status": "active", "search": "owner"},
        headers=auth(super_token),
    )
    assert filtered_role.status_code == 200, filtered_role.text
    assert filtered_role.json()["total"] == 1
    assert filtered_role.json()["users"][0]["email"] == "owner@test.com"
    assert filtered_role.json()["users"][0]["store_count"] == 1

    one = await client.get(
        f"/api/v1/super-admin/users/{state['owner_id']}", headers=auth(super_token)
    )
    assert one.status_code == 200, one.text
    assert one.json()["store_count"] == 1

    # Typed /users endpoint + pagination wrapper
    typed_users = await client.get(
        "/api/v1/users/", params={"role": "customer", "search": "staff"}, headers=auth(super_token)
    )
    assert typed_users.status_code == 200, typed_users.text
    assert typed_users.json()["total"] == 1
    assert typed_users.json()["users"][0]["email"] == "staff@test.com"

    # Cannot modify own status
    self_status = await client.patch(
        f"/api/v1/super-admin/users/{state['super_id']}/status",
        params={"status": "suspended"},
        headers=auth(super_token),
    )
    assert self_status.status_code == 400

    # Suspend staff -> login blocked -> reactivate
    suspend = await client.patch(
        f"/api/v1/super-admin/users/{staff_id}/status",
        params={"status": "suspended"},
        headers=auth(super_token),
    )
    assert suspend.status_code == 200, suspend.text
    blocked_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "staff@test.com", "password": state["staff_password"]},
    )
    assert blocked_login.status_code in (401, 403)
    reactivate = await client.patch(
        f"/api/v1/super-admin/users/{staff_id}/status",
        params={"status": "active"},
        headers=auth(super_token),
    )
    assert reactivate.status_code == 200

    # Impersonate user
    imp = await client.post(
        f"/api/v1/users/{staff_id}/impersonate", headers=auth(super_token)
    )
    assert imp.status_code == 200, imp.text
    imp_token = imp.json()["access_token"]
    imp_me = await client.get("/api/v1/users/me", headers=auth(imp_token))
    assert imp_me.status_code == 200
    assert imp_me.json()["email"] == "staff@test.com"

    # Create user as super admin
    created_user = await client.post(
        "/api/v1/users/",
        headers=auth(super_token),
        json={
            "email": "created@test.com",
            "password": "CreatedPass1!",
            "name": "Created User",
            "role": "store_admin",
            "status": "active",
        },
    )
    assert created_user.status_code == 201, created_user.text
    state["created_user_id"] = created_user.json()["id"]
    assert created_user.json()["role"] == "store_admin"

    # Super admin store suspend/activate
    suspend_store = await client.patch(
        f"/api/v1/super-admin/stores/{store_id}/suspend",
        headers=auth(super_token),
    )
    assert suspend_store.status_code == 200, suspend_store.text
    activate_store = await client.patch(
        f"/api/v1/super-admin/stores/{store_id}/activate",
        headers=auth(super_token),
    )
    assert activate_store.status_code == 200, activate_store.text
    # Super admin store context with explicit store_id
    store_ctx = await client.get(
        "/api/v1/stores/me",
        params={"store_id": store_id},
        headers=auth(super_token),
    )
    assert store_ctx.status_code == 200, store_ctx.text

    # Subdomains & analytics
    subdomains = await client.get(
        "/api/v1/super-admin/subdomains", headers=auth(super_token)
    )
    assert subdomains.status_code == 200, subdomains.text
    assert any(s["slug"] == "demo-store" for s in subdomains.json()["subdomains"])

    daily = await client.get(
        "/api/v1/super-admin/analytics/daily",
        params={"days": 7},
        headers=auth(super_token),
    )
    assert daily.status_code == 200, daily.text
    assert "analytics" in daily.json()

    # Settings
    settings_resp = await client.get(
        "/api/v1/super-admin/settings", headers=auth(super_token)
    )
    assert settings_resp.status_code == 200, settings_resp.text
    assert settings_resp.json()["site_name"] == "ShopFlow"

    updated_settings = await client.patch(
        "/api/v1/super-admin/settings",
        headers=auth(super_token),
        json={
            "site_name": "TestShop",
            "site_description": "Testing platform",
            "maintenance_mode": True,
            "maintenance_message": "Back soon",
            "supported_currencies": ["INR", "USD"],
        },
    )
    assert updated_settings.status_code == 200, updated_settings.text
    assert updated_settings.json()["site_name"] == "TestShop"
    assert updated_settings.json()["maintenance_mode"] is True
    assert updated_settings.json()["supported_currencies"] == ["INR", "USD"]

    maintenance = await client.post(
        "/api/v1/super-admin/maintenance",
        params={"enabled": "false"},
        headers=auth(super_token),
    )
    assert maintenance.status_code == 200, maintenance.text
    assert maintenance.json()["maintenance_mode"] is False

    # Audit logs with filters
    logs = await client.get(
        "/api/v1/super-admin/audit-logs",
        params={"page": 1, "per_page": 50},
        headers=auth(super_token),
    )
    assert logs.status_code == 200, logs.text
    log_data = logs.json()
    assert log_data["total"] > 0
    assert "logs" in log_data
    actions = {entry["action"] for entry in log_data["logs"]}
    assert "plan.created" in actions

    filtered_logs = await client.get(
        "/api/v1/super-admin/audit-logs",
        params={"action": "plan.created"},
        headers=auth(super_token),
    )
    assert filtered_logs.status_code == 200, filtered_logs.text
    assert filtered_logs.json()["total"] >= 1
    assert all(e["action"] == "plan.created" for e in filtered_logs.json()["logs"])


# ---------------------------------------------------------------------------
# 10. Analytics service (portable upserts) + final dashboard numbers
# ---------------------------------------------------------------------------


async def test_analytics_service_upserts_and_dashboard(client, state):
    from app.services.analytics_service import AnalyticsService

    store_id = UUID(state["store_id"])
    async with async_session_maker() as db:
        analytics = AnalyticsService(db)
        today = date.today()
        await analytics.record_store_visit(store_id, is_new_session=True)
        await analytics.record_store_visit(store_id, is_new_session=False)
        await analytics.record_pageview(store_id)
        await analytics.record_order(store_id, 24000)
        await db.commit()

        summary = await analytics.get_store_summary(store_id, days=1)
        assert summary["total_visitors"] >= 2
        assert summary["total_pageviews"] >= 3
        assert summary["total_orders"] >= 1
        assert summary["total_revenue"] >= 24000

        await analytics.update_platform_daily_analytics()
        await db.commit()
        rows = await analytics.get_platform_analytics(days=1)
        assert len(rows) == 1
        assert rows[0].date == today
        assert rows[0].total_orders >= 2

    dash = await client.get(
        "/api/v1/super-admin/dashboard", headers=auth(state["super_token"])
    )
    assert dash.status_code == 200, dash.text
    data = dash.json()
    assert data["total_stores"] >= 1
    assert data["active_stores"] >= 1
    assert data["total_orders"] >= 2
    # The only subscription was cancelled, so it must no longer contribute to MRR
    assert data["mrr"] == 0
    assert data["arr"] == 0
