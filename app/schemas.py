from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


class UserCreate(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)


class UserSwitch(BaseModel):
    user_id: int


class UserResponse(BaseModel):
    id: int
    username: str
    created_at: str
    last_active_at: str
    word_count: int = 0
    learned_count: int = 0
    streak_days: int = 0


class ReviewSubmit(BaseModel):
    user_id: int
    word_id: int
    quality: int = Field(..., ge=1, le=4)


class ReviewResult(BaseModel):
    word_id: int
    easiness_factor: float
    interval_days: int
    repetitions: int
    next_review_date: str
    is_learned: bool


class LearningWord(BaseModel):
    word_id: int
    word: str
    phonetic: str
    part_of_speech: str
    definition: str
    example: str = ""
    type: str  # "new" or "review"
    easiness_factor: Optional[float] = None
    interval_days: Optional[int] = None
    repetitions: Optional[int] = None


class ReviewSessionResponse(BaseModel):
    session_id: str
    words: list[dict]


class TodayPlan(BaseModel):
    new_words_planned: int
    review_words_planned: int
    new_words_done: int
    review_words_done: int
    is_completed: bool


class DashboardResponse(BaseModel):
    stats: dict
    today_plan: dict
    next_review_words: list[dict]


class ArticleCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=50)
    difficulty: str = "CET4"


class ArticleProgress(BaseModel):
    user_id: int
    completed: bool = False
    score: Optional[float] = None


class WordClick(BaseModel):
    user_id: int
    word_id: int


class AnswerSubmit(BaseModel):
    user_id: int
    answers: list[dict]  # [{question_id: int, selected_index: int}]


class PlanRegenerate(BaseModel):
    user_id: int
