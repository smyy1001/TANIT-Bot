"""
WhatsApp Cloud API ile tüm iletişim bu modülden geçer.
Fonksiyonlar saf (side-effect = HTTP isteği), test edilebilir.
"""

import os
import logging
import requests

logger = logging.getLogger(__name__)

ACCESS_TOKEN     = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID  = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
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


# ── Görsel gönder (URL'den — bytes olarak indirir, Media API ile yükler) ──────
def send_image_url(to: str, url: str, caption: str = ""):
    """URL'den görseli indir ve WhatsApp Media API aracılığıyla gönder.

    WhatsApp'ın kendi sunucuları localhost URL'lerine erişemeyeceğinden,
    görseli önce yerel olarak indirip Media API'ye yüklüyoruz.
    """
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        image_bytes = r.content
        content_type = r.headers.get("Content-Type", "image/jpeg").split(";")[0].strip()
    except Exception as e:
        logger.error(f"Görsel URL'den indirilemedi ({url}): {e}")
        return

    _send_image_bytes(to, image_bytes, content_type, caption)


def _send_image_bytes(to: str, image_bytes: bytes, content_type: str = "image/jpeg", caption: str = ""):
    """Ham görsel byte'larını WhatsApp Media API'ye yükle ve gönder."""
    ext_map = {"image/jpeg": "photo.jpg", "image/png": "photo.png", "image/webp": "photo.webp"}
    filename = ext_map.get(content_type, "photo.jpg")
    try:
        r = requests.post(
            MEDIA_API_URL,
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            files={
                "file": (filename, image_bytes, content_type),
                "messaging_product": (None, "whatsapp"),
            },
            timeout=30,
        )
        r.raise_for_status()
        media_id = r.json().get("id")
        if not media_id:
            logger.error(f"Media API'den media_id alınamadı: {r.text}")
            return
    except Exception as e:
        logger.error(f"Görsel Media API'ye yüklenemedi: {e}")
        return

    _post({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "image",
        "image": {"id": media_id, "caption": caption},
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
def download_image(media_id: str, retries: int = 2) -> bytes | None:
    """Kullanıcının gönderdiği görseli byte olarak indir. Hata durumunda retry yapar."""
    for attempt in range(1, retries + 1):
        try:
            meta = requests.get(
                f"https://graph.facebook.com/v24.0/{media_id}",
                headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
                timeout=30,
            ).json()
            img = requests.get(
                meta["url"],
                headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
                timeout=60,
            )
            return img.content
        except Exception as e:
            logger.warning(f"Görsel indirme hatası (deneme {attempt}/{retries}): {e}")
    logger.error(f"Görsel indirilemedi: {media_id}")
    return None