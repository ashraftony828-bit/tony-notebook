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
            st.success(f"🎉 إجمالي {len(full_text)} حرف")
            st.text_area("نص كل الملفات", full_text, height=200)

def call_gemini(prompt):
    if not gemini_key: return None
    genai.configure(api_key=gemini_key)
    model = genai.GenerativeModel("gemini-3.6-flash")
    return model.generate_content(prompt).text

# ===== 1. بودكاست حوار 2 =====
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
            # بالتناوب لو مش مكتوب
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

def make_video_no_limit(summary, title, audio_file):
    lines = [clean_for_audio(l).strip() for l in summary.split("\n") if len(clean_for_audio(l).strip())>10]
    if not lines: lines = ["ذاكر كويس يا بطل"]
    st.write(f"📊 هنعمل {len(lines)} شريحة - متزامنة - من غير نجمة - صوت مجاني أحسن")
    try:
        font_title = ImageFont.truetype("arial.ttf", 50)
        font_body = ImageFont.truetype("arial.ttf", 32)
        font_small = ImageFont.truetype("arial.ttf", 24)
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
    draw.text((640,360), ar(fix_english(title[:40])), fill="white", anchor="mm", font=font_title)
    draw.text((640,430), ar("شرح الدرس"), fill=(251,191,36), anchor="mm", font=font_body)
    img.save("slide_intro.png")
    loop.run_until_complete(make_audio_for_line(f"أهلا بيك يا بطل. النهاردة هنشرح {title} بالتفصيل.", "intro.mp3"))
    intro_audio = AudioFileClip("intro.mp3")
    clips.append(ImageClip("slide_intro.png").with_duration(intro_audio.duration))
    audio_clips.append(intro_audio)
    for i, line in enumerate(lines):
        st.write(f"🎙️ شريحة {i+1}/{len(lines)} - {line[:30]}...")
        loop.run_until_complete(make_audio_for_line(line, f"line_{i}.mp3"))
        line_audio = AudioFileClip(f"line_{i}.mp3")
        audio_clips.append(line_audio)
        img = Image.new("RGB",(W,H),(30,27,75))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0,0,W,8], fill=(245,158,11))
        draw.text((640,70), ar("Tony Notebook"), fill=(251,191,36), anchor="mm", font=font_small)
        draw.text((640,115), ar("شرح الدرس"), fill=(165,180,252), anchor="mm", font=font_small)
        draw.text((640,155), ar(fix_english(title[:60])), fill=(200,200,200), anchor="mm", font=font_small)
        draw.text((250,360), ar(fix_english(title[:25])), fill="white", anchor="mm", font=font_title)
        draw.text((250,410), ar("شرح الدرس"), fill=(251,191,36), anchor="mm", font=font_body)
        draw.line([(500,150),(500,600)], fill=(100,100,150), width=3)
        wrapped = textwrap.wrap(line, width=32)
        y=280
        for w in wrapped:
            draw.text((880,y), ar(w), fill="white", anchor="mm", font=font_body)
            y+=55
        draw.rectangle([100,670,100+1080*(i+1)/len(lines),682], fill=(245,158,11))
        img.save(f"slide_{i}.png")
        clips.append(ImageClip(f"slide_{i}.png").with_duration(line_audio.duration))
    loop.close()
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
    for i in range(len(lines)):
        try: os.remove(f"slide_{i}.png"); os.remove(f"line_{i}.mp3")
        except: pass
    return "tony_video.mp4"

if "text" in st.session_state and st.session_state["text"]:
    text = st.session_state["text"]
    title = st.session_state.get("title","درس")
    if st.session_state.get("loaded_from_db"):
        st.info(f"📂 فتحت درس محفوظ: {title}")
    st.subheader("2. لخص واعمل فيديو")
    if st.button("💾 لخص كل الملفات", use_container_width=True):
        with st.spinner("⏳ بيلخص..."):
            ai = call_gemini(f"لخص بالعربية المصرية المبسطة، كل نقطة في سطر لوحده، اشرح كل حاجة، متختصرش، ممنوع تحط نجوم أو * أو • في التلخيص، اكتب كلام عادي بس، وأهم حاجة: أي كلمة انجليزي اكتبها بالحروف العربية زي ما بتتنطق، واكتب الأرقام بالحروف العربية، يعني 2026 اكتبها ألفين ستة وعشرين، واسم الكتاب InfoTech اكتبه انفو تك، ممنوع تكتب أي كلمة انجليزي بحروف انجليزي أو أرقام انجليزي:\n{text}")
            if not ai:
                ai = "\n".join([clean_for_audio(l) for l in text.split("\n") if len(l.strip())>20])
            ai = clean_for_audio(ai)
            st.session_state["summary"] = ai
            save_to_db(title, st.session_state.get("files_names","ملف محفوظ"), text, ai)
            st.success("✅ اتحفظ في الداتابيز! من غير نجمة - صوت مجاني أحسن")
            st.write(ai)
    if "summary" in st.session_state:
        st.write(st.session_state["summary"])

        # ===== Tabs زي NotebookLM =====
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["🎙️ بودكاست حوار", "🎙️ بودكاست صوت واحد", "🃏 فلاش كاردز", "📝 كويز", "🗺️ Mind Map"])

        with tab1:
            st.write("**بودكاست NotebookLM - 2 بيحاوروا بعض: سارة + حامد**")
            if st.button("🎙️ اعمل بودكاست حوار - 2 أصوات", use_container_width=True):
                with st.spinner("⏳ بنعمل حوار سارة وحامد..."):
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
                    الدرس: {st.session_state['summary'][:6000]}""")
                    st.session_state["dialogue"] = dialogue
                    st.write(dialogue)
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    f = loop.run_until_complete(make_dialogue_audio(dialogue))
                    loop.close()
                    st.audio(f, format="audio/mp3")
            if "dialogue" in st.session_state:
                st.write(st.session_state["dialogue"])

        with tab2:
            if st.button("🎙️ بودكاست - صوت واحد", use_container_width=True):
                with st.spinner("⏳ بيجهز الصوت..."):
                    script = clean_for_audio(f"أهلا بيك في بودكاست توني. النهاردة هنشرح {title}. {st.session_state['summary']}")
                    audio_file = play_edge_no_limit(script)
                    st.audio(audio_file, format="audio/mp3")

        with tab3:
            st.write("**فلاش كاردز للمراجعة السريعة**")
            if st.button("🃏 اعمل فلاش كاردز", use_container_width=True):
                with st.spinner("⏳ بنعمل كروت..."):
                    cards_text = call_gemini(f"""اعمل 10 فلاش كاردز من الدرس ده.
                    كل كارت في سطرين:
                    س: السؤال؟
                    ج: الإجابة المختصرة
                    بالعربي المبسط، من غير نجوم، أي كلمة انجليزي بالحروف العربية.
                    الدرس: {st.session_state['summary'][:6000]}""")
                    st.session_state["cards"] = cards_text
            if "cards" in st.session_state:
                # تحويل النص لكروت
                parts = st.session_state["cards"].split("س:")
                for idx, p in enumerate(parts):
                    if "ج:" in p:
                        q, a = p.split("ج:", 1)
                        with st.expander(f"🃏 كارت {idx} - {q.strip()[:60]}"):
                            st.write(f"**س:** {q.strip()}")
                            st.success(f"**ج:** {a.strip()}")

        with tab4:
            st.write("**كويز 10 أسئلة - زي الامتحان**")
            if st.button("📝 اعمل كويز", use_container_width=True):
                with st.spinner("⏳ بنعمل كويز..."):
                    quiz_text = call_gemini(f"""اعمل كويز 10 أسئلة اختيار من متعدد من الدرس ده.
                    صيغة كل سؤال:
                    س1: السؤال؟
                    أ) اختيار 1
                    ب) اختيار 2
                    ج) اختيار 3
                    د) اختيار 4
                    الإجابة: أ
                    بالعربي المبسط، من غير نجوم، أي كلمة انجليزي بالحروف العربية.
                    الدرس: {st.session_state['summary'][:6000]}""")
                    st.session_state["quiz"] = quiz_text
            if "quiz" in st.session_state:
                st.write(st.session_state["quiz"])
                st.info("اقرأ السؤال، اختار إجابتك، وبعدين قارنها بالإجابة اللي تحت كل سؤال")

        with tab5:
            st.write("**Mind Map - خريطة الدرس**")
            if st.button("🗺️ اعمل Mind Map", use_container_width=True):
                with st.spinner("⏳ بنرسم الخريطة..."):
                    mind = call_gemini(f"""اعمل Mind Map للدرس ده على شكل شجرة.
                    الصيغة:
                    الدرس الرئيسي
                    - فرع 1
                      - نقطة 1
                      - نقطة 2
                    - فرع 2
                      - نقطة 1
                    بالعربي المبسط، من غير نجوم أو *، أي كلمة انجليزي بالحروف العربية.
                    الدرس: {st.session_state['summary'][:6000]}""")
                    st.session_state["mind"] = mind
            if "mind" in st.session_state:
                st.code(st.session_state["mind"], language="text")
                # عرض شجرة بشكل حلو
                for line in st.session_state["mind"].split("\n"):
                    if line.strip().startswith("-"):
                        level = line.count("  ")
                        st.write("  " * level + "↳ " + line.strip().replace("-","").strip())
                    elif line.strip():
                        st.subheader(f"📌 {line.strip()}")

        q = st.text_input("اسأل أي سؤال في كل الملفات...")
        if st.button("🔍 اسأل AI"):
            if q:
                ans = call_gemini(f"جاوب بالعربي المبسط. السؤال: {q}\nالنص: {text}")
                st.write(ans)
        if st.button("🎬 اعمل فيديو أفقي كامل - متزامن - مجاني - صوت أحسن", use_container_width=True):
            with st.spinner("⏳ بيعمل الفيديو متزامن... سيبه شغال"):
                video_file = make_video_no_limit(st.session_state["summary"], title, None)
                st.video(video_file)
                with open(video_file,"rb") as f:
                    st.download_button("⬇️ حمل الفيديو", f, file_name="tony_video.mp4")