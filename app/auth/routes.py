"""Authentication routes."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from datetime import timedelta
import uuid

from app.db.database import get_db
from app.db.unit_of_work import on_duplicate, unit_of_work
from app.auth.schemas import SignupRequest, LoginRequest, TokenResponse, UserResponse, HealthCheck
from app.models.user import User, RoleEnum
from app.utils import hash_password, verify_password, create_access_token
from app.auth.throttle import Window
from app.auth.passwords import PASSWORD_RULE, is_strong_password
from app.exceptions import (
    EmailAlreadyExists,
    InvalidCredentials,
    RoleNotSelfAssignable,
    TooManyAttempts,
    ValidationError,
)
from app.config import settings
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.api.v1.serializers import user_response
from app.dependencies import CurrentUser, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

SELF_ASSIGNABLE_ROLES = (RoleEnum.INTERN, RoleEnum.NURSE)

# Checked when an address is unknown, so that login costs the same either way.
_UNKNOWN_USER_HASH = hash_password("no account has this password")

# failed logins per address and account, and per address alone; signups per address
login_failures = Window(settings.login_max_failures, settings.login_window_seconds)
address_failures = Window(
    settings.login_max_failures_per_address, settings.login_window_seconds)
signups = Window(settings.signup_max_per_hour, 3600)


def _address(http: Request) -> str:
    return http.client.host if http.client else ""


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(request: SignupRequest, http: Request, db: Session = Depends(get_db)):
    """Create a new user account."""

    # before the email lookup, so a refused request says nothing about who exists
    if request.role not in SELF_ASSIGNABLE_ROLES:
        raise RoleNotSelfAssignable(request.role.value)
    
    address = _address(http)
    if signups.full(address):
        raise TooManyAttempts(signups.seconds)
    signups.add(address)

    repo = UserRepository(db)
    
    with unit_of_work(db):
        existing_user = repo.find_by_email(request.email)
        if existing_user:
            raise EmailAlreadyExists(request.email)
    
        if not is_strong_password(request.password):
            raise ValidationError(
                PASSWORD_RULE,
                {"password": "Invalid password complexity"}
            )
    
        user = User(
            id=str(uuid.uuid4()),
            email=request.email,
            hashed_password=hash_password(request.password),
            role=request.role,
            is_active=True,
        )
    
        with on_duplicate("email", EmailAlreadyExists(request.email)):
            user = repo.create(user)
    
        audit = AuditService(db)
        audit.log_action(
            user_id=user.id,
            entity_type="USER",
            entity_id=user.id,
            action="CREATE",
            new_values=user.to_dict(),
            reason=f"User {user.email} created account",
        )
        # built before the commit, so nothing can fail after the change is saved
        response = user_response(user)

    return response


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(request: LoginRequest, http: Request, db: Session = Depends(get_db)):
    """Login and receive JWT token."""
    
    address = _address(http)
    account = f"{address} {request.email.casefold()}"
    # before the password is looked at, so a refusal says nothing about it
    if login_failures.full(account) or address_failures.full(address):
        raise TooManyAttempts(login_failures.seconds)

    repo = UserRepository(db)
    user = repo.find_by_email(request.email)
    
    hashed = user.hashed_password if user else _UNKNOWN_USER_HASH
    if not verify_password(request.password, hashed) or not user or not user.is_active:
        login_failures.add(account)
        address_failures.add(address)
        raise InvalidCredentials()

    login_failures.forget(account)
    
    expires_delta = timedelta(hours=settings.jwt_expiry_hours)
    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role.value,
        expires_delta=expires_delta,
    )
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=int(expires_delta.total_seconds()),
        user=user_response(user),
    )


@router.get("/me", response_model=UserResponse)
async def me(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """The signed-in user, as stored now."""
    return user_response(UserRepository(db).get(current_user.user_id))


@router.get("/health", response_model=HealthCheck, status_code=status.HTTP_200_OK)
async def health_check():
    """Health check endpoint."""
    return HealthCheck(
        status="healthy",
        message=f"{settings.app_name} v{settings.app_version} running"
    )
