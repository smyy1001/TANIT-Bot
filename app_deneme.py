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

# --- Per-user state (in-memory) ---
STATE_WAIT_IMAGE = "WAIT_IMAGE"
STATE_WAIT_MAGIC = "WAIT_MAGIC"

user_states = {}  # { from_number: state }
user_states_lock = threading.Lock()


# --- Helper Function for Sending Messages ---
def send_whatsapp_message(to_number, payload):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(API_URL, json=payload, headers=headers, timeout=15)
        response.raise_for_status()
        print(
            f"✅ Message sent successfully to {to_number}. Status: {response.status_code}"
        )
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
    return None


# --- Normalization for "tanit / tanıt" ---
def normalize_magic_word(text: str) -> str:
    if not text:
        return ""
    # unicode normalize + casefold
    t = unicodedata.normalize("NFKC", text).casefold().strip()
    # remove whitespace and common punctuation
    t = re.sub(r"[\s\W_]+", "", t, flags=re.UNICODE)
    # handle Turkish dotless i: "tanıt" -> "tanit"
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

        # Behavior based on state
        if state == STATE_WAIT_IMAGE:
            send_text(from_number, "Paylaşmak istediğin fotoğrafı gönder.")
            return

        if state == STATE_WAIT_MAGIC:
            norm = normalize_magic_word(text)
            if norm == "tanit":
                send_text(from_number, "Yaşasın! Sihir başlatılıyor...")
                # İstersen burada state'i resetleyebilirsin:
                set_state(from_number, STATE_WAIT_IMAGE)
                return
            else:
                # İstenmedi ama kullanıcı farklı bir şey yazarsa tekrar soralım:
                send_text(from_number, "Sihirli kelimeyi hatırlıyor musun???")
                return

        # fallback
        send_text(from_number, "Paylaşmak istediğin fotoğrafı gönder.")
        return

    elif msg_type == "image":
        media_id = message.get("image", {}).get("id")
        caption = message.get("image", {}).get("caption", "(No Caption)")

        if media_id:
            log_image(dir_name, media_id, caption)
            print(f"🖼️ Image message received. Captured ID: {media_id}")

            # Download & save (kept)
            download_media(
                media_id, os.path.join(dir_name, f"image_{int(time.time())}")
            )

        # Update state and reply
        set_state(from_number, STATE_WAIT_MAGIC)
        send_text(from_number, "Sihirli  kelimeyi hatırlıyor musun???")
        return

    else:
        # Other message types: keep logging minimally if you want
        # For now: treat as "no image"
        send_text(from_number, "Paylaşmak istediğin fotoğrafı gönder.")
        return


# --- Incoming Message Endpoint ---
@app.route(WEBHOOK_PATH, methods=["POST"])
def receive_message():
    data = request.get_json(silent=True) or {}

    # ACK immediately to avoid timeout
    res = jsonify({"status": "ok"})
    res.status_code = 200

    # Process in background thread (so media download won't block Meta)
    def background_handler(payload):
        try:
            if payload.get("object") != "whatsapp_business_account":
                return

            entry0 = (payload.get("entry") or [{}])[0]
            changes0 = (entry0.get("changes") or [{}])[0]
            value = changes0.get("value") or {}

            # Only handle inbound messages
            messages = value.get("messages") or []
            for msg in messages:
                process_incoming_message(msg)

        except Exception as e:
            print(f"Error processing message payload: {e}")

    threading.Thread(target=background_handler, args=(data,), daemon=True).start()
    return res


if __name__ == "__main__":
    app.run(debug=True)
