"""
Pydantic schemas for Datasets.
"""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class DatasetResponse(BaseModel):
    id: str
    filename: str
    size_bytes: int
    row_count: int
    profile_data: Any | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
