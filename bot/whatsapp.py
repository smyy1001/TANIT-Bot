"""
WhatsApp Cloud API ile tüm iletişim bu modülden geçer.
Fonksiyonlar saf (side-effect = HTTP isteği), test edilebilir.
"""

import os
import logging
import requests

logger = logging.getLogger(__name__)

ACCESS_TOKEN = os.getenv(
    "WHATSAPP_ACCESS_TOKEN",
    "EAAU2ZAjprABwBRIkGSUEBYl551lSoEhRJO0ZA4dCpZAKPb3hfIMlRDrSWK5SObRSFPCjNg32oVeZB9ViO18qcqqo18whlqN7plvd4fRU0RlspSx9DcrfJYhuyqX5zFFg3GJtQlj98JUVGRBLRiZAhZAk81vflLmgRItoRYL5r2b5y9p0UbCJcWnQTZCELZAj5wZDZD",
)
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "1102047369655221")

API_URL          = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"
MEDIA_API_URL    = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/media"

_HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json",
}


def _post(payload: dict) -> dict:
    """Tüm mesaj gönderme isteklerinin ortak çıkış noktası."""
    try:
        r = requests.post(API_URL, json=payload, headers=_HEADERS, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error(f"WhatsApp API hatası: {e}")
        return {}


# ── Metin ────────────────────────────────────────────────────────────────────
def send_text(to: str, text: str):
    _post({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    })


# ── 2-3 butonlu interactive mesaj ────────────────────────────────────────────
def send_buttons(to: str, body: str, buttons: list[tuple[str, str]]):
    """
    buttons: [(id, başlık), ...]  — maksimum 3 adet
    Örnek: [("btn_post", "Post"), ("btn_reels", "Reels")]
    """
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body},
            "action": {
                "buttons": [
                    {"type": "reply", "reply": {"id": bid, "title": title}}
                    for bid, title in buttons[:3]
                ]
            },
        },
    }
    _post(payload)


# ── Kaydırmalı liste menü (3+ seçenek) ───────────────────────────────────────
def send_list(to: str, body: str, button_label: str, rows: list[tuple[str, str, str]]):
    """
    rows: [(id, başlık, açıklama), ...]  — maksimum 10 adet
    Örnek: [("1", "1 Fotoğraf", "Tek görsel"), ...]
    """
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": body},
            "action": {
                "button": button_label,
                "sections": [
                    {
                        "rows": [
                            {"id": rid, "title": title, "description": desc}
                            for rid, title, desc in rows
                        ]
                    }
                ],
            },
        },
    }
    _post(payload)


# ── Görsel gönder (URL'den) ───────────────────────────────────────────────────
def send_image_url(to: str, url: str, caption: str = ""):
    """Backend'den dönen direkt URL ile görsel gönder."""
    _post({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "image",
        "image": {"link": url, "caption": caption},
    })


# ── Görsel gönder (yerel dosyadan) ───────────────────────────────────────────
def send_image_file(to: str, path: str, caption: str = "") -> bool:
    """Yerel dosyayı önce Media API'ye yükle, sonra gönder."""
    try:
        with open(path, "rb") as f:
            r = requests.post(
                MEDIA_API_URL,
                headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
                files={
                    "file": (os.path.basename(path), f, "image/jpeg"),
                    "messaging_product": (None, "whatsapp"),
                },
                timeout=30,
            )
        media_id = r.json().get("id")
        if not media_id:
            return False
        _post({
            "messaging_product": "whatsapp",
            "to": to,
            "type": "image",
            "image": {"id": media_id, "caption": caption},
        })
        return True
    except Exception as e:
        logger.error(f"Görsel yükleme hatası: {e}")
        return False


# ── WhatsApp'tan gelen görseli indir ─────────────────────────────────────────
def download_image(media_id: str) -> bytes | None:
    """Kullanıcının gönderdiği görseli byte olarak indir."""
    try:
        meta = requests.get(
            f"https://graph.facebook.com/v24.0/{media_id}",
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            timeout=10,
        ).json()
        img = requests.get(
            meta["url"],
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            timeout=30,
        )
        return img.content
    except Exception as e:
        logger.error(f"Görsel indirme hatası: {e}")
        return None
