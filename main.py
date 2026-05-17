import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

from app.database import init_db, get_connection
from app.seed import seed_words, seed_articles, seed_questions, build_article_word_mappings
from app.config import STATIC_DIR

app = FastAPI(title="English Learning App", version="1.0.0")

# Import routers
from app.router_users import router as users_router
from app.router_words import router as words_router
from app.router_articles import router as articles_router
from app.router_dashboard import router as dashboard_router

app.include_router(users_router, prefix="/api")
app.include_router(words_router, prefix="/api")
app.include_router(articles_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")


@app.on_event("startup")
def on_startup():
    init_db()
    db = get_connection()
    try:
        n = seed_words(db)
        if n:
            print(f"Seeded {n} new words")
        a = seed_articles(db)
        if a:
            print(f"Seeded {a} new articles")
            m = build_article_word_mappings(db)
            if m:
                print(f"Built {m} article-word mappings")
        q = seed_questions(db)
        if q:
            print(f"Seeded {q} comprehension questions")
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    """Serve static files and SPA fallback."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404)

    # Try serving as a static file
    file_path = STATIC_DIR / full_path
    if file_path.is_file():
        return FileResponse(file_path)

    # SPA fallback: serve index.html for all non-file paths
    index_path = STATIC_DIR / "index.html"
    return FileResponse(index_path) if index_path.exists() else FileResponse(
        "index.html not found", status_code=404
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
