from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math

# FSRS-4.5 default parameters (17 weights). Source: FSRS reference defaults.
DEFAULT_W = (
    0.4072, 1.1829, 3.1262, 15.4722, 7.2102,
    0.5316, 1.0651, 0.0234, 1.616, 0.1544,
    1.0824, 1.9813, 0.0953, 0.2975, 2.2042,
    0.2407, 2.9466,
)


@dataclass
class FSRSState:
    stability: float = 0.0
    difficulty: float = 0.3
    reps: int = 0
    lapses: int = 0
    state: str = "new"  # new, learning, review, relearning
    due_at: datetime = None
    last_review_at: datetime | None = None
    scheduled_days: int = 0
    elapsed_days: int = 0


def _clamp_d(d: float) -> float:
    return min(10.0, max(1.0, d))


def _clamp_s(s: float) -> float:
    return max(0.01, s)


def init_d(w, rating: int) -> float:
    # D0(G)
    return _clamp_d(w[4] - math.exp(w[5] * (rating - 1)) + 1)


def init_s(w, rating: int) -> float:
    return _clamp_s(w[rating - 1])


def next_d(w, d: float, rating: int) -> float:
    # linear damping then mean reversion
    d0 = init_d(w, 4)  # easy as target anchor
    d_next = d - w[6] * (rating - 3)
    d_next = (1 - w[7]) * d_next + w[7] * d0
    return _clamp_d(d_next)


def retrievability(elapsed_days: float, stability: float) -> float:
    if stability <= 0:
        return 0.0
    return (1 + elapsed_days / (9 * stability)) ** -1


def next_s_recall(w, d: float, s: float, r: float, rating: int) -> float:
    hard_penalty = w[15] if rating == 2 else 1.0
    easy_bonus = w[16] if rating == 4 else 1.0
    s_next = s * (1 + math.exp(w[8]) * (11 - d) * (s ** -w[9]) * (math.exp(w[10] * (1 - r)) - 1) * hard_penalty * easy_bonus)
    return _clamp_s(s_next)


def next_s_forget(w, d: float, s: float, r: float) -> float:
    s_next = w[11] * (d ** -w[12]) * (((s + 1) ** w[13]) - 1) * math.exp(w[14] * (1 - r))
    return _clamp_s(min(s_next, s))


def next_interval_days(stability: float, desired_retention: float = 0.9) -> int:
    # Solve for interval where R = desired_retention
    if stability <= 0:
        return 1
    interval = 9 * stability * ((1 / desired_retention) - 1)
    return max(1, int(round(interval)))


class FSRSScheduler:
    def __init__(self, w=DEFAULT_W, desired_retention: float = 0.9):
        self.w = w
        self.desired_retention = desired_retention

    def review(self, state: FSRSState, rating: int, now: datetime | None = None) -> FSRSState:
        if now is None:
            now = datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        rating = int(rating)
        if rating < 1 or rating > 4:
            raise ValueError("rating must be 1-4")

        elapsed_days = 0
        if state.last_review_at:
            last = state.last_review_at
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            elapsed_days = max(0, (now - last).days)
        r = retrievability(elapsed_days, state.stability) if state.reps > 0 else 0.0

        s = FSRSState(
            stability=state.stability,
            difficulty=state.difficulty,
            reps=state.reps,
            lapses=state.lapses,
            state=state.state,
            due_at=state.due_at,
            last_review_at=state.last_review_at,
            scheduled_days=state.scheduled_days,
            elapsed_days=elapsed_days,
        )

        if s.state == "new":
            s.difficulty = init_d(self.w, rating)
            s.stability = init_s(self.w, rating)
            if rating == 1:
                s.state = "learning"
                s.lapses = 1
                s.scheduled_days = 0
                s.due_at = now + timedelta(minutes=1)
            elif rating == 2:
                s.state = "learning"
                s.scheduled_days = 0
                s.due_at = now + timedelta(minutes=10)
            else:
                s.state = "review"
                s.scheduled_days = next_interval_days(s.stability, self.desired_retention)
                s.due_at = now + timedelta(days=s.scheduled_days)
            s.reps = 1
        elif s.state in ("learning", "relearning"):
            s.difficulty = next_d(self.w, s.difficulty, rating)
            if rating == 1:
                s.stability = max(0.01, s.stability * 0.5) if s.stability > 0 else init_s(self.w, 1)
                s.state = "learning"
                s.scheduled_days = 0
                s.due_at = now + timedelta(minutes=5)
            elif rating == 2:
                s.stability = max(s.stability, init_s(self.w, 2))
                s.state = "learning"
                s.scheduled_days = 0
                s.due_at = now + timedelta(minutes=10)
            else:
                # graduate
                if s.stability <= 0:
                    s.stability = init_s(self.w, rating)
                else:
                    s.stability = next_s_recall(self.w, s.difficulty, s.stability, max(r, 0.9), rating)
                s.state = "review"
                s.scheduled_days = next_interval_days(s.stability, self.desired_retention)
                s.due_at = now + timedelta(days=s.scheduled_days)
            s.reps += 1
            if rating == 1:
                s.lapses += 1
        else:  # review
            s.difficulty = next_d(self.w, s.difficulty, rating)
            if rating == 1:
                s.stability = next_s_forget(self.w, s.difficulty, s.stability, r)
                s.state = "relearning"
                s.lapses += 1
                s.reps += 1
                s.scheduled_days = 0
                s.due_at = now + timedelta(minutes=10)
            else:
                s.stability = next_s_recall(self.w, s.difficulty, s.stability, r, rating)
                s.state = "review"
                s.reps += 1
                s.scheduled_days = next_interval_days(s.stability, self.desired_retention)
                # small fuzz-free; keep deterministic
                if rating == 2:
                    s.scheduled_days = max(1, int(round(s.scheduled_days * 0.8)))
                if rating == 4:
                    s.scheduled_days = max(1, int(round(s.scheduled_days * 1.3)))
                s.due_at = now + timedelta(days=s.scheduled_days)

        s.last_review_at = now
        return s
