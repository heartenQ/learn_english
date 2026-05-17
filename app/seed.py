import json
import sqlite3
import re
from pathlib import Path
from app.config import WORDS_JSON_PATH


def seed_words(db: sqlite3.Connection) -> int:
    if not WORDS_JSON_PATH.exists():
        return 0

    with open(WORDS_JSON_PATH, "r", encoding="utf-8") as f:
        words = json.load(f)

    inserted = 0
    for w in words:
        try:
            db.execute(
                """INSERT INTO words (word, phonetic, part_of_speech, definition, example, level)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    w["word"].strip().lower(),
                    w.get("phonetic", ""),
                    w.get("pos", ""),
                    w.get("definition", ""),
                    w.get("example", ""),
                    w.get("level", "CET4"),
                ),
            )
            inserted += 1
        except sqlite3.IntegrityError:
            pass
    db.commit()
    return inserted


def seed_articles(db: sqlite3.Connection) -> int:
    count = db.execute("SELECT COUNT(*) FROM articles WHERE is_seeded = 1").fetchone()[0]
    if count > 0:
        return 0

    articles = [
        {
            "title": "The Benefits of Reading Every Day",
            "content": "Reading is one of the most beneficial habits a person can develop. Studies have shown that people who read regularly have better vocabulary, improved concentration, and stronger analytical thinking skills. When you read, your brain is forced to process new information, make connections between ideas, and think critically about the content. Developing a daily reading habit can help you learn new words naturally in context rather than through memorization alone. Many successful people, including business leaders and scientists, credit their achievements to a lifelong habit of reading. Whether you prefer fiction or non-fiction, the key is consistency. Even just 15 minutes a day can make a significant difference over time.",
            "source": "Adapted from educational research",
            "difficulty": "CET4",
        },
        {
            "title": "Climate Change and Its Global Impact",
            "content": "Climate change represents one of the most significant challenges facing humanity today. The burning of fossil fuels such as coal, oil, and gas releases greenhouse gases into the atmosphere, trapping heat and causing global temperatures to rise. This phenomenon has led to more frequent extreme weather events, including hurricanes, droughts, and floods. Rising sea levels threaten coastal communities, while changing weather patterns disrupt agricultural production worldwide. Scientists agree that urgent action is needed to reduce carbon emissions and transition to sustainable energy sources. Individuals can contribute by making environmentally conscious choices about transportation, diet, and energy consumption. The transition to a greener economy also presents significant economic opportunities for innovation and job creation.",
            "source": "Environmental Science Digest",
            "difficulty": "CET6",
        },
        {
            "title": "Artificial Intelligence in Modern Education",
            "content": "Artificial intelligence is transforming the landscape of education in profound ways. Adaptive learning systems use AI algorithms to personalize educational content based on each student's strengths, weaknesses, and learning pace. These systems can identify knowledge gaps and automatically adjust the difficulty of material to maintain an optimal level of challenge. Natural language processing enables automated essay scoring and instant feedback on writing assignments. However, the integration of AI in education also raises important ethical considerations regarding data privacy, algorithmic bias, and the potential for over-reliance on technology. Educators must strike a careful balance between leveraging AI's capabilities and preserving the irreplaceable human elements of teaching, such as mentorship, emotional support, and the cultivation of critical thinking skills.",
            "source": "Education Technology Review",
            "difficulty": "POSTGRAD",
        },
        {
            "title": "The Science of Memory and Learning",
            "content": "Memory is a complex cognitive process that involves encoding, storing, and retrieving information. Neuroscientists have discovered that spaced repetition is one of the most effective strategies for long-term retention. By reviewing material at gradually increasing intervals, learners can significantly improve their ability to recall information. This phenomenon is closely related to the forgetting curve, which describes how information fades from memory over time without reinforcement. Active recall, where learners test themselves rather than simply re-reading material, has also been shown to strengthen neural connections. Sleep plays a crucial role in memory consolidation, as the brain processes and organizes newly acquired information during rest. Understanding these principles can help learners develop more effective study habits and achieve better academic outcomes.",
            "source": "Cognitive Science Journal",
            "difficulty": "CET4",
        },
        {
            "title": "Urbanization and Sustainable Development",
            "content": "The rapid pace of urbanization has fundamentally altered how people live and work across the globe. More than half of the world's population now resides in urban areas, a proportion that continues to grow steadily. While cities offer unprecedented opportunities for economic advancement and cultural exchange, they also concentrate challenges such as air pollution, traffic congestion, and housing affordability. Sustainable urban development seeks to address these issues through thoughtful planning and innovative design. Concepts such as green buildings, efficient public transportation systems, and mixed-use neighborhoods aim to create cities that are both livable and environmentally responsible. The most successful urban transformations have involved meaningful community participation, ensuring that development meets the actual needs of residents rather than imposing solutions from above.",
            "source": "Urban Planning Quarterly",
            "difficulty": "CET6",
        },
    ]

    inserted = 0
    for art in articles:
        db.execute(
            """INSERT INTO articles (title, content, source, difficulty, is_seeded)
               VALUES (?, ?, ?, ?, 1)""",
            (art["title"], art["content"], art["source"], art["difficulty"]),
        )
        inserted += 1
    db.commit()
    return inserted


SEED_QUESTIONS = [
    {
        "title": "The Benefits of Reading Every Day",
        "questions": [
            {
                "question": "What is the main benefit of daily reading mentioned in the article?",
                "options": '["Better vocabulary and concentration","Making more money","Learning to write faster","Meeting new people"]',
                "correct_index": 0,
            },
            {
                "question": "According to the article, how much daily reading time can make a difference?",
                "options": '["2 hours","1 hour","15 minutes","5 minutes"]',
                "correct_index": 2,
            },
            {
                "question": "What do successful people credit their achievements to?",
                "options": '["Good luck","A lifelong habit of reading","Expensive education","Natural talent"]',
                "correct_index": 1,
            },
        ],
    },
    {
        "title": "Climate Change and Its Global Impact",
        "questions": [
            {
                "question": "What causes greenhouse gases to be released into the atmosphere?",
                "options": '["Planting trees","Burning of fossil fuels","Solar energy","Wind power"]',
                "correct_index": 1,
            },
            {
                "question": "Which of these is NOT mentioned as an effect of climate change?",
                "options": '["Hurricanes","Droughts","Volcanic eruptions","Floods"]',
                "correct_index": 2,
            },
            {
                "question": "What can individuals do to help according to the article?",
                "options": '["Nothing","Make environmentally conscious choices about transportation, diet, and energy","Only government action matters","Wait for technology to solve the problem"]',
                "correct_index": 1,
            },
        ],
    },
    {
        "title": "The Science of Memory and Learning",
        "questions": [
            {
                "question": "What is the most effective strategy for long-term retention according to neuroscientists?",
                "options": '["Cramming before exams","Spaced repetition","Reading once","Highlighting text"]',
                "correct_index": 1,
            },
            {
                "question": "What role does sleep play in memory?",
                "options": '["No role at all","It only rests the body","Memory consolidation","It reduces learning ability"]',
                "correct_index": 2,
            },
        ],
    },
    {
        "title": "Urbanization and Sustainable Development",
        "questions": [
            {
                "question": "What proportion of the world's population now lives in urban areas?",
                "options": '["Less than a quarter","About one third","More than half","Almost everyone"]',
                "correct_index": 2,
            },
            {
                "question": "Which of these is NOT mentioned as an urban challenge?",
                "options": '["Air pollution","Traffic congestion","Housing affordability","Decreasing population"]',
                "correct_index": 3,
            },
        ],
    },
    {
        "title": "Artificial Intelligence in Modern Education",
        "questions": [
            {
                "question": "What do adaptive learning systems use AI for?",
                "options": '["Replacing teachers entirely","Personalizing educational content based on student needs","Grading only multiple choice tests","Managing school budgets"]',
                "correct_index": 1,
            },
            {
                "question": "What ethical concern does the article raise about AI in education?",
                "options": '["AI is too expensive","Data privacy and algorithmic bias","AI cannot read text","Students dislike technology"]',
                "correct_index": 1,
            },
        ],
    },
]


def seed_questions(db: sqlite3.Connection) -> int:
    existing = db.execute("SELECT COUNT(*) FROM comprehension_questions").fetchone()[0]
    if existing > 0:
        return 0

    articles = db.execute("SELECT id, title FROM articles WHERE is_seeded = 1").fetchall()
    inserted = 0

    for art in articles:
        q_set = next((q for q in SEED_QUESTIONS if q["title"] == art["title"]), None)
        if q_set:
            for q in q_set["questions"]:
                db.execute(
                    """INSERT INTO comprehension_questions (article_id, question, options, correct_index)
                       VALUES (?, ?, ?, ?)""",
                    (art["id"], q["question"], q["options"], q["correct_index"]),
                )
                inserted += 1
    db.commit()
    return inserted


def build_article_word_mappings(db: sqlite3.Connection) -> int:
    """Match words from the word bank against article content and build article_words rows."""
    articles = db.execute("SELECT id, content FROM articles").fetchall()
    words = db.execute("SELECT id, word FROM words").fetchall()
    word_map = {w["word"].lower(): w["id"] for w in words}

    inserted = 0
    for art in articles:
        text_lower = art["content"].lower()
        for word_str, word_id in word_map.items():
            if re.search(r'\b' + re.escape(word_str) + r'\b', text_lower):
                try:
                    db.execute(
                        "INSERT INTO article_words (article_id, word_id) VALUES (?, ?)",
                        (art["id"], word_id),
                    )
                    inserted += 1
                except sqlite3.IntegrityError:
                    pass
    db.commit()
    return inserted
