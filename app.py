"""CodeAlpha Task 1 - Language Translation Tool.

A Streamlit web app: type text, pick source and target languages, and get the
translation from the Google Translate service (via the deep-translator library).
Extras: copy button, text-to-speech playback, swap languages, translation history.

Run:  streamlit run app.py
"""
import io

import requests
import streamlit as st
from deep_translator import GoogleTranslator  # used only for its language list
from gtts import gTTS
from gtts.lang import tts_langs

st.set_page_config(page_title="AI Language Translator", page_icon="🌐", layout="centered")


@st.cache_data
def get_languages() -> dict:
    """Return {'english': 'en', ...} for every language Google Translate supports."""
    return GoogleTranslator().get_supported_languages(as_dict=True)


@st.cache_data
def get_tts_languages() -> set:
    return set(tts_langs().keys())


GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"


def google_translate(text: str, source: str, target: str) -> tuple[str, str]:
    """Call the Google Translate web API. Returns (translation, detected_source)."""
    r = requests.post(GOOGLE_URL, params={"client": "gtx", "sl": source, "tl": target, "dt": "t"},
                      data={"q": text}, timeout=15)
    r.raise_for_status()
    data = r.json()
    translated = "".join(seg[0] for seg in data[0] if seg and seg[0])
    return translated, data[2] or source


def mymemory_translate(text: str, source: str, target: str) -> tuple[str, str]:
    """Fallback: the free MyMemory translation API (needs an explicit source language)."""
    src = "en" if source == "auto" else source
    r = requests.get(MYMEMORY_URL, params={"q": text, "langpair": f"{src}|{target}"}, timeout=15)
    r.raise_for_status()
    data = r.json()
    if data.get("responseStatus") != 200:
        raise RuntimeError(data.get("responseDetails", "MyMemory error"))
    return data["responseData"]["translatedText"], src


def translate(text: str, source: str, target: str) -> tuple[str, str, str]:
    """Send text to the translation API and return (translation, detected_lang, engine).

    Long text is split into ~4500-character chunks on line breaks, because the
    APIs limit the size of one request. Google is tried first; if it fails
    (network error or rate limit), MyMemory is used instead.
    """
    chunks, current = [], ""
    for line in text.splitlines(keepends=True):
        if current and len(current) + len(line) > 4500:
            chunks.append(current)
            current = ""
        current += line
    chunks.append(current)

    for engine, fn in (("Google Translate", google_translate), ("MyMemory", mymemory_translate)):
        try:
            parts, detected = [], source
            for c in chunks:
                if c.strip():
                    out, detected = fn(c, source, target)
                    parts.append(out)
            return "".join(parts), detected, engine
        except Exception as e:  # try the next engine
            last_error = e
    raise RuntimeError(f"All translation services failed: {last_error}")


def speak(text: str, lang: str) -> bytes:
    """Convert text to MP3 audio with Google Text-to-Speech."""
    buf = io.BytesIO()
    gTTS(text=text, lang=lang).write_to_fp(buf)
    return buf.getvalue()


def swap_languages():
    # Runs before the widgets are redrawn, so changing their keys is allowed.
    st.session_state.source, st.session_state.target = (
        st.session_state.target, st.session_state.source)


languages = get_languages()
names = sorted(languages.keys())

st.session_state.setdefault("source", "auto")
st.session_state.setdefault("target", "hindi")
st.session_state.setdefault("history", [])
st.session_state.setdefault("result", None)

st.title("🌐 AI Language Translator")
st.caption("Translate text between 100+ languages using the Google Translate API.")

source_options = ["auto"] + names
col1, col_swap, col2 = st.columns([5, 1, 5])
with col1:
    source_name = st.selectbox(
        "From", source_options, key="source",
        format_func=lambda n: "Detect language" if n == "auto" else n.title(),
    )
with col_swap:
    st.write("")
    st.write("")
    st.button("⇄", help="Swap languages", disabled=source_name == "auto",
              on_click=swap_languages)
with col2:
    target_name = st.selectbox("To", names, key="target", format_func=str.title)

text = st.text_area("Enter text", height=160, max_chars=15000,
                    placeholder="Type or paste text here...")

if st.button("Translate", type="primary", use_container_width=True):
    if not text.strip():
        st.warning("Please enter some text to translate.")
    elif source_name != "auto" and source_name == target_name:
        st.warning("Source and target languages are the same.")
    else:
        src = "auto" if source_name == "auto" else languages[source_name]
        tgt = languages[target_name]
        try:
            with st.spinner("Translating..."):
                result, detected, engine = translate(text, src, tgt)
            st.session_state.result = (result, tgt, target_name)
            code_to_name = {v: k for k, v in languages.items()}
            note = f"Translated with {engine}"
            if source_name == "auto":
                note += f" · detected language: {code_to_name.get(detected, detected).title()}"
            st.session_state.note = note
            st.session_state.history.insert(0, (source_name, target_name, text, result))
            st.session_state.history = st.session_state.history[:10]
        except Exception as e:  # network errors, API limits, etc.
            st.error(f"Translation failed: {e}")

if st.session_state.result:
    result, tgt, tgt_name = st.session_state.result
    st.subheader(f"Translation ({tgt_name.title()})")
    # st.code shows a built-in copy-to-clipboard button in its corner.
    st.code(result, language=None, wrap_lines=True)
    st.caption(st.session_state.get("note", ""))

    tts_code = tgt if tgt in get_tts_languages() else tgt.split("-")[0]
    if tts_code in get_tts_languages():
        if st.button("🔊 Listen"):
            try:
                st.audio(speak(result, tts_code), format="audio/mp3", autoplay=True)
            except Exception as e:
                st.error(f"Text-to-speech failed: {e}")
    else:
        st.caption("Text-to-speech is not available for this language.")

if st.session_state.history:
    with st.expander("Recent translations"):
        for src_n, tgt_n, original, translated in st.session_state.history:
            st.markdown(f"**{src_n.title()} → {tgt_n.title()}**")
            st.text(f"{original[:200]}\n→ {translated[:200]}")
            st.divider()
