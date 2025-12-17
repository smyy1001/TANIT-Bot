import os
import requests
import threading  # For non-blocking, delayed tasks
import time
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# --- Configuration ---
load_dotenv()
app = Flask(__name__)

VERIFY_TOKEN = "my_secret_bot_key_2025"
WEBHOOK_PATH = "/webhook"

# Load sensitive data from environment variables for security
ACCESS_TOKEN = os.getenv(
    "WHATSAPP_ACCESS_TOKEN", "YOUR_ACCESS_TOKEN"
)  # <-- REPLACE THIS
PHONE_NUMBER_ID = os.getenv(
    "WHATSAPP_PHONE_NUMBER_ID", "YOUR_PHONE_NUMBER_ID"
)  # <-- REPLACE THIS
API_URL = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"
MEDIA_API_URL = "https://graph.facebook.com/v24.0"
# ---------------------


# --- Helper Function for Sending Messages ---
def send_whatsapp_message(to_number, payload):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(API_URL, json=payload, headers=headers)
        response.raise_for_status()  # Raise an exception for bad status codes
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


# The download_media helper is no longer needed for the delayed reply logic,
# but it's kept here for the saving logic you requested previously.
def download_media(media_id, save_path):
    # ... (function remains unchanged)
    # 1. Get the temporary media URL
    url_request = f"{MEDIA_API_URL}/{media_id}"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}

    media_url_response = requests.get(url_request, headers=headers)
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

    # 2. Download the media file
    download_response = requests.get(download_url, headers=headers)
    if download_response.status_code == 200:
        file_extension = mime_type.split("/")[-1]
        final_filename = f"{save_path}.{file_extension}"

        with open(final_filename, "wb") as f:
            f.write(download_response.content)

        print(f"✅ Media downloaded successfully to {final_filename}")
        return final_filename
    else:
        print(
            f"❌ Failed to download media from URL. Status: {download_response.status_code}"
        )
        return None


# --- Delayed Task Function (Revised) ---
# It now accepts the image_id received from the user.
def send_delayed_reply(to_number, delay_minutes, received_media_id=None):
    print(f"⏳ Waiting for {delay_minutes} minute(s) before sending delayed message...")
    time.sleep(delay_minutes * 60)  # THIS IS SAFE inside a thread

    # --- Determine Payload ---
    if received_media_id:
        print(f"🖼️ Re-sending received image (ID: {received_media_id})")

        # NOTE: We use the ID directly from the incoming message for the outgoing reply.
        # This is allowed because media IDs from webhooks are stored on Meta's servers
        # and can be reused in outgoing messages for a period (usually up to 30 days).

        delayed_payload = {
            "messaging_product": "whatsapp",
            "to": to_number,
            "type": "image",
            "image": {
                "id": received_media_id,
                "caption": "Anne bitti!",  # Turkish: "Mom, it's done!"
            },
        }
    else:
        print("💬 Sending text reply because no image was received.")
        delayed_payload = {
            "messaging_product": "whatsapp",
            "to": to_number,
            "type": "text",
            "text": {"body": "Anne bitti!"},
        }

    send_whatsapp_message(to_number, delayed_payload)


# 2. Incoming Message Endpoint (Handles POST requests from Meta)
@app.route(WEBHOOK_PATH, methods=["POST"])
def receive_message():
    data = request.get_json()

    # ACKNOWLEDGE IMMEDIATELY (Requirement for not timing out)
    res = jsonify({"status": "ok"})
    res.status_code = 200

    # Variable to store the ID for the delayed reply
    delayed_media_id = None

    if data and data.get("object") == "whatsapp_business_account":
        try:
            message_value = data["entry"][0]["changes"][0]["value"]
            if "messages" in message_value:
                message = message_value["messages"][0]
                from_number = message["from"]

                # Format directory path: phone_number_data (for previous saving logic)
                dir_name = f"{from_number.replace('+', '')}_data"
                os.makedirs(dir_name, exist_ok=True)

                # --- 1. Save Message and Capture Media ID ---

                # A. Handle Text Message
                if message["type"] == "text":
                    text = message["text"]["body"]
                    with open(
                        os.path.join(dir_name, "message_log.txt"), "a", encoding="utf-8"
                    ) as f:
                        f.write(f"[{time.ctime()}] TEXT: {text}\n")
                    print(f"📝 Text saved: {text}")

                # B. Handle Image Message
                elif message["type"] == "image":
                    # Capture the media ID for the delayed reply
                    delayed_media_id = message["image"]["id"]
                    caption = message["image"].get("caption", "(No Caption)")

                    # Log message
                    with open(
                        os.path.join(dir_name, "message_log.txt"), "a", encoding="utf-8"
                    ) as f:
                        f.write(
                            f"[{time.ctime()}] IMAGE: ID={delayed_media_id}, Caption={caption}\n"
                        )
                    print(f"🖼️ Image message received. Captured ID: {delayed_media_id}")

                    # Download the image (Kept for file-saving requirement)
                    download_media(
                        delayed_media_id,
                        os.path.join(dir_name, f"image_{int(time.time())}"),
                    )

                # --- 2. Immediate Reply ---
                immediate_payload = {
                    "messaging_product": "whatsapp",
                    "to": from_number,
                    "type": "text",
                    "text": {
                        "body": "İşleminiz başlamıştır. 10-30 dk içerisinde tamamlanacaktır."
                    },
                }
                send_whatsapp_message(from_number, immediate_payload)

                # --- 3. Delayed Reply (Starts New Thread) ---
                # Pass the captured media ID (or None if a text message was received)
                delay_thread = threading.Thread(
                    target=send_delayed_reply,
                    args=(
                        from_number,
                        0.5,
                        delayed_media_id,
                    ),  # Using 1 minute for fast testing
                )
                delay_thread.start()

        except Exception as e:
            print(f"Error processing message payload: {e}")

    return res


if __name__ == "__main__":
    app.run(debug=True)
