from pydantic import BaseModel
from datetime import datetime


class BidCreate(BaseModel):
    amount: float


class BidResponse(BaseModel):
    id: str
    amount: float
    bidder_id: str
    artwork_id: str
    created_at: datetime

    class Config:
        from_attributes = True
