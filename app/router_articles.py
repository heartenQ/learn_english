import re
from fastapi import APIRouter, HTTPException, Query
from app.database import get_connection
from app.schemas import ArticleCreate, ArticleProgress, WordClick, AnswerSubmit

router = APIRouter(tags=["articles"])


def _word_map_for_content(db, content: str, user_id: int) -> dict:
    """Build a word_map dict for article content."""
    words = db.execute("SELECT id, word, phonetic, part_of_speech, definition FROM words").fetchall()
    text_lower = content.lower()

    word_map = {}
    for w in words:
        if re.search(r'\b' + re.escape(w["word"]) + r'\b', text_lower):
            user_state = None
            if user_id > 0:
                uw = db.execute(
                    "SELECT * FROM user_words WHERE user_id = ? AND word_id = ?",
                    (user_id, w["id"]),
                ).fetchone()
                if uw:
                    user_state = {
                        "is_learned": bool(uw["is_learned"]),
                        "interval_days": uw["interval_days"],
                        "easiness_factor": uw["easiness_factor"],
                    }
            word_map[w["word"]] = {
                "word_id": w["id"],
                "phonetic": w["phonetic"],
                "pos": w["part_of_speech"],
                "definition": w["definition"],
                "user_state": user_state,
            }

    return word_map


@router.get("/articles")
def list_articles(
    user_id: int = 0,
    difficulty: str = Query("", description="Filter by CET4/CET6/POSTGRAD"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    db = get_connection()
    try:
        conditions = []
        params = []

        if difficulty and difficulty in ("CET4", "CET6", "POSTGRAD"):
            conditions.append("difficulty = ?")
            params.append(difficulty)

        where = "WHERE " + " AND ".join(conditions) if conditions else ""

        total = db.execute(
            f"SELECT COUNT(*) as cnt FROM articles {where}", params
        ).fetchone()["cnt"]

        offset = (page - 1) * per_page
        rows = db.execute(
            f"SELECT * FROM articles {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
            params + [per_page, offset],
        ).fetchall()

        articles = []
        for r in rows:
            word_count = db.execute(
                "SELECT COUNT(*) as cnt FROM article_words WHERE article_id = ?",
                (r["id"],),
            ).fetchone()["cnt"]

            progress = None
            if user_id > 0:
                rp = db.execute(
                    "SELECT * FROM reading_progress WHERE user_id = ? AND article_id = ?",
                    (user_id, r["id"]),
                ).fetchone()
                if rp:
                    progress = {
                        "started_at": rp["started_at"],
                        "completed_at": rp["completed_at"],
                        "comprehension_score": rp["comprehension_score"],
                    }

            articles.append({
                "id": r["id"],
                "title": r["title"],
                "difficulty": r["difficulty"],
                "is_seeded": bool(r["is_seeded"]),
                "source": r["source"],
                "word_count": word_count,
                "created_at": r["created_at"],
                "progress": progress,
            })

        return {"total": total, "page": page, "per_page": per_page, "articles": articles}
    finally:
        db.close()


@router.get("/articles/{article_id}")
def get_article(article_id: int, user_id: int = 0):
    db = get_connection()
    try:
        article = db.execute(
            "SELECT * FROM articles WHERE id = ?", (article_id,)
        ).fetchone()
        if not article:
            raise HTTPException(status_code=404, detail="Article not found")

        word_map = _word_map_for_content(db, article["content"], user_id)

        # Log reading start if user_id provided
        if user_id > 0:
            existing = db.execute(
                "SELECT * FROM reading_progress WHERE user_id = ? AND article_id = ?",
                (user_id, article_id),
            ).fetchone()
            if not existing:
                db.execute(
                    "INSERT INTO reading_progress (user_id, article_id) VALUES (?, ?)",
                    (user_id, article_id),
                )
                db.commit()

        questions = db.execute(
            "SELECT * FROM comprehension_questions WHERE article_id = ?",
            (article_id,),
        ).fetchall()

        return {
            "article": {
                "id": article["id"],
                "title": article["title"],
                "content": article["content"],
                "difficulty": article["difficulty"],
                "source": article["source"],
            },
            "word_map": word_map,
            "questions": [
                {
                    "id": q["id"],
                    "question": q["question"],
                    "options": q["options"],
                }
                for q in questions
            ],
        }
    finally:
        db.close()


@router.post("/articles")
def create_article(body: ArticleCreate):
    db = get_connection()
    try:
        cur = db.execute(
            """INSERT INTO articles (title, content, difficulty, is_seeded)
               VALUES (?, ?, ?, 0)""",
            (body.title, body.content, body.difficulty),
        )
        db.commit()

        article_id = cur.lastrowid

        # Build article-word mappings
        words = db.execute("SELECT id, word FROM words").fetchall()
        text_lower = body.content.lower()
        mapped = 0
        for w in words:
            if re.search(r'\b' + re.escape(w["word"]) + r'\b', text_lower):
                try:
                    db.execute(
                        "INSERT INTO article_words (article_id, word_id) VALUES (?, ?)",
                        (article_id, w["id"]),
                    )
                    mapped += 1
                except Exception:
                    pass
        db.commit()

        return {
            "id": article_id,
            "title": body.title,
            "word_count": mapped,
        }
    finally:
        db.close()


@router.post("/articles/{article_id}/progress")
def update_reading_progress(article_id: int, body: ArticleProgress):
    db = get_connection()
    try:
        existing = db.execute(
            "SELECT * FROM reading_progress WHERE user_id = ? AND article_id = ?",
            (body.user_id, article_id),
        ).fetchone()

        if not existing:
            raise HTTPException(status_code=404, detail="No reading session found")

        if body.completed:
            db.execute(
                "UPDATE reading_progress SET completed_at = datetime('now','localtime'), "
                "comprehension_score = ? WHERE user_id = ? AND article_id = ?",
                (body.score, body.user_id, article_id),
            )
        db.commit()
        return {"id": article_id, "message": "Progress updated"}
    finally:
        db.close()


@router.post("/articles/{article_id}/click-word")
def click_word(article_id: int, body: WordClick):
    db = get_connection()
    try:
        db.execute(
            "INSERT INTO word_clicks (user_id, article_id, word_id) VALUES (?, ?, ?)",
            (body.user_id, article_id, body.word_id),
        )
        db.commit()
        return {"message": "Click recorded"}
    finally:
        db.close()


@router.get("/articles/{article_id}/questions")
def get_questions(article_id: int):
    db = get_connection()
    try:
        rows = db.execute(
            "SELECT * FROM comprehension_questions WHERE article_id = ?",
            (article_id,),
        ).fetchall()
        return [
            {"id": r["id"], "question": r["question"], "options": r["options"]}
            for r in rows
        ]
    finally:
        db.close()


@router.post("/articles/{article_id}/answers")
def submit_answers(article_id: int, body: AnswerSubmit):
    import json
    db = get_connection()
    try:
        questions = db.execute(
            "SELECT * FROM comprehension_questions WHERE article_id = ?",
            (article_id,),
        ).fetchall()

        q_map = {q["id"]: q["correct_index"] for q in questions}
        correct = 0
        total = len(body.answers)

        for ans in body.answers:
            qid = ans.get("question_id")
            selected = ans.get("selected_index")
            if qid in q_map and selected == q_map[qid]:
                correct += 1

        score = correct / max(total, 1)

        # Update reading progress with score
        db.execute(
            "UPDATE reading_progress SET comprehension_score = ? "
            "WHERE user_id = ? AND article_id = ?",
            (score, body.user_id, article_id),
        )
        db.commit()

        return {
            "score": round(score, 2),
            "correct_count": correct,
            "total_count": total,
        }
    finally:
        db.close()
