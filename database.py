import asyncio
import random
from collections import Counter, defaultdict
from cloud_db import supabase


# Подключение к базе данных
async def init_db():
    await asyncio.to_thread(
        lambda: supabase.table("results")
        .select("id")
        .limit(1)
        .execute()
    )

    await asyncio.to_thread(
        lambda: supabase.table("questions")
        .select("id")
        .limit(1)
        .execute()
    )

    print("Supabase database connected!")
    print("Question bank connected!")


# Единые названия предметов
def normalize_subject(subject):
    aliases = {
        "математикалық сауаттылық": "Математическая грамотность",
        "оқу сауаттылығы": "Грамотность чтения",
        "қазақстан тарихы": "История Казахстана",
        "математическая грамотность": "Математическая грамотность",
        "грамотность чтения": "Грамотность чтения",
        "история казахстана": "История Казахстана"
    }

    return aliases.get(
        str(subject).strip().lower(),
        subject
    )


# Сохранение результата ученика
async def save_result(
    user_id,
    subject,
    topic,
    is_correct,
    question_id=None
):
    data = {
        "user_id": int(user_id),
        "subject": normalize_subject(subject),
        "topic": topic,
        "is_correct": int(is_correct)
    }

    if question_id is not None:
        data["question_id"] = int(question_id)

    await asyncio.to_thread(
        lambda: supabase.table("results")
        .insert(data)
        .execute()
    )


# Получение истории обучения
async def get_user_history(user_id):
    history = []
    offset = 0
    page_size = 500

    while True:
        response = await asyncio.to_thread(
            lambda: supabase.table("results")
            .select("*")
            .eq("user_id", int(user_id))
            .order("id", desc=True)
            .range(offset, offset + page_size - 1)
            .execute()
        )

        rows = response.data
        history.extend(rows)

        if len(rows) < page_size:
            break

        offset += page_size

    return history


# Определение слабых тем
async def get_weak_topics(user_id):
    history = await get_user_history(user_id)
    errors = Counter()

    for row in history:
        if row["is_correct"] == 0:
            subject = normalize_subject(row["subject"])
            topic = row["topic"]

            errors[(subject, topic)] += 1

    return [
        (subject, topic, count)
        for (subject, topic), count
        in errors.most_common(5)
    ]


# Получение заданий из банка
async def get_questions(subject, language="ru"):
    subject = normalize_subject(subject)

    questions = []
    offset = 0
    page_size = 500

    while True:
        response = await asyncio.to_thread(
            lambda: supabase.table("questions")
            .select("*")
            .eq("subject", subject)
            .eq("language", language)
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        rows = response.data
        questions.extend(rows)

        if len(rows) < page_size:
            break

        offset += page_size

    return questions


# Адаптивный подбор задания
async def get_adaptive_question(
    user_id,
    subject,
    language="ru",
    last_question_id=None
):
    subject = normalize_subject(subject)

    questions = await get_questions(
        subject,
        language
    )

    if not questions:
        return None

    history = await get_user_history(user_id)

    history = [
        row for row in history
        if normalize_subject(row["subject"]) == subject
    ]

    # Последние выполненные задания
    recent_ids = [
        row["question_id"]
        for row in history
        if row.get("question_id") is not None
    ]

    if last_question_id is None and recent_ids:
        last_question_id = recent_ids[0]

    # Не повторяем один вопрос подряд
    candidates = [
        q for q in questions
        if q["id"] != last_question_id
    ]

    if not candidates:
        candidates = questions

    # Статистика по темам
    topic_stats = defaultdict(list)

    for row in history:
        topic = row["topic"]

        if len(topic_stats[topic]) < 5:
            topic_stats[topic].append(
                row["is_correct"]
            )

    weak_topics = set()

    for topic, answers in topic_stats.items():
        accuracy = sum(answers) / len(answers)

        if accuracy < 0.7:
            weak_topics.add(topic)

    # Новые задания
    seen_ids = set(recent_ids)

    new_questions = [
        q for q in candidates
        if q["id"] not in seen_ids
    ]

    # Задания по слабым темам
    weak_questions = [
        q for q in candidates
        if q["topic"] in weak_topics
    ]

    # Повторение ранее пройденных заданий
    review_questions = [
        q for q in candidates
        if q["id"] in seen_ids
        and q["id"] not in recent_ids[:3]
    ]

    # Работа над последней ошибкой
    if history and history[0]["is_correct"] == 0:
        last_topic = history[0]["topic"]

        similar_questions = [
            q for q in candidates
            if q["topic"] == last_topic
        ]

        if similar_questions:
            return random.choice(similar_questions)

    # Распределение заданий
    groups = []
    weights = []

    if weak_questions:
        groups.append(weak_questions)
        weights.append(50)

    if new_questions:
        groups.append(new_questions)
        weights.append(30)

    if review_questions:
        groups.append(review_questions)
        weights.append(20)

    if groups:
        selected_group = random.choices(
            groups,
            weights=weights,
            k=1
        )[0]

        return random.choice(selected_group)

    # Продолжаем тренировку,
    # даже если все вопросы уже пройдены
    return random.choice(candidates)


# Статистика освоения тем
async def get_topic_progress(user_id):
    history = await get_user_history(user_id)
    stats = defaultdict(
        lambda: {
            "total": 0,
            "correct": 0,
            "wrong": 0
        }
    )

    for row in history:
        subject = normalize_subject(row["subject"])
        topic = row["topic"]

        key = (subject, topic)

        stats[key]["total"] += 1

        if row["is_correct"] == 1:
            stats[key]["correct"] += 1
        else:
            stats[key]["wrong"] += 1

    result = []

    for (subject, topic), data in stats.items():
        accuracy = round(
            data["correct"] / data["total"] * 100,
            1
        )

        result.append({
            "subject": subject,
            "topic": topic,
            "total": data["total"],
            "correct": data["correct"],
            "wrong": data["wrong"],
            "accuracy": accuracy
        })

    return result