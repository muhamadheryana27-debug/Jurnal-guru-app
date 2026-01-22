from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional

class AttendanceBase(BaseModel):
    # Menggunakan Optional[date] agar lebih eksplisit bagi Python
    date: Optional[date] = None
    time: Optional[str] = None
    status: str  # Hadir, Sakit, Izin, Alpa
    note: Optional[str] = None

class AttendanceCreate(AttendanceBase):
    user_id: int

class AttendanceRead(AttendanceBase):
    id: int
    user_id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
