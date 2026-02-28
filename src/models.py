"""
SQLAlchemy ORM models for database entities.
"""

from sqlalchemy import Column, String, Float, DateTime, Integer, ForeignKey
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    """User entity."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    email = Column(String, unique=True)

class Transaction(Base):
    """Transaction entity."""
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    date = Column(String)
    category = Column(String)
    amount = Column(Float)
    description = Column(String)

class Recommendation(Base):
    """AI recommendation entity."""
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    type = Column(String)  # spending_adjustment, investment_move, etc.
    description = Column(String)
    ai_reasoning = Column(String)
    status = Column(String)  # pending, approved, rejected

class AnalysisResult(Base):
    """Stored analysis results."""
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    spending_summary = Column(String)
    cash_flow_prediction = Column(String)
