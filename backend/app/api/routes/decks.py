from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
import json, csv, io
from app.db.session import get_db
from app.api.deps import get_current_user, log_activity
from app.models.models import User, Deck, Card, FSRSCardState, Tag, CardTag
from app.schemas.schemas import DeckCreate, DeckUpdate, DeckOut
from app.core.datetime_utils import ensure_aware

router = APIRouter(prefix='/decks', tags=['Baralhos'])


def _get_deck(db: Session, deck_id: int, user: User) -> Deck:
    deck = db.query(Deck).filter(Deck.id == deck_id, Deck.owner_id == user.id).first()
    if not deck:
        raise HTTPException(404, 'Baralho não encontrado')
    return deck


def _out(db: Session, deck: Deck) -> DeckOut:
    count = db.query(func.count(Card.id)).filter(Card.deck_id == deck.id).scalar() or 0
    now = datetime.now(timezone.utc)
    states = db.query(FSRSCardState).join(Card, Card.id == FSRSCardState.card_id).filter(Card.deck_id == deck.id).all()
    due = sum(1 for s in states if s.state != 'new' and (ensure_aware(s.due_at) or now) <= now)
    new = sum(1 for s in states if s.state == 'new')
    return DeckOut(
        id=deck.id, owner_id=deck.owner_id, name=deck.name, description=deck.description,
        category=deck.category, color=deck.color, icon=deck.icon, archived=deck.archived,
        created_at=deck.created_at, updated_at=deck.updated_at, card_count=count, due_count=due, new_count=new,
    )


@router.get('', response_model=List[DeckOut])
def list_decks(q: Optional[str] = None, category: Optional[str] = None, archived: bool = False,
               sort: str = 'updated', order: str = 'desc', db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(Deck).filter(Deck.owner_id == user.id, Deck.archived == archived)
    if q:
        query = query.filter(Deck.name.ilike(f'%{q}%'))
    if category and category != 'Todas':
        query = query.filter(Deck.category == category)
    if sort == 'name':
        query = query.order_by(Deck.name.asc() if order == 'asc' else Deck.name.desc())
    elif sort == 'created':
        query = query.order_by(Deck.created_at.asc() if order == 'asc' else Deck.created_at.desc())
    else:
        query = query.order_by(Deck.updated_at.asc() if order == 'asc' else Deck.updated_at.desc())
    return [_out(db, d) for d in query.all()]


@router.get('/categories')
def categories(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Deck.category).filter(Deck.owner_id == user.id).distinct().all()
    return [r[0] for r in rows if r[0]]


@router.post('', response_model=DeckOut, status_code=201)
def create_deck(payload: DeckCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = Deck(owner_id=user.id, **payload.model_dump())
    db.add(deck)
    db.flush()
    log_activity(db, user.id, 'deck_created', deck.name)
    db.commit()
    db.refresh(deck)
    return _out(db, deck)


@router.get('/{deck_id}', response_model=DeckOut)
def get_deck(deck_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _out(db, _get_deck(db, deck_id, user))


@router.patch('/{deck_id}', response_model=DeckOut)
def update_deck(deck_id: int, payload: DeckUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = _get_deck(db, deck_id, user)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(deck, k, v)
    db.commit()
    db.refresh(deck)
    return _out(db, deck)


@router.delete('/{deck_id}', status_code=204)
def delete_deck(deck_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = _get_deck(db, deck_id, user)
    db.delete(deck)
    db.commit()


@router.post('/{deck_id}/archive', response_model=DeckOut)
def archive_deck(deck_id: int, archived: bool = True, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = _get_deck(db, deck_id, user)
    deck.archived = archived
    db.commit()
    db.refresh(deck)
    return _out(db, deck)


@router.post('/{deck_id}/duplicate', response_model=DeckOut, status_code=201)
def duplicate_deck(deck_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    source = _get_deck(db, deck_id, user)
    new = Deck(owner_id=user.id, name=f'{source.name} (cópia)', description=source.description,
               category=source.category, color=source.color, icon=source.icon, archived=False)
    db.add(new)
    db.flush()
    for c in source.cards:
        card = Card(deck_id=new.id, owner_id=user.id, type=c.type, front=c.front, back=c.back,
                    notes=c.notes, image_url=c.image_url, choices=c.choices, correct_answer=c.correct_answer)
        db.add(card)
        db.flush()
        db.add(FSRSCardState(card_id=card.id, user_id=user.id, state='new', due_at=datetime.now(timezone.utc)))
        for t in c.tags:
            db.add(CardTag(card_id=card.id, tag_id=t.id))
    db.commit()
    db.refresh(new)
    return _out(db, new)


@router.get('/{deck_id}/stats')
def deck_stats(deck_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = _get_deck(db, deck_id, user)
    states = db.query(FSRSCardState).join(Card, Card.id == FSRSCardState.card_id).filter(Card.deck_id == deck.id).all()
    now = datetime.now(timezone.utc)
    return {'deck_id': deck.id, 'total': len(states), 'new': sum(1 for s in states if s.state == 'new'),
            'learning': sum(1 for s in states if s.state in ('learning', 'relearning')),
            'review': sum(1 for s in states if s.state == 'review'),
            'due': sum(1 for s in states if s.state != 'new' and (ensure_aware(s.due_at) or now) <= now)}


@router.get('/{deck_id}/export')
def export_deck(deck_id: int, format: str = 'json', db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    deck = _get_deck(db, deck_id, user)
    data = {
        'deck': {'name': deck.name, 'description': deck.description, 'category': deck.category, 'color': deck.color, 'icon': deck.icon},
        'cards': [{'front': c.front, 'back': c.back, 'type': c.type.value, 'notes': c.notes,
                   'tags': [t.name for t in c.tags], 'choices': c.choices, 'correct_answer': c.correct_answer} for c in deck.cards],
    }
    if format == 'csv':
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=['front', 'back', 'type', 'notes', 'tags'])
        writer.writeheader()
        for c in data['cards']:
            writer.writerow({'front': c['front'], 'back': c['back'], 'type': c['type'], 'notes': c['notes'], 'tags': ','.join(c['tags'])})
        return Response(content=out.getvalue(), media_type='text/csv', headers={'Content-Disposition': f'attachment; filename="{deck.name}.csv"'})
    return JSONResponse(content=data, headers={'Content-Disposition': f'attachment; filename="{deck.name}.json"'})


@router.post('/import', response_model=DeckOut, status_code=201)
async def import_deck(request: Request, name: str, format: str = 'json', db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    body = await request.body()
    deck = Deck(owner_id=user.id, name=name)
    db.add(deck)
    db.flush()
    cards_data = []
    if format == 'csv':
        text = body.decode('utf-8-sig')
        for row in csv.DictReader(io.StringIO(text)):
            cards_data.append({'front': row.get('front', ''), 'back': row.get('back', ''),
                               'notes': row.get('notes', ''), 'tags': [t for t in row.get('tags', '').split(',') if t],
                               'type': row.get('type', 'basic')})
    else:
        obj = json.loads(body)
        if 'deck' in obj:
            meta = obj['deck']
            deck.description = meta.get('description', '')
            deck.category = meta.get('category', 'Geral')
            deck.color = meta.get('color', deck.color)
            deck.icon = meta.get('icon', deck.icon)
        cards_data = obj.get('cards', [])
    for item in cards_data:
        card = Card(deck_id=deck.id, owner_id=user.id, front=item.get('front', ''), back=item.get('back', ''),
                    notes=item.get('notes', ''))
        db.add(card)
        db.flush()
        db.add(FSRSCardState(card_id=card.id, user_id=user.id, state='new', due_at=datetime.now(timezone.utc)))
        for tag_name in item.get('tags', []):
            tag = db.query(Tag).filter(Tag.owner_id == user.id, Tag.name == tag_name).first()
            if not tag:
                tag = Tag(owner_id=user.id, name=tag_name)
                db.add(tag)
                db.flush()
            db.add(CardTag(card_id=card.id, tag_id=tag.id))
    db.commit()
    db.refresh(deck)
    return _out(db, deck)
