import streamlit as st
import pandas as pd
import plotly.express as px

from cloud_db import supabase
from auth_service import verify_login_code

st.set_page_config(
    page_title="ENT Coach AI",
    page_icon="🎓",
    layout="wide"
)

# Боковое меню
st.sidebar.title("🎓 ENT Coach AI")

language = st.sidebar.radio(
    "Язык / Тіл",
    ["Русский", "Қазақша"]
)

kk = language == "Қазақша"


def tr(ru, kz):
    return kz if kk else ru


st.sidebar.divider()

st.sidebar.link_button(
    tr("Открыть Telegram-бота", "Telegram ботты ашу"),
    "https://t.me/ENTCoachAI_bot"
)

# Главная страница
st.title("🎓 ENT Coach AI")

st.subheader(
    tr(
        "Личный кабинет ученика",
        "Оқушының жеке кабинеті"
    )
)

st.caption(
    tr(
        "Персональная аналитика подготовки к ЕНТ",
        "ҰБТ-ға дайындықтың жеке аналитикасы"
    )
)

st.divider()

# Авторизация
if "user_id" not in st.session_state:
    st.session_state.user_id = None

if st.session_state.user_id is None:

    st.subheader(
        tr("🔐 Вход в личный кабинет",
           "🔐 Жеке кабинетке кіру")
    )

    st.info(tr(
        "Открой Telegram-бота, нажми «Личный кабинет» "
        "и получи одноразовый код для входа.",

        "Telegram ботты ашып, «Жеке кабинет» "
        "батырмасын басып, кіру кодын ал."
    ))

    with st.form("login_form", clear_on_submit=True):

        code = st.text_input(
            tr("Код для входа", "Кіру коды"),
            type="password",
            max_chars=16
        )

        submitted = st.form_submit_button(
            tr("Войти", "Кіру"),
            type="primary"
        )

    if submitted:
        try:
            user_id = verify_login_code(code)

            if user_id is not None:
                st.session_state.user_id = int(user_id)
                st.rerun()

            else:
                st.error(tr(
                    "Код неверный, уже использован "
                    "или срок его действия истёк.",

                    "Код қате, қолданылған немесе "
                    "оның жарамдылық мерзімі аяқталған."
                ))

        except Exception:
            st.error(tr(
                "Не удалось выполнить вход. Попробуй позже.",
                "Кіру мүмкін болмады. Кейін қайталап көр."
            ))

    st.caption(tr(
        "Код действует 5 минут и используется один раз.",
        "Код 5 минут жарамды және бір рет қолданылады."
    ))

    st.stop()

# Авторизованный пользователь
st.sidebar.success(
    tr("🔐 Вход выполнен", "🔐 Кіру сәтті аяқталды")
)

st.sidebar.info(
    tr("☁️ Облачная база Supabase",
       "☁️ Supabase бұлттық деректер базасы")
)

if st.sidebar.button(tr("🔄 Обновить", "🔄 Жаңарту")):
    st.rerun()

if st.sidebar.button(tr("🚪 Выйти", "🚪 Шығу")):
    st.session_state.clear()
    st.rerun()

# Переводы предметов
subject_names = {
    "Математическая грамотность": "Математикалық сауаттылық",
    "История Казахстана": "Қазақстан тарихы",
    "Грамотность чтения": "Оқу сауаттылығы",
    "Математика": "Математика",
    "Физика": "Физика",
    "Химия": "Химия",
    "Биология": "Биология",
    "География": "География",
    "Информатика": "Информатика",
    "Английский язык": "Ағылшын тілі"
}

topic_names = {
    "Проценты": "Пайыздар",
    "Уравнения": "Теңдеулер",
    "Геометрия": "Геометрия",
    "Движение": "Қозғалыс",
    "Пропорции": "Пропорциялар",
    "Вероятность": "Ықтималдық",
    "Сложение": "Қосу",
    "Казахское ханство": "Қазақ хандығы",
    "Независимость": "Тәуелсіздік",
    "Национальная валюта": "Ұлттық валюта",
    "Конституция": "Конституция",
    "Древние племена": "Ежелгі тайпалар",
    "Восстания": "Көтерілістер",
    "Советский период": "Кеңестік кезең",
    "Основная мысль": "Негізгі ой",
    "Поиск информации": "Ақпарат іздеу",
    "Причина и следствие": "Себеп пен салдар",
    "Тип текста": "Мәтін түрі",
    "Вывод": "Қорытынды",
    "Стиль текста": "Мәтін стилі"
}


def translate_name(value, dictionary):
    reverse = {v: k for k, v in dictionary.items()}
    canonical = reverse.get(value, value)

    if kk:
        return dictionary.get(canonical, canonical)

    return canonical


# Загрузка только личных результатов
def load_results(user_id):
    rows = []
    offset = 0
    page_size = 500

    while True:
        response = (
            supabase.table("results")
            .select("id,subject,topic,is_correct,created_at")
            .eq("user_id", int(user_id))
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        batch = response.data or []
        rows.extend(batch)

        if len(batch) < page_size:
            break

        offset += page_size

    return pd.DataFrame(rows)


try:
    df = load_results(st.session_state.user_id)

except Exception:
    st.error(tr(
        "Не удалось загрузить результаты.",
        "Нәтижелерді жүктеу мүмкін болмады."
    ))
    st.stop()

if df.empty:
    st.info(tr(
        "Пока нет результатов обучения. "
        "Выполни задания в Telegram-боте.",

        "Әзірге оқу нәтижелері жоқ. "
        "Telegram ботта тапсырмаларды орында."
    ))
    st.stop()

# Подготовка данных
df["is_correct"] = pd.to_numeric(
    df["is_correct"], errors="coerce"
)

df = df[df["is_correct"].isin([0, 1])].copy()

df["created_at"] = pd.to_datetime(
    df["created_at"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Almaty")

df["subject"] = df["subject"].apply(
    lambda x: translate_name(x, subject_names)
)

df["topic"] = df["topic"].apply(
    lambda x: translate_name(x, topic_names)
)

# Фильтр предметов
available_subjects = sorted(
    df["subject"].dropna().unique().tolist()
)

selected_subjects = st.sidebar.multiselect(
    tr("Предметы", "Пәндер"),
    options=available_subjects,
    default=available_subjects,
    key=f"subjects_{language}"
)

df = df[df["subject"].isin(selected_subjects)].copy()

# Основные показатели
total = len(df)
correct = int(df["is_correct"].sum())
wrong = total - correct

accuracy = round(correct / total * 100, 1) if total else 0

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    tr("📝 Всего заданий", "📝 Барлық тапсырма"),
    total
)

c2.metric(
    tr("✅ Правильных", "✅ Дұрыс жауап"),
    correct
)

c3.metric(
    tr("❌ Ошибок", "❌ Қате жауап"),
    wrong
)

c4.metric(
    tr("📈 Успеваемость", "📈 Үлгерім"),
    f"{accuracy}%"
)

st.progress(accuracy / 100)

if total == 0:
    st.info(tr(
        "Нет результатов по выбранным предметам.",
        "Таңдалған пәндер бойынша нәтиже жоқ."
    ))
    st.stop()

st.divider()

# Графики
left, right = st.columns(2)

with left:
    st.subheader(
        tr("Результаты обучения", "Оқу нәтижелері")
    )

    correct_label = tr("Правильно", "Дұрыс")
    wrong_label = tr("Неправильно", "Қате")

    chart_data = pd.DataFrame({
        "result": [correct_label, wrong_label],
        "count": [correct, wrong]
    })

    fig = px.pie(
        chart_data,
        names="result",
        values="count",
        hole=0.6,
        color="result",
        color_discrete_map={
            correct_label: "#10B981",
            wrong_label: "#EF4444"
        }
    )

    fig.update_traces(
        textinfo="percent+label"
    )

    st.plotly_chart(fig, width="stretch")

with right:
    st.subheader(
        tr("Слабые темы", "Әлсіз тақырыптар")
    )

    errors = df[df["is_correct"] == 0]

    weak = (
        errors.groupby(["subject", "topic"])
        .size()
        .reset_index(name="errors")
        .sort_values("errors", ascending=False)
        .head(10)
    )

    if weak.empty:
        st.success(
            tr("Ошибок пока нет!", "Әзірге қате жоқ!")
        )

    else:
        weak["label"] = (
            weak["subject"] + " — " + weak["topic"]
        )

        fig = px.bar(
            weak,
            x="errors",
            y="label",
            orientation="h",
            color="errors",
            color_continuous_scale="Oranges",
            labels={
                "errors": tr("Ошибки", "Қателер"),
                "label": tr("Тема", "Тақырып")
            }
        )

        fig.update_yaxes(autorange="reversed")

        st.plotly_chart(fig, width="stretch")

# Статистика по предметам
st.divider()

st.subheader(tr(
    "📚 Успеваемость по предметам",
    "📚 Пәндер бойынша үлгерім"
))

stats = (
    df.groupby("subject")["is_correct"]
    .mean()
    .mul(100)
    .reset_index()
)

fig = px.bar(
    stats,
    x="subject",
    y="is_correct",
    color="is_correct",
    range_y=[0, 100],
    range_color=[0, 100],
    color_continuous_scale="Blues",
    labels={
        "subject": tr("Предмет", "Пән"),
        "is_correct": tr("Успеваемость %", "Үлгерім %")
    }
)

st.plotly_chart(fig, width="stretch")

# Динамика обучения
st.divider()

st.subheader(tr(
    "📈 Динамика обучения",
    "📈 Оқу динамикасы"
))

progress = df.dropna(
    subset=["created_at"]
).copy()

progress["date"] = progress["created_at"].dt.date

progress = (
    progress.groupby("date")["is_correct"]
    .mean()
    .mul(100)
    .reset_index()
)

if not progress.empty:
    fig = px.line(
        progress,
        x="date",
        y="is_correct",
        markers=True,
        range_y=[0, 100],
        labels={
            "date": tr("Дата", "Күні"),
            "is_correct": tr("Успеваемость %", "Үлгерім %")
        }
    )

    st.plotly_chart(fig, width="stretch")

# История результатов
st.divider()

st.subheader(
    tr("📋 История обучения", "📋 Оқу тарихы")
)

history = df[
    ["created_at", "subject", "topic", "is_correct"]
].copy()

history = history.sort_values(
    "created_at",
    ascending=False
)

history["created_at"] = (
    history["created_at"]
    .dt.strftime("%d.%m.%Y %H:%M")
    .fillna("—")
)

history["is_correct"] = history["is_correct"].map({
    1: tr("✅ Правильно", "✅ Дұрыс"),
    0: tr("❌ Неправильно", "❌ Қате")
})

history.columns = [
    tr("Дата", "Күні"),
    tr("Предмет", "Пән"),
    tr("Тема", "Тақырып"),
    tr("Результат", "Нәтиже")
]

st.dataframe(
    history,
    width="stretch",
    hide_index=True
)

st.divider()

st.caption(
    "ENT Coach AI | GPT-OSS-20B | Groq API | Supabase | 2026"
)