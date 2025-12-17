import os
import re
import time
import threading
import unicodedata
import requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# --- Configuration ---
load_dotenv()
app = Flask(__name__)

VERIFY_TOKEN = "my_secret_bot_key_2025"
WEBHOOK_PATH = "/webhook"

ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "YOUR_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "YOUR_PHONE_NUMBER_ID")
API_URL = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"
MEDIA_API_URL = "https://graph.facebook.com/v24.0"

# --- Instagram Graph API config ---
IG_USER_ID = os.getenv("IG_USER_ID", "")
IG_GRAPH_TOKEN = os.getenv("IG_GRAPH_TOKEN", "")
GRAPH_VER = "v24.0"

# --- Cloudinary config (fastest public hosting) ---
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "")

# --- Per-user state (in-memory) ---
STATE_WAIT_IMAGE = "WAIT_IMAGE"
STATE_WAIT_MAGIC = "WAIT_MAGIC"

user_states = {}  # { from_number: state }
user_states_lock = threading.Lock()

last_image_path = {}  # { from_number: "/path/to/file.jpg" }
last_image_lock = threading.Lock()


# --- Helper Function for Sending Messages ---
def send_whatsapp_message(to_number, payload):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(API_URL, json=payload, headers=headers, timeout=15)
        response.raise_for_status()
        print(f"✅ Message sent to {to_number}. Status: {response.status_code}")
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to send message to {to_number}: {e}")
        print(
            f"Meta API Error Response: {e.response.text if e.response else 'No response'}"
        )
        return None


def send_text(to_number, text):
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": text},
    }
    return send_whatsapp_message(to_number, payload)


# --- Media download (kept) ---
def download_media(media_id, save_path_without_ext):
    # 1) Get temp media URL
    url_request = f"{MEDIA_API_URL}/{media_id}"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}

    media_url_response = requests.get(url_request, headers=headers, timeout=20)
    if media_url_response.status_code != 200:
        print(
            f"❌ Failed to get media URL for ID {media_id}. Status: {media_url_response.status_code}"
        )
        print(f"Body: {media_url_response.text}")
        return None

    media_info = media_url_response.json()
    download_url = media_info.get("url")
    mime_type = media_info.get("mime_type", "application/octet-stream")
    if not download_url:
        print("❌ Download URL not found in media info.")
        return None

    # 2) Download
    download_response = requests.get(download_url, headers=headers, timeout=40)
    if download_response.status_code == 200:
        file_extension = mime_type.split("/")[-1]
        final_filename = f"{save_path_without_ext}.{file_extension}"
        with open(final_filename, "wb") as f:
            f.write(download_response.content)
        print(f"✅ Media downloaded successfully to {final_filename}")
        return final_filename

    print(
        f"❌ Failed to download media from URL. Status: {download_response.status_code}"
    )
    print(f"Body: {download_response.text}")
    return None


# --- Normalization for "tanit / tanıt" ---
def normalize_magic_word(text: str) -> str:
    if not text:
        return ""
    t = unicodedata.normalize("NFKC", text).casefold().strip()
    t = re.sub(r"[\s\W_]+", "", t, flags=re.UNICODE)
    t = t.replace("ı", "i")
    return t


def get_user_dir(from_number: str) -> str:
    dir_name = f"{from_number.replace('+', '')}_data"
    os.makedirs(dir_name, exist_ok=True)
    return dir_name


def log_text(dir_name: str, text: str):
    with open(os.path.join(dir_name, "message_log.txt"), "a", encoding="utf-8") as f:
        f.write(f"[{time.ctime()}] TEXT: {text}\n")


def log_image(dir_name: str, media_id: str, caption: str):
    with open(os.path.join(dir_name, "message_log.txt"), "a", encoding="utf-8") as f:
        f.write(f"[{time.ctime()}] IMAGE: ID={media_id}, Caption={caption}\n")


def get_state(from_number: str) -> str:
    with user_states_lock:
        return user_states.get(from_number, STATE_WAIT_IMAGE)


def set_state(from_number: str, state: str):
    with user_states_lock:
        user_states[from_number] = state


# --- Cloudinary upload -> public HTTPS URL ---
def upload_to_cloudinary(file_path: str) -> str | None:
    if not (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET):
        print("❌ Cloudinary env vars missing.")
        return None

    # Simple signed upload using basic auth style parameters (server-side).
    # Cloudinary supports this upload method via their Upload API. :contentReference[oaicite:8]{index=8}
    upload_url = f"https://api.cloudinary.com/v1_1/{CLOUDINARY_CLOUD_NAME}/image/upload"

    # Cloudinary "signed" upload typically uses an API secret signature for some params.
    # For simplest “works now” approach, we can use the official SDK,
    # but to keep dependencies minimal, we’ll do a basic upload that Cloudinary accepts
    # with api_key + timestamp + signature.
    #
    # NOTE: This requires signing. We’ll implement signature with sha1.
    import hashlib

    timestamp = str(int(time.time()))
    # We only sign parameters we send that require signing.
    # Here we send timestamp only (plus optional folder).
    params_to_sign = f"timestamp={timestamp}{CLOUDINARY_API_SECRET}"
    signature = hashlib.sha1(params_to_sign.encode("utf-8")).hexdigest()

    files = {"file": open(file_path, "rb")}
    data = {
        "api_key": CLOUDINARY_API_KEY,
        "timestamp": timestamp,
        "signature": signature,
        # optional: "folder": "whatsapp_ig_bot"
    }

    try:
        r = requests.post(upload_url, files=files, data=data, timeout=60)
        r.raise_for_status()
        j = r.json()
        return j.get("secure_url")
    except Exception as e:
        print(f"❌ Cloudinary upload failed: {e}")
        try:
            print(getattr(e, "response", None).text)  # may be None
        except Exception:
            pass
        return None
    finally:
        try:
            files["file"].close()
        except Exception:
            pass


def ig_create_container(image_url: str, caption: str) -> str:
    """
    Instagram'da paylaşılacak görsel için bir medya konteyneri oluşturur.
    IG_USER_ID: 17841479640224874 olmalı.
    """
    # API uç noktası (v24.0 sürümü kullanılıyor)
    url = f"https://graph.facebook.com/v24.0/{IG_USER_ID}/media"

    # Token'ı header içinde gönderiyoruz (Parsing hatalarını önlemek için en iyi yöntem)
    headers = {
        "Authorization": f"Bearer {IG_GRAPH_TOKEN}",
        "Content-Type": "application/json",
    }

    # Meta'ya gönderilecek veri paketi
    payload = {"image_url": image_url, "caption": caption}

    try:
        print(f"🚀 Instagram konteyneri oluşturuluyor: {IG_USER_ID}")
        response = requests.post(url, headers=headers, json=payload, timeout=30)

        # Hata varsa detaylarını yazdır
        if response.status_code != 200:
            print(f"❌ Konteyner oluşturma hatası! Statü: {response.status_code}")
            print(f"Hata Detayı: {response.text}")
            response.raise_for_status()  # Hatayı fırlat ki ana döngüde yakalansın

        result = response.json()
        creation_id = result.get("id")
        print(f"✅ Konteyner başarıyla oluşturuldu. ID: {creation_id}")
        return creation_id

    except requests.exceptions.RequestException as e:
        print(f"❌ API isteği sırasında teknik bir hata oluştu: {e}")
        return None


def ig_publish_container(creation_id: str) -> dict:
    url = f"https://graph.facebook.com/{GRAPH_VER}/{IG_USER_ID}/media_publish"
    params = {"access_token": IG_GRAPH_TOKEN}
    data = {"creation_id": creation_id}

    r = requests.post(url, params=params, data=data, timeout=30)
    if r.status_code != 200:
        print("❌ ig_publish_container failed:", r.status_code, r.text)
    r.raise_for_status()
    return r.json()


def publish_last_image_to_instagram(from_number: str, caption: str):
    if not (IG_USER_ID and IG_GRAPH_TOKEN):
        send_text(
            from_number, "Instagram ayarları eksik: IG_USER_ID / IG_GRAPH_TOKEN yok."
        )
        return

    with last_image_lock:
        path = last_image_path.get(from_number)

    if not path or not os.path.exists(path):
        send_text(from_number, "Önce bir fotoğraf göndermelisin 🙂")
        return

    send_text(from_number, "Fotoğrafı yüklüyorum (1/2)...")

    public_url = upload_to_cloudinary(path)
    if not public_url:
        send_text(from_number, "Cloudinary yükleme başarısız oldu. Loglara bak.")
        return

    send_text(from_number, "Instagram post hazırlanıyor (2/2)...")

    try:
        creation_id = ig_create_container(public_url, caption)
        result = ig_publish_container(creation_id)
        send_text(from_number, "✅ Paylaşıldı! Instagram'a post olarak bastım.")
        print("✅ IG publish result:", result)
    except requests.exceptions.RequestException as e:
        err_text = e.response.text if getattr(e, "response", None) else str(e)
        print("❌ IG publish failed:", err_text)
        send_text(from_number, f"❌ Instagram paylaşımı başarısız: {err_text[:300]}")
        return


# --- Core processing per inbound message (runs in thread) ---
def process_incoming_message(message: dict):
    msg_type = message.get("type")
    from_number = message.get("from")
    if not from_number:
        return

    dir_name = get_user_dir(from_number)
    state = get_state(from_number)

    if msg_type == "text":
        text = message.get("text", {}).get("body", "")
        log_text(dir_name, text)
        print(f"📝 Text saved: {text}")

        if state == STATE_WAIT_IMAGE:
            send_text(from_number, "Paylaşmak istediğin fotoğrafı gönder.")
            return

        if state == STATE_WAIT_MAGIC:
            norm = normalize_magic_word(text)
            if norm == "tanit":
                send_text(from_number, "Yaşasın! Sihir başlatılıyor...")
                # Use last received image caption (optional). For now we post with a simple caption:
                # You can also persist caption per-user similarly to last_image_path.
                publish_last_image_to_instagram(from_number, caption="✨")
                set_state(from_number, STATE_WAIT_IMAGE)
                return
            else:
                send_text(from_number, "Sihirli kelimeyi hatırlıyor musun???")
                return

        send_text(from_number, "Paylaşmak istediğin fotoğrafı gönder.")
        return

    elif msg_type == "image":
        media_id = message.get("image", {}).get("id")
        caption = message.get("image", {}).get("caption", "")

        if media_id:
            log_image(dir_name, media_id, caption)
            print(f"🖼️ Image message received. Captured ID: {media_id}")

            saved = download_media(
                media_id, os.path.join(dir_name, f"image_{int(time.time())}")
            )
            if saved:
                with last_image_lock:
                    last_image_path[from_number] = saved

        set_state(from_number, STATE_WAIT_MAGIC)
        send_text(from_number, "Sihirli kelimeyi hatırlıyor musun???")
        return

    else:
        send_text(from_number, "Paylaşmak istediğin fotoğrafı gönder.")
        return


# --- Incoming Message Endpoint ---
@app.route(WEBHOOK_PATH, methods=["POST"])
def receive_message():
    data = request.get_json(silent=True) or {}

    res = jsonify({"status": "ok"})
    res.status_code = 200

    def background_handler(payload):
        try:
            if payload.get("object") != "whatsapp_business_account":
                return

            entry0 = (payload.get("entry") or [{}])[0]
            changes0 = (entry0.get("changes") or [{}])[0]
            value = changes0.get("value") or {}

            messages = value.get("messages") or []
            for msg in messages:
                process_incoming_message(msg)

        except Exception as e:
            print(f"Error processing message payload: {e}")

    threading.Thread(target=background_handler, args=(data,), daemon=True).start()
    return res


@app.route(WEBHOOK_PATH, methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("✅ Webhook verified")
        return challenge, 200  # must return raw challenge
    print("❌ Webhook verification failed")
    return "Forbidden", 403


if __name__ == "__main__":
    # port NOT set/changed here (kept default behavior)
    app.run(debug=True)
