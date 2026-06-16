from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import desc, select

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.bid import Bid
from app.schemas.bid import BidCreate, BidResponse
from app.crud.bid import place_bid, place_quick_bid, get_artwork_bids

router = APIRouter()


@router.post("/artworks/{artwork_id}", response_model=BidResponse)
async def create_bid(
    artwork_id: str,
    bid_data: BidCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        new_bid = await place_bid(db, artwork_id, current_user.id, bid_data.amount)
        return new_bid
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/artworks/{artwork_id}/quick", response_model=BidResponse)
async def create_quick_bid(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Сделать ставку одним кликом (текущая цена + шаг)"""
    try:
        new_bid = await place_quick_bid(db, artwork_id, current_user.id)
        return new_bid
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/artworks/{artwork_id}/history", response_model=list[BidResponse])
async def get_bid_history(
    artwork_id: str,
    db: AsyncSession = Depends(get_db)
):
    return await get_artwork_bids(db, artwork_id)


@router.get("/artworks/{artwork_id}/history", response_model=list[BidResponse])
async def get_bid_history(
    artwork_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Получить историю ставок по лоту (от новых к старым)"""
    result = await db.execute(
        select(Bid)
        .where(Bid.artwork_id == artwork_id)
        .order_by(desc(Bid.created_at))
    )
    return result.scalars().all()