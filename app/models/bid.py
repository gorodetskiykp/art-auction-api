import uuid
from sqlalchemy import Column, String, Float, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Bid(Base):
    __tablename__ = "bids"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    
    # Сумма ставки
    amount = Column(Float, nullable=False)
    
    # Кто сделал ставку
    bidder_id = Column(String, ForeignKey("users.id"), nullable=False)
    bidder = relationship("User", back_populates="bids")
    
    # На какой лот ставка
    artwork_id = Column(String, ForeignKey("artworks.id"), nullable=False)
    artwork = relationship("Artwork", back_populates="bids")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
