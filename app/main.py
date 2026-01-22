from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy import distinct

from app.database import engine, get_db
from app.models.base import Base
from app.models.user import User
from app.models.attendance import Subject, Student, AttendanceLog
from jose import JWTError, jwt
from passlib.context import CryptContext

SECRET_KEY = "RAHASIA_SEKOLAH_V2"
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI(title="Sistem Absensi Sekolah")
Base.metadata.create_all(bind=engine)

# --- SCHEMAS ---
class UserCreate(BaseModel):
    username: str
    full_name: str
    role: str = "guru"
    password: str

class StudentCreate(BaseModel):
    name: str
    class_name: str # Input Kelas

class SubjectCreate(BaseModel):
    name: str

class AttendanceItem(BaseModel):
    student_id: int
    status: str 

class AttendanceBulkCreate(BaseModel):
    subject_id: int
    topic: str
    date: Optional[date] = None
    students: List[AttendanceItem]

# --- UTILS ---
def get_password_hash(p): return pwd_context.hash(p)
def verify_password(p, h): return pwd_context.verify(p, h)
def create_access_token(data: dict):
    to_encode = data.copy()
    to_encode.update({"exp": datetime.utcnow() + timedelta(minutes=120)})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user = db.query(User).filter(User.username == payload.get("sub")).first()
        if user is None: raise HTTPException(status_code=401)
        return user
    except: raise HTTPException(status_code=401)

# --- ENDPOINTS ---
@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Gagal Login")
    return {"access_token": create_access_token({"sub": user.username}), "token_type": "bearer"}

@app.post("/users")
def create_user(u: UserCreate, db: Session = Depends(get_db)):
    db.add(User(username=u.username, full_name=u.full_name, role=u.role, hashed_password=get_password_hash(u.password)))
    db.commit()
    return {"msg": "User OK"}

@app.get("/users/me")
def me(u: User = Depends(get_current_user)): return u

# --- SISWA & KELAS ---
@app.post("/students")
def add_student(s: StudentCreate, db: Session = Depends(get_db)):
    db.add(Student(name=s.name, class_name=s.class_name))
    db.commit()
    return {"msg": "Siswa OK"}

@app.get("/students")
def get_students(class_name: Optional[str] = None, db: Session = Depends(get_db)):
    """Bisa ambil semua, atau filter per kelas"""
    query = db.query(Student)
    if class_name:
        query = query.filter(Student.class_name == class_name)
    return query.all()

@app.get("/classes")
def get_classes(db: Session = Depends(get_db)):
    """Mengambil daftar nama kelas yang unik"""
    classes = db.query(distinct(Student.class_name)).all()
    return [c[0] for c in classes]

@app.post("/subjects")
def add_subject(s: SubjectCreate, db: Session = Depends(get_db)):
    # Cek duplikat biar gak error
    exist = db.query(Subject).filter(Subject.name == s.name).first()
    if not exist:
        db.add(Subject(name=s.name))
        db.commit()
    return {"msg": "Mapel OK"}

@app.get("/subjects")
def get_subjects(db: Session = Depends(get_db)): return db.query(Subject).all()

# --- ABSENSI (INPUT) ---
@app.post("/attendance/bulk")
def submit_attendance(data: AttendanceBulkCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    tgl = data.date or date.today()
    for item in data.students:
        db.add(AttendanceLog(
            date=tgl, topic=data.topic, status=item.status,
            student_id=item.student_id, subject_id=data.subject_id, teacher_id=u.id
        ))
    db.commit()
    return {"msg": "Absen Tersimpan"}

# --- ABSENSI (REPORT/RIWAYAT) --- 
# (BAGIAN INI YANG BARU DITAMBAHKAN)
@app.get("/attendance/recap")
def get_recap(db: Session = Depends(get_db)):
    # Mengambil data Log, di-join dengan Siswa, Mapel, dan Guru
    # Supaya yang muncul Nama (bukan Angka ID)
    results = (
        db.query(
            AttendanceLog.date,
            Subject.name.label("mapel"),
            AttendanceLog.topic,
            Student.name.label("siswa"),
            Student.class_name.label("kelas"),
            AttendanceLog.status,
            User.full_name.label("guru")
        )
        .join(Subject, AttendanceLog.subject_id == Subject.id)
        .join(Student, AttendanceLog.student_id == Student.id)
        .join(User, AttendanceLog.teacher_id == User.id)
        .order_by(AttendanceLog.date.desc())
        .all()
    )
    
    # Format data agar mudah dibaca Frontend
    list_data = []
    for r in results:
        list_data.append({
            "Tanggal": r.date,
            "Kelas": r.kelas,
            "Mata Pelajaran": r.mapel,
            "Materi": r.topic,
            "Nama Siswa": r.siswa,
            "Status": r.status,
            "Guru": r.guru
        })
    return list_data