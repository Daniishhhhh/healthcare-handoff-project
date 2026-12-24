"""Patient endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
import uuid

from app import policy
from app.api.v1.serializers import patient_response
from app.db.database import get_db
from app.db.unit_of_work import on_duplicate, unit_of_work
from app.dependencies import get_current_user, require_role, CurrentUser
from app.schemas.common import MAX_OFFSET
from app.schemas.patient import PatientCreate, PatientList, PatientResponse
from app.models.patient import Patient
from app.repositories.patient_repo import PatientRepository
from app.exceptions import ResourceNotFound, MRNAlreadyExists
from app.services.audit_service import AuditService

router = APIRouter(prefix="/patients", tags=["patients"])


@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    request: PatientCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_role("doctor", "admin")),
):
    """Create a new patient (doctor/admin only)."""
    
    repo = PatientRepository(db)
    audit = AuditService(db)
    
    with unit_of_work(db):
        existing = repo.find_by_mrn(request.mrn)
        if existing:
            raise MRNAlreadyExists(request.mrn)
    
        patient = Patient(
            id=str(uuid.uuid4()),
            mrn=request.mrn,
            name=request.name,
            date_of_birth=request.date_of_birth,
            created_by=current_user.user_id,
        )
    
        with on_duplicate("mrn", MRNAlreadyExists(request.mrn)):
            patient = repo.create(patient)
    
        audit.log_action(
            user_id=current_user.user_id,
            entity_type="PATIENT",
            entity_id=patient.id,
            action="CREATE",
            new_values=patient.to_dict(),
            reason=f"User {current_user.email} created patient",
        )
        response = patient_response(patient)

    return response


@router.get("", response_model=PatientList)
async def list_patients(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0, le=MAX_OFFSET),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Patients the caller may open, newest first."""

    query = db.query(Patient).filter(policy.visible_patients(current_user))
    page = query.order_by(Patient.created_at.desc(), Patient.id.desc()).offset(offset).limit(limit)

    return PatientList(
        total=query.count(),
        limit=limit,
        offset=offset,
        items=[patient_response(patient) for patient in page.all()],
    )


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Get patient by ID."""
    
    repo = PatientRepository(db)
    patient = repo.get(patient_id)
    
    if not patient:
        raise ResourceNotFound("Patient", patient_id)
    policy.require_patient_access(db, current_user, patient)
    
    return patient_response(patient)
