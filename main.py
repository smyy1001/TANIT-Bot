import os
import time
import threading
import requests
import subprocess
import shutil
import glob
import hashlib
import logging
import sys
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from PIL import Image

# =========================
# YAPILANDIRMA
# =========================

load_dotenv()
app = Flask(__name__)

VERIFY_TOKEN = "my_secret_bot_key_2025"
WEBHOOK_PATH = "/webhook"

ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
API_URL = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"
MEDIA_API_URL = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/media"
DOWNLOAD_API_URL = "https://graph.facebook.com/v24.0"

IG_USER_ID = os.getenv("IG_USER_ID")
IG_GRAPH_TOKEN = os.getenv("IG_GRAPH_TOKEN")
GRAPH_VER = "v24.0"

CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")

STATE_WAIT_IMAGE = "WAIT_IMAGE"
STATE_WAIT_APPROVAL = "WAIT_APPROVAL"

user_states = {}
state_lock = threading.Lock()

# Global Klasörleri Hazırla
os.makedirs("images", exist_ok=True)
os.makedirs("output", exist_ok=True)
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# =========================
# YARDIMCI FONKSİYONLAR
# =========================


def clear_global_dirs():
    """Yeni bir işlem başlamadan önce global klasörleri temizler."""
    for folder in ["images", "output"]:
        for filename in os.listdir(folder):
            file_path = os.path.join(folder, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                logger.error(f"Temizlik hatası ({file_path}): {e}")


def compress_image(path, max_size_mb=4.8):
    file_size = os.path.getsize(path) / (1024 * 1024)
    if file_size <= max_size_mb:
        return path

    img = Image.open(path)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.save(path, "JPEG", quality=85, optimize=True)
    return path


def get_state(phone):
    with state_lock:
        return user_states.get(phone, STATE_WAIT_IMAGE)


def set_state(phone, state):
    with state_lock:
        user_states[phone] = state


# =========================
# WHATSAPP ETKİLEŞİM
# =========================


def send_text(to, text):
    requests.post(
        API_URL,
        json={
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        },
        headers={
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json",
        },
    )


def send_interactive_buttons(to, body_text):
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body_text},
            "action": {
                "buttons": [
                    {"type": "reply", "reply": {"id": "btn_share", "title": "Paylaş"}},
                    {"type": "reply", "reply": {"id": "btn_cancel", "title": "İptal"}},
                ]
            },
        },
    }
    requests.post(
        API_URL,
        json=payload,
        headers={
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json",
        },
    )


def upload_and_send_image(to, path):
    safe_path = compress_image(path)
    with open(safe_path, "rb") as f:
        r = requests.post(
            MEDIA_API_URL,
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            files={
                "file": (os.path.basename(safe_path), f, "image/jpeg"),
                "messaging_product": (None, "whatsapp"),
            },
        )
    data = r.json()
    if "id" in data:
        requests.post(
            API_URL,
            json={
                "messaging_product": "whatsapp",
                "to": to,
                "type": "image",
                "image": {"id": data["id"]},
            },
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
        )
        return True
    return False


# =========================
# İŞLEM SÜREÇLERİ
# =========================


def run_query_script():
    """Global output dizinini kullanarak scripti çalıştırır."""
    log_path = "logs/query.log"
    logger.info("--- [BAŞLATILIYOR] 4-query.py ---")

    with open(log_path, "a") as f:
        proc = subprocess.Popen(
            ["python3", "4-query.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        for line in proc.stdout:
            print(f"   [4-query LOG]: {line.strip()}")
            f.write(line)
            f.flush()
        proc.wait()

    return proc.returncode == 0


def publish_to_ig(phone, images):
    caption_path = "output/caption.txt"
    caption = "✨"
    if os.path.exists(caption_path):
        with open(caption_path, "r", encoding="utf-8") as f:
            caption = f.read().strip() or "✨"

    try:
        if len(images) == 1:
            url = upload_to_cloudinary(images[0])
            res = requests.post(
                f"https://graph.facebook.com/{GRAPH_VER}/{IG_USER_ID}/media",
                json={
                    "image_url": url,
                    "caption": caption,
                    "access_token": IG_GRAPH_TOKEN,
                },
            ).json()
            container_id = res.get("id")
        else:
            item_ids = []
            for img in images:
                url = upload_to_cloudinary(img)
                item_res = requests.post(
                    f"https://graph.facebook.com/{GRAPH_VER}/{IG_USER_ID}/media",
                    json={
                        "image_url": url,
                        "is_carousel_item": True,
                        "access_token": IG_GRAPH_TOKEN,
                    },
                ).json()
                if "id" in item_res:
                    item_ids.append(item_res["id"])

            container_res = requests.post(
                f"https://graph.facebook.com/{GRAPH_VER}/{IG_USER_ID}/media",
                json={
                    "media_type": "CAROUSEL",
                    "children": item_ids,
                    "caption": caption,
                    "access_token": IG_GRAPH_TOKEN,
                },
            ).json()
            container_id = container_res.get("id")

        if container_id:
            requests.post(
                f"https://graph.facebook.com/{GRAPH_VER}/{IG_USER_ID}/media_publish",
                json={"creation_id": container_id, "access_token": IG_GRAPH_TOKEN},
            )
            send_text(phone, "✅ Instagram paylaşımı tamamlandı!")
        else:
            send_text(phone, "❌ Paylaşım için içerik oluşturulamadı.")
    except Exception as e:
        logger.error(f"IG Hatası: {e}")
        send_text(phone, f"❌ Paylaşım sırasında hata: {e}")


def upload_to_cloudinary(path):
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"timestamp={ts}{CLOUDINARY_API_SECRET}".encode()).hexdigest()
    try:
        with open(path, "rb") as f:
            r = requests.post(
                f"https://api.cloudinary.com/v1_1/{CLOUDINARY_CLOUD_NAME}/image/upload",
                data={"api_key": CLOUDINARY_API_KEY, "timestamp": ts, "signature": sig},
                files={"file": f},
            )
        return r.json().get("secure_url")
    except Exception as e:
        logger.error(f"Cloudinary Hatası: {e}")
        return None


# =========================
# ANA MESAJ İŞLEMCİSİ
# =========================


def process_message(msg):
    phone = msg["from"]
    msg_type = msg.get("type")
    state = get_state(phone)

    if msg_type == "image":
        # Temizlik: Önceki dosyaları sil
        clear_global_dirs()

        send_text(phone, "Görsel alındı, yapay zeka çalışıyor... ⏳")

        # İndir ve images/test.jpeg olarak kaydet
        meta = requests.get(
            f"{DOWNLOAD_API_URL}/{msg['image']['id']}",
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
        ).json()
        img_data = requests.get(
            meta["url"], headers={"Authorization": f"Bearer {ACCESS_TOKEN}"}
        ).content

        with open("images/test.jpeg", "wb") as f:
            f.write(img_data)

        # 4-query Çalıştır
        if run_query_script():
            output_files = sorted(
                [
                    p
                    for p in glob.glob("output/*.*")
                    if p.lower().endswith((".png", ".jpg", ".jpeg"))
                ]
            )

            if not output_files:
                send_text(phone, "❌ Görsel üretilemedi.")
                return

            for f in output_files:
                upload_and_send_image(phone, f)

            send_interactive_buttons(
                phone, "Görseller hazır! 👆\nInstagram'da paylaşmak ister misin?"
            )
            set_state(phone, STATE_WAIT_APPROVAL)
        else:
            send_text(phone, "❌ İşlem sırasında bir hata oluştu.")

    elif msg_type == "interactive":
        selection = msg["interactive"]["button_reply"]["id"]
        if state == STATE_WAIT_APPROVAL:
            if selection == "btn_share":
                images = sorted(
                    [
                        p
                        for p in glob.glob("output/*.*")
                        if p.lower().endswith((".png", ".jpg", ".jpeg"))
                    ]
                )
                send_text(phone, "Instagram'a yükleniyor... ⏳")
                publish_to_ig(phone, images)
            else:
                send_text(phone, "İptal edildi. İyi günler 🌸")
            set_state(phone, STATE_WAIT_IMAGE)

    elif msg_type == "text":
        send_text(phone, "Lütfen yeni bir işlem için fotoğraf gönderin. 📷")


# =========================
# FLASK YOLLARI
# =========================


@app.route(WEBHOOK_PATH, methods=["POST"])
def webhook():
    data = request.get_json(silent=True) or {}

    def bg():
        try:
            val = data["entry"][0]["changes"][0]["value"]
            for m in val.get("messages", []):
                process_message(m)
        except Exception as e:
            logger.error(f"Webhook hatası: {e}")

    threading.Thread(target=bg, daemon=True).start()
    return jsonify({"status": "ok"}), 200


@app.route(WEBHOOK_PATH, methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge"), 200
    return "Forbidden", 403


if __name__ == "__main__":
    app.run(port=5000, debug=False)
