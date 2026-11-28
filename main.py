import asyncio
import os
import json

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    BotCommand
)
from dotenv import load_dotenv

from ai_service import ask_ai
from database import init_db, save_result, get_weak_topics

load_dotenv()

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()

users = {}

subjects = {
    "ru": [
        "Математическая грамотность",
        "История Казахстана",
        "Грамотность чтения",
        "Математика",
        "Физика",
        "Химия",
        "Биология",
        "География",
        "Информатика",
        "Английский язык"
    ],
    "kk": [
        "Математикалық сауаттылық",
        "Қазақстан тарихы",
        "Оқу сауаттылығы",
        "Математика",
        "Физика",
        "Химия",
        "Биология",
        "География",
        "Информатика",
        "Ағылшын тілі"
    ]
}

menus = {
    "ru": [
        "📝 Разобрать ошибку",
        "📊 Мои слабые темы",
        "🎯 Тренировочное задание",
        "📅 Персональный план",
        "🔄 Сменить язык"
    ],
    "kk": [
        "📝 Қатені талдау",
        "📊 Әлсіз тақырыптарым",
        "🎯 Жаттығу тапсырмасы",
        "📅 Жеке жоспар",
        "🔄 Тілді өзгерту"
    ]
}


def keyboard(items):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=item)]
            for item in items
        ],
        resize_keyboard=True
    )


def tr(user, ru, kk):
    return kk if user.get("language") == "kk" else ru


def parse_json(text):
    start = text.index("{")
    end = text.rindex("}") + 1
    return json.loads(text[start:end])


async def get_user(message):
    user = users.get(message.from_user.id)

    if not user or "subject" not in user:
        await message.answer(
            "Выбери язык и предмет через /start.\n"
            "Тіл мен пәнді /start арқылы таңда."
        )
        return None

    return user


async def ai_error(message, user):
    await message.answer(tr(
        user,
        "⚠️ ИИ временно недоступен. Попробуй ещё раз.",
        "⚠️ ЖИ уақытша қолжетімсіз. Қайталап көр."
    ))


@dp.message(CommandStart())
async def start(message: Message):
    users[message.from_user.id] = {}

    await message.answer(
        "Привет! Сәлем! 👋\n\n"
        "Добро пожаловать в ENT Coach AI!\n"
        "ҰБТ-ға дайындалуға қош келдің!\n\n"
        "Выбери язык / Тілді таңда:",
        reply_markup=keyboard([
            "🇷🇺 Русский",
            "🇰🇿 Қазақша"
        ])
    )


@dp.message(F.text.in_(["🇷🇺 Русский", "🇰🇿 Қазақша"]))
async def choose_language(message: Message):
    lang = "ru" if message.text == "🇷🇺 Русский" else "kk"

    users[message.from_user.id] = {
        "language": lang
    }

    await message.answer(
        "📚 Выбери предмет:" if lang == "ru"
        else "📚 Пәнді таңда:",
        reply_markup=keyboard(subjects[lang])
    )


@dp.message(F.text.in_(subjects["ru"] + subjects["kk"]))
async def choose_subject(message: Message):
    user = users.get(message.from_user.id)

    if not user or "language" not in user:
        await message.answer("Отправь /start")
        return

    user["subject"] = message.text
    user["mode"] = None

    await message.answer(
        tr(
            user,
            f"✅ Предмет: {message.text}\n\nЧто хочешь сделать?",
            f"✅ Пән: {message.text}\n\nНе істегің келеді?"
        ),
        reply_markup=keyboard(menus[user["language"]])
    )


@dp.message(F.text.in_([
    "🔄 Сменить язык",
    "🔄 Тілді өзгерту"
]))
async def change_language(message: Message):
    await start(message)


@dp.message(Command("analyze"))
@dp.message(F.text.in_([
    "📝 Разобрать ошибку",
    "📝 Қатені талдау"
]))
async def analyze(message: Message):
    user = await get_user(message)

    if not user:
        return

    user["mode"] = "analyze"

    await message.answer(tr(
        user,
        "📝 Отправь три строки:\n\n"
        "Вопрос: Найдите 20% от 150\n"
        "Мой ответ: 25\n"
        "Правильный ответ: 30",

        "📝 Үш жолды жібер:\n\n"
        "Сұрақ: 150 санының 20%-ын тап\n"
        "Менің жауабым: 25\n"
        "Дұрыс жауап: 30"
    ))


@dp.message(Command("weak"))
@dp.message(F.text.in_([
    "📊 Мои слабые темы",
    "📊 Әлсіз тақырыптарым"
]))
async def weak(message: Message):
    user = await get_user(message)

    if not user:
        return

    user["mode"] = None

    rows = await get_weak_topics(message.from_user.id)

    if not rows:
        await message.answer(tr(
            user,
            "Пока нет сохранённых ошибок.",
            "Әзірге сақталған қателер жоқ."
        ))
        return

    result = tr(
        user,
        "📊 Твои слабые темы:\n\n",
        "📊 Әлсіз тақырыптарың:\n\n"
    )

    for i, (subject, topic, errors) in enumerate(rows, 1):
        result += (
            f"{i}. {subject}\n"
            f"📌 {topic}: {errors}\n\n"
        )

    await message.answer(result)


@dp.message(Command("task"))
@dp.message(F.text.in_([
    "🎯 Тренировочное задание",
    "🎯 Жаттығу тапсырмасы"
]))
async def task(message: Message):
    user = await get_user(message)

    if not user:
        return

    user["mode"] = None

    rows = await get_weak_topics(message.from_user.id)

    matching = [
        row for row in rows
        if row[0] == user["subject"]
    ]

    topic = matching[0][1] if matching else "Основные темы"

    await message.answer(tr(
        user,
        "⏳ Подбираю задание...",
        "⏳ Тапсырма дайындалуда..."
    ))

    prompt = f"""
Ты репетитор по ЕНТ Казахстана.
Язык ответа: {user['language']}.
Предмет: {user['subject']}.
Тема: {topic}.

Создай одно короткое тренировочное задание
с однозначным правильным ответом.

Верни только JSON:
{{
    "question": "условие задания",
    "answer": "правильный ответ",
    "topic": "название темы"
}}
"""

    try:
        data = parse_json(await ask_ai(prompt))

        user["task"] = data
        user["mode"] = "task_answer"

        await message.answer(
            "🎯 " + data["question"] + "\n\n" +
            tr(user, "Введи свой ответ.", "Жауабыңды енгіз.")
        )

    except Exception:
        await ai_error(message, user)


@dp.message(Command("plan"))
@dp.message(F.text.in_([
    "📅 Персональный план",
    "📅 Жеке жоспар"
]))
async def plan(message: Message):
    user = await get_user(message)

    if not user:
        return

    user["mode"] = None

    rows = await get_weak_topics(message.from_user.id)

    if not rows:
        await message.answer(tr(
            user,
            "Сначала разбери хотя бы одну ошибку.",
            "Алдымен кемінде бір қатені талда."
        ))
        return

    await message.answer(tr(
        user,
        "⏳ Составляю персональный план...",
        "⏳ Жеке жоспар дайындалуда..."
    ))

    prompt = f"""
Ты репетитор по ЕНТ Казахстана.
Язык ответа: {user['language']}.

Слабые темы ученика и число ошибок:
{rows}

Составь план подготовки на 7 дней.
На каждый день дай тему, конкретные задания
и время занятий от 30 до 60 минут.
Отвечай кратко и понятно.
Не используй Markdown, звёздочки и таблицы.
Оформляй каждый день отдельным абзацем.
Указывай тему, задания и время занятий.
Используй эмодзи для удобства чтения.
"""

    try:
        answer = await ask_ai(prompt)

        if not answer:
            raise ValueError("Empty response")

        await message.answer("📅 " + answer[:3900])

    except Exception:
        await ai_error(message, user)


@dp.message(F.text)
async def handle_text(message: Message):
    user = await get_user(message)

    if not user:
        return

    mode = user.get("mode")

    if mode not in ("analyze", "task_answer"):
        await message.answer(tr(
            user,
            "Выбери действие в меню.",
            "Мәзірден әрекетті таңда."
        ))
        return

    if mode == "analyze":
        lines = [
            line for line in message.text.splitlines()
            if line.strip()
        ]

        if len(lines) < 3:
            await message.answer(tr(
                user,
                "Укажи вопрос, свой ответ и правильный ответ в трёх строках.",
                "Сұрақты, өз жауабыңды және дұрыс жауапты үш жолмен жаз."
            ))
            return

        task_data = message.text

    else:
        current_task = user["task"]

        task_data = (
            f"Вопрос: {current_task['question']}\n"
            f"Ответ ученика: {message.text}\n"
            f"Правильный ответ: {current_task['answer']}"
        )

    await message.answer(tr(
        user,
        "⏳ Анализирую твой ответ...",
        "⏳ Жауабыңды талдап жатырмын..."
    ))

    prompt = f"""
Ты репетитор по ЕНТ в Казахстане.
Предмет: {user['subject']}.
Язык ответа: {user['language']}.

Тебе дают задание, ответ ученика
и правильный ответ.

Определи, правильно ли ответил ученик.
Учитывай эквивалентные ответы.
Объясни решение простыми словами.
Назови тему и правило.
Используй краткие единообразные названия тем.
Предложи одно похожее задание без ответа.
Если не уверен, предложи проверить у учителя.
Не выдумывай факты и источники.

Данные ученика:
{task_data}

Верни только JSON:
{{
    "is_correct": true,
    "topic": "название темы",
    "explanation": "объяснение",
    "rule": "правило",
    "practice": "похожее задание"
}}

Если ответ неправильный, is_correct = false.
"""

    try:
        data = parse_json(await ask_ai(prompt))

        if not isinstance(data["is_correct"], bool):
            raise ValueError("Invalid result")

        topic = data["topic"]


        explanation = data["explanation"]
        rule = data["rule"]
        practice = data["practice"]

        await save_result(
            message.from_user.id,
            user["subject"],
            topic,
            data["is_correct"]
        )

        if data["is_correct"]:
            status = tr(
                user,
                "✅ Ответ правильный!",
                "✅ Жауап дұрыс!"
            )
        else:
            status = tr(
                user,
                "❌ Ответ неправильный",
                "❌ Жауап қате"
            )

        result = (
            f"{status}\n\n"
            f"📌 {tr(user, 'Тема', 'Тақырып')}: {topic}\n\n"
            f"📝 {explanation}\n\n"
            f"💡 {tr(user, 'Правило', 'Ереже')}:\n"
            f"{rule}\n\n"
            f"🎯 {tr(user, 'Похожее задание', 'Ұқсас тапсырма')}:\n"
            f"{practice}\n\n"
            + tr(
                user,
                "💾 Результат сохранён.",
                "💾 Нәтиже сақталды."
            )
        )

        user["mode"] = None

        await message.answer(result[:4000])

    except Exception:
        await ai_error(message, user)


async def main():
    await init_db()

    await bot.set_my_commands([
        BotCommand(command="start", description="Начать / Бастау"),
        BotCommand(command="analyze", description="Разбор ошибок"),
        BotCommand(command="weak", description="Слабые темы"),
        BotCommand(command="task", description="Тренировка"),
        BotCommand(command="plan", description="План подготовки")
    ])

    print("ENT Coach AI запущен!", flush=True)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())