import logging
import os
from datetime import datetime, date, timedelta
from typing import List, Optional

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import (Column, DateTime, Float, ForeignKey, Integer, String,
                        create_engine, func)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship, sessionmaker

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Security configuration
API_KEY = "b825571844decde2ef8cb66c0a5ab62837bdfcdb1392567b4ebb0f0b56806123"
security = HTTPBearer()

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./arcade_system.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Security dependency function
async def verify_api_key(credentials: HTTPAuthorizationCredentials = Security(security)):
    """
    Verify the API key from the Authorization header.
    Expected format: Authorization: Bearer your-api-key
    """
    if credentials.credentials != API_KEY:
        logger.warning(f"Invalid API key attempt: {credentials.credentials[:10]}...")
        raise HTTPException(
            status_code=401,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


# Database Models
class ArcadeMachine(Base):
    __tablename__ = "arcade_machines"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    location = Column(String, nullable=True)
    cost_per_play = Column(Integer, default=2)  # Cost in credits per play
    is_active = Column(Integer, default=1)  # 1 = active, 0 = inactive

    transactions = relationship("Transaction", back_populates="machine")


class Card(Base):
    __tablename__ = "cards"

    uuid = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    credits = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    last_used = Column(DateTime, nullable=True)
    is_active = Column(Integer, default=1)  # 1 = active, 0 = blocked

    transactions = relationship("Transaction", back_populates="card")
    credit_additions = relationship("CreditAddition", back_populates="card")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    card_uuid = Column(String, ForeignKey("cards.uuid"))
    machine_id = Column(String, ForeignKey("arcade_machines.id"))
    credits_used = Column(Integer)
    credits_before = Column(Integer)
    credits_after = Column(Integer)
    timestamp = Column(DateTime, default=datetime.now)
    status = Column(String, default="SUCCESS")  # SUCCESS, FAILED, REFUNDED

    card = relationship("Card", back_populates="transactions")
    machine = relationship("ArcadeMachine", back_populates="transactions")


class CreditAddition(Base):
    __tablename__ = "credit_additions"

    id = Column(Integer, primary_key=True, index=True)
    card_uuid = Column(String, ForeignKey("cards.uuid"))
    credits_added = Column(Integer)
    credits_before = Column(Integer)
    credits_after = Column(Integer)
    added_by = Column(String, nullable=False)  # Who added the credits (admin name, system, etc.)
    method = Column(String, default="manual")  # How credits were added (manual, kiosk, admin_panel, etc.)
    notes = Column(String, nullable=True)  # Optional notes about the addition
    timestamp = Column(DateTime, default=datetime.now)

    card = relationship("Card", back_populates="credit_additions")


# Create database tables
Base.metadata.create_all(bind=engine)


# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Pydantic models for API
class CardBase(BaseModel):
    uuid: str
    name: str


class CardCreate(CardBase):
    credits: int = 0


class CardResponse(CardBase):
    credits: int
    created_at: datetime
    last_used: Optional[datetime]
    is_active: int

    class Config:
        orm_mode = True


class MachineBase(BaseModel):
    id: str
    name: str


class MachineCreate(MachineBase):
    location: Optional[str] = None
    cost_per_play: int = 2


class MachineResponse(MachineBase):
    location: Optional[str]
    cost_per_play: int
    is_active: int

    class Config:
        orm_mode = True


class ValidationRequest(BaseModel):
    uuid: str
    machine_id: str


class ValidationResponse(BaseModel):
    valid: bool
    credits_before: Optional[int] = None
    credits_after: Optional[int] = None
    message: str
    transaction_id: Optional[int] = None


class TransactionResponse(BaseModel):
    id: int
    card_uuid: Optional[str]  # Allow None values
    machine_id: Optional[str]  # Allow None values
    credits_used: int
    credits_before: int
    credits_after: int
    timestamp: datetime
    status: str

    class Config:
        orm_mode = True


class CreditAdditionRequest(BaseModel):
    amount: int
    added_by: str
    method: str = "manual"
    notes: Optional[str] = None


class CreditUpdateRequest(BaseModel):
    credits: int
    added_by: str
    method: str = "manual"
    notes: Optional[str] = None


class CreditAdditionResponse(BaseModel):
    id: int
    card_uuid: Optional[str]  # Allow None values
    credits_added: int
    credits_before: int
    credits_after: int
    added_by: str
    method: str
    notes: Optional[str]
    timestamp: datetime

    class Config:
        orm_mode = True


# FastAPI application
app = FastAPI(title="Arcade Credit Management API", version="2.1.0")

# IMPORTANT: Add CORS middleware BEFORE any routes
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "*"  # Allow all origins for development
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"]
)


# Public endpoints (no authentication required)
@app.get("/")
async def root():
    return {
        "message": "Arcade Credit Management API is running",
        "version": "2.1.0",
        "status": "healthy",
        "cors": "enabled"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring - no auth required"""
    return {"status": "healthy", "timestamp": datetime.now()}


# Test endpoint to verify CORS
@app.get("/test-cors")
async def test_cors():
    """Test endpoint to verify CORS is working"""
    return {
        "message": "CORS is working!",
        "timestamp": datetime.now(),
        "headers_received": "OK"
    }


# Database cleanup endpoint
@app.get("/admin/cleanup-data")
async def cleanup_data(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Clean up data integrity issues"""
    
    # Count transactions with NULL machine_id
    null_machine_transactions = db.query(Transaction).filter(Transaction.machine_id.is_(None)).count()
    
    # Count transactions with NULL card_uuid
    null_card_transactions = db.query(Transaction).filter(Transaction.card_uuid.is_(None)).count()
    
    # Get total transactions
    total_transactions = db.query(Transaction).count()
    
    return {
        "total_transactions": total_transactions,
        "transactions_with_null_machine_id": null_machine_transactions,
        "transactions_with_null_card_uuid": null_card_transactions,
        "data_integrity": "OK" if null_machine_transactions == 0 and null_card_transactions == 0 else "Issues found"
    }


# Card endpoints (protected)
@app.post("/cards/", response_model=CardResponse)
async def create_card(
    card: CardCreate, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    logger.info(f"Creating card: {card.uuid}")

    db_card = db.query(Card).filter(Card.uuid == card.uuid).first()
    if db_card:
        raise HTTPException(
            status_code=400, detail="Card with this UUID already exists"
        )

    new_card = Card(**card.dict())
    db.add(new_card)
    db.commit()
    db.refresh(new_card)

    # If card is created with initial credits, record this as a credit addition
    if card.credits > 0:
        credit_addition = CreditAddition(
            card_uuid=card.uuid,
            credits_added=card.credits,
            credits_before=0,
            credits_after=card.credits,
            added_by="system",
            method="card_creation",
            notes="Initial credits during card creation"
        )
        db.add(credit_addition)
        db.commit()
        logger.info(f"Initial credits recorded for new card: {card.uuid}")

    logger.info(f"Card created successfully: {card.uuid}")
    return new_card


@app.get("/cards/", response_model=List[CardResponse])
async def list_cards(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    cards = db.query(Card).offset(skip).limit(limit).all()
    return cards


@app.get("/cards/{uuid}", response_model=CardResponse)
async def get_card(
    uuid: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    card = db.query(Card).filter(Card.uuid == uuid).first()
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return card


@app.put("/cards/{uuid}/credits", response_model=CardResponse)
async def update_credits(
    uuid: str, 
    request: CreditUpdateRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    logger.info(f"Updating credits for card {uuid} to {request.credits}")

    card = db.query(Card).filter(Card.uuid == uuid).first()
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    old_credits = card.credits
    credits_difference = request.credits - old_credits
    card.credits = request.credits

    # Record the credit addition/subtraction
    credit_addition = CreditAddition(
        card_uuid=uuid,
        credits_added=credits_difference,
        credits_before=old_credits,
        credits_after=request.credits,
        added_by=request.added_by,
        method=request.method,
        notes=request.notes or f"Credits updated from {old_credits} to {request.credits}"
    )

    db.add(credit_addition)
    db.commit()
    db.refresh(card)

    logger.info(f"Credits updated for card {uuid}: {old_credits} -> {request.credits} by {request.added_by}")
    return card


@app.post("/cards/{uuid}/add-credits", response_model=CardResponse)
async def add_credits(
    uuid: str, 
    request: CreditAdditionRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    logger.info(f"Adding {request.amount} credits to card {uuid}")

    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    card = db.query(Card).filter(Card.uuid == uuid).first()
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    old_credits = card.credits
    card.credits += request.amount

    # Record the credit addition
    credit_addition = CreditAddition(
        card_uuid=uuid,
        credits_added=request.amount,
        credits_before=old_credits,
        credits_after=card.credits,
        added_by=request.added_by,
        method=request.method,
        notes=request.notes
    )

    db.add(credit_addition)
    db.commit()
    db.refresh(card)

    logger.info(f"Credits added to card {uuid}: {old_credits} -> {card.credits} by {request.added_by}")
    return card


@app.put("/cards/{uuid}/block")
async def block_card(
    uuid: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Block a card from being used"""
    card = db.query(Card).filter(Card.uuid == uuid).first()
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    card.is_active = 0
    db.commit()
    logger.info(f"Card blocked: {uuid}")
    return {"message": "Card blocked successfully"}


@app.put("/cards/{uuid}/unblock")
async def unblock_card(
    uuid: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Unblock a card"""
    card = db.query(Card).filter(Card.uuid == uuid).first()
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    card.is_active = 1
    db.commit()
    logger.info(f"Card unblocked: {uuid}")
    return {"message": "Card unblocked successfully"}


# Machine endpoints (protected)
@app.post("/machines/", response_model=MachineResponse)
async def create_machine(
    machine: MachineCreate, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    logger.info(f"Creating machine: {machine.id}")

    db_machine = db.query(ArcadeMachine).filter(ArcadeMachine.id == machine.id).first()
    if db_machine:
        raise HTTPException(
            status_code=400, detail="Machine with this ID already exists"
        )

    new_machine = ArcadeMachine(**machine.dict())
    db.add(new_machine)
    db.commit()
    db.refresh(new_machine)

    logger.info(f"Machine created successfully: {machine.id}")
    return new_machine


@app.get("/machines/", response_model=List[MachineResponse])
async def list_machines(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    machines = db.query(ArcadeMachine).all()
    return machines


@app.get("/machines/{machine_id}", response_model=MachineResponse)
async def get_machine(
    machine_id: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    machine = db.query(ArcadeMachine).filter(ArcadeMachine.id == machine_id).first()
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    return machine


@app.put("/machines/{machine_id}/cost")
async def update_machine_cost(
    machine_id: str, 
    cost: int, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Update the cost per play for a machine"""
    if cost <= 0:
        raise HTTPException(status_code=400, detail="Cost must be positive")

    machine = db.query(ArcadeMachine).filter(ArcadeMachine.id == machine_id).first()
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    old_cost = machine.cost_per_play
    machine.cost_per_play = cost
    db.commit()

    logger.info(f"Machine {machine_id} cost updated: {old_cost} -> {cost}")
    return {"message": f"Machine cost updated to {cost} credits"}


@app.put("/machines/{machine_id}/toggle")
async def toggle_machine(
    machine_id: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Toggle machine active/inactive status"""
    machine = db.query(ArcadeMachine).filter(ArcadeMachine.id == machine_id).first()
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    machine.is_active = 1 - machine.is_active  # Toggle between 0 and 1
    status = "active" if machine.is_active else "inactive"
    db.commit()

    logger.info(f"Machine {machine_id} set to {status}")
    return {"message": f"Machine is now {status}"}


# Validation endpoint - ESP32 will need API key for this too
@app.post("/validate", response_model=ValidationResponse)
async def validate_card(
    request: ValidationRequest, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    logger.info(
        f"Validation request: card {request.uuid} on machine {request.machine_id}"
    )

    # Get the card
    card = db.query(Card).filter(Card.uuid == request.uuid).first()
    if not card:
        logger.warning(f"Card not found: {request.uuid}")
        return ValidationResponse(valid=False, message="Card not recognized")

    # Check if card is active
    if not card.is_active:
        logger.warning(f"Blocked card attempted use: {request.uuid}")
        return ValidationResponse(
            valid=False,
            credits_before=card.credits,
            credits_after=card.credits,
            message="Card is blocked",
        )

    # Get the machine
    machine = (
        db.query(ArcadeMachine).filter(ArcadeMachine.id == request.machine_id).first()
    )
    if not machine:
        logger.warning(f"Unknown machine: {request.machine_id}")
        return ValidationResponse(valid=False, message="Unknown arcade machine")

    # Check if machine is active
    if not machine.is_active:
        logger.warning(f"Inactive machine accessed: {request.machine_id}")
        return ValidationResponse(
            valid=False,
            credits_before=card.credits,
            credits_after=card.credits,
            message="Machine is currently offline",
        )

    cost = machine.cost_per_play

    # Check if enough credits
    if card.credits < cost:
        logger.info(
            f"Insufficient credits: card {request.uuid} has {card.credits}, needs {cost}"
        )
        return ValidationResponse(
            valid=False,
            credits_before=card.credits,
            credits_after=card.credits,
            message=f"Not enough credits. Need {cost}, have {card.credits}",
        )

    # Process the transaction
    credits_before = card.credits
    card.credits -= cost
    card.last_used = datetime.now()

    # Record the transaction
    transaction = Transaction(
        card_uuid=card.uuid,
        machine_id=machine.id,
        credits_used=cost,
        credits_before=credits_before,
        credits_after=card.credits,
        status="SUCCESS",
    )

    db.add(transaction)
    db.commit()
    db.refresh(card)
    db.refresh(transaction)

    logger.info(
        f"Successful transaction: card {request.uuid}, machine {request.machine_id}, credits {credits_before} -> {card.credits}"
    )

    return ValidationResponse(
        valid=True,
        credits_before=credits_before,
        credits_after=card.credits,
        message=f"Play successful! {card.credits} credits remaining",
        transaction_id=transaction.id,
    )


@app.get("/credit-additions/", response_model=List[CreditAdditionResponse])
async def list_credit_additions(
    skip: int = 0, 
    limit: int = 100,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get all credit additions with pagination and optional date filtering"""
    query = db.query(CreditAddition)
    
    # Apply date filtering if provided - FIXED LOGIC
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(CreditAddition.timestamp >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            # FIXED: Include the entire end date
            end = datetime.strptime(end_date, "%Y-%m-%d")
            end = end.replace(hour=23, minute=59, second=59, microsecond=999999)
            query = query.filter(CreditAddition.timestamp <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")
    
    additions = (
        query
        .order_by(CreditAddition.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return additions


@app.get("/credit-additions/card/{uuid}", response_model=List[CreditAdditionResponse])
async def get_card_credit_additions(
    uuid: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get all credit additions for a specific card"""
    additions = (
        db.query(CreditAddition)
        .filter(CreditAddition.card_uuid == uuid)
        .order_by(CreditAddition.timestamp.desc())
        .all()
    )
    return additions


@app.get("/credit-additions/{addition_id}", response_model=CreditAdditionResponse)
async def get_credit_addition(
    addition_id: int, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get a specific credit addition by ID"""
    addition = db.query(CreditAddition).filter(CreditAddition.id == addition_id).first()
    if addition is None:
        raise HTTPException(status_code=404, detail="Credit addition not found")
    return addition


@app.get("/credit-additions/by-user/{added_by}", response_model=List[CreditAdditionResponse])
async def get_credit_additions_by_user(
    added_by: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get all credit additions made by a specific user"""
    additions = (
        db.query(CreditAddition)
        .filter(CreditAddition.added_by == added_by)
        .order_by(CreditAddition.timestamp.desc())
        .all()
    )
    return additions


@app.get("/credit-additions/by-method/{method}", response_model=List[CreditAdditionResponse])
async def get_credit_additions_by_method(
    method: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get all credit additions made using a specific method"""
    additions = (
        db.query(CreditAddition)
        .filter(CreditAddition.method == method)
        .order_by(CreditAddition.timestamp.desc())
        .all()
    )
    return additions


# Transactions endpoints (protected) - UPDATED WITH DATE FILTERING
@app.get("/transactions/", response_model=List[TransactionResponse])
async def list_transactions(
    skip: int = 0, 
    limit: int = 100,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get all transactions with pagination and optional date filtering"""
    query = db.query(Transaction)
    
    # Apply date filtering if provided - FIXED LOGIC
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Transaction.timestamp >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            # FIXED: Include the entire end date
            end = datetime.strptime(end_date, "%Y-%m-%d")
            end = end.replace(hour=23, minute=59, second=59, microsecond=999999)
            query = query.filter(Transaction.timestamp <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")
    
    transactions = (
        query
        .order_by(Transaction.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return transactions

@app.get("/transactions/card/{uuid}", response_model=List[TransactionResponse])
async def get_card_transactions(
    uuid: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.card_uuid == uuid)
        .order_by(Transaction.timestamp.desc())
        .all()
    )
    return transactions


@app.get("/transactions/machine/{machine_id}", response_model=List[TransactionResponse])
async def get_machine_transactions(
    machine_id: str, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.machine_id == machine_id)
        .order_by(Transaction.timestamp.desc())
        .all()
    )
    return transactions


@app.get("/transactions/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: int, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction


@app.post("/transactions/{transaction_id}/refund")
async def refund_transaction(
    transaction_id: int, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Refund a transaction (add credits back to card)"""
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if transaction.status != "SUCCESS":
        raise HTTPException(
            status_code=400, detail="Can only refund successful transactions"
        )

    # Get the card
    card = db.query(Card).filter(Card.uuid == transaction.card_uuid).first()
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    # Refund credits
    credits_before_refund = card.credits
    card.credits += transaction.credits_used
    transaction.status = "REFUNDED"

    # Create refund transaction record
    refund_transaction = Transaction(
        card_uuid=card.uuid,
        machine_id=transaction.machine_id,
        credits_used=-transaction.credits_used,  # Negative for refund
        credits_before=credits_before_refund,
        credits_after=card.credits,
        status="REFUND",
    )

    # Also record as a credit addition
    credit_addition = CreditAddition(
        card_uuid=card.uuid,
        credits_added=transaction.credits_used,
        credits_before=credits_before_refund,
        credits_after=card.credits,
        added_by="system",
        method="refund",
        notes=f"Refund for transaction #{transaction_id}"
    )

    db.add(refund_transaction)
    db.add(credit_addition)
    db.commit()

    logger.info(
        f"Transaction {transaction_id} refunded: {transaction.credits_used} credits returned to card {card.uuid}"
    )

    return {
        "message": f"Transaction refunded. {transaction.credits_used} credits returned to card.",
        "refund_transaction_id": refund_transaction.id,
    }


# Stats endpoints (protected) - UPDATED WITH DATE FILTERING
@app.get("/stats/daily")
async def daily_stats(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get daily statistics with optional date filtering"""
    query = (
        db.query(
            func.date(Transaction.timestamp).label("date"),
            func.count().label("plays"),
            func.sum(Transaction.credits_used).label("credits_used"),
        )
        .filter(Transaction.status == "SUCCESS")
    )
    
    # Add date filtering if provided
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
            query = query.filter(func.date(Transaction.timestamp) >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
            query = query.filter(func.date(Transaction.timestamp) <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")
    
    daily_stats = query.group_by(func.date(Transaction.timestamp)).all()

    result = []
    for stat in daily_stats:
        result.append(
            {"date": stat.date, "plays": stat.plays, "credits_used": stat.credits_used}
        )

    return result


@app.get("/stats/credit-additions/daily")
async def daily_credit_addition_stats(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get daily credit addition statistics with optional date filtering"""
    query = (
        db.query(
            func.date(CreditAddition.timestamp).label("date"),
            func.count().label("additions_count"),
            func.sum(CreditAddition.credits_added).label("total_credits_added"),
        )
    )
    
    # Add date filtering if provided
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
            query = query.filter(func.date(CreditAddition.timestamp) >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
            query = query.filter(func.date(CreditAddition.timestamp) <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")
    
    daily_additions = query.group_by(func.date(CreditAddition.timestamp)).all()

    result = []
    for stat in daily_additions:
        result.append({
            "date": stat.date, 
            "additions_count": stat.additions_count, 
            "total_credits_added": stat.total_credits_added
        })

    return result


@app.get("/stats/machine/{machine_id}")
async def machine_stats(
    machine_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get statistics for a specific machine with optional date filtering"""
    # Check if machine exists
    machine = db.query(ArcadeMachine).filter(ArcadeMachine.id == machine_id).first()
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    # Base query for machine transactions
    base_query = db.query(Transaction).filter(
        Transaction.machine_id == machine_id, 
        Transaction.status == "SUCCESS"
    )

    # Total stats (all time)
    total_plays = base_query.count()
    total_credits = (
        db.query(func.sum(Transaction.credits_used))
        .filter(Transaction.machine_id == machine_id, Transaction.status == "SUCCESS")
        .scalar() or 0
    )

    # Period-specific stats
    period_query = base_query
    
    # Apply date filtering if provided - FIXED LOGIC
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            period_query = period_query.filter(Transaction.timestamp >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            # FIXED: Include the entire end date
            end = datetime.strptime(end_date, "%Y-%m-%d")
            end = end.replace(hour=23, minute=59, second=59, microsecond=999999)
            period_query = period_query.filter(Transaction.timestamp <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")

    period_plays = period_query.count()
    period_credits = (
        period_query.with_entities(func.sum(Transaction.credits_used)).scalar() or 0
    )

    # Get last 7 days for comparison (this logic remains the same)
    week_ago = date.today() - timedelta(days=7)
    recent_plays = (
        db.query(Transaction)
        .filter(
            Transaction.machine_id == machine_id,
            Transaction.status == "SUCCESS",
            func.date(Transaction.timestamp) >= week_ago,
        )
        .count()
    )

    return {
        "machine_id": machine_id,
        "machine_name": machine.name,
        "total_plays": total_plays,
        "total_credits_earned": total_credits,
        "period_plays": period_plays,
        "period_credits_earned": period_credits,
        "plays_last_7_days": recent_plays,
        "cost_per_play": machine.cost_per_play,
        "is_active": bool(machine.is_active),
    }

@app.get("/stats/overview")
async def system_overview(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Get system overview statistics with optional date filtering for period-specific data"""
    # Total counts (not filtered by date)
    total_cards = db.query(Card).count()
    active_cards = db.query(Card).filter(Card.is_active == 1).count()
    total_machines = db.query(ArcadeMachine).count()
    active_machines = (
        db.query(ArcadeMachine).filter(ArcadeMachine.is_active == 1).count()
    )

    # Total transactions and credits (all time)
    total_transactions = (
        db.query(Transaction).filter(Transaction.status == "SUCCESS").count()
    )
    total_credits_used = (
        db.query(func.sum(Transaction.credits_used))
        .filter(Transaction.status == "SUCCESS")
        .scalar()
        or 0
    )

    # Total credit additions (all time)
    total_credit_additions = db.query(CreditAddition).count()
    total_credits_added = (
        db.query(func.sum(CreditAddition.credits_added)).scalar() or 0
    )

    # Period-specific stats (filtered by date if provided)
    period_transactions_query = db.query(Transaction).filter(Transaction.status == "SUCCESS")
    period_credits_used_query = db.query(func.sum(Transaction.credits_used)).filter(Transaction.status == "SUCCESS")
    period_credit_additions_query = db.query(CreditAddition)
    period_credits_added_query = db.query(func.sum(CreditAddition.credits_added))

    # Apply date filtering to period queries - FIXED LOGIC
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            period_transactions_query = period_transactions_query.filter(Transaction.timestamp >= start)
            period_credits_used_query = period_credits_used_query.filter(Transaction.timestamp >= start)
            period_credit_additions_query = period_credit_additions_query.filter(CreditAddition.timestamp >= start)
            period_credits_added_query = period_credits_added_query.filter(CreditAddition.timestamp >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")

    if end_date:
        try:
            # FIXED: Include the entire end date by setting time to end of day
            end = datetime.strptime(end_date, "%Y-%m-%d")
            end = end.replace(hour=23, minute=59, second=59, microsecond=999999)
            period_transactions_query = period_transactions_query.filter(Transaction.timestamp <= end)
            period_credits_used_query = period_credits_used_query.filter(Transaction.timestamp <= end)
            period_credit_additions_query = period_credit_additions_query.filter(CreditAddition.timestamp <= end)
            period_credits_added_query = period_credits_added_query.filter(CreditAddition.timestamp <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")

    # Execute period queries
    period_plays = period_transactions_query.count()
    period_credits_used = period_credits_used_query.scalar() or 0
    period_additions = period_credit_additions_query.count()
    period_credits_added = period_credits_added_query.scalar() or 0

    # Today's stats (keeping existing logic)
    today = datetime.now().date()
    today_plays = (
        db.query(Transaction)
        .filter(
            Transaction.status == "SUCCESS", func.date(Transaction.timestamp) == today
        )
        .count()
    )

    today_credits = (
        db.query(func.sum(Transaction.credits_used))
        .filter(
            Transaction.status == "SUCCESS", func.date(Transaction.timestamp) == today
        )
        .scalar()
        or 0
    )

    today_additions = (
        db.query(CreditAddition)
        .filter(func.date(CreditAddition.timestamp) == today)
        .count()
    )

    today_credits_added = (
        db.query(func.sum(CreditAddition.credits_added))
        .filter(func.date(CreditAddition.timestamp) == today)
        .scalar()
        or 0
    )

    return {
        "cards": {
            "total": total_cards,
            "active": active_cards,
            "blocked": total_cards - active_cards,
        },
        "machines": {
            "total": total_machines,
            "active": active_machines,
            "offline": total_machines - active_machines,
        },
        "transactions": {
            "total_plays": total_transactions,
            "total_credits_used": total_credits_used,
            "period_plays": period_plays,
            "period_credits": period_credits_used,
            "today_plays": today_plays,
            "today_credits": today_credits,
        },
        "credit_additions": {
            "total_additions": total_credit_additions,
            "total_credits_added": total_credits_added,
            "period_additions": period_additions,
            "period_credits_added": period_credits_added,
            "today_additions": today_additions,
            "today_credits_added": today_credits_added,
        },
    }

if __name__ == "__main__":
    # Run the API server
    print("Starting Arcade Credit Management API v2.1...")
    print("CORS enabled for localhost:3000 and all origins")
    print(f"API Key authentication enabled.")
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)