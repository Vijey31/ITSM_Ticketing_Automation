from sqlalchemy import Column, String, Integer, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    department = Column(String, nullable=False)
    status = Column(String, nullable=False)
    failed_auth_count = Column(Integer, default=0)
    is_managed_device = Column(Boolean, default=False)
    
    device = relationship("MDM_Device", back_populates="user", uselist=False)

class MDM_Device(Base):
    __tablename__ = 'mdm_devices'

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey('users.id'), unique=True)
    os_type = Column(String, nullable=False)
    compliance_status = Column(String, nullable=False)
    last_check_in = Column(String, nullable=False)

    user = relationship("User", back_populates="device")
