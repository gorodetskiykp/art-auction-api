from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.artwork import Artwork, ArtworkStatus
from app.models.audit_log import AuditLog
from app.models.bid import Bid
from app.models.user import User

from app.core.database import get_db
from app.api.deps import get_current_active_user, get_current_admin_user, get_current_user
from app.schemas.artwork import ArtworkCreate, ArtworkPublicResponse, ArtworkResponse
from app.crud.artwork import (
    activate_artwork,
    buy_artwork_now,
    cancel_auction, 
    create_artwork, 
    delete_artwork,
    extend_auction,
    finalize_sale,
    get_artwork_by_id,
    get_artwork_public_info,
    restore_artwork_from_archive,
    update_artwork,
)
from app.services.logger import log_action

router = APIRouter()


@router.post("/", response_model=ArtworkResponse)
async def create_new_artwork(
    artwork_data: ArtworkCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    target_owner_id: str = Query(None) # Только для админа
):
    # Логика определения владельца
    final_owner_id = current_user.id
    
    # Если это админ и он указал другого владельца
    if current_user.role == "admin" and target_owner_id:
        final_owner_id = target_owner_id
        
    new_artwork = await create_artwork(db, artwork_data, final_owner_id)
    
    # Пишем в лог
    desc = f"Создан лот '{new_artwork.title}'"
    if final_owner_id != current_user.id:
        desc += f" от имени пользователя {final_owner_id}"
        
    await log_action(db, current_user.id, "CREATE_ARTWORK", desc, new_artwork.id, "artwork")
    
    return new_artwork


@router.get("/", response_model=list[ArtworkResponse])
async def get_all_active_artworks(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """Получить список всех активных лотов"""
    result = await db.execute(
        select(Artwork)
        .where(Artwork.status == ArtworkStatus.ACTIVE)
        .order_by(desc(Artwork.created_at))
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/history", response_model=list[dict])
async def get_activity_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """История действий: своих (для художника) или всех (для админа)"""
    query = select(AuditLog)
    
    if current_user.role != "admin":
        # Художник видит только то, что касается его лотов или его действий
        # Для простоты пока покажем только его личные действия
        query = query.where(AuditLog.actor_id == current_user.id)
        
    # Для админа можно добавить фильтр по дате или типу
    result = await db.execute(query.order_by(AuditLog.created_at.desc()).limit(50))
    logs = result.scalars().all()
    
    # Преобразуем в словарь для ответа
    return [
        {
            "id": log.id,
            "action": log.action_type,
            "description": log.description,
            "date": log.created_at,
            "actor_id": log.actor_id
        } for log in logs
    ]


@router.get("/my", response_model=list[ArtworkResponse])
async def get_my_artworks(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Получить ВСЕ лоты текущего пользователя (включая черновики и проданные)"""
    result = await db.execute(
        select(Artwork)
        .where(Artwork.owner_id == current_user.id)
        .order_by(desc(Artwork.created_at))
    )
    return result.scalars().all()


@router.post("/{artwork_id}/buy-now", response_model=ArtworkResponse)
async def buy_artwork_now(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    result = await db.execute(select(Artwork).where(Artwork.id == artwork_id))
    artwork = result.scalars().first()
    
    if not artwork:
        raise HTTPException(status_code=404, detail="Лот не найден")
    if artwork.status != ArtworkStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Аукцион не активен")
    if not artwork.buy_now_price:
        raise HTTPException(status_code=400, detail="У лота нет цены мгновенной покупки")
    if artwork.owner_id == current_user.id:
        raise HTTPException(status_code=403, detail="Нельзя купить свой лот")

    # --- ДОБАВЛЯЕМ ЗАПИСЬ В ЛОГ СТАВОК ---
    final_bid = Bid(
        artwork_id=artwork_id,
        bidder_id=current_user.id,
        amount=artwork.buy_now_price,
        created_at=datetime.utcnow()
    )
    db.add(final_bid)
    # -------------------------------------

    # Обновляем лот
    artwork.status = ArtworkStatus.RESERVED
    artwork.buyer_id = current_user.id
    artwork.current_price = artwork.buy_now_price
    
    await db.flush()
    await db.refresh(artwork)
    return artwork


@router.post("/{artwork_id}/finalize", response_model=ArtworkResponse)
async def finalize_artwork_sale(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Только владелец может подтвердить продажу"""
    artwork = await get_artwork_by_id(db, artwork_id)
    if not artwork or artwork.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    try:
        return await finalize_sale(db, artwork_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{artwork_id}/extend", response_model=ArtworkResponse)
async def extend_artwork_auction(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Владелец может продлить/перезапустить аукцион"""
    artwork = await get_artwork_by_id(db, artwork_id)
    if not artwork or artwork.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    try:
        return await extend_auction(db, artwork_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{artwork_id}/public", response_model=ArtworkPublicResponse)
async def get_public_artwork_stats(
    artwork_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Статистика лота для гостей: цена и ажиотаж"""
    data = await get_artwork_public_info(db, artwork_id)
    if not data:
        raise HTTPException(status_code=404, detail="Artwork not found")
        
    # Формируем ответ
    response_data = data["artwork"].__dict__.copy()
    response_data["bid_count"] = data["bid_count"]
    
    # Убираем лишние поля SQLAlchemy (_sa_instance_state)
    response_data.pop("_sa_instance_state", None)
    
    return response_data


@router.post("/{artwork_id}/activate", response_model=ArtworkResponse)
async def activate_lot(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        return await activate_artwork(db, artwork_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))    


@router.post("/{artwork_id}/archive", response_model=ArtworkResponse)
async def archive_artwork(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Отмена аукциона владельцем"""
    artwork = await get_artwork_by_id(db, artwork_id)
    if not artwork or artwork.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав")
        
    if artwork.status not in [ArtworkStatus.ACTIVE, ArtworkStatus.DRAFT]:
        raise HTTPException(status_code=400, detail="Нельзя архивировать лот в этом статусе")
        
    artwork.status = ArtworkStatus.ARCHIVED
    await db.flush()
    await db.refresh(artwork)
    return artwork


@router.put("/{artwork_id}", response_model=ArtworkResponse)
async def edit_artwork(
    artwork_id: str,
    artwork_data: ArtworkCreate, # Используем ту же схему создания
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        # Преобразуем Pydantic модель в словарь, убирая None значения
        update_dict = artwork_data.dict(exclude_unset=True)
        return await update_artwork(db, artwork_id, current_user.id, update_dict)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{artwork_id}")
async def remove_artwork(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        await delete_artwork(db, artwork_id, current_user.id)
        return {"message": "Лот успешно удален"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{artwork_id}/restore", response_model=ArtworkResponse)
async def restore_lot(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        return await restore_artwork_from_archive(db, artwork_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{artwork_id}/cancel", response_model=ArtworkResponse)
async def cancel_lot(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        return await cancel_auction(db, artwork_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    

@router.get("/my-wins", response_model=list[ArtworkResponse])
async def get_my_wins(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Получить лоты, которые выиграл текущий пользователь"""
    result = await db.execute(
        select(Artwork)
        .where(Artwork.buyer_id == current_user.id)
        .order_by(desc(Artwork.updated_at))
    )
    return result.scalars().all()


@router.post("/{artwork_id}/decline-deal", response_model=ArtworkResponse)
async def decline_deal(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Художник отменяет сделку на этапе резерва"""
    try:
        return await cancel_auction(db, artwork_id, current_user.id) 
        # Мы можем переиспользовать функцию cancel_auction, 
        # если добавим в нее проверку статуса RESERVED
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
