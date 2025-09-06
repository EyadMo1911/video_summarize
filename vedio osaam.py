import os
import ffmpeg
import speech_recognition as sr
from transformers import pipeline
from flask import Flask, request, render_template
import subprocess

app = Flask(__name__)

# --- تحويل الفيديو إلى صوت ---
def extract_audio_from_video(video_path):
    audio_path = "audio.wav"
    try:
        subprocess.run([r"C:\Users\HP\Downloads\ffmpeg-2025-03-31-git-35c091f4b7-essentials_build\ffmpeg-2025-03-31-git-35c091f4b7-essentials_build\bin\ffmpeg.exe",
                        "-i", video_path, audio_path, "-y"], check=True)
        return audio_path
    except Exception as e:
        return None

# --- تحويل الصوت إلى نص ---
def audio_to_text(audio_path):
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_path) as source:
            audio = recognizer.record(source)
        text = recognizer.recognize_google(audio)
        return text
    except sr.UnknownValueError:
        return "⚠️ Unable to recognize speech."
    except sr.RequestError as e:
        return f"⚠️ Error with the speech recognition service: {e}"

# --- تلخيص النص ---
def summarize_text(text, max_len):
    try:
        summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
        summary = summarizer(text, max_length=max_len, min_length=max(20, int(max_len / 2)), do_sample=False)
        return summary[0]['summary_text']
    except Exception as e:
        return f"❌ Error during summarization:\n{str(e)}"

# --- واجهة الويب ---
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # رفع الفيديو
        video_file = request.files['video']
        video_path = os.path.join("uploads", video_file.filename)
        video_file.save(video_path)
        
        # الحصول على عدد الكلمات من المستخدم
        try:
            max_words = int(request.form['max_words'])
        except ValueError:
            return "❗ Please enter a valid number of words."
        
        # استخراج الصوت من الفيديو
        audio_path = extract_audio_from_video(video_path)
        if not audio_path:
            return "❌ Error during audio extraction."
        
        # تحويل الصوت إلى نص
        text = audio_to_text(audio_path)
        if not text.strip():
            return "⚠️ No speech recognized in the video."
        
        # تلخيص النص
        summary = summarize_text(text, max_words)
        
        return render_template('index.html', summary=summary)
    
    return render_template('index.html', summary=None)

if __name__ == '__main__':
    app.run(debug=True)
