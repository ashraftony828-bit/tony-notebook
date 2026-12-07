import streamlit as st
import fitz
import asyncio
import edge_tts
import google.generativeai as genai
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, concatenate_audioclips
import textwrap
import os
import sqlite3
import re
import random
from datetime import datetime
import arabic_reshaper
from bidi.algorithm import get_display

def ar(text):
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

EN_TO_AR = {
    "operating system": "أوبريتينج سيستم",
    "microsoft word": "مايكروسوفت وورد",
    "microsoft excel": "مايكروسوفت إكسل",
    "microsoft powerpoint": "مايكروسوفت باوربوينت",
    "computer science": "كمبيوتر ساينس",
    "computer": "كمبيوتر",
    "database": "داتابيز",
    "powerpoint": "باوربوينت",
    "excel": "إكسل",
    "word": "وورد",
    "internet": "إنترنت",
    "software": "سوفت وير",
    "hardware": "هارد وير",
    "lecture": "لكتشر",
    "chapter": "شابتر",
    "module": "موديول",
    "windows": "ويندوز",
    "system": "سيستم",
    "program": "بروجرام",
    "file": "فايل",
    "folder": "فولدر",
    "keyboard": "كيبورد",
    "mouse": "ماوس",
    "monitor": "مونيتور",
    "printer": "برينتر",
    "network": "نتورك",
    "email": "إيميل",
    "website": "ويب سايت",
    "application": "أبليكيشن",
    "digital": "ديجيتال",
}

def fix_english(text):
    text = str(text)
    for en, ar_word in EN_TO_AR.items():
        text = re.sub(en, ar_word, text, flags=re.IGNORECASE)
    return text

def fix_numbers_and_names(text):
    text = str(text)
    names = {
        "2026": "ألفين ستة وعشرين",
        "2025": "ألفين خمسة وعشرين",
        "InfoTech": "انفو تك",
        "Infotech": "انفو تك",
        "Computers Today": "كمبيوترز توداي",
        "Dr. Sameh Sherif": "دكتور سامح شريف",
        "Sameh Sherif": "سامح شريف",
        "4th Edition": "الطبعة الرابعة",
        "Edition": "الطبعة",
    }
    for en, ar_word in names.items():
        text = re.sub(en, ar_word, text, flags=re.IGNORECASE)
    return text

def clean_for_audio(text):
    text = fix_numbers_and_names(text)
    text = fix_english(text)
    text = str(text).replace("*","").replace("•","").replace("#","").replace("_","").replace("**","")
    text = text.replace("نجمة","").replace("نجمه","").replace("⭐","")
    text = text.replace("A:","").replace("B:","").replace("[A]","").replace("[B]","")
    return text.strip()

def init_db():
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS notebooks
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT, files TEXT, full_text TEXT, summary TEXT, created_at TEXT)''')
    conn.commit()
    conn.close()

def save_to_db(title, files, full_text, summary):
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("INSERT INTO notebooks (title, files, full_text, summary, created_at) VALUES (?,?,?,?,?)",
              (title, files, full_text, summary, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

def get_all_notebooks():
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("SELECT id, title, files, created_at FROM notebooks ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def get_notebook(notebook_id):
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("SELECT title, files, full_text, summary FROM notebooks WHERE id=?", (notebook_id,))
    row = c.fetchone()
    conn.close()
    return row

def delete_notebook(notebook_id):
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("DELETE FROM notebooks WHERE id=?", (notebook_id,))
    conn.commit()
    conn.close()

init_db()

st.set_page_config(page_title="Tony NotebookLM - مجاني", page_icon="📓", layout="centered")
st.markdown("<h1 style='text-align:center'>📓 Tony NotebookLM - مجاني</h1>", unsafe_allow_html=True)
st.info("📍 هتعرف هو واقف فين في كل خطوة - شريط التقدم هيقولك كام %")

st.sidebar.header("💾 الدروس المحفوظة")
notebooks = get_all_notebooks()
if notebooks:
    for nid, ntitle, nfiles, ndate in notebooks:
        with st.sidebar.expander(f"{ntitle[:30]} - {ndate}"):
            st.write(f"📄 {nfiles}")
            col1, col2 = st.columns(2)
            if col1.button("📂 افتح", key=f"open_{nid}"):
                title, files, full_text, summary = get_notebook(nid)
                st.session_state["text"] = full_text
                st.session_state["title"] = title
                st.session_state["summary"] = summary
                st.session_state["loaded_from_db"] = True
                st.rerun()
            if col2.button("🗑️ امسح", key=f"del_{nid}"):
                delete_notebook(nid)
                st.rerun()
else:
    st.sidebar.write("لسه مفيش دروس محفوظة")

gemini_key = st.text_input("🔑 مفتاح Gemini", type="password", placeholder="من aistudio.google.com")

voice = st.selectbox("🎤 اختار الصوت - مجاني", [
    "ar-SA-ZariyahNeural - زارية بنت - أحسن صوت مجاني ⭐",
    "ar-SA-HamedNeural - حامد ولد - طبيعي ⭐",
    "ar-AE-FatimaNeural - فاطمة بنت - واضح",
    "ar-EG-SalmaNeural - سلمى بنت مصرية 🇪🇬",
    "ar-EG-ShakirNeural - شاكر ولد مصري 🇪🇬",
])
voice_id = voice.split(" - ")[0]
VOICE_FEMALE = "ar-SA-ZariyahNeural"
VOICE_MALE = "ar-SA-HamedNeural"

st.subheader("1. ارفع اكتر من ملف")
uploaded_files = st.file_uploader("اختار ملفات كتير مع بعض", type=["pdf", "txt"], accept_multiple_files=True)

if uploaded_files:
    st.success(f"✅ اترفع {len(uploaded_files)} ملف")
    for f in uploaded_files:
        st.write(f"📄 {f.name}")
    if st.button("📖 اقرأ كل الملفات", use_container_width=True):
        p = st.progress(0, text="📍 واقف فين؟ بنبدأ القراءة... 0%")
        p.progress(30, text="📍 واقف فين؟ بيقرأ الملفات... 30%")
        with st.spinner("⏳ بيقرأ كل الملفات..."):
            all_texts = []
            all_titles = []
            for uploaded in uploaded_files:
                if uploaded.name.endswith(".txt"):
                    text_part = uploaded.read().decode("utf-8", errors="ignore")
                else:
                    doc = fitz.open(stream=uploaded.read(), filetype="pdf")
                    st.write(f"📄 {uploaded.name} - {len(doc)} صفحة")
                    text_part = "\n".join([p.get_text() for p in doc])
                    doc.close()
                all_texts.append(f"\n\n=== ملف: {uploaded.name} ===\n{text_part}")
                all_titles.append(uploaded.name.replace(".pdf","").replace(".txt",""))
            full_text = "\n".join(all_texts)
            full_title = " + ".join(all_titles)
            st.session_state["text"] = full_text
            st.session_state["title"] = full_title
            st.session_state["files_names"] = ", ".join([f.name for f in uploaded_files])
            p.progress(100, text="✅ خلص القراءة! 100%")
            st.success(f"🎉 إجمالي {len(full_text)} حرف - 📍 واقف فين؟ خلص القراءة")
            st.text_area("نص كل الملفات", full_text, height=200)

def call_gemini(prompt):
    if not gemini_key: return None
    genai.configure(api_key=gemini_key)
    model = genai.GenerativeModel("gemini-3.6-flash")
    return model.generate_content(prompt).text

async def make_dialogue_audio(dialogue_text, filename="tony_dialogue.mp3"):
    lines = []
    for line in dialogue_text.split("\n"):
        line = line.strip()
        if not line: continue
        if line.startswith("A:") or line.startswith("سارة:") or line.startswith("[A]"):
            speaker = VOICE_FEMALE
            txt = re.sub(r"^(A:|سارة:|\[A\])", "", line).strip()
        elif line.startswith("B:") or line.startswith("حامد:") or line.startswith("[B]"):
            speaker = VOICE_MALE
            txt = re.sub(r"^(B:|حامد:|\[B\])", "", line).strip()
        else:
            speaker = VOICE_FEMALE if len(lines)%2==0 else VOICE_MALE
            txt = line
        if txt:
            lines.append((speaker, clean_for_audio(txt)))
    temp_files = []
    for idx, (spk, txt) in enumerate(lines):
        tmp = f"dlg_{idx}.mp3"
        await edge_tts.Communicate(txt, spk).save(tmp)
        temp_files.append(tmp)
    clips = [AudioFileClip(f) for f in temp_files]
    concatenate_audioclips(clips).write_audiofile(filename, logger=None)
    for f in temp_files:
        try: os.remove(f)
        except: pass
    return filename

async def make_audio_for_line(text, filename):
    clean = clean_for_audio(text)
    if not clean.strip(): clean = "نكمل الشرح"
    await edge_tts.Communicate(clean, voice_id).save(filename)
    return filename

async def make_audio_no_limit(text_to_speak, filename="tony.mp3"):
    clean = clean_for_audio(text_to_speak)
    chunks = [clean[i:i+2500] for i in range(0, len(clean), 2500)]
    temp_files = []
    for idx, chunk in enumerate(chunks):
        tmp = f"temp_{idx}.mp3"
        await edge_tts.Communicate(chunk, voice_id).save(tmp)
        temp_files.append(tmp)
    clips = [AudioFileClip(f) for f in temp_files]
    concatenate_audioclips(clips).write_audiofile(filename, logger=None)
    for f in temp_files:
        try: os.remove(f)
        except: pass
    return filename

def play_edge_no_limit(t):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    f = loop.run_until_complete(make_audio_no_limit(t))
    loop.close()
    return f

def make_video_no_limit(summary_ar_for_audio, title, audio_file):
    # الصوت عربي، والشرايح إنجليزي عشان الخط على Cloud - من غير مربعات
    summary_en = st.session_state.get("summary", summary_ar_for_audio)
    lines_en = [l.strip() for l in summary_en.split("\n") if len(l.strip())>10]
    if not lines_en: lines_en = ["Study hard"]
    lines_ar = [clean_for_audio(l).strip() for l in summary_ar_for_audio.split("\n") if len(clean_for_audio(l).strip())>10]
    if len(lines_ar) < len(lines_en):
        lines_ar = lines_ar + ["نكمل الشرح"] * (len(lines_en)-len(lines_ar))
    st.info(f"📍 واقف فين؟ هنعمل {len(lines_en)} شريحة - شرايح إنجليزي + صوت عربي - من غير مربعات")
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 42)
        font_body = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except:
        font_title = ImageFont.load_default()
        font_body = font_title
        font_small = font_title
    clips = []
    audio_clips = []
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    W,H = 1280,720
    img = Image.new("RGB",(W,H),(30,27,75))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0,0,W,8], fill=(245,158,11))
    draw.text((640,360), title[:40], fill="white", anchor="mm", font=font_title)
    draw.text((640,430), "Lesson Explanation", fill=(251,191,36), anchor="mm", font=font_body)
    img.save("slide_intro.png")
    st.write("📍 واقف فين؟ بيعمل المقدمة...")
    loop.run_until_complete(make_audio_for_line(f"أهلا بيك يا بطل. النهاردة هنشرح {title} بالتفصيل.", "intro.mp3"))
    intro_audio = AudioFileClip("intro.mp3")
    clips.append(ImageClip("slide_intro.png").with_duration(intro_audio.duration))
    audio_clips.append(intro_audio)
    for i, line_en in enumerate(lines_en):
        line_ar = lines_ar[i] if i < len(lines_ar) else line_en
        pct = int((i+1)/len(lines_en)*100)
        st.write(f"📍 واقف فين؟ شريحة {i+1}/{len(lines_en)} - {pct}%")
        loop.run_until_complete(make_audio_for_line(line_ar, f"line_{i}.mp3"))
        line_audio = AudioFileClip(f"line_{i}.mp3")
        audio_clips.append(line_audio)
        img = Image.new("RGB",(W,H),(30,27,75))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0,0,W,8], fill=(245,158,11))
        draw.text((640,70), "Tony Notebook", fill=(251,191,36), anchor="mm", font=font_small)
        draw.text((640,115), "Lesson Explanation", fill=(165,180,252), anchor="mm", font=font_small)
        wrapped = textwrap.wrap(line_en, width=55)
        y=280
        for w in wrapped[:6]:
            draw.text((640,y), w, fill="white", anchor="mm", font=font_body)
            y+=50
        draw.text((640,650), f"Slide {i+1}/{len(lines_en)}", fill=(200,200,200), anchor="mm", font=font_small)
        draw.rectangle([100,680,100+1080*(i+1)/len(lines_en),692], fill=(245,158,11))
        img.save(f"slide_{i}.png")
        clips.append(ImageClip(f"slide_{i}.png").with_duration(line_audio.duration))
    loop.close()
    st.write("📍 واقف فين؟ بيعمل الخاتمة وبيجمع الفيديو...")
    loop2 = asyncio.new_event_loop()
    asyncio.set_event_loop(loop2)
    loop2.run_until_complete(make_audio_for_line("وبكده خلصنا. ذاكر كويس يا بطل.", "outro.mp3"))
    loop2.close()
    outro_audio = AudioFileClip("outro.mp3")
    audio_clips.append(outro_audio)
    clips.append(ImageClip("slide_intro.png").with_duration(outro_audio.duration))
    full_audio = concatenate_audioclips(audio_clips)
    final = concatenate_videoclips(clips, method="compose").with_audio(full_audio)
    final.write_videofile("tony_video.mp4", fps=12, codec="libx264", audio_codec="aac", preset="ultrafast", threads=2, logger='bar')
    for f in ["intro.mp3","outro.mp3","slide_intro.png"]:
        try: os.remove(f)
        except: pass
    for i in range(len(lines_en)):
        try: os.remove(f"slide_{i}.png"); os.remove(f"line_{i}.mp3")
        except: pass
    st.success("📍 واقف فين؟ خلص الفيديو 100%!")
    return "tony_video.mp4"

if "text" in st.session_state and st.session_state["text"]:
    text = st.session_state["text"]
    title = st.session_state.get("title","درس")
    if st.session_state.get("loaded_from_db"):
        st.info(f"📂 فتحت درس محفوظ: {title}")
    st.subheader("2. لخص واعمل فيديو")
    if st.button("💾 لخص كل الملفات", use_container_width=True):
        progress = st.progress(0, text="📍 واقف فين؟ بنبدأ... 0%")
        status_box = st.empty()
        status_box.info("📍 واقف فين؟ بنبدأ...")
        progress.progress(10, text="📍 واقف فين؟ بيقرأ الملف... 10%")
        status_box.info("📍 واقف فين؟ بيقرأ ملفك...")
        ai_en = call_gemini(f"Summarize in simple clear English, each point in a separate line, explain everything in detail, do not shorten, no stars or * or •, write normal text only:\n{text}")
        progress.progress(50, text="📍 واقف فين؟ بيلخص إنجليزي... 50%")
        status_box.info("📍 واقف فين؟ خلص قراءة، دلوقتي بيلخص إنجليزي...")
        if not ai_en:
            ai_en = text[:4000]
        st.session_state["summary"] = ai_en
        progress.progress(75, text="📍 واقف فين؟ بيترجم عربي للبودكاست... 75%")
        status_box.info("📍 واقف فين؟ خلص الإنجليزي، دلوقتي بيترجم عربي للبودكاست...")
        ai_ar = call_gemini(f"ترجم الملخص ده للعربية المصرية المبسطة، كل نقطة في سطر لوحده، اشرح كل حاجة، متختصرش، ممنوع نجوم أو * أو •، أي كلمة انجليزي اكتبها بالحروف العربية، والأرقام بالحروف العربية:\n{ai_en}")
        if not ai_ar:
            ai_ar = ai_en
        ai_ar = clean_for_audio(ai_ar)
        st.session_state["summary_ar"] = ai_ar
        progress.progress(100, text="✅ خلص! 100%")
        status_box.success("📍 واقف فين؟ خلص خالص! الملخص جاهز تحت")
        save_to_db(title, st.session_state.get("files_names","ملف محفوظ"), text, ai_en)
        st.write(ai_en)
    if "summary" in st.session_state:
        st.write(st.session_state["summary"])

        tab1, tab2, tab3, tab4, tab5 = st.tabs(["🎙️ بودكاست حوار - عربي", "🎙️ بودكاست صوت واحد - عربي", "🃏 Flashcards - English", "📝 Quiz - English", "🗺️ Mind Map - English"])

        with tab1:
            st.write("**بودكاست NotebookLM - 2 بيحاوروا بعض: سارة + حامد - بالعربي**")
            if st.button("🎙️ اعمل بودكاست حوار - 2 أصوات - عربي", use_container_width=True):
                progress2 = st.progress(0, text="📍 واقف فين؟ بنبدأ الحوار... 0%")
                progress2.progress(30, text="📍 واقف فين؟ سارة وحامد بيكتبوا الحوار... 30%")
                st.info("📍 واقف فين؟ بيكتب الحوار...")
                dialogue = call_gemini(f"""اعمل حوار بودكاست بين سارة وحامد عن الدرس ده بالعربية المصرية المبسطة.
                    القواعد:
                    - كل سطر يبدأ بـ A: لو سارة اللي بتتكلم، و B: لو حامد اللي بيتكلم
                    - سارة تسأل، وحامد يشرح، وبعدين يبدلوا
                    - 14 سطر بس، كل سطر جملتين بالكتير
                    - اشرح كل حاجة، متختصرش
                    - ممنوع نجوم أو * أو •
                    - أي كلمة انجليزي اكتبها بالحروف العربية، والأرقام بالحروف العربية
                    - مثال:
                    A: أهلا بيك يا حامد، النهاردة هنشرح ايه؟
                    B: النهاردة هنشرح الكمبيوتر ومكوناته
                    الدرس: {st.session_state.get('summary_ar', st.session_state['summary'])[:6000]}""")
                progress2.progress(60, text="📍 واقف فين؟ سارة بتسجل صوتها... 60%")
                st.info("📍 واقف فين؟ خلص كتابة، سارة بتسجل...")
                st.session_state["dialogue"] = dialogue
                st.write(dialogue)
                progress2.progress(80, text="📍 واقف فين؟ حامد بيسجل صوته... 80%")
                st.info("📍 واقف فين؟ سارة خلصت، حامد بيسجل...")
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                f = loop.run_until_complete(make_dialogue_audio(dialogue))
                loop.close()
                progress2.progress(100, text="✅ البودكاست جاهز! 100%")
                st.success("📍 واقف فين؟ خلص! اسمع تحت")
                st.audio(f, format="audio/mp3")
            if "dialogue" in st.session_state:
                st.write(st.session_state["dialogue"])

        with tab2:
            if st.button("🎙️ بودكاست - صوت واحد - عربي", use_container_width=True):
                st.info("📍 واقف فين؟ بيجهز الصوت...")
                script = clean_for_audio(f"أهلا بيك في بودكاست توني. النهاردة هنشرح {title}. {st.session_state.get('summary_ar', st.session_state['summary'])}")
                st.info("📍 واقف فين؟ بيحول النص لصوت...")
                audio_file = play_edge_no_limit(script)
                st.success("📍 واقف فين؟ خلص! اسمع تحت")
                st.audio(audio_file, format="audio/mp3")

        with tab3:
            st.write("**Flashcards for quick review - English**")
            if st.button("🃏 Make Flashcards - English", use_container_width=True):
                p3 = st.progress(0, text="📍 واقف فين؟ بنبدأ الكروت... 0%")
                p3.progress(50, text="📍 واقف فين؟ بيكتب الأسئلة... 50%")
                cards_text = call_gemini(f"""Make 10 flashcards from this lesson in English.
                    Format for each card:
                    Q: Question?
                    A: Short answer
                    Simple English, no stars, no •.
                    Lesson: {st.session_state['summary'][:6000]}""")
                p3.progress(100, text="✅ الكروت جاهزة! 100%")
                st.success("📍 واقف فين؟ خلص! الكروت تحت")
                st.session_state["cards"] = cards_text
            if "cards" in st.session_state:
                parts = st.session_state["cards"].split("Q:")
                for idx, p in enumerate(parts):
                    if "A:" in p:
                        q, a = p.split("A:", 1)
                        with st.expander(f"🃏 Card {idx} - {q.strip()[:60]}"):
                            st.write(f"**Q:** {q.strip()}")
                            st.success(f"**A:** {a.strip()}")

        with tab4:
            st.write("**Quiz 10 Questions - English**")
            if st.button("📝 Make Quiz - English", use_container_width=True):
                p4 = st.progress(0, text="📍 واقف فين؟ بنبدأ الكويز... 0%")
                p4.progress(50, text="📍 واقف فين؟ بيكتب الأسئلة... 50%")
                quiz_text = call_gemini(f"""Make a quiz of 10 multiple choice questions from this lesson in English.
                    Format for each question:
                    Q1: Question?
                    A) Option 1
                    B) Option 2
                    C) Option 3
                    D) Option 4
                    Answer: A
                    Simple English, no stars.
                    Lesson: {st.session_state['summary'][:6000]}""")
                p4.progress(100, text="✅ الكويز جاهز! 100%")
                st.success("📍 واقف فين؟ خلص! الكويز تحت")
                st.session_state["quiz"] = quiz_text
            if "quiz" in st.session_state:
                st.write(st.session_state["quiz"])
                st.info("Read the question, choose your answer, then compare with the answer below each question")

        with tab5:
            st.write("**Mind Map - English**")
            if st.button("🗺️ Make Mind Map - English", use_container_width=True):
                p5 = st.progress(0, text="📍 واقف فين؟ بنبدأ الخريطة... 0%")
                p5.progress(50, text="📍 واقف فين؟ بيرسم الفروع... 50%")
                mind = call_gemini(f"""Make a Mind Map for this lesson in English as a tree.
                    Format:
                    Main Topic
                    - Branch 1
                      - Point 1
                      - Point 2
                    - Branch 2
                      - Point 1
                    Simple English, no stars or *.
                    Lesson: {st.session_state['summary'][:6000]}""")
                p5.progress(100, text="✅ الخريطة جاهزة! 100%")
                st.success("📍 واقف فين؟ خلص! الخريطة تحت")
                st.session_state["mind"] = mind
            if "mind" in st.session_state:
                st.code(st.session_state["mind"], language="text")
                for line in st.session_state["mind"].split("\n"):
                    if line.strip().startswith("-"):
                        level = line.count("  ")
                        st.write("  " * level + "↳ " + line.strip().replace("-","").strip())
                    elif line.strip():
                        st.subheader(f"📌 {line.strip()}")

        q = st.text_input("اسأل أي سؤال في كل الملفات... Ask any question")
        if st.button("🔍 اسأل AI"):
            if q:
                st.info("📍 واقف فين؟ بيدور في الملفات...")
                ans = call_gemini(f"Answer in English, simple and clear. Question: {q}\nText: {text}")
                st.success("📍 واقف فين؟ لقى الإجابة!")
                st.write(ans)
        if st.button("🎬 اعمل فيديو أفقي كامل - متزامن - مجاني - صوت أحسن - عربي", use_container_width=True):
            st.info("📍 واقف فين؟ بنبدأ الفيديو... سيبه شغال ومتقفلش الصفحة")
            st.warning("⏳ الفيديو بياخد 2-3 دقايق، هتلاقي تحت كل شريحة مكتوب رقمها، زي: شريحة 1/10، شريحة 2/10... كده هتعرف هو واقف في انهي شريحة")
            video_file = make_video_no_limit(st.session_state.get('summary_ar', st.session_state['summary']), title, None)
            st.video(video_file)
            with open(video_file,"rb") as f:
                st.download_button("⬇️ حمل الفيديو", f, file_name="tony_video.mp4")