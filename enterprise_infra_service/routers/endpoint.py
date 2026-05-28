from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database.seed import SessionLocal
from database.models import MDM_Device

router = APIRouter(prefix="/api/v1/endpoint", tags=["endpoint"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class PushScriptRequest(BaseModel):
    device_id: str
    script_payload: str

@router.post("/push_script")
def push_script(req: PushScriptRequest, db: Session = Depends(get_db)):
    device = db.query(MDM_Device).filter(MDM_Device.id == req.device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    if device.compliance_status != 'COMPLIANT':
        raise HTTPException(status_code=400, detail="Device is not compliant, cannot push script")
    
    # Simulate remote script execution
    execution_result = f"Script executed successfully on {device.os_type} device {device.id}"
    
    return {
        "device_id": device.id,
        "status": "SUCCESS",
        "output": execution_result
    }
