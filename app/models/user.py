from sqlalchemy import Column, Integer, String
from app.models.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    full_name = Column(String)
    role = Column(String, default="guru")
    hashed_password = Column(String)

    # Kita hapus baris 'attendances = relationship(...)' 
    # karena tabel Attendance yang lama sudah tidak ada.