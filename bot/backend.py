"""
Harici backend ile iletişim.
MOCK_MODE=true iken gerçek istek atmaz, sahte yanıt döner.
Backend hazır olunca sadece MOCK_MODE=false yapılır — başka değişiklik gerekmez.
"""

import os
import time
import logging
import requests # pyright: ignore[reportMissingModuleSource]

logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
MOCK_MODE = os.getenv("MOCK_MODE", "true").lower() == "true"

# logo.jpg, app.py ile aynı dizinde olmalı
_MOCK_LOGO_PATH = os.path.join(os.path.dirname(__file__), "..", "logo.jpg")

_MOCK_REGISTERED_NUMBERS = {}  # Mock modda kullanılmaz — hepsi kayıtlı sayılır


# ── Kayıt kontrolü ────────────────────────────────────────────────────────────
def check_user_registered(phone: str) -> bool:
    if MOCK_MODE:
        logger.info(f"[MOCK] check_user_registered({phone}) → True")
        return True

    try:
        r = requests.get(
            f"{BACKEND_URL}/check-user",
            params={"phone": phone},
            timeout=5,
        )
        return r.status_code == 200
    except Exception as e:
        logger.error(f"Kayıt kontrolü hatası: {e}")
        return False


# ── Görsel üretme isteği ──────────────────────────────────────────────────────
def generate_images(
    image_bytes: bytes,
    icerik_turu: str,
    foto_adet: int,
    stil: str,
    phone: str,
) -> list[str] | None:
    """
    Dönen değer:
      - Gerçek modda: URL listesi (str)
      - Mock modda: None  →  handler logo.jpg'yi dosya olarak gönderir
    Hata durumunda boş liste döner.
    """
    if MOCK_MODE:
        adet = foto_adet if icerik_turu == "post" else 1
        logger.info(f"[MOCK] generate_images → logo.jpg x{adet} (2s gecikme)")
        time.sleep(2)  # Backend işleme süresini simüle et
        return None  # None = "logo.jpg'yi dosyadan gönder" sinyali

    try:
        r = requests.post(
            f"{BACKEND_URL}/generate",
            data={
                "phone": phone,
                "icerik_turu": icerik_turu,
                "foto_adet": foto_adet,
                "stil": stil,
            },
            files={"image": ("photo.jpg", image_bytes, "image/jpeg")},
            timeout=120,
        )
        r.raise_for_status()
        data = r.json()
        return data.get("urls", [])
    except Exception as e:
        logger.error(f"Backend görsel üretme hatası: {e}")
        return []


def get_mock_logo_path() -> str:
    return os.path.abspath(_MOCK_LOGO_PATH)
