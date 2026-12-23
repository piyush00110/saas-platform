"""Audit service."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog
from app.schemas.base import PaginationParams, PaginatedResponse


class AuditService:
    """Audit service for logging actions."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def log(
        self,
        action: str,
        entity_type: str,
        entity_id: Optional[UUID] = None,
        actor_id: Optional[UUID] = None,
        actor_role: Optional[str] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        """Log an audit entry."""
        audit = AuditLog(
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        self.db.add(audit)
        await self.db.flush()
        return audit
    
    async def get_logs(
        self,
        pagination: PaginationParams,
        actor_id: Optional[UUID] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[UUID] = None,
        action: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> "PaginatedResponse[AuditLog]":
        """Get audit logs with filters."""
        query = select(AuditLog)
        
        if actor_id:
            query = query.where(AuditLog.actor_id == actor_id)
        if entity_type:
            query = query.where(AuditLog.entity_type == entity_type)
        if entity_id:
            query = query.where(AuditLog.entity_id == entity_id)
        if action:
            query = query.where(AuditLog.action == action)
        if date_from:
            query = query.where(AuditLog.created_at >= date_from)
        if date_to:
            query = query.where(AuditLog.created_at <= date_to)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(AuditLog.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        logs = result.scalars().all()
        
        return PaginatedResponse.create(logs, total, pagination)
    
    async def get_entity_history(
        self,
        entity_type: str,
        entity_id: UUID,
        pagination: PaginationParams,
    ) -> "PaginatedResponse[AuditLog]":
        """Get audit history for a specific entity."""
        return await self.get_logs(
            pagination=pagination,
            entity_type=entity_type,
            entity_id=entity_id,
        )