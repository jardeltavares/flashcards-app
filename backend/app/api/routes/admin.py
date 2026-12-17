from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, timezone
from app.db.session import get_db
from app.api.deps import get_current_admin, log_activity
from app.models.models import User, RoleEnum, Deck, Card, CardReview, StudySession, ActivityLog, UserSettings, SystemSetting
from app.schemas.schemas import UserOut, UserUpdate, UserCreate, AdminStats, ActivityOut
from app.core.security import hash_password

router = APIRouter(prefix='/admin', tags=['Administração'])


@router.get('/stats', response_model=AdminStats)
def stats(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    now = datetime.now(timezone.utc)
    week = now - timedelta(days=7)
    return AdminStats(
        total_users=db.query(func.count(User.id)).scalar() or 0,
        active_users=db.query(func.count(User.id)).filter(User.is_active == True, User.is_blocked == False).scalar() or 0,
        new_users_7d=db.query(func.count(User.id)).filter(User.created_at >= week).scalar() or 0,
        total_decks=db.query(func.count(Deck.id)).scalar() or 0,
        total_cards=db.query(func.count(Card.id)).scalar() or 0,
        total_reviews=db.query(func.count(CardReview.id)).scalar() or 0,
        reviews_7d=db.query(func.count(CardReview.id)).filter(CardReview.reviewed_at >= week).scalar() or 0,
    )


@router.get('/users', response_model=dict)
def list_users(q: str = None, role: str = None, status: str = None,
               skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=200),
               db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    query = db.query(User)
    if q:
        query = query.filter((User.email.ilike(f'%{q}%')) | (User.name.ilike(f'%{q}%')))
    if role:
        query = query.filter(User.role == role)
    if status == 'active':
        query = query.filter(User.is_active == True, User.is_blocked == False)
    elif status == 'blocked':
        query = query.filter(User.is_blocked == True)
    total = query.count()
    users = query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()
    return {'items': [UserOut.model_validate(u).model_dump(mode='json') for u in users], 'total': total, 'skip': skip, 'limit': limit}


@router.post('/users', response_model=UserOut, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(400, 'E-mail já cadastrado')
    user = User(email=payload.email.lower(), name=payload.name, password_hash=hash_password(payload.password), role=RoleEnum.user)
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id))
    log_activity(db, admin.id, 'admin_user_created', user.email)
    db.commit()
    db.refresh(user)
    return user


@router.patch('/users/{user_id}', response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, 'Usuário não encontrado')
    data = payload.model_dump(exclude_unset=True)
    if 'email' in data and data['email']:
        if db.query(User).filter(User.email == data['email'].lower(), User.id != user_id).first():
            raise HTTPException(400, 'E-mail já em uso')
        data['email'] = data['email'].lower()
    for k, v in data.items():
        setattr(user, k, v)
    log_activity(db, admin.id, 'admin_user_updated', f'user_id={user_id}')
    db.commit()
    db.refresh(user)
    return user


@router.post('/users/{user_id}/block', response_model=UserOut)
def block_user(user_id: int, blocked: bool = True, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, 'Usuário não encontrado')
    user.is_blocked = blocked
    log_activity(db, admin.id, 'admin_user_block' if blocked else 'admin_user_unblock', f'user_id={user_id}')
    db.commit()
    db.refresh(user)
    return user


@router.delete('/users/{user_id}', status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, 'Usuário não encontrado')
    if user.id == admin.id:
        raise HTTPException(400, 'Não é possível excluir a própria conta')
    log_activity(db, admin.id, 'admin_user_deleted', f'user_id={user_id}')
    db.delete(user)
    db.commit()


@router.post('/users/{user_id}/reset-password', status_code=204)
def reset_password(user_id: int, new_password: str = Query(..., min_length=8), db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, 'Usuário não encontrado')
    user.password_hash = hash_password(new_password)
    log_activity(db, admin.id, 'admin_password_reset', f'user_id={user_id}')
    db.commit()


@router.get('/activity', response_model=dict)
def activity(limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    rows = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return {'items': [ActivityOut.model_validate(r).model_dump(mode='json') for r in rows]}


@router.get('/usage')
def usage(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    now = datetime.now(timezone.utc)
    data = []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date()
        nxt = day + timedelta(days=1)
        count = db.query(func.count(CardReview.id)).filter(CardReview.reviewed_at >= day, CardReview.reviewed_at < nxt).scalar() or 0
        new_users = db.query(func.count(User.id)).filter(User.created_at >= day, User.created_at < nxt).scalar() or 0
        data.append({'date': day.isoformat(), 'reviews': count, 'new_users': new_users})
    return data


@router.get('/settings')
def get_system_settings(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    from app.core.config import settings
    stored = {s.key: s.value for s in db.query(SystemSetting).all()}
    return {
        'app_name': stored.get('app_name', settings.APP_NAME),
        'app_env': stored.get('app_env', settings.APP_ENV),
        'access_token_minutes': int(stored.get('access_token_minutes', settings.ACCESS_TOKEN_EXPIRE_MINUTES)),
        'refresh_token_days': int(stored.get('refresh_token_days', settings.REFRESH_TOKEN_EXPIRE_DAYS)),
        'rate_limit_per_minute': int(stored.get('rate_limit_per_minute', settings.RATE_LIMIT_PER_MINUTE)),
    }


@router.patch('/settings')
def update_system_settings(payload: dict, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    allowed = {'app_name', 'app_env', 'access_token_minutes', 'refresh_token_days', 'rate_limit_per_minute'}
    for key, value in payload.items():
        if key in allowed:
            row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
            if not row:
                row = SystemSetting(key=key, value='')
                db.add(row)
            row.value = str(value)
    log_activity(db, admin.id, 'admin_settings_updated', ','.join(k for k in payload if k in allowed))
    db.commit()
    return get_system_settings(db, admin)
