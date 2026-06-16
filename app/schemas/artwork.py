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
    bid_increment: Optional[float] = 100.0
    auction_end: Optional[datetime] = None
    year_created: Optional[str] = None
    materials: Optional[str] = None
    dimensions: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ArtworkResponse(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    artist_name: str
    start_price: float
    current_price: float
    buy_now_price: Optional[float] = None
    bid_increment: Optional[float] = None
    auction_start: Optional[datetime] = None
    auction_end: Optional[datetime] = None
    status: ArtworkStatus
    owner_id: str
    buyer_id: Optional[str] = None
    created_at: datetime
    year_created: Optional[str] = None
    materials: Optional[str] = None
    dimensions: Optional[str] = None

    class Config:
        from_attributes = True


class ArtworkPublicResponse(BaseModel):
    id: str
    title: str
    image_url: Optional[str] = None
    artist_name: str
    current_price: float
    start_price: float
    buy_now_price: Optional[float] = None
    bid_count: int = 0
    auction_end: Optional[datetime] = None
    status: ArtworkStatus
    year_created: Optional[str] = None
    materials: Optional[str] = None   
    dimensions: Optional[str] = None  

    class Config:
        from_attributes = True
