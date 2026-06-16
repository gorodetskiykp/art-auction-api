from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.schemas.artwork import ArtworkResponse
from app.schemas.bid import BidResponse
from app.schemas.user import UserResponse


class BuyerDashboardResponse(BaseModel):
    my_bids: List[BidResponse]
    active_auctions: List[ArtworkResponse]


class ArtworkDetailResponse(BaseModel):
    artwork: ArtworkResponse
    artist: UserResponse
    my_last_bid: Optional[BidResponse] = None
    recent_bids: List[BidResponse]
