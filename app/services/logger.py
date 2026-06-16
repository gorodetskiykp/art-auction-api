from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog


async def log_action(
    db: AsyncSession, 
    actor_id: str, 
    action_type: str, 
    description: str, 
    target_id: str = None, 
    target_type: str = None
):
    log_entry = AuditLog(
        actor_id=actor_id,
        action_type=action_type,
        description=description,
        target_id=target_id,
        target_type=target_type
    )
    db.add(log_entry)
    await db.flush()
