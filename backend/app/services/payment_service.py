"""Payment service - Razorpay integration."""
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import razorpay

from app.core.config import get_settings
from app.core.security import verify_razorpay_signature
from app.core.exceptions import NotFoundError, ValidationError, PaymentError
from app.models.payment import PlatformPayment, PaymentStatus
from app.models.order import Order, PaymentStatus as OrderPaymentStatus, PaymentMode
from app.models.subscription import Subscription
from app.schemas.payment import PaymentIntentCreate, RazorpayOrderCreate, RazorpayWebhookPayload


settings = get_settings()


class RazorpayService:
    """Razorpay payment service."""
    
    def __init__(self):
        self.client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        self.mock_mode = bool(
            settings.DEV_MOCK_PAYMENTS
            or not settings.RAZORPAY_KEY_ID
            or "xxx" in settings.RAZORPAY_KEY_ID.lower()
        )
    
    def create_order(self, data: RazorpayOrderCreate) -> Dict[str, Any]:
        """Create Razorpay order (mocked in API testing mode)."""
        if self.mock_mode:
            import time
            import uuid
            return {
                "id": f"order_mock_{uuid.uuid4().hex[:14]}",
                "entity": "order",
                "amount": data.amount,
                "amount_paid": 0,
                "amount_due": data.amount,
                "currency": data.currency,
                "receipt": data.receipt,
                "status": "created",
                "attempts": 0,
                "created_at": int(time.time()),
                "notes": data.notes or {},
            }
        order_data = {
            "amount": data.amount,
            "currency": data.currency,
            "receipt": data.receipt,
            "notes": data.notes or {},
            "payment_capture": 1,  # Auto-capture
        }
        return self.client.order.create(order_data)
    
    def verify_payment_signature(
        self,
        order_id: str,
        payment_id: str,
        signature: str,
    ) -> bool:
        """Verify Razorpay payment signature."""
        payload = f"{order_id}|{payment_id}".encode()
        return verify_razorpay_signature(payload, signature, settings.RAZORPAY_KEY_SECRET)
    
    def get_payment(self, payment_id: str) -> Dict[str, Any]:
        """Get payment details from Razorpay."""
        return self.client.payment.fetch(payment_id)
    
    def capture_payment(self, payment_id: str, amount: int) -> Dict[str, Any]:
        """Capture authorized payment."""
        return self.client.payment.capture(payment_id, amount)
    
    def refund_payment(self, payment_id: str, amount: Optional[int] = None) -> Dict[str, Any]:
        """Refund payment (full or partial)."""
        data = {"amount": amount} if amount else {}
        return self.client.payment.refund(payment_id, data)
    
    def create_subscription(self, plan_id: str, customer_id: str, total_count: int = 12) -> Dict[str, Any]:
        """Create Razorpay subscription."""
        return self.client.subscription.create({
            "plan_id": plan_id,
            "customer_id": customer_id,
            "total_count": total_count,
        })
    
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify webhook signature."""
        return verify_razorpay_signature(payload, signature, settings.RAZORPAY_WEBHOOK_SECRET)


class PaymentService:
    """Payment service for managing payments."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.razorpay = RazorpayService()
    
    async def create_payment_intent(self, data: PaymentIntentCreate, actor_id: Optional[UUID] = None) -> PlatformPayment:
        """Create payment intent."""
        # Create Razorpay order
        receipt = str(data.order_id or data.subscription_id) if (data.order_id or data.subscription_id) else None
        razorpay_order = self.razorpay.create_order(RazorpayOrderCreate(
            amount=data.amount,
            currency=data.currency,
            receipt=receipt,
            notes=data.notes,
        ))
        
        payment = PlatformPayment(
            user_id=actor_id or UUID("00000000-0000-0000-0000-000000000000"),  # Will be set by caller
            order_id=data.order_id,
            subscription_id=data.subscription_id,
            amount=data.amount,
            currency=data.currency,
            provider="razorpay",
            provider_order_id=razorpay_order["id"],
            status=PaymentStatus.PENDING,
            payload_json={
                "razorpay_order": razorpay_order,
                "customer_email": data.customer_email,
                "customer_phone": data.customer_phone,
                "customer_name": data.customer_name,
            },
        )
        
        self.db.add(payment)
        await self.db.flush()
        await self.db.refresh(payment)
        
        return payment
    
    async def handle_razorpay_webhook(self, payload: bytes, signature: str) -> Dict[str, Any]:
        """Handle Razorpay webhook."""
        # Verify signature
        if not self.razorpay.verify_webhook_signature(payload, signature):
            raise ValidationError("Invalid webhook signature")
        
        import json
        webhook_data = json.loads(payload)
        
        event = webhook_data.get("event")
        payment_entity = webhook_data.get("payload", {}).get("payment", {}).get("entity", {})
        
        if event == "payment.captured":
            await self._handle_payment_captured(payment_entity)
        elif event == "payment.failed":
            await self._handle_payment_failed(payment_entity)
        elif event == "order.paid":
            await self._handle_order_paid(payment_entity)
        elif event == "subscription.charged":
            await self._handle_subscription_charged(payment_entity)
        
        return {"status": "ok"}
    
    async def _handle_payment_captured(self, payment_entity: Dict[str, Any]) -> None:
        """Handle successful payment capture."""
        razorpay_order_id = payment_entity.get("order_id")
        razorpay_payment_id = payment_entity.get("id")
        amount = payment_entity.get("amount")
        
        # Find our payment record
        result = await self.db.execute(
            select(PlatformPayment).where(
                PlatformPayment.provider_order_id == razorpay_order_id,
            )
        )
        payment = result.scalar_one_or_none()
        
        if not payment:
            return
        
        # Verify signature
        signature = payment_entity.get("signature")
        if signature and not self.razorpay.verify_payment_signature(
            razorpay_order_id, razorpay_payment_id, signature
        ):
            payment.status = PaymentStatus.FAILED
            await self.db.flush()
            return
        
        # Update payment
        payment.status = PaymentStatus.PAID
        payment.provider_payment_id = razorpay_payment_id
        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature = signature
        payment.processed_at = datetime.utcnow()
        old_payload = payment.payload_json or {}
        payment.payload_json = {**old_payload, "webhook_payload": payment_entity}
        
        # If linked to order, update order
        if payment.order_id:
            await self._update_order_payment(payment.order_id, razorpay_payment_id, signature)
        
        # If linked to subscription, activate (only if currently trialing/past due)
        if payment.subscription_id:
            from app.models.subscription import SubscriptionStatus
            from app.services.subscription_service import SubscriptionService
            sub_service = SubscriptionService(self.db)
            subscription = await sub_service.get_by_id(payment.subscription_id)
            if subscription and subscription.status in (
                SubscriptionStatus.TRIALING,
                SubscriptionStatus.PAST_DUE,
            ):
                await sub_service.activate(payment.subscription_id)
        
        await self.db.flush()
    
    async def _handle_payment_failed(self, payment_entity: Dict[str, Any]) -> None:
        """Handle failed payment."""
        razorpay_order_id = payment_entity.get("order_id")
        
        result = await self.db.execute(
            select(PlatformPayment).where(
                PlatformPayment.provider_order_id == razorpay_order_id,
            )
        )
        payment = result.scalar_one_or_none()
        
        if payment:
            payment.status = PaymentStatus.FAILED
            old_payload = payment.payload_json or {}
            payment.payload_json = {**old_payload, "webhook_payload": payment_entity}
            await self.db.flush()
    
    async def _handle_order_paid(self, payment_entity: Dict[str, Any]) -> None:
        """Handle order paid event."""
        # Similar to payment.captured but for order-level
        pass
    
    async def _handle_subscription_charged(self, payment_entity: Dict[str, Any]) -> None:
        """Handle subscription renewal charge."""
        # Handle subscription renewal
        pass
    
    async def _update_order_payment(
        self,
        order_id: UUID,
        razorpay_payment_id: str,
        signature: str,
    ) -> None:
        """Update order with payment details."""
        result = await self.db.execute(
            select(Order).where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        
        if order:
            from app.models.order import OrderStatus
            order.payment_status = OrderPaymentStatus.PAID
            order.payment_id = razorpay_payment_id
            order.razorpay_payment_id = razorpay_payment_id
            order.razorpay_signature = signature
            order.updated_at = datetime.utcnow()
            
            # Update order status if pending
            if order.order_status == OrderStatus.PENDING:
                order.order_status = OrderStatus.CONFIRMED
                
                # Create status history
                from app.models.order import OrderStatusHistory
                history = OrderStatusHistory(
                    order_id=order.id,
                    from_status=OrderStatus.PENDING,
                    to_status=OrderStatus.CONFIRMED,
                    note="Payment confirmed via Razorpay",
                )
                self.db.add(history)
            
            await self.db.flush()
    
    async def refund_order(
        self,
        order_id: UUID,
        amount: Optional[int] = None,
        actor_id: Optional[UUID] = None,
    ) -> PlatformPayment:
        """Refund order payment."""
        result = await self.db.execute(
            select(Order).where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        
        if not order:
            raise NotFoundError("Order", str(order_id))
        
        if order.payment_status != OrderPaymentStatus.PAID:
            raise ValidationError("Order payment not completed")
        
        if not order.razorpay_payment_id:
            raise ValidationError("No Razorpay payment ID found")
        
        # Process refund via Razorpay
        refund_amount = amount or order.total_amount
        refund = self.razorpay.refund_payment(order.razorpay_payment_id, refund_amount)
        
        # Create refund payment record
        refund_payment = PlatformPayment(
            user_id=actor_id,
            order_id=order_id,
            amount=refund_amount,
            currency=order.currency,
            provider="razorpay",
            provider_payment_id=refund["id"],
            status=PaymentStatus.REFUNDED,
            payload_json={"razorpay_refund": refund, "original_payment_id": order.razorpay_payment_id},
            processed_at=datetime.utcnow(),
        )
        
        self.db.add(refund_payment)
        
        # Update order
        order.payment_status = OrderPaymentStatus.REFUNDED if amount is None else OrderPaymentStatus.PARTIALLY_REFUNDED
        order.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(refund_payment)
        
        return refund_payment