from datetime import datetime, timedelta, timezone
import hashlib
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token
from app.core.config import settings
from app.models.models import User, RefreshToken, PasswordResetToken, RoleEnum
from app.schemas.schemas import LoginRequest, Token, TokenRefresh, UserCreate, UserOut, PasswordResetRequest, PasswordResetConfirm, PasswordChange
from app.api.deps import get_current_user, log_activity
from app.core.datetime_utils import ensure_aware

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _issue_tokens(db: Session, user: User) -> Token:
    access = create_access_token(str(user.id))
    refresh = create_refresh_token()
    expires = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    db.add(RefreshToken(user_id=user.id, token_hash=_hash_token(refresh), expires_at=expires))
    db.commit()
    return Token(access_token=access, refresh_token=refresh)


@router.post('/register', response_model=Token, status_code=201)
def register(payload: UserCreate, request: Request, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=400, detail='E-mail já cadastrado')
    user = User(email=payload.email.lower(), name=payload.name, password_hash=hash_password(payload.password), role=RoleEnum.user)
    db.add(user)
    db.flush()
    from app.models.models import UserSettings as US
    db.add(US(user_id=user.id))
    log_activity(db, user.id, 'register', 'Novo cadastro', request.client.host if request.client else None)
    db.commit()
    db.refresh(user)
    return _issue_tokens(db, user)


@router.post('/login', response_model=Token)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Credenciais inválidas')
    if not user.is_active or user.is_blocked:
        raise HTTPException(status_code=403, detail='Conta bloqueada ou inativa')
    user.last_login_at = datetime.now(timezone.utc)
    log_activity(db, user.id, 'login', 'Login realizado', request.client.host if request.client else None)
    db.commit()
    return _issue_tokens(db, user)


@router.post('/refresh', response_model=Token)
def refresh(payload: TokenRefresh, db: Session = Depends(get_db)):
    token_hash = _hash_token(payload.refresh_token)
    record = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if not record or record.revoked or ensure_aware(record.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail='Refresh token inválido')
    user = db.query(User).filter(User.id == record.user_id).first()
    if not user or not user.is_active or user.is_blocked:
        raise HTTPException(status_code=401, detail='Usuário inválido')
    record.revoked = True
    db.flush()
    new_token = _issue_tokens(db, user)
    record.replaced_by = new_token.refresh_token
    db.commit()
    return new_token


@router.post('/logout', status_code=204)
def logout(payload: TokenRefresh, db: Session = Depends(get_db)):
    token_hash = _hash_token(payload.refresh_token)
    record = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if record:
        record.revoked = True
        db.commit()


@router.get('/me', response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


def _send_reset_email(to: str, token: str):
    import smtplib
    from email.message import EmailMessage
    if not settings.SMTP_HOST:
        return False
    link = f"{settings.FRONTEND_URL}/forgot?token={token}"
    msg = EmailMessage()
    msg["Subject"] = "Redefinição de senha - Flashcards Inteligentes"
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to
    msg.set_content(f"Use o link abaixo para redefinir sua senha:\n{link}\n\nO link expira em 1 hora.")
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
        smtp.starttls()
        if settings.SMTP_USER:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(msg)
    return True


@router.post('/password/request', status_code=202)
def password_request(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user:
        import secrets
        token = secrets.token_urlsafe(48)
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        db.add(PasswordResetToken(user_id=user.id, token_hash=_hash_token(token), expires_at=expires))
        db.commit()
        _send_reset_email(user.email, token)
        if settings.APP_ENV != "production" and not settings.SMTP_HOST:
            return {"message": "Solicitação processada", "token": token}
    return {"message": "Solicitação processada"}


@router.post('/password/reset', status_code=204)
def password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    record = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == _hash_token(payload.token)).first()
    if not record or record.used or ensure_aware(record.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail='Token inválido ou expirado')
    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail='Token inválido')
    user.password_hash = hash_password(payload.new_password)
    record.used = True
    db.commit()


@router.post('/password/change', status_code=204)
def password_change(payload: PasswordChange, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail='Senha atual incorreta')
    user.password_hash = hash_password(payload.new_password)
    db.commit()
