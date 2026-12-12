# CodeAlpha – Language Translation Tool

Task 1 of the CodeAlpha Artificial Intelligence internship.

A web app where you type text, choose the source and target languages, and get the translation back from a translation API.

## Features
- 100+ languages, with **automatic language detection**
- Uses the **Google Translate API**. If Google fails or rate-limits the request, it falls back to the free **MyMemory Translation API**
- Long text is split into chunks so it stays under the API's size limit
- **Copy button** on the translated text
- **Text-to-speech** (🔊 Listen), using Google Text-to-Speech (gTTS)
- **Swap languages** button and a history of your last 10 translations

## How it works
1. Streamlit builds the UI: a text box and two language dropdowns.
2. When you click **Translate**, the text is sent over HTTP to the translation API along with the source and target language codes.
3. The JSON response is parsed, and the translated text is shown in a box with a copy button.
4. **Listen** sends the translation to gTTS, which returns an MP3 that plays in the browser.

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
This opens http://localhost:8501 in your browser.

## Tech
Python · Streamlit · Requests · Google Translate API · MyMemory API · gTTS
