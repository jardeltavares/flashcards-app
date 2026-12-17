from app.services.fsrs import FSRSScheduler, FSRSState
from datetime import datetime, timedelta, timezone


def test_fsrs_new_card_good_graduates():
    s = FSRSState(state='new', due_at=datetime.now(timezone.utc))
    out = FSRSScheduler().review(s, 3)
    assert out.state == 'review'
    assert out.reps == 1
    assert out.scheduled_days >= 1
    assert out.stability > 0


def test_fsrs_again_stays_in_learning():
    s = FSRSState(state='new', due_at=datetime.now(timezone.utc))
    out = FSRSScheduler().review(s, 1)
    assert out.state == 'learning'
    assert out.lapses == 1
    assert out.due_at > datetime.now(timezone.utc)


def test_fsrs_intervals_grow():
    scheduler = FSRSScheduler()
    now = datetime.now(timezone.utc)
    s = FSRSState(state='new', due_at=now)
    s = scheduler.review(s, 4, now)
    first = s.scheduled_days
    s.last_review_at = now - timedelta(days=first)
    s = scheduler.review(s, 4, now)
    assert s.scheduled_days > first


def test_fsrs_review_forgetting_resets_state():
    scheduler = FSRSScheduler()
    now = datetime.now(timezone.utc)
    s = FSRSState(state='review', stability=30.0, difficulty=5.0, reps=5, due_at=now, last_review_at=now - timedelta(days=35))
    out = scheduler.review(s, 1, now)
    assert out.state == 'relearning'
    assert out.lapses == 1
    assert out.stability <= 30.0
