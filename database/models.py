# database/models.py
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()

class Product(Base):
    """Таблица товаров (книг)"""
    __tablename__ = 'products'

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    url = Column(String(500), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Связь с историей цен (один товар - много записей цен)
    prices = relationship("PriceHistory", back_populates="product")

class PriceHistory(Base):
    """Таблица истории цен"""
    __tablename__ = 'price_history'

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    price = Column(Float, nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    # Обратная связь
    product = relationship("Product", back_populates="prices")
