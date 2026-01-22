from pydantic import BaseModel, ConfigDict

class UserBase(BaseModel):
    username: str
    full_name: str
    role: str = "user"

# INI YANG PENTING: Class ini dipakai saat Register
class UserCreate(UserBase):
    password: str  # <--- Wajib ada agar tidak Validation Error

# Class ini dipakai saat menampilkan data (password disembunyikan)
class UserRead(UserBase):
    id: int
    # Jangan taruh password di sini
    
    model_config = ConfigDict(from_attributes=True)