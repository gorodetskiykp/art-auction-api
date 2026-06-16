from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.artwork import ArtworkStatus


class ArtworkCreate(BaseModel):
    title: str
    description: Optional[str] = None
    artist_name: str
    year_created: Optional[str] = None
    materials: Optional[str] = None
    dimensions: Optional[str] = None
    start_price: float
    buy_now_price: Optional[float] = None


class ArtworkResponse(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    artist_name: str
    start_price: float
    current_price: float
    buy_now_price: Optional[float] = None
    status: ArtworkStatus
    owner_id: str
    buyer_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
