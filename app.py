from flask import Flask, request, jsonify, send_file
import subprocess
import os
import uuid
import logging
from threading import Timer

# إعداد السيرفر
app = Flask(__name__)

# 🔒 مفتاح API بسيط للأمان
API_KEY = "YOUR_SECRET_KEY"  # غيّره قبل النشر

# مجلد مؤقت للتحميل
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# إعداد الـ Logs
logging.basicConfig(filename='server.log', level=logging.INFO, format='%(asctime)s - %(message)s')

# حذف الملفات بعد وقت معين لتوفير المساحة
def delete_file_later(path, delay=60):
    def remove():
        if os.path.exists(path):
            os.remove(path)
            logging.info(f"🧹 Deleted temp file: {path}")
    Timer(delay, remove).start()


def check_api_key(req):
    key = req.args.get('key')
    if key != API_KEY:
        return False
    return True


@app.route('/')
def home():
    return jsonify({"message": "✅ yt-dlp secure server is running!"})


# عرض الصيغ
@app.route('/formats')
def get_formats():
    if not check_api_key(request):
        return jsonify({"error": "Unauthorized"}), 401

    url = request.args.get('url')
    if not url:
        return jsonify({"error": "❌ Please provide ?url=<YouTube URL>"}), 400

    logging.info(f"Formats requested for: {url}")

    result = subprocess.run(['yt-dlp', '-F', url], capture_output=True, text=True)

    if result.returncode != 0:
        logging.error(result.stderr)
        return jsonify({"error": result.stderr}), 500

    return jsonify({"output": result.stdout})


# تحميل الصوت فقط
@app.route('/download_audio')
def download_audio():
    if not check_api_key(request):
        return jsonify({"error": "Unauthorized"}), 401

    url = request.args.get('url')
    if not url:
        return jsonify({"error": "❌ Please provide ?url=<YouTube URL>"}), 400

    file_id = str(uuid.uuid4())
    output_path = os.path.join(DOWNLOAD_DIR, f"{file_id}.mp3")

    logging.info(f"Downloading audio for: {url}")

    result = subprocess.run(['yt-dlp', '-x', '--audio-format', 'mp3', '-o', output_path, url],
                            capture_output=True, text=True)

    if result.returncode != 0:
        logging.error(result.stderr)
        return jsonify({"error": result.stderr}), 500

    delete_file_later(output_path)
    return send_file(output_path, as_attachment=True)


# تحميل الفيديو مع الصوت
@app.route('/download_video')
def download_video():
    if not check_api_key(request):
        return jsonify({"error": "Unauthorized"}), 401

    url = request.args.get('url')
    if not url:
        return jsonify({"error": "❌ Please provide ?url=<YouTube URL>"}), 400

    file_id = str(uuid.uuid4())
    output_path = os.path.join(DOWNLOAD_DIR, f"{file_id}.mp4")

    logging.info(f"Downloading video for: {url}")

    result = subprocess.run(['yt-dlp', '-f', 'bestvideo+bestaudio', '-o', output_path, url],
                            capture_output=True, text=True)

    if result.returncode != 0:
        logging.error(result.stderr)
        return jsonify({"error": result.stderr}), 500

    delete_file_later(output_path)
    return send_file(output_path, as_attachment=True)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
