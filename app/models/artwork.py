import uuid
from sqlalchemy import Column, String, Text, Float, DateTime, ForeignKey, Enum as SQLEnum, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from datetime import datetime, timezone

from app.core.database import Base


class ArtworkStatus(str, enum.Enum):
    DRAFT = "draft"       # Черновик (редактирование доступно)
    ACTIVE = "active"     # Аукцион идет
    RESERVED = "reserved" # Победитель определен
    SOLD = "sold"         # Сделка завершена
    ARCHIVED = "archived" # Отменен или завершен без продаж


class Artwork(Base):
    __tablename__ = "artworks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    image_url = Column(String, nullable=True)
    
    # Атрибуция
    artist_name = Column(String, nullable=False)
    year_created = Column(String, nullable=True)
    materials = Column(String, nullable=True)
    dimensions = Column(String, nullable=True)
    
    # Финансы
    start_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    buy_now_price = Column(Float, nullable=True)
    bid_increment = Column(Float, default=100.0)
    
    # Даты аукциона
    auction_start = Column(DateTime(timezone=True), nullable=True)
    auction_end = Column(DateTime(timezone=True), nullable=True)
    
    status = Column(SQLEnum(ArtworkStatus), default=ArtworkStatus.DRAFT)
    
    # Связи
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    owner = relationship("User", back_populates="artworks", foreign_keys=[owner_id])
    buyer_id = Column(String, ForeignKey("users.id"), nullable=True)
    buyer = relationship(
        "User", 
        back_populates="purchased_artworks", # <--- Зеркальная связь
        foreign_keys=[buyer_id]
    )
    bids = relationship("Bid", back_populates="artwork", order_by="Bid.created_at")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Вспомогательное свойство (не колонка БД)
    @property
    def is_active_now(self) -> bool:
        now = datetime.now(timezone.utc)
        if self.auction_start and self.auction_end:
            return self.status == ArtworkStatus.ACTIVE and self.auction_start <= now <= self.auction_end
        return False
