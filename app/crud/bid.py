from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.bid import Bid
from app.models.artwork import Artwork, ArtworkStatus
from app.schemas.bid import BidCreate


async def place_bid(db: AsyncSession, artwork_id: str, bidder_id: str, amount: float) -> Bid:
    # 1. Находим лот
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        raise ValueError("Лот не найден")
        
    # 2. Проверки
    if artwork.status != ArtworkStatus.ACTIVE:
        raise ValueError(f"Аукцион не активен (статус: {artwork.status})")
        
    if artwork.owner_id == bidder_id:
        raise ValueError("Нельзя делать ставки на свой собственный лот")
        
    if amount <= artwork.current_price:
        raise ValueError(f"Ставка должна быть выше текущей цены ({artwork.current_price})")

    # 3. Обновляем цену лота
    artwork.current_price = amount
    
    # Если ставка достигает цены "Купить сейчас", сразу продаем
    if artwork.buy_now_price and amount >= artwork.buy_now_price:
        artwork.current_price = artwork.buy_now_price
        artwork.status = ArtworkStatus.RESERVED
        artwork.buyer_id = bidder_id

    # 4. Создаем запись о ставке
    new_bid = Bid(
        artwork_id=artwork_id,
        bidder_id=bidder_id,
        amount=amount,
        created_at=datetime.utcnow()
    )
    
    db.add(new_bid)
    
    # 5. Сохраняем все изменения
    await db.flush()
    await db.refresh(artwork)
    await db.refresh(new_bid)
    
    return new_bid


async def place_quick_bid(db: AsyncSession, artwork_id: str, bidder_id: str) -> Bid:
    """Разместить ставку с автоматическим шагом"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        raise ValueError("Лот не найден")

    # Рассчитываем новую цену: текущая + шаг
    next_price = artwork.current_price + (artwork.bid_increment or 100.0)
    
    # Вызываем общую функцию
    return await place_bid(db, artwork_id, bidder_id, next_price)


async def get_artwork_bids(db: AsyncSession, artwork_id: str):
    result = await db.execute(
        select(Bid)
        .where(Bid.artwork_id == artwork_id)
        .order_by(Bid.created_at.desc())
    )
    return result.scalars().all()
