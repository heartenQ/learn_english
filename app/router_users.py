from fastapi import APIRouter, HTTPException
from app.database import get_connection
from app.schemas import UserCreate, UserSwitch
from datetime import date

router = APIRouter(tags=["users"])


@router.get("/users")
def list_users():
    db = get_connection()
    try:
        rows = db.execute("""
            SELECT u.*,
                COUNT(uw.id) as word_count,
                SUM(CASE WHEN uw.is_learned = 1 THEN 1 ELSE 0 END) as learned_count
            FROM users u
            LEFT JOIN user_words uw ON uw.user_id = u.id
            GROUP BY u.id
            ORDER BY u.last_active_at DESC
        """).fetchall()
        today = date.today().isoformat()
        result = []
        for r in rows:
            streak = db.execute("""
                SELECT COUNT(*) as days FROM daily_plans
                WHERE user_id = ? AND is_completed = 1
                  AND plan_date >= date(?, '-30 days')
            """, (r["id"], today)).fetchone()
            result.append({
                "id": r["id"],
                "username": r["username"],
                "created_at": r["created_at"],
                "last_active_at": r["last_active_at"],
                "word_count": r["word_count"] or 0,
                "learned_count": r["learned_count"] or 0,
                "streak_days": streak["days"] if streak else 0,
            })
        return result
    finally:
        db.close()


@router.post("/users")
def create_user(body: UserCreate):
    db = get_connection()
    try:
        try:
            cur = db.execute(
                "INSERT INTO users (username) VALUES (?)", (body.username,)
            )
            db.commit()
            uid = cur.lastrowid
            row = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            return {"id": row["id"], "username": row["username"], "created_at": row["created_at"]}
        except Exception:
            raise HTTPException(status_code=409, detail="Username already exists")
    finally:
        db.close()


@router.post("/users/switch")
def switch_user(body: UserSwitch):
    db = get_connection()
    try:
        row = db.execute("SELECT * FROM users WHERE id = ?", (body.user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="User not found")
        db.execute(
            "UPDATE users SET last_active_at = datetime('now','localtime') WHERE id = ?",
            (body.user_id,),
        )
        db.commit()
        return {"id": row["id"], "username": row["username"], "message": "Switched successfully"}
    finally:
        db.close()
