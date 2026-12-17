from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import json, csv, io
from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.models import User, Card, Deck, FSRSCardState, Tag, CardTag
from app.schemas.schemas import CardCreate, CardUpdate, CardOut

router = APIRouter(prefix='/cards', tags=['Cartões'])


def _tags(db: Session, card: Card) -> List[str]:
    return [t.name for t in card.tags]


def _out(db: Session, card: Card) -> CardOut:
    state = card.fsrs_state
    return CardOut(
        id=card.id, deck_id=card.deck_id, owner_id=card.owner_id, type=card.type,
        front=card.front, back=card.back, notes=card.notes, image_url=card.image_url,
        choices=json.loads(card.choices) if card.choices else None, correct_answer=card.correct_answer,
        suspended=card.suspended, tags=_tags(db, card), created_at=card.created_at, updated_at=card.updated_at,
        state=state.state if state else None, due_at=state.due_at if state else None,
    )


def _get_card(db: Session, card_id: int, user: User) -> Card:
    card = db.query(Card).filter(Card.id == card_id, Card.owner_id == user.id).first()
    if not card:
        raise HTTPException(404, 'Cartão não encontrado')
    return card


def _apply_tags(db: Session, card: Card, names: List[str], user_id: int):
    card.tags.clear()
    for name in names:
        name = name.strip()
        if not name:
            continue
        tag = db.query(Tag).filter(Tag.owner_id == user_id, Tag.name == name).first()
        if not tag:
            tag = Tag(owner_id=user_id, name=name)
            db.add(tag)
            db.flush()
        card.tags.append(tag)


@router.get('/export')
def export_cards(deck_id: int, format: str = 'json', db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = db.query(Deck).filter(Deck.id == deck_id, Deck.owner_id == user.id).first()
    if not deck:
        raise HTTPException(404, 'Baralho não encontrado')
    cards = [_out(db, c).model_dump(mode='json') for c in deck.cards]
    if format == 'csv':
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=['front', 'back', 'type', 'notes', 'tags'])
        writer.writeheader()
        for c in cards:
            writer.writerow({'front': c['front'], 'back': c['back'], 'type': c['type'],
                             'notes': c['notes'], 'tags': ','.join(c['tags'])})
        return Response(content=out.getvalue(), media_type='text/csv', headers={'Content-Disposition': f'attachment; filename="cards-{deck.id}.csv"'})
    return JSONResponse(content=cards, headers={'Content-Disposition': f'attachment; filename="cards-{deck.id}.json"'})


@router.get('', response_model=List[CardOut])
def list_cards(deck_id: Optional[int] = None, q: Optional[str] = None, tag: Optional[str] = None,
               skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(Card).filter(Card.owner_id == user.id)
    if deck_id:
        query = query.filter(Card.deck_id == deck_id)
    if q:
        query = query.filter((Card.front.ilike(f'%{q}%')) | (Card.back.ilike(f'%{q}%')))
    if tag:
        query = query.join(Card.tags).filter(Tag.name == tag)
    return [_out(db, c) for c in query.order_by(Card.created_at.desc()).offset(skip).limit(limit).all()]


@router.post('', response_model=CardOut, status_code=201)
def create_card(deck_id: int, payload: CardCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = db.query(Deck).filter(Deck.id == deck_id, Deck.owner_id == user.id).first()
    if not deck:
        raise HTTPException(404, 'Baralho não encontrado')
    data = payload.model_dump(exclude={'tags'})
    if data.get('choices'):
        data['choices'] = json.dumps(data['choices'], ensure_ascii=False)
    card = Card(deck_id=deck_id, owner_id=user.id, **data)
    db.add(card)
    db.flush()
    _apply_tags(db, card, payload.tags, user.id)
    db.add(FSRSCardState(card_id=card.id, user_id=user.id, state='new', due_at=datetime.now(timezone.utc)))
    db.commit()
    db.refresh(card)
    return _out(db, card)


@router.get('/{card_id}', response_model=CardOut)
def get_card(card_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _out(db, _get_card(db, card_id, user))


@router.patch('/{card_id}', response_model=CardOut)
def update_card(card_id: int, payload: CardUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    card = _get_card(db, card_id, user)
    data = payload.model_dump(exclude_unset=True, exclude={'tags'})
    if 'choices' in data and data['choices'] is not None:
        data['choices'] = json.dumps(data['choices'], ensure_ascii=False)
    for k, v in data.items():
        setattr(card, k, v)
    if payload.tags is not None:
        _apply_tags(db, card, payload.tags, user.id)
    db.commit()
    db.refresh(card)
    return _out(db, card)


@router.delete('/{card_id}', status_code=204)
def delete_card(card_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    card = _get_card(db, card_id, user)
    db.delete(card)
    db.commit()


@router.post('/{card_id}/suspend', response_model=CardOut)
def suspend_card(card_id: int, suspended: bool = True, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    card = _get_card(db, card_id, user)
    card.suspended = suspended
    db.commit()
    db.refresh(card)
    return _out(db, card)
