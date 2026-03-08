from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.models import AttendanceStatus, SessionStatus, UserRole


# ── Auth ─────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    user_id: int
    full_name: str


class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[UserRole] = None


# ── User ─────────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: UserRole


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Student ───────────────────────────────────────────────────────────────

class StudentCreate(UserCreate):
    student_number: str = Field(..., min_length=1, max_length=20)
    department: Optional[str] = None
    role: UserRole = UserRole.student


class StudentOut(BaseModel):
    id: int
    user_id: int
    student_number: str
    department: Optional[str] = None
    face_enrolled: bool
    user: UserOut

    model_config = {"from_attributes": True}


# ── Instructor ────────────────────────────────────────────────────────────

class InstructorCreate(UserCreate):
    department: Optional[str] = None
    title: Optional[str] = None
    role: UserRole = UserRole.instructor


class InstructorOut(BaseModel):
    id: int
    user_id: int
    department: Optional[str] = None
    title: Optional[str] = None
    user: UserOut

    model_config = {"from_attributes": True}


# ── Course ────────────────────────────────────────────────────────────────

class CourseCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None


class CourseOut(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None
    is_active: bool
    instructor_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CourseWithInstructor(CourseOut):
    instructor: Optional[InstructorOut] = None

    model_config = {"from_attributes": True}


# ── Enrollment ────────────────────────────────────────────────────────────

class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int


class EnrollmentOut(BaseModel):
    id: int
    student_id: int
    course_id: int
    enrolled_at: datetime

    model_config = {"from_attributes": True}


# ── Session ───────────────────────────────────────────────────────────────

class SessionCreate(BaseModel):
    course_id: int
    title: Optional[str] = None


class SessionOut(BaseModel):
    id: int
    course_id: int
    title: Optional[str] = None
    status: SessionStatus
    qr_token: Optional[str] = None
    qr_expires_at: Optional[datetime] = None
    started_at: datetime
    ended_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class SessionWithQR(SessionOut):
    qr_image_base64: Optional[str] = None


# ── Attendance ────────────────────────────────────────────────────────────

class AttendanceSubmit(BaseModel):
    qr_token: str


class AttendanceOut(BaseModel):
    id: int
    session_id: int
    student_id: int
    status: AttendanceStatus
    face_similarity_score: Optional[float] = None
    qr_validated: bool
    face_validated: bool
    submitted_at: datetime

    model_config = {"from_attributes": True}


class AttendanceWithStudent(AttendanceOut):
    student: StudentOut

    model_config = {"from_attributes": True}


# ── Face ──────────────────────────────────────────────────────────────────

class FaceEnrollmentResult(BaseModel):
    success: bool
    photos_processed: int
    message: str


# ── Reports ───────────────────────────────────────────────────────────────

class SessionAttendanceSummary(BaseModel):
    session_id: int
    session_title: Optional[str] = None
    course_code: str
    course_name: str
    started_at: datetime
    total_enrolled: int
    total_present: int
    attendance_rate: float
    records: List[AttendanceWithStudent]

    model_config = {"from_attributes": True}


class StudentAttendanceSummary(BaseModel):
    course_id: int
    course_code: str
    course_name: str
    total_sessions: int
    attended: int
    attendance_rate: float


# ── Generic ───────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    detail: str
