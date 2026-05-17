import uuid
import random
from datetime import date
from fastapi import APIRouter, HTTPException, Query
from app.database import get_connection
from app.schemas import ReviewSubmit, PlanRegenerate
from app.sm2 import sm2_calculate
from app.config import CAPACITY, MIN_NEW_WORDS, MAX_NEW_WORDS, SESSION_MAX_CARDS, LEVEL_ORDER

router = APIRouter(tags=["words"])


def _get_unlearned_count(db, user_id: int) -> int:
    row = db.execute("""
        SELECT COUNT(*) as cnt FROM words w
        WHERE w.id NOT IN (SELECT word_id FROM user_words WHERE user_id = ?)
    """, (user_id,)).fetchone()
    return row["cnt"]


def _calculate_new_words_count(db, user_id: int) -> int:
    today = date.today().isoformat()
    row = db.execute("""
        SELECT COUNT(*) as cnt FROM user_words
        WHERE user_id = ? AND next_review <= ? AND is_learned = 0
    """, (user_id, today)).fetchone()
    reviews_due = row["cnt"] if row else 0
    new_count = max(MIN_NEW_WORDS, min(MAX_NEW_WORDS, CAPACITY - reviews_due))
    unlearned = _get_unlearned_count(db, user_id)
    return min(new_count, unlearned)


def _select_new_words(db, user_id: int, count: int) -> list[int]:
    if count <= 0:
        return []

    selected = []

    # Tier 1: context words from clicked words in articles
    context_rows = db.execute("""
        SELECT DISTINCT wc.word_id
        FROM word_clicks wc
        WHERE wc.user_id = ?
          AND wc.word_id NOT IN (SELECT word_id FROM user_words WHERE user_id = ?)
        ORDER BY wc.clicked_at DESC
        LIMIT ?
    """, (user_id, user_id, count)).fetchall()
    for r in context_rows:
        selected.append(r["word_id"])

    # Tier 2: fill by level order
    remaining = count - len(selected)
    already = set(selected)
    known = set(r["word_id"] for r in db.execute(
        "SELECT word_id FROM user_words WHERE user_id = ?", (user_id,)
    ).fetchall())

    for level in LEVEL_ORDER:
        if remaining <= 0:
            break
        batch = db.execute("""
            SELECT id FROM words
            WHERE level = ? AND id NOT IN (
                SELECT word_id FROM user_words WHERE user_id = ?
            )
            ORDER BY RANDOM()
            LIMIT ?
        """, (level, user_id, remaining)).fetchall()
        for r in batch:
            if r["id"] not in already:
                selected.append(r["id"])
                already.add(r["id"])
                remaining -= 1

    random.shuffle(selected)
    return selected


def _generate_daily_plan(db, user_id: int) -> dict:
    today = date.today().isoformat()

    existing = db.execute(
        "SELECT * FROM daily_plans WHERE user_id = ? AND plan_date = ?",
        (user_id, today),
    ).fetchone()
    if existing:
        return dict(existing)

    due_count = db.execute("""
        SELECT COUNT(*) as cnt FROM user_words
        WHERE user_id = ? AND next_review <= ? AND is_learned = 0
    """, (user_id, today)).fetchone()["cnt"]

    new_count = _calculate_new_words_count(db, user_id)

    db.execute(
        """INSERT INTO daily_plans (user_id, plan_date, new_words_planned, review_words_planned)
           VALUES (?, ?, ?, ?)""",
        (user_id, today, new_count, due_count),
    )
    db.commit()

    return {
        "id": db.execute("SELECT last_insert_rowid()").fetchone()[0],
        "user_id": user_id,
        "plan_date": today,
        "new_words_planned": new_count,
        "review_words_planned": due_count,
        "new_words_done": 0,
        "review_words_done": 0,
        "is_completed": False,
    }


@router.get("/reviews/session")
def get_review_session(user_id: int):
    today = date.today().isoformat()

    db = get_connection()
    try:
        plan = _generate_daily_plan(db, user_id)

        # Fetch due reviews
        due_review_rows = db.execute("""
            SELECT uw.*, w.word, w.phonetic, w.part_of_speech, w.definition, w.example
            FROM user_words uw
            JOIN words w ON w.id = uw.word_id
            WHERE uw.user_id = ? AND uw.next_review <= ? AND uw.is_learned = 0
            ORDER BY uw.next_review ASC
            LIMIT ?
        """, (user_id, today, SESSION_MAX_CARDS)).fetchall()

        reviews_due = len(due_review_rows)

        # Fetch new words
        new_count = plan["new_words_planned"]
        new_word_ids = _select_new_words(db, user_id, new_count)

        new_word_rows = []
        if new_word_ids:
            placeholders = ",".join("?" for _ in new_word_ids)
            new_word_rows = db.execute(
                f"SELECT id, word, phonetic, part_of_speech, definition, example, level "
                f"FROM words WHERE id IN ({placeholders})",
                new_word_ids,
            ).fetchall()

        words = []
        # Reviews first (priority)
        for r in due_review_rows:
            words.append({
                "word_id": r["word_id"],
                "word": r["word"],
                "phonetic": r["phonetic"],
                "part_of_speech": r["part_of_speech"],
                "definition": r["definition"],
                "example": r["example"],
                "type": "review",
                "easiness_factor": r["easiness_factor"],
                "interval_days": r["interval_days"],
                "repetitions": r["repetitions"],
            })
        # Then new words
        for r in new_word_rows:
            words.append({
                "word_id": r["id"],
                "word": r["word"],
                "phonetic": r["phonetic"],
                "part_of_speech": r["part_of_speech"],
                "definition": r["definition"],
                "example": r["example"],
                "type": "new",
                "easiness_factor": None,
                "interval_days": None,
                "repetitions": None,
            })

        return {
            "session_id": uuid.uuid4().hex[:12],
            "words": words,
        }
    finally:
        db.close()


@router.post("/reviews/submit")
def submit_review(body: ReviewSubmit):
    db = get_connection()
    try:
        today = date.today().isoformat()

        # Find or create user_word row
        row = db.execute(
            "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?",
            (body.user_id, body.word_id),
        ).fetchone()

        if row:
            ef_before = row["easiness_factor"]
            interval_before = row["interval_days"]
            reps_before = row["repetitions"]
            word_type = "review"
        else:
            # First encounter
            db.execute(
                """INSERT INTO user_words (user_id, word_id, next_review)
                   VALUES (?, ?, ?)""",
                (body.user_id, body.word_id, today),
            )
            db.commit()
            ef_before = 2.5
            interval_before = 0
            reps_before = 0
            word_type = "new"

        result = sm2_calculate(
            quality=body.quality,
            ef=ef_before,
            interval=interval_before,
            reps=reps_before,
        )

        db.execute(
            """UPDATE user_words SET
               easiness_factor = ?, interval_days = ?, repetitions = ?,
               next_review = ?, last_review = ?, last_quality = ?, is_learned = ?
               WHERE user_id = ? AND word_id = ?""",
            (
                result["easiness_factor"],
                result["interval_days"],
                result["repetitions"],
                result["next_review_date"],
                today,
                body.quality,
                1 if result["is_learned"] else 0,
                body.user_id,
                body.word_id,
            ),
        )

        # Log review
        db.execute(
            """INSERT INTO review_log
               (user_id, word_id, quality, ef_before, ef_after,
                interval_before, interval_after, reps_before, reps_after, word_type)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                body.user_id, body.word_id, body.quality,
                ef_before, result["easiness_factor"],
                interval_before, result["interval_days"],
                reps_before, result["repetitions"],
                word_type,
            ),
        )

        # Update daily plan count
        field = "new_words_done" if word_type == "new" else "review_words_done"
        db.execute(
            f"UPDATE daily_plans SET {field} = {field} + 1 "
            "WHERE user_id = ? AND plan_date = ?",
            (body.user_id, today),
        )

        # Check if plan complete
        plan = db.execute(
            "SELECT * FROM daily_plans WHERE user_id = ? AND plan_date = ?",
            (body.user_id, today),
        ).fetchone()
        if plan:
            done = plan["new_words_done"] >= plan["new_words_planned"] and \
                   plan["review_words_done"] >= plan["review_words_planned"]
            if done and plan["new_words_planned"] + plan["review_words_planned"] > 0:
                db.execute(
                    "UPDATE daily_plans SET is_completed = 1 WHERE id = ?",
                    (plan["id"],),
                )

        db.commit()

        return {
            "word_id": body.word_id,
            "easiness_factor": result["easiness_factor"],
            "interval_days": result["interval_days"],
            "repetitions": result["repetitions"],
            "next_review_date": result["next_review_date"],
            "is_learned": result["is_learned"],
        }
    finally:
        db.close()


@router.get("/words")
def list_words(
    user_id: int = 0,
    level: str = Query("", description="Filter by CET4/CET6/POSTGRAD"),
    search: str = Query("", description="Search word text"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
):
    db = get_connection()
    try:
        conditions = []
        params = []

        if level and level in ("CET4", "CET6", "POSTGRAD"):
            conditions.append("w.level = ?")
            params.append(level)

        if search:
            conditions.append("w.word LIKE ?")
            params.append(f"%{search}%")

        where = "WHERE " + " AND ".join(conditions) if conditions else ""

        total = db.execute(
            f"SELECT COUNT(*) as cnt FROM words w {where}", params
        ).fetchone()["cnt"]

        offset = (page - 1) * per_page
        rows = db.execute(
            f"SELECT w.* FROM words w {where} ORDER BY w.id LIMIT ? OFFSET ?",
            params + [per_page, offset],
        ).fetchall()

        words = []
        for r in rows:
            user_state = None
            if user_id > 0:
                uw = db.execute(
                    "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?",
                    (user_id, r["id"]),
                ).fetchone()
                if uw:
                    user_state = {
                        "easiness_factor": uw["easiness_factor"],
                        "interval_days": uw["interval_days"],
                        "repetitions": uw["repetitions"],
                        "next_review": uw["next_review"],
                        "is_learned": bool(uw["is_learned"]),
                    }
            words.append({
                "word_id": r["id"],
                "word": r["word"],
                "phonetic": r["phonetic"],
                "pos": r["part_of_speech"],
                "definition": r["definition"],
                "example": r["example"],
                "level": r["level"],
                "user_state": user_state,
            })

        return {"total": total, "page": page, "per_page": per_page, "words": words}
    finally:
        db.close()


@router.get("/words/search")
def search_words(q: str = Query("", min_length=1)):
    db = get_connection()
    try:
        rows = db.execute(
            "SELECT id, word, definition FROM words WHERE word LIKE ? LIMIT 10",
            (f"{q}%",),
        ).fetchall()
        return [{"word_id": r["id"], "word": r["word"], "definition": r["definition"]} for r in rows]
    finally:
        db.close()


@router.get("/words/{word_id}")
def get_word(word_id: int, user_id: int = 0):
    db = get_connection()
    try:
        row = db.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Word not found")

        user_state = None
        if user_id > 0:
            uw = db.execute(
                "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?",
                (user_id, word_id),
            ).fetchone()
            if uw:
                user_state = {
                    "easiness_factor": uw["easiness_factor"],
                    "interval_days": uw["interval_days"],
                    "repetitions": uw["repetitions"],
                    "next_review": uw["next_review"],
                    "is_learned": bool(uw["is_learned"]),
                }

        return {
            "word_id": row["id"],
            "word": row["word"],
            "phonetic": row["phonetic"],
            "pos": row["part_of_speech"],
            "definition": row["definition"],
            "example": row["example"],
            "level": row["level"],
            "user_state": user_state,
        }
    finally:
        db.close()


@router.post("/plan/regenerate")
def regenerate_plan(body: PlanRegenerate):
    db = get_connection()
    try:
        today = date.today().isoformat()
        db.execute(
            "DELETE FROM daily_plans WHERE user_id = ? AND plan_date = ?",
            (body.user_id, today),
        )
        db.commit()
        plan = _generate_daily_plan(db, body.user_id)
        return {"plan": plan}
    finally:
        db.close()
