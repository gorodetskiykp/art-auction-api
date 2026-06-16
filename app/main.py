from datetime import datetime, timezone
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.future import select
from sqlalchemy import func 

from app.core.config import settings
from app.core.database import engine, Base, async_session_maker
from app.api.v1 import admin, artworks, bids, buyer, users 

# Импортируем модели
from app.models import artwork, audit_log, bid, user
from app.models.artwork import Artwork, ArtworkStatus
from app.models.bid import Bid


async def close_expired_auctions():
    print("🚀 ФОНОВАЯ ЗАДАЧА ЗАПУЩЕНА!") # <-- Добавь эту строку
    while True:
        try:
            async with async_session_maker() as db:
                now = datetime.now(timezone.utc)
                print(f"🕒 Проверка времени: {now}") # <-- И эту
                
                # Ищем активные лоты, у которых вышло время
                result = await db.execute(
                    select(Artwork).where(
                        Artwork.status == ArtworkStatus.ACTIVE,
                        Artwork.auction_end <= now
                    )
                )
                expired_artworks = result.scalars().all()
                
                print(f"🔍 Найдено просроченных лотов: {len(expired_artworks)}") # <-- И эту

                for aw in expired_artworks:
                    print(f"⚙️ Обрабатываю лот: {aw.title}")
                    # 2. Проверяем наличие ставок
                    count_result = await db.execute(
                        select(func.count(Bid.id)).where(Bid.artwork_id == aw.id)
                    )
                    bid_count = count_result.scalar()
                    
                    if bid_count > 0:
                        # Если ставки были — переходим в резерв
                        aw.status = ArtworkStatus.RESERVED
                        
                        # ВАЖНО: Находим последнюю ставку и назначаем победителя
                        last_bid_res = await db.execute(
                            select(Bid)
                            .where(Bid.artwork_id == aw.id)
                            .order_by(Bid.created_at.desc())
                            .limit(1)
                        )
                        last_bid = last_bid_res.scalars().first()
                        
                        if last_bid:
                            aw.buyer_id = last_bid.bidder_id
                            aw.current_price = last_bid.amount # Фиксируем финальную цену
                            
                    else:
                        # Если ставок не было — сразу в архив
                        aw.status = ArtworkStatus.ARCHIVED
                
                if expired_artworks:
                    await db.commit()
                    print(f"✅ Завершено аукционов: {len(expired_artworks)}")
                    
        except Exception as e:
            print(f"❌ Error in background task: {e}")
            
        # Ждем 60 секунд перед следующей проверкой
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создаем таблицы при старте
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Запускаем фоновую задачу
    task = asyncio.create_task(close_expired_auctions())

    yield

    # Корректная остановка задачи при выключении сервера
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
        
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(users.router, prefix="/api/v1", tags=["Users"])
app.include_router(artworks.router, prefix="/api/v1/artworks", tags=["Artworks"])
app.include_router(bids.router, prefix="/api/v1/bids", tags=["Bids"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(buyer.router, prefix="/api/v1/buyer", tags=["Buyer"])


@app.get("/")
def read_root():
    return {"message": "Welcome to Art Auction API", "version": settings.APP_VERSION}
