"""Database column types with cross-dialect variants.

Production uses PostgreSQL native types (UUID, JSONB, INET, ARRAY). For the
lightweight API testing mode (SQLite / aiosqlite) the same declarations fall
back to portable equivalents so the full test-suite can run anywhere without
a PostgreSQL server.
"""
from uuid import UUID
from typing import Any

from sqlalchemy import JSON, String, Uuid
from sqlalchemy.dialects.postgresql import (
    ARRAY as PG_ARRAY,
    INET as PG_INET,
    JSONB as PG_JSONB,
    UUID as PG_UUID,
)


def GUID(as_uuid: bool = True):
    """UUID column type (native UUID on PostgreSQL, Uuid on SQLite)."""
    return PG_UUID(as_uuid=as_uuid).with_variant(Uuid(as_uuid=as_uuid), "sqlite")


# JSONB on PostgreSQL, plain JSON (serialized by the engine) on SQLite.
JSONType: Any = PG_JSONB().with_variant(JSON(), "sqlite")

# INET on PostgreSQL, string on SQLite.
INETType: Any = PG_INET().with_variant(String(45), "sqlite")


def ARRAY(item_type: Any):
    """PostgreSQL ARRAY with a JSON fallback for SQLite."""
    return PG_ARRAY(item_type).with_variant(JSON(), "sqlite")
