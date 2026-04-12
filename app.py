"""
WhatsApp Bot - Ana uygulama
Çalıştırmak için: python app.py
"""

import logging
import sys
import threading

from flask import Flask, request, jsonify
from dotenv import load_dotenv

from bot.handlers import handle_message

load_dotenv()

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ── Flask ─────────────────────────────────────────────────────────────────────
app = Flask(__name__)

VERIFY_TOKEN = "my_secret_bot_key_2026"
WEBHOOK_PATH = "/webhook"


@app.route(WEBHOOK_PATH, methods=["GET"])
def verify():
    """Meta webhook doğrulaması."""
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        logger.info("Webhook doğrulandı.")
        return request.args.get("hub.challenge"), 200
    return "Forbidden", 403


@app.route(WEBHOOK_PATH, methods=["POST"])
def webhook():
    """Gelen her WhatsApp mesajını arka planda işle."""
    data = request.get_json(silent=True) or {}

    def process():
        try:
            value = data["entry"][0]["changes"][0]["value"]

            # Statüs güncellemelerini (delivered, read) yoksay
            if "statuses" in value and "messages" not in value:
                return

            for msg in value.get("messages", []):
                handle_message(msg)

        except (KeyError, IndexError) as e:
            logger.warning(f"Beklenmeyen webhook yapısı: {e}")
        except Exception as e:
            logger.error(f"Webhook işleme hatası: {e}", exc_info=True)

    threading.Thread(target=process, daemon=True).start()
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    logger.info("Bot başlatılıyor... (MOCK_MODE aktif)")
    app.run(port=5000, debug=False)
