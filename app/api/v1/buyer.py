from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.schemas.buyer import BuyerDashboardResponse, ArtworkDetailResponse
from app.crud.buyer import get_buyer_dashboard, get_artwork_details_with_bids
from app.crud.artwork import get_artwork_by_id

router = APIRouter()


@router.get("/dashboard", response_model=BuyerDashboardResponse)
async def get_my_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Кабинет покупателя: мои ставки и активные аукционы"""
    return await get_buyer_dashboard(db, current_user.id)


@router.get("/artworks/{artwork_id}/details", response_model=ArtworkDetailResponse)
async def get_artwork_for_buyer(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Страница лота: информация о картине, художнике и моих ставках"""
    data = await get_artwork_details_with_bids(db, artwork_id, current_user.id)
    if not data:
        raise HTTPException(status_code=404, detail="Artwork not found")
    return data
