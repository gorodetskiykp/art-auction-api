import uuid
from sqlalchemy import Boolean, Column, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String(72), nullable=False) 
    full_name = Column(String, nullable=True)
    role = Column(String, default="buyer", nullable=False) # buyer, artist, admin
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    artworks = relationship(
        "Artwork", 
        back_populates="owner", 
        cascade="all, delete-orphan",
        foreign_keys="Artwork.owner_id"
    )
    
    bids = relationship("Bid", back_populates="bidder")
    
    # Связь с купленными лотами
    purchased_artworks = relationship(
        "Artwork", 
        back_populates="buyer", # <--- Теперь они связаны
        foreign_keys="Artwork.buyer_id"
    )
