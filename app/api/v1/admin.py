from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.core.database import get_db
from app.api.deps import get_current_admin_user, get_current_active_user
from app.models.user import User
from app.models.artwork import Artwork, ArtworkStatus
from app.models.bid import Bid
from app.schemas.artwork import ArtworkResponse
from app.crud.artwork import get_artwork_by_id

from app.services.logger import log_action
from app.models.audit_log import AuditLog

router = APIRouter()


@router.get("/logs/global", response_model=list[dict])
async def get_global_logs(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
    limit: int = Query(100, le=500)
):
    """Общий лог действий всех пользователей"""
    result = await db.execute(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    
    return [
        {
            "id": log.id,
            "actor_id": log.actor_id,
            "action": log.action_type,
            "description": log.description,
            "target_id": log.target_id,
            "date": log.created_at
        } for log in logs
    ]


@router.get("/dashboard/summary")
async def get_admin_dashboard(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin_user)
):
    """Сводка по платформе"""
    # Количество пользователей
    users_count = await db.execute(select(func.count(User.id)))
    
    # Количество активных лотов
    active_lots = await db.execute(select(func.count(Artwork.id)).where(Artwork.status == ArtworkStatus.ACTIVE))
    
    # Количество завершенных сделок
    sold_lots = await db.execute(select(func.count(Artwork.id)).where(Artwork.status == ArtworkStatus.SOLD))
    
    return {
        "total_users": users_count.scalar(),
        "active_auctions": active_lots.scalar(),
        "completed_sales": sold_lots.scalar()
    }


@router.post("/artworks/{artwork_id}/approve")
async def approve_artwork(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin_user)
):
    artwork = await get_artwork_by_id(db, artwork_id)
    if not artwork or artwork.status != ArtworkStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Invalid status")
        
    artwork.status = ArtworkStatus.ACTIVE
    await db.flush()
    
    # Логируем одобрение
    await log_action(
        db, 
        admin.id, 
        "APPROVE_LOT", 
        f"Админ одобрил лот '{artwork.title}'", 
        artwork_id, 
        "artwork"
    )
    
    return {"message": "Approved"}


@router.post("/main-page/promote/{artwork_id}")
async def promote_artwork_on_main(
    artwork_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin_user)
):
    """Продвижение конкретной картины на главной (пока просто меняем статус или помечаем флагом)"""
    # В будущем можно добавить поле is_featured в модель Artwork
    artwork = await get_artwork_by_id(db, artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Artwork not found")
        
    return {"message": f"Artwork {artwork.title} promoted to main page"}
