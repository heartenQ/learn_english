from datetime import date
from fastapi import APIRouter, HTTPException
from app.database import get_connection
from app.router_words import _generate_daily_plan

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def get_dashboard(user_id: int):
    today = date.today().isoformat()

    db = get_connection()
    try:
        user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Overall stats
        total_words = db.execute("SELECT COUNT(*) as cnt FROM words").fetchone()["cnt"]
        word_stats = db.execute("""
            SELECT
                COUNT(*) as words_learning,
                SUM(CASE WHEN is_learned = 1 THEN 1 ELSE 0 END) as words_learned
            FROM user_words WHERE user_id = ?
        """, (user_id,)).fetchone()

        total_reviews = db.execute(
            "SELECT COUNT(*) as cnt FROM review_log WHERE user_id = ?",
            (user_id,),
        ).fetchone()["cnt"]

        # 7-day accuracy
        accuracy_row = db.execute("""
            SELECT AVG(CASE WHEN quality >= 3 THEN 1.0 ELSE 0.0 END) as acc
            FROM review_log
            WHERE user_id = ? AND reviewed_at >= date('now','-7 days')
        """, (user_id,)).fetchone()

        # Current streak
        streak_row = db.execute("""
            SELECT plan_date FROM daily_plans
            WHERE user_id = ? AND is_completed = 1
            ORDER BY plan_date DESC
        """, (user_id,)).fetchall()

        streak = 0
        expected = date.today()
        for r in streak_row:
            d = date.fromisoformat(r["plan_date"])
            expected_diff = (expected - d).days
            if expected_diff <= 1:
                streak += 1
                expected = d
            else:
                break

        plan = _generate_daily_plan(db, user_id)

        # Next 5 preview words
        next_words = []
        # Reviews first
        review_rows = db.execute("""
            SELECT w.id, w.word, w.phonetic, w.part_of_speech, w.definition, w.example,
                   uw.easiness_factor, uw.interval_days, uw.repetitions
            FROM user_words uw
            JOIN words w ON w.id = uw.word_id
            WHERE uw.user_id = ? AND uw.next_review <= ? AND uw.is_learned = 0
            ORDER BY uw.next_review ASC
            LIMIT 3
        """, (user_id, today)).fetchall()

        for r in review_rows:
            next_words.append({
                "word_id": r["id"],
                "word": r["word"],
                "phonetic": r["phonetic"],
                "definition": r["definition"],
                "type": "review",
            })

        # Then new words
        if len(next_words) < 5:
            remaining = 5 - len(next_words)
            new_rows = db.execute("""
                SELECT id, word, phonetic, part_of_speech, definition, example
                FROM words
                WHERE id NOT IN (SELECT word_id FROM user_words WHERE user_id = ?)
                ORDER BY CASE level WHEN 'CET4' THEN 1 WHEN 'CET6' THEN 2 ELSE 3 END, RANDOM()
                LIMIT ?
            """, (user_id, remaining)).fetchall()

            for r in new_rows:
                next_words.append({
                    "word_id": r["id"],
                    "word": r["word"],
                    "phonetic": r["phonetic"],
                    "definition": r["definition"],
                    "type": "new",
                })

        return {
            "stats": {
                "total_words": total_words,
                "words_learning": word_stats["words_learning"] or 0,
                "words_learned": word_stats["words_learned"] or 0,
                "total_reviews": total_reviews,
                "current_streak_days": streak,
                "accuracy_7day": round(accuracy_row["acc"] * 100) / 100 if accuracy_row and accuracy_row["acc"] else 0,
            },
            "today_plan": {
                "new_words_planned": plan["new_words_planned"],
                "review_words_planned": plan["review_words_planned"],
                "new_words_done": plan["new_words_done"],
                "review_words_done": plan["review_words_done"],
                "is_completed": bool(plan["is_completed"]),
            },
            "next_review_words": next_words,
        }
    finally:
        db.close()
