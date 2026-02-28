"""
Database access layer for transaction and recommendation persistence.

Handles:
- Connection pooling and session management
- CRUD operations for all entities
- Transaction logging and audit trails
- Error handling and rollback logic
"""

import os
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError

from models import Base, User, Transaction, Recommendation, AnalysisResult

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and operations."""
    
    def __init__(self, db_url: Optional[str] = None):
        """
        Initialize database manager.
        
        Args:
            db_url: Database connection URL. Uses DATABASE_URL env var if not provided.
        """
        if db_url is None:
            db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/wealthsimple")
        
        self.db_url = db_url
        
        try:
            # Create engine with connection pooling
            self.engine = create_engine(
                db_url,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                echo=False,
                connect_args={"connect_timeout": 10}
            )
            
            # Create tables if they don't exist
            Base.metadata.create_all(self.engine)
            
            # Create session factory
            self.SessionLocal = sessionmaker(bind=self.engine)
            
            logger.info("Database connection established successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}")
            raise
    
    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    def close(self):
        """Close all connections."""
        self.engine.dispose()


# Global database manager instance
_db_manager = None


def get_db_manager() -> DatabaseManager:
    """Get or create the global database manager."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def get_db_session() -> Session:
    """Create a new database session."""
    manager = get_db_manager()
    return manager.get_session()


# ========== User Operations ==========

def create_user(username: str, email: str) -> Optional[User]:
    """Create a new user."""
    session = get_db_session()
    try:
        # Check if user exists
        existing = session.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        if existing:
            logger.warning(f"User already exists: {username}")
            return existing
        
        # Create new user
        user = User(username=username, email=email)
        session.add(user)
        session.commit()
        logger.info(f"User created: {username}")
        return user
    
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Error creating user: {str(e)}")
        return None
    
    finally:
        session.close()


def get_or_create_demo_user() -> Optional[User]:
    """Get or create the demo user for testing."""
    return create_user("demo_user", "demo@wealthsimple.local")


def get_user_by_id(user_id: int) -> Optional[User]:
    """Get user by ID."""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.id == user_id).first()
        return user
    finally:
        session.close()


# ========== Transaction Operations ==========

def save_transactions(user_id: int, transactions: List[Dict]) -> bool:
    """
    Save multiple transactions to database.
    
    Args:
        user_id: User ID
        transactions: List of transaction dictionaries
    
    Returns:
        Success status
    """
    session = get_db_session()
    try:
        for trans_data in transactions:
            transaction = Transaction(
                user_id=user_id,
                date=trans_data.get("date"),
                category=trans_data.get("category"),
                amount=trans_data.get("amount"),
                description=trans_data.get("description", ""),
                transaction_type=trans_data.get("transaction_type", "expense")
            )
            session.add(transaction)
        
        session.commit()
        logger.info(f"Saved {len(transactions)} transactions for user {user_id}")
        return True
    
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Error saving transactions: {str(e)}")
        return False
    
    finally:
        session.close()


def get_user_transactions(user_id: int, limit: int = 1000) -> List[Dict]:
    """
    Retrieve user's transactions.
    
    Args:
        user_id: User ID
        limit: Maximum number of transactions to retrieve
    
    Returns:
        List of transaction dictionaries
    """
    session = get_db_session()
    try:
        transactions = session.query(Transaction).filter(
            Transaction.user_id == user_id
        ).order_by(Transaction.date.desc()).limit(limit).all()
        
        result = [
            {
                "id": t.id,
                "date": t.date.isoformat() if t.date else None,
                "category": t.category,
                "amount": float(t.amount),
                "description": t.description,
                "transaction_type": t.transaction_type,
                "created_at": t.created_at.isoformat() if t.created_at else None
            }
            for t in transactions
        ]
        
        return result
    
    except SQLAlchemyError as e:
        logger.error(f"Error retrieving transactions: {str(e)}")
        return []
    
    finally:
        session.close()


def delete_user_transactions(user_id: int) -> bool:
    """Delete all transactions for a user."""
    session = get_db_session()
    try:
        session.query(Transaction).filter(Transaction.user_id == user_id).delete()
        session.commit()
        logger.info(f"Deleted all transactions for user {user_id}")
        return True
    
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Error deleting transactions: {str(e)}")
        return False
    
    finally:
        session.close()


# ========== Recommendation Operations ==========

def save_recommendation(
    user_id: int,
    rec_type: str,
    title: str,
    description: str,
    ai_reasoning: str,
    estimated_impact: Optional[float] = None
) -> Optional[int]:
    """
    Save AI recommendation to database.
    
    Args:
        user_id: User ID
        rec_type: Type of recommendation
        title: Recommendation title
        description: Recommendation description
        ai_reasoning: AI's reasoning
        estimated_impact: Estimated financial impact
    
    Returns:
        Recommendation ID or None if failed
    """
    session = get_db_session()
    try:
        recommendation = Recommendation(
            user_id=user_id,
            type=rec_type,
            title=title,
            description=description,
            ai_reasoning=ai_reasoning,
            estimated_impact=estimated_impact,
            status="pending"
        )
        session.add(recommendation)
        session.commit()
        rec_id = recommendation.id
        logger.info(f"Recommendation saved: {rec_id}")
        return rec_id
    
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Error saving recommendation: {str(e)}")
        return None
    
    finally:
        session.close()


def get_pending_recommendations(user_id: int) -> List[Dict]:
    """Get recommendations awaiting user approval."""
    session = get_db_session()
    try:
        recommendations = session.query(Recommendation).filter(
            (Recommendation.user_id == user_id) & 
            (Recommendation.status == "pending")
        ).order_by(Recommendation.created_at.desc()).all()
        
        result = [
            {
                "id": r.id,
                "type": r.type,
                "title": r.title,
                "description": r.description,
                "ai_reasoning": r.ai_reasoning,
                "estimated_impact": float(r.estimated_impact) if r.estimated_impact else None,
                "status": r.status,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in recommendations
        ]
        
        return result
    
    except SQLAlchemyError as e:
        logger.error(f"Error retrieving recommendations: {str(e)}")
        return []
    
    finally:
        session.close()


def update_recommendation_status(
    recommendation_id: int,
    status: str,
    user_notes: Optional[str] = None
) -> bool:
    """
    Update recommendation approval status.
    
    Args:
        recommendation_id: Recommendation ID
        status: New status (approved, rejected)
        user_notes: Optional user's notes
    
    Returns:
        Success status
    """
    session = get_db_session()
    try:
        recommendation = session.query(Recommendation).filter(
            Recommendation.id == recommendation_id
        ).first()
        
        if not recommendation:
            return False
        
        recommendation.status = status
        if user_notes:
            recommendation.user_notes = user_notes
        recommendation.updated_at = datetime.utcnow()
        
        session.commit()
        logger.info(f"Recommendation {recommendation_id} updated to {status}")
        return True
    
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Error updating recommendation: {str(e)}")
        return False
    
    finally:
        session.close()


def get_recommendation_stats(user_id: int) -> Dict:
    """Get recommendation statistics for a user."""
    session = get_db_session()
    try:
        total = session.query(func.count(Recommendation.id)).filter(
            Recommendation.user_id == user_id
        ).scalar()
        
        approved = session.query(func.count(Recommendation.id)).filter(
            (Recommendation.user_id == user_id) &
            (Recommendation.status == "approved")
        ).scalar()
        
        rejected = session.query(func.count(Recommendation.id)).filter(
            (Recommendation.user_id == user_id) &
            (Recommendation.status == "rejected")
        ).scalar()
        
        pending = session.query(func.count(Recommendation.id)).filter(
            (Recommendation.user_id == user_id) &
            (Recommendation.status == "pending")
        ).scalar()
        
        return {
            "total": total,
            "approved": approved,
            "rejected": rejected,
            "pending": pending
        }
    
    except SQLAlchemyError as e:
        logger.error(f"Error getting stats: {str(e)}")
        return {"error": str(e)}
    
    finally:
        session.close()


# ========== Analysis Results Operations ==========

def save_analysis_result(
    user_id: int,
    analysis_type: str,
    result_json: Dict[str, Any]
) -> bool:
    """
    Save analysis result to database.
    
    Args:
        user_id: User ID
        analysis_type: Type of analysis
        result_json: Analysis result as JSON
    
    Returns:
        Success status
    """
    session = get_db_session()
    try:
        import json
        analysis = AnalysisResult(
            user_id=user_id,
            analysis_type=analysis_type,
            result_json=json.dumps(result_json)
        )
        session.add(analysis)
        session.commit()
        logger.info(f"Analysis result saved for user {user_id}")
        return True
    
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Error saving analysis: {str(e)}")
        return False
    
    finally:
        session.close()


def get_latest_analysis(user_id: int, analysis_type: str) -> Optional[Dict]:
    """Get the latest analysis result of a specific type."""
    session = get_db_session()
    try:
        import json
        analysis = session.query(AnalysisResult).filter(
            (AnalysisResult.user_id == user_id) &
            (AnalysisResult.analysis_type == analysis_type)
        ).order_by(AnalysisResult.created_at.desc()).first()
        
        if analysis:
            return {
                "id": analysis.id,
                "type": analysis.analysis_type,
                "result": json.loads(analysis.result_json),
                "created_at": analysis.created_at.isoformat()
            }
        return None
    
    except (SQLAlchemyError, Exception) as e:
        logger.error(f"Error retrieving analysis: {str(e)}")
        return None
    
    finally:
        session.close()


# ========== Health Check ==========

def health_check() -> bool:
    """Check if database connection is healthy."""
    try:
        session = get_db_session()
        session.execute("SELECT 1")
        session.close()
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return False
