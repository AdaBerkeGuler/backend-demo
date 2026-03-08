from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models.models import Instructor, Student, User, UserRole
from app.schemas.schemas import InstructorCreate, MessageResponse, StudentCreate, Token, UserOut

router = APIRouter()


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account is inactive")

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})
    return Token(
        access_token=access_token,
        token_type="bearer",
        role=user.role,
        user_id=user.id,
        full_name=user.full_name,
    )


@router.post("/register/student", response_model=UserOut, status_code=201)
def register_student(payload: StudentCreate, db: Session = Depends(get_db)) -> UserOut:
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(Student).filter(Student.student_number == payload.student_number).first():
        raise HTTPException(status_code=400, detail="Student number already registered")

    user = User(
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        role=UserRole.student,
    )
    db.add(user)
    db.flush()
    db.add(Student(user_id=user.id, student_number=payload.student_number, department=payload.department))
    db.commit()
    db.refresh(user)
    return user  # type: ignore[return-value]


@router.post("/register/instructor", response_model=UserOut, status_code=201)
def register_instructor(payload: InstructorCreate, db: Session = Depends(get_db)) -> UserOut:
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        role=UserRole.instructor,
    )
    db.add(user)
    db.flush()
    db.add(Instructor(user_id=user.id, department=payload.department, title=payload.title))
    db.commit()
    db.refresh(user)
    return user  # type: ignore[return-value]


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return current_user  # type: ignore[return-value]
