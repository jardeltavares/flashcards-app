from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.models import User, Card, Deck, FSRSCardState, CardReview, StudySession, UserSettings
from app.schemas.schemas import StudySessionStart, StudyAnswer, ReviewOut
from app.services.fsrs import FSRSScheduler, FSRSState
from app.core.datetime_utils import ensure_aware

router = APIRouter(prefix='/study', tags=['Estudo'])
scheduler = FSRSScheduler()


def _state_to_dataclass(s: FSRSCardState) -> FSRSState:
    return FSRSState(stability=s.stability, difficulty=s.difficulty, reps=s.reps, lapses=s.lapses,
                     state=s.state, due_at=ensure_aware(s.due_at) or datetime.now(timezone.utc),
                     last_review_at=ensure_aware(s.last_review_at),
                     scheduled_days=s.scheduled_days, elapsed_days=s.elapsed_days)


@router.post('/sessions', status_code=201)
def start_session(payload: StudySessionStart, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.deck_id:
        deck = db.query(Deck).filter(Deck.id == payload.deck_id, Deck.owner_id == user.id).first()
        if not deck:
            raise HTTPException(404, 'Baralho não encontrado')
    session = StudySession(user_id=user.id, deck_id=payload.deck_id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return {'id': session.id, 'started_at': session.started_at}


@router.post('/sessions/{session_id}/end', status_code=204)
def end_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    session = db.query(StudySession).filter(StudySession.id == session_id, StudySession.user_id == user.id).first()
    if not session:
        raise HTTPException(404, 'Sessão não encontrada')
    session.ended_at = datetime.now(timezone.utc)
    db.commit()


@router.get('/queue')
def queue(deck_id: Optional[int] = None, limit: int = 30, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    now = datetime.now(timezone.utc)
    settings = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    new_limit = settings.daily_new_limit if settings else 20
    review_limit = settings.daily_review_limit if settings else 100
    q = db.query(FSRSCardState).join(Card).filter(FSRSCardState.user_id == user.id, Card.suspended == False, Deck.archived == False).join(Deck, Deck.id == Card.deck_id)
    if deck_id:
        q = q.filter(Card.deck_id == deck_id)
    states = q.all()
    new_cards = [s for s in states if s.state == 'new'][:new_limit]
    due_cards = [s for s in states if s.state != 'new' and (ensure_aware(s.due_at) or now) <= now][:review_limit]
    selected = due_cards + new_cards
    card_ids = [s.card_id for s in selected]
    cards = db.query(Card).filter(Card.id.in_(card_ids)).all() if card_ids else []
    by_id = {c.id: c for c in cards}
    result = []
    for s in selected:
        c = by_id.get(s.card_id)
        if not c:
            continue
        result.append({
            'card_id': c.id, 'deck_id': c.deck_id, 'type': c.type.value, 'front': c.front, 'back': c.back,
            'notes': c.notes, 'image_url': c.image_url, 'choices': c.choices,
            'state': s.state, 'due_at': s.due_at, 'stability': s.stability, 'difficulty': s.difficulty,
        })
    return result[:limit]


@router.post('/answer', response_model=ReviewOut)
def answer(payload: StudyAnswer, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    state = db.query(FSRSCardState).join(Card).filter(FSRSCardState.card_id == payload.card_id, Card.owner_id == user.id, FSRSCardState.user_id == user.id).first()
    if not state:
        raise HTTPException(404, 'Cartão não encontrado na fila de estudo')
    now = datetime.now(timezone.utc)
    before = state.state
    new_state = scheduler.review(_state_to_dataclass(state), payload.rating, now)
    state.stability = new_state.stability
    state.difficulty = new_state.difficulty
    state.reps = new_state.reps
    state.lapses = new_state.lapses
    state.state = new_state.state
    state.due_at = new_state.due_at
    state.last_review_at = new_state.last_review_at
    state.scheduled_days = new_state.scheduled_days
    state.elapsed_days = new_state.elapsed_days
    review = CardReview(card_id=payload.card_id, user_id=user.id, rating=payload.rating,
                        elapsed_days=new_state.elapsed_days, scheduled_days=new_state.scheduled_days,
                        state_before=before, state_after=new_state.state, reviewed_at=now)
    db.add(review)
    db.commit()
    return ReviewOut(card_id=payload.card_id, rating=payload.rating, next_due_at=state.due_at,
                     scheduled_days=state.scheduled_days, state=state.state, stability=state.stability, difficulty=state.difficulty)


@router.get('/reviews')
def list_reviews(limit: int = 50, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(CardReview).filter(CardReview.user_id == user.id).order_by(CardReview.reviewed_at.desc()).limit(limit).all()
    return [{'id': r.id, 'card_id': r.card_id, 'rating': r.rating, 'reviewed_at': r.reviewed_at,
             'scheduled_days': r.scheduled_days, 'state_before': r.state_before, 'state_after': r.state_after} for r in rows]
