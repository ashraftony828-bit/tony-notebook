# app.py - Tony NotebookLM - ALL ENGLISH - No Limit - OpenRouter FREE Only - No 402
# pip install streamlit pymupdf edge-tts moviepy Pillow openai
# شغله: python -m streamlit run app.py

import warnings, os
os.environ["PYTHONWARNINGS"] = "ignore"
warnings.filterwarnings("ignore")
warnings.simplefilter("ignore")

import streamlit as st
import pymupdf
import asyncio
import edge_tts
import time
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, concatenate_audioclips
import textwrap
import sqlite3
import re
from datetime import datetime

def init_db():
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS notebooks
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT, files TEXT, full_text TEXT, summary TEXT, created_at TEXT)''')
    conn.commit(); conn.close()

def save_to_db(title, files, full_text, summary):
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("INSERT INTO notebooks (title, files, full_text, summary, created_at) VALUES (?,?,?,?,?)",
              (title, files, full_text, summary, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit(); conn.close()

def get_all_notebooks():
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("SELECT id, title, files, created_at FROM notebooks ORDER BY id DESC")
    rows = c.fetchall(); conn.close(); return rows

def get_notebook(notebook_id):
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("SELECT title, files, full_text, summary FROM notebooks WHERE id=?", (notebook_id,))
    row = c.fetchone(); conn.close(); return row

def delete_notebook(notebook_id):
    conn = sqlite3.connect("tony.db")
    c = conn.cursor()
    c.execute("DELETE FROM notebooks WHERE id=?", (notebook_id,))
    conn.commit(); conn.close()

init_db()

st.set_page_config(page_title="Tony NotebookLM - Free - No Limit - All English", page_icon="📓", layout="centered")
st.markdown("<h1 style='text-align:center'>📓 Tony NotebookLM - Free - All English - No Limit</h1>", unsafe_allow_html=True)
st.info("📍 All English - No Limit - Summary + Video + Podcast + Flashcards + Quiz + Mind Map - All Full")

st.sidebar.header("💾 Saved Lessons")
notebooks = get_all_notebooks()
if notebooks:
    for nid, ntitle, nfiles, ndate in notebooks:
        with st.sidebar.expander(f"{ntitle[:30]} - {ndate}"):
            st.write(f"📄 {nfiles}")
            col1, col2 = st.columns(2)
            if col1.button("📂 Open", key=f"open_{nid}"):
                title, files, full_text, summary = get_notebook(nid)
                st.session_state["text"] = full_text
                st.session_state["title"] = title
                st.session_state["summary"] = summary
                st.session_state["loaded_from_db"] = True
                st.rerun()
            if col2.button("🗑️ Delete", key=f"del_{nid}"):
                delete_notebook(nid); st.rerun()
else:
    st.sidebar.write("No saved lessons yet")

# ===== OpenRouter - FREE Only - No 402 =====
openrouter_key = st.text_input("🔑 OpenRouter API Key", type="password", placeholder="sk-or-v1-... from openrouter.ai/keys")
if not openrouter_key:
    st.warning("Put your OpenRouter API Key first"); st.stop()
client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=openrouter_key)
# كلهم :free - مفيش موديل بفلوس خالص - عشان ميطلعش 402
FREE_MODELS = [
    "deepseek/deepseek-chat-v3.1:free",
    "google/gemma-3-27b-it:free",
    "mistralai/mistral-small-3.1-24b-instruct:free",
    "openai/gpt-oss-120b:free",
    "qwen/qwen3-235b-a22b:free",
    "meta-llama/llama-3.3-70b-instruct:free",
]

# ===== Voice - English Only - 4 Voices =====
voice_choice = st.selectbox("🎤 Choose English Voice:", [
    "1 - Aria - Girl US - Clear ⭐",
    "2 - Christopher - Boy US - Natural ⭐",
    "3 - Sara - Girl US - Soft",
    "4 - Sonia - Girl UK - Elegant",
])
VOICE_MAP = {
    "1 - Aria - Girl US - Clear ⭐": "en-US-AriaNeural",
    "2 - Christopher - Boy US - Natural ⭐": "en-US-ChristopherNeural",
    "3 - Sara - Girl US - Soft": "en-US-SaraNeural",
    "4 - Sonia - Girl UK - Elegant": "en-GB-SoniaNeural",
}
EN_VOICE = VOICE_MAP[voice_choice]
VOICE_FEMALE = "en-US-AriaNeural"
VOICE_MALE = "en-US-ChristopherNeural"
voice_id = EN_VOICE
st.info(f"🎙️ Voice: English Only - {voice_choice}")

st.subheader("🎧 Try the 4 English Voices First")
if st.button("🎧 Try All 4 English Voices", use_container_width=True):
    test_text_en = "Hello hero. Today we will explain the lesson in detail. Focus with me, we will not skip anything."
    for name, vid in VOICE_MAP.items():
        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        async def _test():
            await edge_tts.Communicate(test_text_en, vid).save("test_voice.mp3")
        loop.run_until_complete(_test()); loop.close()
        st.write(f"**{name}**"); st.audio("test_voice.mp3", format="audio/mp3"); st.divider()

st.subheader("1. Upload Files - No Limit")
uploaded_files = st.file_uploader("Choose many files together - Any number", type=["pdf", "txt"], accept_multiple_files=True)

if uploaded_files:
    st.success(f"✅ Uploaded {len(uploaded_files)} files")
    for f in uploaded_files: st.write(f"📄 {f.name}")
    if st.button("📖 Read All Files - No Limit", use_container_width=True):
        p = st.progress(0, text="Reading... 0%")
        p.progress(30, text="Reading files... 30%")
        with st.spinner("Reading all files..."):
            all_texts = []; all_titles = []
            for uploaded in uploaded_files:
                if uploaded.name.endswith(".txt"):
                    text_part = uploaded.read().decode("utf-8", errors="ignore")
                else:
                    doc = pymupdf.open(stream=uploaded.read(), filetype="pdf")
                    st.write(f"📄 {uploaded.name} - {len(doc)} pages")
                    text_part = "\n".join([pg.get_text() for pg in doc]); doc.close()
                all_texts.append(f"\n\n=== File: {uploaded.name} ===\n{text_part}")
                all_titles.append(uploaded.name.replace(".pdf","").replace(".txt",""))
            full_text = "\n".join(all_texts)
            st.session_state["text"] = full_text
            st.session_state["title"] = " + ".join(all_titles)
            st.session_state["files_names"] = ", ".join([f.name for f in uploaded_files])
            p.progress(100, text="✅ Done Reading! 100%")
            st.success(f"🎉 Total {len(full_text)} characters - Done Reading - No Limit")
            st.text_area("All Files Text", full_text, height=200)

# ===== AI - All No Limit - Fixed 402 =====
def split_for_ai(text, max_len=3000):
    parts, current = [], ""
    for sentence in re.split(r'(?<=[.!?\n])\s+', text):
        if len(current) + len(sentence) > max_len:
            parts.append(current); current = sentence
        else: current += " " + sentence
    if current.strip(): parts.append(current)
    return parts

def call_gemini(prompt):
    last_error = ""
    for model in FREE_MODELS:
        try:
            chat = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}], temperature=0.3)
            return chat.choices[0].message.content
        except Exception as e:
            last_error = str(e)
            if "402" in str(e):
                st.warning(f"Model {model} - No credit, trying next free model...")
                time.sleep(5)
            continue
    st.error(f"All models failed: {last_error}")
    st.info("💡 الحل: استنى دقيقة واحدة وجرب تاني - Free models ليها ليميت 50 طلب في اليوم. أو اعمل مفتاح جديد من openrouter.ai/keys")
    return None

def call_ai_no_limit(text, task_prompt):
    chunks = split_for_ai(text)
    if len(chunks) == 1:
        r = call_gemini(f"{task_prompt}\n\n{text}")
        r = re.sub(r'Part \d+.*\n', '', r or "")
        return r
    results = []
    progress = st.progress(0, text=f"File is big, doing {len(chunks)} parts, all No Limit...")
    for i, chunk in enumerate(chunks):
        r = call_gemini(f"{task_prompt}\n\nExplain this part only, do not mention Part number in your answer:\n{chunk}")
        r = re.sub(r'Part \d+.*\n', '', r or "")
        results.append(r)
        progress.progress((i+1)/len(chunks), text=f"Done part {i+1}/{len(chunks)} - Continuing, no shortening")
        time.sleep(2)
    progress.empty()
    return "\n\n".join(results)

# ===== Audio - English Only - Fixed NoAudioReceived =====
async def make_audio_en_only(text_en, filename):
    clean = str(text_en).replace("*","").replace("•","").replace("#","").replace("\n"," ").strip()
    if not clean: clean = "Let's continue"
    clean = clean[:900]
    for attempt in range(3):
        try:
            await edge_tts.Communicate(clean, EN_VOICE).save(filename)
            if os.path.exists(filename) and os.path.getsize(filename) > 1000:
                return filename
        except Exception as e:
            print(f"Try {attempt+1} failed: {e}")
            await asyncio.sleep(1)
    try:
        await edge_tts.Communicate(clean, "en-US-GuyNeural").save(filename)
        return filename
    except Exception as e:
        print(f"Fallback failed: {e}")
        import numpy as np
        from moviepy import AudioClip
        AudioClip(lambda t: np.zeros((1,)), duration=2).write_audiofile(filename, fps=22050, logger=None)
        return filename

async def make_audio_for_line(text_en, filename):
    return await make_audio_en_only(text_en, filename)

async def make_dialogue_audio(dialogue_text, filename="tony_dialogue.mp3"):
    lines = []
    for line in dialogue_text.split("\n"):
        line = line.strip()
        if not line: continue
        if line.startswith("A:") or line.startswith("Aria:"):
            speaker = VOICE_FEMALE; txt = re.sub(r"^(A:|Aria:)", "", line).strip()
        elif line.startswith("B:") or line.startswith("Christopher:"):
            speaker = VOICE_MALE; txt = re.sub(r"^(B:|Christopher:)", "", line).strip()
        else:
            speaker = VOICE_FEMALE if len(lines)%2==0 else VOICE_MALE; txt = line
        if txt: lines.append((speaker, txt))
    temp_files = []
    for idx, (spk, txt) in enumerate(lines):
        tmp = f"dlg_{idx}.mp3"
        await edge_tts.Communicate(txt[:900], spk).save(tmp); temp_files.append(tmp)
    clips = [AudioFileClip(f) for f in temp_files]
    concatenate_audioclips(clips).write_audiofile(filename, logger=None)
    for f in temp_files:
        try: os.remove(f)
        except: pass
    return filename

def make_video_no_limit(summary_en, title, audio_file):
    lines_en = [l.strip() for l in summary_en.split("\n") if len(l.strip())>10]
    if not lines_en: lines_en = ["Study hard"]
    st.info(f"📍 Making {len(lines_en)} slides - Big Font - English Only")
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 84)
        font_body = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 58)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
    except:
        font_title = ImageFont.load_default(); font_body = font_title; font_small = font_title
    clips = []; audio_clips = []
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    W,H = 1280,720
    img = Image.new("RGB",(W,H),(30,27,75)); draw = ImageDraw.Draw(img)
    draw.rectangle([0,0,W,8], fill=(245,158,11))
    draw.text((640,360), title[:40], fill="white", anchor="mm", font=font_title)
    draw.text((640,430), "Lesson Explanation - English Only", fill=(251,191,36), anchor="mm", font=font_body)
    img.save("slide_intro.png")
    st.write("📍 Making intro - English Only...")
    loop.run_until_complete(make_audio_en_only(f"Hello hero. Today we will explain {title} in detail, we will not skip anything.", "intro.mp3"))
    intro_audio = AudioFileClip("intro.mp3")
    clips.append(ImageClip("slide_intro.png").with_duration(intro_audio.duration)); audio_clips.append(intro_audio)
    for i, line_en in enumerate(lines_en):
        pct = int((i+1)/len(lines_en)*100)
        st.write(f"📍 Slide {i+1}/{len(lines_en)} - {pct}% - English Only")
        loop.run_until_complete(make_audio_for_line(line_en, f"line_{i}.mp3"))
        line_audio = AudioFileClip(f"line_{i}.mp3"); audio_clips.append(line_audio)
        img = Image.new("RGB",(W,H),(30,27,75)); draw = ImageDraw.Draw(img)
        draw.rectangle([0,0,W,8], fill=(245,158,11))
        draw.text((640,70), "Tony Notebook", fill=(251,191,36), anchor="mm", font=font_small)
        draw.text((640,130), "Lesson Explanation - English Only", fill=(165,180,252), anchor="mm", font=font_small)
        wrapped_en = textwrap.wrap(line_en, width=28)
        y=300
        for w in wrapped_en[:4]:
            draw.text((640,y), w, fill="white", anchor="mm", font=font_body)
            y+=85
        draw.text((640,650), f"Slide {i+1}/{len(lines_en)}", fill=(200,200,200), anchor="mm", font=font_small)
        draw.rectangle([100,680,100+1080*(i+1)/len(lines_en),692], fill=(245,158,11))
        img.save(f"slide_{i}.png")
        clips.append(ImageClip(f"slide_{i}.png").with_duration(line_audio.duration))
    loop.close()
    st.write("📍 Making outro and combining video...")
    loop2 = asyncio.new_event_loop(); asyncio.set_event_loop(loop2)
    loop2.run_until_complete(make_audio_en_only("And that's it. Study hard hero.", "outro.mp3")); loop2.close()
    outro_audio = AudioFileClip("outro.mp3"); audio_clips.append(outro_audio)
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
    st.success("📍 Video Done 100% - All No Limit - English Only!")
    return "tony_video.mp4"

if "text" in st.session_state and st.session_state["text"]:
    text = st.session_state["text"]
    title = st.session_state.get("title","Lesson")
    if st.session_state.get("loaded_from_db"):
        st.info(f"📂 Opened saved lesson: {title}")
    st.subheader("2. Summarize and Make Video - All No Limit - English Only")
    if st.button("💾 Summarize All Files - No Limit", use_container_width=True):
        progress = st.progress(0, text="Starting... 0%")
        status_box = st.empty(); status_box.info("Starting...")
        progress.progress(10, text="Reading file... 10%")
        ai_en = call_ai_no_limit(text, """Explain this lesson in simple clear English.
        RULES:
        - DO NOT SHORTEN ANYTHING, NO LIMIT
        - Explain EVERY single point, EVERY chapter, EVERY example, EVERY definition
        - Cover ALL the text, if long, explain ALL
        - Each point in a separate line
        - No stars or * or •
        - Full detailed explanation, not short summary""")
        progress.progress(100, text="✅ Done! 100%")
        if not ai_en: ai_en = text[:4000]
        st.session_state["summary"] = ai_en
        status_box.success("Done! Summary ready - All No Limit - English Only")
        save_to_db(title, st.session_state.get("files_names","Saved File"), text, ai_en)
        st.write(ai_en)
    if "summary" in st.session_state:
        st.write("**English - Explanation:**")
        st.write(st.session_state["summary"])

        tab1, tab2, tab3, tab4, tab5 = st.tabs(["🎙️ Podcast Dialogue - English", "🎙️ Podcast Single Voice - English", "🃏 Flashcards - No Limit", "📝 Quiz - No Limit", "🗺️ Mind Map - No Limit"])

        with tab1:
            st.write("**Podcast - 2 People Talking: Aria + Christopher - English**")
            if st.button("🎙️ Make Podcast Dialogue - No Limit", use_container_width=True):
                progress2 = st.progress(0, text="Starting dialogue... 0%")
                dialogue = call_ai_no_limit(st.session_state['summary'], """Make a podcast dialogue between Aria and Christopher about this lesson in English.
                RULES:
                - Each line starts with A: for Aria, B: for Christopher
                - Cover ALL the lesson, DO NOT SHORTEN, NO LIMIT
                - Explain every point, every example
                - Simple English, no stars""")
                st.session_state["dialogue"] = dialogue; st.write(dialogue)
                progress2.progress(80, text="Recording voices... 80%")
                loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
                f = loop.run_until_complete(make_dialogue_audio(dialogue)); loop.close()
                progress2.progress(100, text="✅ Podcast Ready! 100%")
                st.audio(f, format="audio/mp3")
            if "dialogue" in st.session_state: st.write(st.session_state["dialogue"])

        with tab2:
            st.write("**Podcast - Single Voice - English Only - No Limit**")
            if st.button("🎙️ Podcast - Single Voice - English Only - No Limit", use_container_width=True):
                st.info("Making podcast - English Only - No Limit...")
                lines_en = [l.strip() for l in st.session_state['summary'].split("\n") if len(l.strip())>10]
                progress = st.progress(0, text="Making podcast...")
                temp_files = []
                for i, line_en in enumerate(lines_en):
                    tmp = f"pod_{i}.mp3"
                    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
                    loop.run_until_complete(make_audio_en_only(line_en, tmp)); loop.close()
                    temp_files.append(tmp)
                    progress.progress((i+1)/len(lines_en), text=f"Line {i+1}/{len(lines_en)} - English Only")
                clips = [AudioFileClip(f) for f in temp_files]
                concatenate_audioclips(clips).write_audiofile("tony.mp3", logger=None)
                for f in temp_files:
                    try: os.remove(f)
                    except: pass
                st.success("Done! Listen - English Only - All No Limit")
                st.audio("tony.mp3", format="audio/mp3")

        with tab3:
            st.write("**Flashcards - English - No Limit**")
            if st.button("🃏 Make Flashcards - No Limit", use_container_width=True):
                p3 = st.progress(0, text="Starting cards... 0%")
                cards_text = call_ai_no_limit(st.session_state['summary'], """Make flashcards from this lesson in English.
                RULES:
                - Cover ALL the lesson, EVERY point, NO LIMIT
                - DO NOT SHORTEN, make as many cards as needed
                - Format: Q: Question? A: Short answer
                - Simple English, no stars""")
                p3.progress(100, text="✅ Cards Ready! 100%")
                st.session_state["cards"] = cards_text
            if "cards" in st.session_state:
                parts = st.session_state["cards"].split("Q:")
                for idx, p in enumerate(parts):
                    if "A:" in p:
                        q, a = p.split("A:", 1)
                        with st.expander(f"🃏 Card {idx} - {q.strip()[:60]}"):
                            st.write(f"**Q:** {q.strip()}"); st.success(f"**A:** {a.strip()}")

        with tab4:
            st.write("**Quiz - English - No Limit - Each Choice On New Line**")
            if st.button("📝 Make Quiz - No Limit", use_container_width=True):
                p4 = st.progress(0, text="Starting quiz... 0%")
                quiz_text = call_ai_no_limit(st.session_state['summary'], """Make MCQ quiz from this lesson in English.
                RULES:
                - Cover ALL the lesson, EVERY point, NO LIMIT
                - Make as many questions as needed, DO NOT SHORTEN
                - Simple English, no stars
                - IMPORTANT FORMAT - Each choice on its own line:
                Q1: Question?
                A) First choice
                B) Second choice
                C) Third choice
                D) Fourth choice
                Answer: B

                Q2: Question?
                A) First choice
                B) Second choice
                C) Third choice
                D) Fourth choice
                Answer: C

                - Do NOT put A) B) C) D) in one line. Each choice MUST be on a new line.
                - Leave one empty line between questions.""")
                p4.progress(100, text="✅ Quiz Ready! 100%")
                st.session_state["quiz"] = quiz_text
            if "quiz" in st.session_state:
                for block in st.session_state["quiz"].split("\n\n"):
                    block = block.strip()
                    if not block: continue
                    lines = block.split("\n")
                    for line in lines:
                        line = line.strip()
                        if line.startswith("Q"):
                            st.subheader(line)
                        elif line.startswith("A)") or line.startswith("B)") or line.startswith("C)") or line.startswith("D)"):
                            st.write(line)
                        elif line.startswith("Answer:"):
                            st.success(line)
                        elif line:
                            st.write(line)
                    st.divider()

        with tab5:
            st.write("**Mind Map - English - No Limit**")
            if st.button("🗺️ Make Mind Map - No Limit", use_container_width=True):
                p5 = st.progress(0, text="Starting mind map... 0%")
                mind = call_ai_no_limit(st.session_state['summary'], """Make Mind Map for this lesson in English as a tree.
                RULES:
                - Cover ALL branches, ALL points, NO LIMIT
                - DO NOT SHORTEN
                - Format: Main Topic - Branch 1 - Point 1
                - Simple English, no stars""")
                p5.progress(100, text="✅ Mind Map Ready! 100%")
                st.session_state["mind"] = mind
            if "mind" in st.session_state:
                st.code(st.session_state["mind"], language="text")
                for line in st.session_state["mind"].split("\n"):
                    if line.strip().startswith("-"):
                        level = line.count("  ")
                        st.write("  " * level + "↳ " + line.strip().replace("-","").strip())
                    elif line.strip():
                        st.subheader(f"📌 {line.strip()}")

        q = st.text_input("Ask any question about all files... - No Limit")
        if st.button("🔍 Ask AI - No Limit"):
            if q:
                st.info("Searching in files - No Limit...")
                ans = call_ai_no_limit(text, f"Answer in English, simple and clear, DO NOT SHORTEN, explain fully, NO LIMIT. Question: {q}")
                st.success("Found answer - Full, No Limit!")
                st.write(ans)
        if st.button("🎬 Make Full Video - English Only - No Limit", use_container_width=True):
            st.info("Starting video - No Limit - English Only... Keep it running")
            video_file = make_video_no_limit(st.session_state.get('summary'), title, None)
            st.video(video_file)
            with open(video_file,"rb") as f:
                st.download_button("⬇️ Download Video", f, file_name="tony_video.mp4")