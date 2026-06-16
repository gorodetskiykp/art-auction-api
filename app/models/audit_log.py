import uuid
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Кто совершил действие
    actor_id = Column(String, ForeignKey("users.id"), nullable=False)
    actor = relationship("User", foreign_keys=[actor_id])
    
    # Тип действия (CREATE_ARTWORK, APPROVE_LOT, PLACE_BID и т.д.)
    action_type = Column(String, nullable=False)
    
    # Описание (например: "Создан лот 'Закат' от имени пользователя Ivan")
    description = Column(Text, nullable=True)
    
    # Связанный объект (ID лота или ставки)
    target_id = Column(String, nullable=True)
    target_type = Column(String, nullable=True) # 'artwork', 'bid', 'user'

    created_at = Column(DateTime(timezone=True), server_default=func.now())
