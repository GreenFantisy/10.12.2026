"""
Дигитален помощник на учителя – Streamlit приложение
Стартиране:  streamlit run app.py
"""
import json
import os
import random
import uuid
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------
# 1. НАСТРОЙКИ И РАБОТА С ФАЙЛОВЕ (данните се пазят в JSON файлове)
# ----------------------------------------------------------------------
st.set_page_config(page_title="Дигитален помощник на учителя", page_icon="🎓", layout="wide")

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)               # създава папката data, ако я няма
STUDENTS_FILE = DATA_DIR / "students.json"
LESSONS_FILE = DATA_DIR / "lessons.json"
GRADES_FILE = DATA_DIR / "grades.json"

AI_MODELS = {"Gemini": "gemini-3.5-flash-lite",  # модели за ИИ чата (може да се сменят)
             "Claude": "claude-sonnet-5-5"}
KEY_NAMES = {"Gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
             "Claude": ["ANTHROPIC_API_KEY"]}
SYSTEM_PROMPT = "Ти си помощник на учител. Отговаряй на български, кратко и практично."


def load(path: Path) -> list:
    """Чете списък от JSON файл. Ако файлът липсва или е повреден – връща []."""
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def save(path: Path, data: list) -> None:
    """Записва списък във JSON файл (ensure_ascii=False запазва кирилицата)."""
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def new_id() -> str:
    return uuid.uuid4().hex[:8]


# ----------------------------------------------------------------------
# 2. СТРАНИЦА "НАЧАЛО"
# ----------------------------------------------------------------------
def page_home():
    st.title("🎓 Дигитален помощник на учителя")
    st.write("Добре дошли! Използвайте менюто вляво, за да въвеждате ученици и уроци, "
             "да водите дневник с оценки и да ползвате асистента.")

    students, lessons, grades = load(STUDENTS_FILE), load(LESSONS_FILE), load(GRADES_FILE)
    c1, c2, c3 = st.columns(3)
    c1.metric("Ученици", len(students))
    c2.metric("Уроци", len(lessons))
    c3.metric("Оценки", len(grades))

    upcoming = [l for l in lessons if l["date"] >= str(date.today())]
    if upcoming:
        st.subheader("📅 Предстоящи уроци")
        upcoming.sort(key=lambda l: l["date"])
        st.dataframe(pd.DataFrame(upcoming)[["date", "class", "subject", "title"]]
                     .rename(columns={"date": "Дата", "class": "Клас",
                                      "subject": "Предмет", "title": "Тема"}),
                     hide_index=True, use_container_width=True)


# ----------------------------------------------------------------------
# 3. УЧЕНИЦИ  (оценка 3)
# ----------------------------------------------------------------------
def page_students():
    st.header("👩‍🎓 Ученици")
    students = load(STUDENTS_FILE)

    # st.form групира полетата – приложението не се презарежда при всяко натискане
    with st.form("add_student", clear_on_submit=True):
        c1, c2, c3 = st.columns([3, 1, 1])
        name = c1.text_input("Име и фамилия")
        klass = c2.text_input("Клас (напр. 8А)")
        number = c3.number_input("№ в класа", min_value=1, max_value=40, value=1)
        note = st.text_input("Бележка / контакт (по желание)")
        submitted = st.form_submit_button("➕ Добави ученик")

    if submitted:
        if not name.strip() or not klass.strip():
            st.error("Моля, въведете име и клас.")
        else:
            students.append({"id": new_id(), "name": name.strip(),
                             "class": klass.strip().upper(),
                             "number": int(number), "note": note.strip()})
            save(STUDENTS_FILE, students)
            st.success(f"Ученикът {name} е добавен.")

    st.subheader("Списък")
    if not students:
        st.info("Все още няма въведени ученици.")
        return

    classes = ["Всички"] + sorted({s["class"] for s in students})
    chosen = st.selectbox("Филтър по клас", classes)
    shown = [s for s in students if chosen == "Всички" or s["class"] == chosen]
    shown.sort(key=lambda s: (s["class"], s["number"]))
    st.dataframe(pd.DataFrame(shown).drop(columns="id")
                 .rename(columns={"name": "Име", "class": "Клас",
                                  "number": "№", "note": "Бележка"}),
                 hide_index=True, use_container_width=True)

    with st.expander("🗑️ Изтриване на ученик"):
        victim = st.selectbox("Изберете ученик", students,
                              format_func=lambda s: f'{s["name"]} ({s["class"]})')
        if st.button("Изтрий"):
            students = [s for s in students if s["id"] != victim["id"]]
            save(STUDENTS_FILE, students)
            st.rerun()                      # презарежда страницата


# ----------------------------------------------------------------------
# 4. УРОЦИ  (оценка 4)
# ----------------------------------------------------------------------
def page_lessons():
    st.header("📚 Уроци")
    lessons = load(LESSONS_FILE)

    with st.form("add_lesson", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        subject = c1.text_input("Предмет")
        klass = c2.text_input("Клас")
        lesson_date = c3.date_input("Дата", value=date.today())
        title = st.text_input("Тема на урока")
        goals = st.text_area("Цели / съдържание")
        homework = st.text_input("Домашна работа")
        submitted = st.form_submit_button("➕ Добави урок")

    if submitted:
        if not title.strip() or not subject.strip():
            st.error("Предметът и темата са задължителни.")
        else:
            lessons.append({"id": new_id(), "subject": subject.strip(),
                            "class": klass.strip().upper(), "date": str(lesson_date),
                            "title": title.strip(), "goals": goals.strip(),
                            "homework": homework.strip()})
            save(LESSONS_FILE, lessons)
            st.success("Урокът е добавен.")

    st.subheader("Всички уроци")
    if not lessons:
        st.info("Все още няма въведени уроци.")
        return

    subjects = ["Всички"] + sorted({l["subject"] for l in lessons})
    chosen = st.selectbox("Филтър по предмет", subjects)
    shown = sorted([l for l in lessons if chosen == "Всички" or l["subject"] == chosen],
                   key=lambda l: l["date"])
    for l in shown:
        with st.expander(f'{l["date"]} · {l["subject"]} · {l["title"]}'):
            st.write(f'**Клас:** {l["class"]}')
            st.write(f'**Цели:** {l["goals"] or "—"}')
            st.write(f'**Домашна работа:** {l["homework"] or "—"}')
            if st.button("🗑️ Изтрий", key=f'del_{l["id"]}'):
                save(LESSONS_FILE, [x for x in lessons if x["id"] != l["id"]])
                st.rerun()


# ----------------------------------------------------------------------
# 5. АСИСТЕНТ НА УЧИТЕЛЯ  (оценка 5)
# ----------------------------------------------------------------------
def make_lesson_plan(lesson: dict, minutes: int) -> str:
    """Разпределя времето на урока по класическите етапи."""
    parts = [("Мотивация и въведение", 0.10),
             ("Преговор на предишния материал", 0.20),
             ("Нов материал", 0.45),
             ("Затвърдяване (упражнения)", 0.20),
             ("Обратна връзка и домашна работа", 0.05)]
    lines = [f'### План за урок: {lesson["title"]}',
             f'**Предмет:** {lesson["subject"]} · **Клас:** {lesson["class"]} · '
             f'**Продължителност:** {minutes} мин.', ""]
    for i, (stage, share) in enumerate(parts, 1):
        lines.append(f"{i}. **{stage}** – {max(1, round(minutes * share))} мин.")
    if lesson["goals"]:
        lines += ["", f'**Цели:** {lesson["goals"]}']
    if lesson["homework"]:
        lines += ["", f'**Домашна работа:** {lesson["homework"]}']
    return "\n".join(lines)


def make_quiz(lesson: dict, n: int) -> list:
    """Шаблонни въпроси върху темата на урока."""
    t = lesson["title"]
    pool = [f"Със свои думи обяснете основната идея на темата „{t}“.",
            f"Посочете три ключови понятия от „{t}“.",
            f"Дайте пример от ежедневието, свързан с „{t}“.",
            f"Кои са най-честите грешки при „{t}“?",
            f"Как „{t}“ се връзка с предишния урок по {lesson['subject']}?",
            f"Съставете задача по темата „{t}“ и я решете.",
            f"Защо е важно да познаваме „{t}“?"]
    return random.sample(pool, min(n, len(pool)))


def get_key(provider: str) -> str | None:
    """Търси ключа в .streamlit/secrets.toml, после в променливите на средата."""
    for name in KEY_NAMES[provider]:
        try:
            value = st.secrets.get(name)
        except Exception:                   # няма secrets.toml
            value = None
        value = value or os.getenv(name)
        if value:
            return value
    return None


def ai_reply(provider: str, key: str, history: list) -> str:
    """Изпраща разговора към избрания ИИ (Gemini или Claude) и връща отговора."""
    model = AI_MODELS[provider]
    try:
        if provider == "Gemini":
            # Директно REST извикване – не изисква специална библиотека (requests идва със Streamlit)
            import requests
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            # Gemini използва роли "user" и "model" (не "assistant")
            contents = [{"role": "user" if m["role"] == "user" else "model",
                         "parts": [{"text": m["content"]}]} for m in history]
            body = {"system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": contents}
            r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=60)
            if r.status_code != 200:
                return f"⚠️ Gemini върна грешка {r.status_code}: {r.text[:300]}"
            data = r.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        resp = client.messages.create(model=model, max_tokens=1000,
                                      system=SYSTEM_PROMPT, messages=history)
        return resp.content[0].text
    except Exception as e:                  # мрежа, грешен ключ, лимити и т.н.
        return f"⚠️ Грешка при връзката с {provider}: {e}"


def page_assistant():
    st.header("🤖 Асистент на учителя")
    students, lessons = load(STUDENTS_FILE), load(LESSONS_FILE)
    tab1, tab2, tab3, tab4 = st.tabs(["📝 План на урок", "❓ Въпроси за проверка",
                                      "🎲 Случаен ученик", "💬 ИИ чат"])

    with tab1:
        if not lessons:
            st.info("Първо въведете поне един урок.")
        else:
            lesson = st.selectbox("Урок", lessons, key="plan_l",
                                  format_func=lambda l: f'{l["date"]} – {l["title"]}')
            minutes = st.slider("Продължителност (мин.)", 20, 90, 45, 5)
            if st.button("Генерирай план"):
                st.markdown(make_lesson_plan(lesson, minutes))

    with tab2:
        if not lessons:
            st.info("Първо въведете поне един урок.")
        else:
            lesson = st.selectbox("Урок", lessons, key="quiz_l",
                                  format_func=lambda l: f'{l["date"]} – {l["title"]}')
            n = st.number_input("Брой въпроси", 1, 7, 3)
            if st.button("Генерирай въпроси"):
                for i, q in enumerate(make_quiz(lesson, int(n)), 1):
                    st.write(f"**{i}.** {q}")

    with tab3:
        if not students:
            st.info("Първо въведете ученици.")
        else:
            classes = sorted({s["class"] for s in students})
            klass = st.selectbox("Клас", classes)
            if st.button("🎲 Избери ученик за изпитване"):
                pick = random.choice([s for s in students if s["class"] == klass])
                st.success(f'Днес отговаря: **{pick["name"]}** (№ {pick["number"]})')

    with tab4:
        c1, c2 = st.columns([1, 2])
        provider = c1.selectbox("ИИ доставчик", list(AI_MODELS))
        typed_key = c2.text_input(f"{provider} API ключ (по желание – иначе се чете от secrets.toml)",
                                  type="password")
        key = typed_key.strip() or get_key(provider)
        if not key:
            st.info(f"Няма {provider} API ключ. Въведете го по-горе или го добавете в "
                    f".streamlit/secrets.toml ({KEY_NAMES[provider][0]}).")

        if "messages" not in st.session_state:   # session_state пази данни между презарежданията
            st.session_state.messages = []
        for m in st.session_state.messages:
            st.chat_message(m["role"]).write(m["content"])
        if prompt := st.chat_input("Попитайте асистента…", disabled=not key):
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.chat_message("user").write(prompt)
            with st.spinner("Мисля…"):
                answer = ai_reply(provider, key, st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.chat_message("assistant").write(answer)


# ----------------------------------------------------------------------
# 6. НОВА ФУНКЦИОНАЛНОСТ (пример за оценка 6): ДНЕВНИК С ОЦЕНКИ
# ----------------------------------------------------------------------
def page_grades():
    st.header("📊 Дневник с оценки")
    students, grades = load(STUDENTS_FILE), load(GRADES_FILE)
    if not students:
        st.info("Първо въведете ученици.")
        return

    with st.form("add_grade", clear_on_submit=True):
        c1, c2, c3 = st.columns([3, 2, 1])
        student = c1.selectbox("Ученик", students,
                               format_func=lambda s: f'{s["name"]} ({s["class"]})')
        subject = c2.text_input("Предмет")
        value = c3.selectbox("Оценка", [6, 5, 4, 3, 2])
        if st.form_submit_button("➕ Запиши оценка"):
            if subject.strip():
                grades.append({"id": new_id(), "student_id": student["id"],
                               "subject": subject.strip(), "value": value,
                               "date": str(date.today())})
                save(GRADES_FILE, grades)
                st.success("Оценката е записана.")
            else:
                st.error("Въведете предмет.")

    if grades:
        names = {s["id"]: s["name"] for s in students}
        df = pd.DataFrame(grades)
        df["Ученик"] = df["student_id"].map(names).fillna("(изтрит ученик)")
        st.subheader("Среден успех по ученици")
        avg = df.groupby("Ученик")["value"].mean().round(2)
        st.bar_chart(avg)
        st.dataframe(df[["date", "Ученик", "subject", "value"]]
                     .rename(columns={"date": "Дата", "subject": "Предмет", "value": "Оценка"})
                     .sort_values("Дата", ascending=False),
                     hide_index=True, use_container_width=True)


# ----------------------------------------------------------------------
# 7. НАВИГАЦИЯ
# ----------------------------------------------------------------------
PAGES = {"🏠 Начало": page_home, "👩‍🎓 Ученици": page_students, "📚 Уроци": page_lessons,
         "🤖 Асистент": page_assistant, "📊 Оценки": page_grades}

st.sidebar.title("Меню")
choice = st.sidebar.radio("Страница", list(PAGES))
PAGES[choice]()
