from __future__ import annotations

from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_instructor, get_current_user
from app.db.session import get_db
from app.models.models import (
    AttendanceRecord, AttendanceSession, Course,
    Enrollment, Instructor, SessionStatus, Student, User,
)
from app.schemas.schemas import (
    MessageResponse, SessionAttendanceSummary,
    SessionCreate, SessionOut, SessionWithQR,
)
from app.services.qr_service import create_session_qr, renew_session_qr

router = APIRouter()


def _get_instructor(user: User, db: Session) -> Instructor:
    inst = db.query(Instructor).filter(Instructor.user_id == user.id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instructor profile not found")
    return inst


@router.post("", response_model=SessionWithQR, status_code=201)
def create_session(
    payload: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_instructor),
) -> SessionWithQR:
    instructor = _get_instructor(current_user, db)
    course = db.query(Course).filter(
        Course.id == payload.course_id,
        Course.instructor_id == instructor.id,
        Course.is_active == True,
    ).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found or not yours")

    # Close any other active session for this course
    db.query(AttendanceSession).filter(
        AttendanceSession.course_id == course.id,
        AttendanceSession.status == SessionStatus.active,
    ).update({"status": SessionStatus.closed, "ended_at": datetime.utcnow()})

    title = payload.title or f"Session – {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}"
    session = AttendanceSession(
        course_id=course.id,
        title=title,
        status=SessionStatus.active,
        created_by_id=current_user.id,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    _token, qr_image_b64, _expires = create_session_qr(session, db)

    result = SessionWithQR.model_validate(session)
    result.qr_image_base64 = qr_image_b64
    return result


@router.post("/{session_id}/renew-qr", response_model=SessionWithQR)
def renew_qr(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_instructor),
) -> SessionWithQR:
    instructor = _get_instructor(current_user, db)
    session = (
        db.query(AttendanceSession)
        .join(Course)
        .filter(AttendanceSession.id == session_id, Course.instructor_id == instructor.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.status != SessionStatus.active:
        raise HTTPException(status_code=400, detail="Session is not active")

    _token, qr_image_b64, _expires = renew_session_qr(session, db)
    result = SessionWithQR.model_validate(session)
    result.qr_image_base64 = qr_image_b64
    return result


@router.post("/{session_id}/close", response_model=SessionOut)
def close_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_instructor),
) -> SessionOut:
    instructor = _get_instructor(current_user, db)
    session = (
        db.query(AttendanceSession)
        .join(Course)
        .filter(AttendanceSession.id == session_id, Course.instructor_id == instructor.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session.status = SessionStatus.closed
    session.ended_at = datetime.utcnow()
    session.qr_token = None
    db.commit()
    db.refresh(session)
    return session  # type: ignore[return-value]


@router.get("/course/{course_id}", response_model=List[SessionOut])
def list_sessions_for_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_instructor),
) -> List[SessionOut]:
    instructor = _get_instructor(current_user, db)
    course = db.query(Course).filter(Course.id == course_id, Course.instructor_id == instructor.id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return (
        db.query(AttendanceSession)
        .filter(AttendanceSession.course_id == course_id)
        .order_by(AttendanceSession.started_at.desc())
        .all()
    )  # type: ignore[return-value]


@router.get("/{session_id}", response_model=SessionOut)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionOut:
    session = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session  # type: ignore[return-value]


@router.get("/{session_id}/attendance", response_model=SessionAttendanceSummary)
def get_session_attendance(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_instructor),
) -> SessionAttendanceSummary:
    instructor = _get_instructor(current_user, db)
    session = (
        db.query(AttendanceSession)
        .join(Course)
        .filter(AttendanceSession.id == session_id, Course.instructor_id == instructor.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    total_enrolled = db.query(Enrollment).filter(Enrollment.course_id == session.course_id).count()
    records = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session_id).all()
    total_present = sum(1 for r in records if r.face_validated and r.qr_validated)

    return SessionAttendanceSummary(
        session_id=session.id,
        session_title=session.title,
        course_code=session.course.code,
        course_name=session.course.name,
        started_at=session.started_at,
        total_enrolled=total_enrolled,
        total_present=total_present,
        attendance_rate=round(total_present / total_enrolled * 100, 1) if total_enrolled > 0 else 0.0,
        records=records,  # type: ignore[arg-type]
    )
