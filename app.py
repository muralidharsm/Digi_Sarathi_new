"""DigiSaarthi — Streamlit chat UI.

Run:
    python setup_demo.py        # first time only
    streamlit run app.py

Works with zero AI setup. Install Ollama / ChromaDB / gTTS / Whisper to unlock
real LLM responses, semantic search, and voice (see README).
"""
import tempfile

import streamlit as st

from digisaarthi import config, llm
from digisaarthi.database import db, seed_data
from digisaarthi.knowledge_base import vectorstore
from digisaarthi.orchestrator import Orchestrator
from digisaarthi.agents import language_agent
import dashboard

st.set_page_config(page_title="DigiSaarthi", page_icon="🧭", layout="centered")

# ----------------------------------------------------------- styling
st.markdown(
    f"""
    <style>
      .ds-header {{
        background: linear-gradient(135deg, {config.BRAND['navy']}, {config.BRAND['blue']});
        padding: 18px 22px; border-radius: 14px; color: white; margin-bottom: 10px;
      }}
      .ds-header h1 {{ margin: 0; font-size: 26px; }}
      .ds-header p  {{ margin: 2px 0 0; opacity: .9; font-size: 14px; }}
      .ds-badge {{ display:inline-block; padding:2px 9px; border-radius:10px;
                   font-size:11px; font-weight:600; margin-right:6px; }}
      .ds-on  {{ background:#1f7a4d; color:white; }}
      .ds-off {{ background:#9aa0a6; color:white; }}
      div[data-testid="stChatMessage"] {{ font-size: 15px; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------- bootstrap data
@st.cache_resource
def _bootstrap():
    db.init_db()
    if not db.list_users():
        seed_data.seed(n_random=12, reset=True)
    vectorstore.build()
    return True


_bootstrap()


# ----------------------------------------------------------- session helpers
def _init_state():
    st.session_state.setdefault("user_id", None)
    st.session_state.setdefault("messages", [])     # [{role, text, agent}]
    st.session_state.setdefault("flow_session", {})  # orchestrator flow state
    st.session_state.setdefault("suggestions", [])
    st.session_state.setdefault("pending", None)
    st.session_state.setdefault("lang", "en")


_init_state()


def _orch() -> Orchestrator:
    return Orchestrator(st.session_state.user_id)


def _add(role, text, agent=""):
    st.session_state.messages.append({"role": role, "text": text, "agent": agent})


def _process(display_text: str):
    lang = st.session_state.lang
    english = language_agent.to_english(display_text, lang)
    db.log_chat(st.session_state.user_id, "user", display_text)
    _add("user", display_text)

    replies = _orch().handle(english, st.session_state.flow_session)
    for r in replies:
        shown = language_agent.from_english(r.text, lang) if lang != "en" else r.text
        db.log_chat(st.session_state.user_id, "assistant", shown, r.agent)
        _add("assistant", shown, r.agent)
    st.session_state.suggestions = replies[-1].suggestions if replies else []


def _login(user_id: str):
    st.session_state.user_id = user_id
    st.session_state.messages = []
    st.session_state.flow_session = {}
    st.session_state.suggestions = []
    user = db.get_user(user_id)
    st.session_state.lang = user.get("language", "en")
    replies = _orch().greet(st.session_state.flow_session)
    lang = st.session_state.lang
    for r in replies:
        shown = language_agent.from_english(r.text, lang) if lang != "en" else r.text
        db.log_chat(user_id, "assistant", shown, r.agent)
        _add("assistant", shown, r.agent)
    st.session_state.suggestions = replies[-1].suggestions if replies else []


# ----------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(f"### 🧭 {config.BRAND['name']}")
    st.caption(config.BRAND["tagline"])

    mode = st.radio("View", ["Customer Chat", "SBI Dashboard"], label_visibility="collapsed")

    st.divider()
    st.markdown("**Login as a customer**")
    users = db.list_users()
    options = {f"{u['name']} ({u['user_id']})": u["user_id"] for u in users}
    # Put hero customers first for a clean demo.
    pick = st.selectbox("Customer", list(options.keys()))
    if st.button("Login", use_container_width=True, type="primary"):
        _login(options[pick])
        st.rerun()

    if st.session_state.user_id:
        u = db.get_user(st.session_state.user_id)
        st.session_state.lang = st.selectbox(
            "Language",
            list(config.SUPPORTED_LANGUAGES.keys()),
            index=list(config.SUPPORTED_LANGUAGES.keys()).index(st.session_state.lang),
            format_func=lambda c: config.SUPPORTED_LANGUAGES[c],
        )

    st.divider()
    st.markdown("**System status**")
    caps = language_agent.capabilities()

    def badge(label, on):
        cls = "ds-on" if on else "ds-off"
        txt = "live" if on else "fallback"
        st.markdown(f'<span class="ds-badge {cls}">{label}: {txt}</span>',
                    unsafe_allow_html=True)

    badge("LLM", llm.is_live())
    badge("Search", vectorstore.backend_name() == "chromadb")
    badge("Translate", caps["translate"])
    badge("Voice TTS", caps["tts"])
    badge("Voice STT", caps["stt"])
    st.caption("Green = full AI installed. Grey = lightweight fallback (still works).")


# ----------------------------------------------------------- main pane
st.markdown(
    f'<div class="ds-header"><h1>🧭 DigiSaarthi</h1>'
    f'<p>Your personal guide to confident digital banking</p></div>',
    unsafe_allow_html=True,
)

if mode == "SBI Dashboard":
    dashboard.render()
    st.stop()

if not st.session_state.user_id:
    st.info("👈 Pick a customer in the sidebar and click **Login** to begin. "
            "Try **Lakshmi Iyer** — she has never used digital banking.")
    st.stop()

user = db.get_user(st.session_state.user_id)
st.caption(f"Logged in as **{user['name']}** · {user['city']} · "
           f"{config.SUPPORTED_LANGUAGES.get(user['language'], 'English')}")

# handle queued chip click before rendering
if st.session_state.pending:
    txt = st.session_state.pending
    st.session_state.pending = None
    _process(txt)

# render conversation
for m in st.session_state.messages:
    avatar = "🧭" if m["role"] == "assistant" else "🙂"
    with st.chat_message(m["role"], avatar=avatar):
        if m["role"] == "assistant" and m.get("agent"):
            st.caption(m["agent"])
        st.write(m["text"])

# quick-reply chips
if st.session_state.suggestions:
    cols = st.columns(len(st.session_state.suggestions))
    for i, sug in enumerate(st.session_state.suggestions):
        if cols[i].button(sug, key=f"sug_{len(st.session_state.messages)}_{i}"):
            st.session_state.pending = sug
            st.rerun()

# optional voice input
if language_agent.capabilities()["stt"]:
    audio = st.audio_input("🎙️ Or speak your message")
    if audio is not None:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(audio.getbuffer())
            path = f.name
        text = language_agent.transcribe(path)
        if text:
            _process(text)
            st.rerun()

# text input
if prompt := st.chat_input("Type your message..."):
    _process(prompt)
    st.rerun()

# play the latest assistant reply aloud (if TTS available)
if language_agent.capabilities()["tts"] and st.session_state.messages:
    last = st.session_state.messages[-1]
    if last["role"] == "assistant":
        with st.expander("🔊 Listen to this reply"):
            audio_bytes = language_agent.speak(last["text"], st.session_state.lang)
            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3")
