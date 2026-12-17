from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import APIRouter, Depends
from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.models import User, Deck, Card, FSRSCardState, CardReview, StudySession, UserSettings
from app.schemas.schemas import UserOut, UserSettingsOut, UserSettingsUpdate, UserUpdate
from app.core.datetime_utils import ensure_aware

router = APIRouter(prefix='/users/me', tags=['Dashboard'])


@router.get('', response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch('', response_model=UserOut)
def update_me(payload: UserUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    data = payload.model_dump(exclude_unset=True)
    if 'email' in data and data['email']:
        data['email'] = data['email'].lower()
    for k, v in data.items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user


@router.get('/settings', response_model=UserSettingsOut)
def get_settings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not settings:
        settings = UserSettings(user_id=user.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.patch('/settings', response_model=UserSettingsOut)
def update_settings(payload: UserSettingsUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not settings:
        settings = UserSettings(user_id=user.id)
        db.add(settings)
        db.flush()
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(settings, k, v)
    db.commit()
    db.refresh(settings)
    return settings


@router.get('/dashboard')
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    now = datetime.now(timezone.utc)
    today = now.date()
    total_cards = db.query(func.count(Card.id)).filter(Card.owner_id == user.id).scalar() or 0
    total_decks = db.query(func.count(Deck.id)).filter(Deck.owner_id == user.id).scalar() or 0
    states = db.query(FSRSCardState).join(Card).filter(Card.owner_id == user.id, FSRSCardState.user_id == user.id).all()
    due_today = sum(1 for s in states if s.state != 'new' and (ensure_aware(s.due_at) or now) <= now)
    overdue = due_today
    learned = sum(1 for s in states if s.state == 'review')
    new_available = sum(1 for s in states if s.state == 'new')
    reviews_today = db.query(func.count(CardReview.id)).filter(CardReview.user_id == user.id, func.date(CardReview.reviewed_at) == today.isoformat()).scalar() or 0
    review_days = db.query(func.date(CardReview.reviewed_at)).filter(CardReview.user_id == user.id).distinct().all()
    days = sorted({str(d[0]) for d in review_days if d[0]}, reverse=True)
    streak = 0
    cur = today
    for d in days:
        if d == cur.isoformat():
            streak += 1
            cur = cur.fromordinal(cur.toordinal() - 1)
        elif d == cur.fromordinal(cur.toordinal() - 1).isoformat():
            cur = cur.fromordinal(cur.toordinal() - 1)
            streak += 1
            cur = cur.fromordinal(cur.toordinal() - 1)
        else:
            break
    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).all()
    total_minutes = 0
    for s in sessions:
        if s.ended_at and s.started_at:
            start = ensure_aware(s.started_at)
            end = ensure_aware(s.ended_at)
            total_minutes += max(0, int((end - start).total_seconds() // 60))
    return {
        'total_cards': total_cards, 'total_decks': total_decks, 'due_today': due_today, 'overdue': overdue,
        'learned': learned, 'streak_days': streak, 'total_study_time_minutes': total_minutes,
        'reviews_today': reviews_today, 'new_available': new_available,
    }


@router.get('/history')
def history(limit: int = 20, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(CardReview).filter(CardReview.user_id == user.id).order_by(CardReview.reviewed_at.desc()).limit(limit).all()
    return [{'id': r.id, 'card_id': r.card_id, 'rating': r.rating, 'reviewed_at': r.reviewed_at, 'state_after': r.state_after} for r in rows]
