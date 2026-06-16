from datetime import datetime, timezone
import pytz

from sqlalchemy import delete, func

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.artwork import Artwork, ArtworkStatus
from app.models.bid import Bid
from app.schemas.artwork import ArtworkCreate


async def create_artwork(db: AsyncSession, artwork_data: ArtworkCreate, owner_id: str) -> Artwork:
    """Создание нового лота"""
    
    # --- НАЧАЛО ВСТАВКИ КОДА ---
    if artwork_data.auction_end:
        # Если дата пришла без часового пояса (например, из HTML input), 
        # считаем её московским временем и переводим в UTC
        if artwork_data.auction_end.tzinfo is None:
            local_tz = pytz.timezone('Europe/Moscow')
            local_dt = local_tz.localize(artwork_data.auction_end)
            artwork_data.auction_end = local_dt.astimezone(pytz.utc)
    # --- КОНЕЦ ВСТАВКИ КОДА ---

    db_artwork = Artwork(
        **artwork_data.dict(),
        owner_id=owner_id,
        status=ArtworkStatus.DRAFT,
        current_price=artwork_data.start_price
    )
    db.add(db_artwork)
    await db.flush()
    await db.refresh(db_artwork)
    return db_artwork


async def get_artwork_by_id(db: AsyncSession, artwork_id: str):
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    return result.scalars().first()


async def buy_artwork_now(db: AsyncSession, artwork_id: str, buyer_id: str) -> Artwork:
    """Мгновенная покупка -> сразу в РЕЗЕРВ"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        return None
        
    if artwork.status != ArtworkStatus.ACTIVE:
        raise ValueError("Аукцион не активен")
        
    if not artwork.buy_now_price:
        raise ValueError("У лота нет фиксированной цены")

    artwork.status = ArtworkStatus.RESERVED # <-- Меняем на RESERVE
    artwork.buyer_id = buyer_id
    artwork.current_price = artwork.buy_now_price
    
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def reserve_artwork(db: AsyncSession, artwork_id: str, buyer_id: str) -> Artwork:
    """Перевод лота в резерв после победы в аукционе"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        return None
        
    if artwork.status != ArtworkStatus.ACTIVE:
        raise ValueError("Аукцион не активен")

    artwork.status = ArtworkStatus.RESERVED
    artwork.buyer_id = buyer_id
    
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def finalize_sale(db: AsyncSession, artwork_id: str) -> Artwork:
    """Художник подтверждает, что деньги получены -> ПРОДАНО"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.status != ArtworkStatus.RESERVED:
        raise ValueError("Лот не находится в резерве")
        
    artwork.status = ArtworkStatus.SOLD
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def extend_auction(db: AsyncSession, artwork_id: str) -> Artwork:
    """Художник решает продлить аукцион (возврат из резерва или черновика)"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        return None
        
    # Можно возвращать в ACTIVE только из DRAFT или RESERVED
    if artwork.status not in [ArtworkStatus.DRAFT, ArtworkStatus.RESERVED]:
        raise ValueError("Невозможно продлить аукцион в текущем статусе")

    artwork.status = ArtworkStatus.ACTIVE
    # Если возвращаем из резерва, можно очистить buyer_id, если нужно
    artwork.buyer_id = None 
    
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def get_user_artworks(db: AsyncSession, owner_id: str):
    """Получить все лоты конкретного художника"""
    result = await db.execute(select(Artwork).where(Artwork.owner_id == owner_id))
    return result.scalars().all()


async def get_artwork_public_info(db: AsyncSession, artwork_id: str):
    """Получает публичную информацию о лоте + количество ставок"""
    # Получаем сам лот
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        return None
        
    # Считаем количество ставок
    count_result = await db.execute(
        select(func.count(Bid.id)).where(Bid.artwork_id == artwork_id)
    )
    bid_count = count_result.scalar()
    
    # Добавляем виртуальное поле в объект (или возвращаем словарь)
    # Для простоты вернем словарь, так как в модели нет поля bid_count
    return {
        "artwork": artwork,
        "bid_count": bid_count
    }


async def activate_artwork(db: AsyncSession, artwork_id: str, owner_id: str) -> Artwork:
    """Художник самостоятельно запускает аукцион"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.owner_id != owner_id:
        raise ValueError("Лот не найден или нет прав")
        
    if artwork.status != ArtworkStatus.DRAFT:
        raise ValueError("Активировать можно только черновик")
        
    # Проверка обязательных полей для старта
    if not artwork.auction_end:
        raise ValueError("Укажите дату окончания аукциона")
        
    artwork.status = ArtworkStatus.ACTIVE
    artwork.auction_start = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def update_artwork(
    db: AsyncSession, 
    artwork_id: str, 
    owner_id: str, 
    update_data: dict
) -> Artwork:
    """Обновление данных лота"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.owner_id != owner_id:
        raise ValueError("Лот не найден или нет прав")
        
    if artwork.status != ArtworkStatus.DRAFT:
        raise ValueError("Редактировать можно только черновики")

    # Обновляем только переданные поля
    for key, value in update_data.items():
        if hasattr(artwork, key) and value is not None:
            setattr(artwork, key, value)
            
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def delete_artwork(db: AsyncSession, artwork_id: str, owner_id: str) -> bool:
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.owner_id != owner_id:
        raise ValueError("Лот не найден или нет прав")
        
    if artwork.status not in (ArtworkStatus.DRAFT, ArtworkStatus.ARCHIVED):
        raise ValueError("Удалить можно только черновик или архив")
        
    await db.delete(artwork)
    return True


async def archive_artwork(db: AsyncSession, artwork_id: str, owner_id: str) -> Artwork:
    """Отмена аукциона владельцем"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.owner_id != owner_id:
        raise ValueError("Нет прав")
        
    if artwork.status != ArtworkStatus.ACTIVE:
        raise ValueError("Отменить можно только активный аукцион")

    # ПРОВЕРКА НА СТАВКИ
    count_result = await db.execute(select(func.count(Bid.id)).where(Bid.artwork_id == artwork_id))
    if count_result.scalar() > 0:
        raise ValueError("Нельзя отменить аукцион, в котором уже участвуют люди (есть ставки)")
        
    artwork.status = ArtworkStatus.DRAFT
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def restore_artwork_from_archive(db: AsyncSession, artwork_id: str, owner_id: str) -> Artwork:
    """Возврат лота в черновики с полной очисткой"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.owner_id != owner_id:
        raise ValueError("Лот не найден или нет прав")
        
    # 1. Удаляем ВСЕ ставки этого лота
    await db.execute(delete(Bid).where(Bid.artwork_id == artwork_id))
    
    # 2. Сбрасываем данные лота
    artwork.status = ArtworkStatus.DRAFT
    artwork.buyer_id = None
    artwork.current_price = artwork.start_price
    artwork.auction_start = None
    artwork.auction_end = None
    
    await db.flush()
    await db.refresh(artwork)
    return artwork


async def cancel_auction(db: AsyncSession, artwork_id: str, owner_id: str) -> Artwork:
    """Отмена активного аукциона с возвратом в черновики"""
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork or artwork.owner_id != owner_id:
        raise ValueError("Лот не найден или нет прав")
        
    if artwork.status not in (ArtworkStatus.ACTIVE, ArtworkStatus.RESERVED):
        raise ValueError("Отменить можно только активный аукцион или зарезервированный лот")

    # Проверка на наличие ставок (если хочешь запретить отмену при ставках)
    if artwork.status == ArtworkStatus.ACTIVE:
        count_result = await db.execute(select(func.count(Bid.id)).where(Bid.artwork_id == artwork_id))
        if count_result.scalar() > 0:
            raise ValueError("Нельзя отменить аукцион, в котором уже есть ставки")

    # 1. Удаляем ставки (чтобы история не мешала новому запуску)
    await db.execute(delete(Bid).where(Bid.artwork_id == artwork_id))

    # 2. Сбрасываем данные
    artwork.status = ArtworkStatus.DRAFT
    artwork.buyer_id = None
    artwork.current_price = artwork.start_price
    artwork.auction_start = None
    
    await db.flush()
    await db.refresh(artwork)
    return artwork
