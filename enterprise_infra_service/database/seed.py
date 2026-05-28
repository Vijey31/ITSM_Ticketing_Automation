import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, User, MDM_Device

DATABASE_URL = "sqlite:///./enterprise.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def seed_data():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    users = [
        User(id='E1045', name='John Doe', department='Finance', status='LOCKED', failed_auth_count=5, is_managed_device=True),
        User(id='E1046', name='Jane Smith', department='HR', status='ACTIVE', failed_auth_count=0, is_managed_device=True),
        User(id='E1047', name='Alice Johnson', department='Engineering', status='ACTIVE', failed_auth_count=0, is_managed_device=False),
        User(id='E1048', name='Bob Brown', department='Marketing', status='LOCKED', failed_auth_count=3, is_managed_device=True),
        User(id='E1049', name='Charlie Davis', department='Sales', status='ACTIVE', failed_auth_count=1, is_managed_device=True),
        User(id='E1050', name='Diana Evans', department='Finance', status='ACTIVE', failed_auth_count=0, is_managed_device=False),
        User(id='E1051', name='Evan Foster', department='Engineering', status='LOCKED', failed_auth_count=6, is_managed_device=True),
        User(id='E1052', name='Fiona Green', department='HR', status='ACTIVE', failed_auth_count=0, is_managed_device=True),
        User(id='E1053', name='George Harris', department='IT', status='ACTIVE', failed_auth_count=0, is_managed_device=True),
        User(id='E1054', name='Hannah White', department='Legal', status='LOCKED', failed_auth_count=4, is_managed_device=False),
    ]
    
    db.add_all(users)
    db.commit()

    devices = [
        MDM_Device(id='DEV001', user_id='E1045', os_type='Windows', compliance_status='COMPLIANT', last_check_in='2023-10-01T10:00:00Z'),
        MDM_Device(id='DEV002', user_id='E1046', os_type='macOS', compliance_status='COMPLIANT', last_check_in='2023-10-01T10:05:00Z'),
        MDM_Device(id='DEV003', user_id='E1048', os_type='Windows', compliance_status='NON_COMPLIANT', last_check_in='2023-09-28T09:00:00Z'),
        MDM_Device(id='DEV004', user_id='E1049', os_type='macOS', compliance_status='COMPLIANT', last_check_in='2023-10-01T11:00:00Z'),
        MDM_Device(id='DEV005', user_id='E1051', os_type='Windows', compliance_status='COMPLIANT', last_check_in='2023-10-01T10:30:00Z'),
        MDM_Device(id='DEV006', user_id='E1052', os_type='macOS', compliance_status='COMPLIANT', last_check_in='2023-10-01T09:45:00Z'),
        MDM_Device(id='DEV007', user_id='E1053', os_type='Linux', compliance_status='COMPLIANT', last_check_in='2023-10-01T10:15:00Z'),
    ]
    
    db.add_all(devices)
    db.commit()
    db.close()

if __name__ == "__main__":
    seed_data()
    print("Database seeded successfully.")
