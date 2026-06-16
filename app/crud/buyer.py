from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from app.models.artwork import Artwork, ArtworkStatus
from app.models.bid import Bid
from app.models.user import User


async def get_buyer_dashboard(db: AsyncSession, buyer_id: str):
    """Получает сводную информацию для покупателя"""
    
    # 1. Мои ставки (история)
    bids_stmt = select(Bid).where(Bid.bidder_id == buyer_id).order_by(Bid.created_at.desc())
    bids_result = await db.execute(bids_stmt)
    my_bids = bids_result.scalars().all()
    
    # Получаем ID лотов, на которые я ставил
    artwork_ids = [bid.artwork_id for bid in my_bids]
    
    # 2. Активные лоты, где я участвую (чтобы видеть текущую цену и дату конца)
    active_lots_stmt = select(Artwork).where(
        Artwork.id.in_(artwork_ids),
        Artwork.status == ArtworkStatus.ACTIVE
    ).options(joinedload(Artwork.owner)) # Подгружаем данные художника сразу
    
    active_lots_result = await db.execute(active_lots_stmt)
    active_lots = active_lots_result.scalars().unique().all()
    
    return {
        "my_bids": my_bids,
        "active_auctions": active_lots
    }


async def get_artwork_details_with_bids(db: AsyncSession, artwork_id: str, buyer_id: str):
    """Детальная страница лота для покупателя"""
    # Получаем лот с данными владельца
    stmt = select(Artwork).where(Artwork.id == artwork_id).options(joinedload(Artwork.owner))
    result = await db.execute(stmt)
    artwork = result.scalars().first()
    
    if not artwork:
        return None
        
    # Получаем последнюю ставку этого покупателя на этот лот
    last_bid_stmt = select(Bid).where(
        Bid.artwork_id == artwork_id, 
        Bid.bidder_id == buyer_id
    ).order_by(Bid.created_at.desc()).limit(1)
    
    bid_result = await db.execute(last_bid_stmt)
    my_last_bid = bid_result.scalars().first()
    
    # Получаем историю ставок (топ-5 последних)
    history_stmt = select(Bid).where(
        Bid.artwork_id == artwork_id
    ).order_by(Bid.created_at.desc()).limit(5)
    
    history_result = await db.execute(history_stmt)
    bid_history = history_result.scalars().all()
    
    return {
        "artwork": artwork,
        "artist": artwork.owner,
        "my_last_bid": my_last_bid,
        "recent_bids": bid_history
    }
