"""Webhooks API routes."""
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_razorpay_signature
from app.core.config import get_settings
from app.services.payment_service import PaymentService


settings = get_settings()

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(..., alias="X-Razorpay-Signature"),
    db: AsyncSession = Depends(get_db),
):
    """Handle Razorpay webhooks."""
    # Get raw body
    payload = await request.body()
    
    # Verify signature
    if not verify_razorpay_signature(payload, x_razorpay_signature, settings.RAZORPAY_WEBHOOK_SECRET):
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Process webhook
    payment_service = PaymentService(db)
    await payment_service.handle_razorpay_webhook(payload, x_razorpay_signature)
    
    return {"status": "ok"}


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(..., alias="Stripe-Signature"),
    db: AsyncSession = Depends(get_db),
):
    """Handle Stripe webhooks (placeholder)."""
    # In production, verify Stripe signature and process events
    # For now, just acknowledge
    return {"status": "ok"}


@router.post("/shiprocket")
async def shiprocket_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Handle Shiprocket webhooks for order tracking (placeholder)."""
    return {"status": "ok"}