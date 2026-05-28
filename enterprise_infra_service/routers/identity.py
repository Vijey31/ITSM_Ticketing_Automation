from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database.seed import SessionLocal
from database.models import User

router = APIRouter(prefix="/api/v1/identity", tags=["identity"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class UnlockRequest(BaseModel):
    user_id: str

@router.get("/status/{user_id}")
def get_user_status(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    device = user.device
    return {
        "id": user.id,
        "name": user.name,
        "department": user.department,
        "status": user.status,
        "failed_auth_count": user.failed_auth_count,
        "is_managed_device": user.is_managed_device,
        "device": {
            "id": device.id,
            "os_type": device.os_type,
            "compliance_status": device.compliance_status,
            "last_check_in": device.last_check_in
        } if device else None
    }

@router.post("/unlock/{user_id}")
def unlock_user(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.status = 'ACTIVE'
    user.failed_auth_count = 0
    db.commit()
    db.refresh(user)
    
    return {"message": f"User {user.id} unlocked successfully", "status": user.status}
