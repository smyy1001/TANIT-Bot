"""
Harici backend ile iletişim.
MOCK_MODE=true iken gerçek istek atmaz, sahte yanıt döner.
Backend hazır olunca sadece MOCK_MODE=false yapılır — başka değişiklik gerekmez.
"""

import os
import time
import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
MOCK_MODE = os.getenv("MOCK_MODE", "true").lower() == "true"
MOCK_KATEGORI = os.getenv("MOCK_KATEGORI")

# logo.jpg, app.py ile aynı dizinde olmalı
_MOCK_LOGO_PATH = os.path.join(os.path.dirname(__file__), "..", "logo.jpg")

_MOCK_REGISTERED_NUMBERS = {}  # Mock modda kullanılmaz — hepsi kayıtlı sayılır


# ── Kayıt kontrolü ────────────────────────────────────────────────────────────
def check_user_by_phone(phone: str) -> Optional[dict]:
    """
    Kullanıcının telefon numarası ile kayıtlı olup olmadığını kontrol eder.
    Şu an veritabanında telefon kolonu olmadığı için TODO olarak beklemektedir.
    """
    if MOCK_MODE:
        # Mock modda telefon kontrolü her zaman başarısız dönsün (email akışını görelim)
        return None

    try:
        # Backend'de telefon kolonu eklendiğinde bu endpoint çalışmaya başlayacak.
        # Şu an 404 döneceği için email sorma akışı tetiklenecektir.
        r = requests.get(
            f"{BACKEND_URL}/api/users/check-phone", params={"phone": phone}, timeout=5
        )
        if r.status_code == 200:
            data = r.json()
            return {
                "kategori": data.get("kategori", "giyim"),
                "company_industry": data.get("company_industry"),
            }
        return None
    except Exception as e:
        logger.error(f"Telefon kontrolü hatası: {e}")
        return None


def check_user_by_email(email: str) -> Optional[dict]:
    """
    Kullanıcının email ile kayıtlı olup olmadığını ve kategorisini döner.
    Dönen değer: "giyim" | "cafe_restoran" | None (kayıtsız)
    Mock modda MOCK_KATEGORI env değişkenine göre davranır.
    """
    if MOCK_MODE:
        logger.info(f"[MOCK] check_user_by_email({email}) → {MOCK_KATEGORI}")
        return {"kategori": MOCK_KATEGORI, "company_industry": "Mock Industry"}

    try:
        # Not: Backend tarafında email ile kontrol endpointi hazırlanmalıdır.
        r = requests.get(
            f"{BACKEND_URL}/api/users/check",
            params={"email": email},
            timeout=5,
        )
        if r.status_code == 200:
            data = r.json()
            return {
                "kategori": data.get("kategori", "giyim"),
                "company_industry": data.get("company_industry"),
            }
        return None
    except Exception as e:
        logger.error(f"Kayıt kontrolü hatası: {e}")
        return None


# ── Görsel üretme isteği ──────────────────────────────────────────────────────
def generate_images(
    image_bytes: bytes,
    icerik_turu: str,
    foto_adet: int,
    stil: str,
    phone: str,
    cinsiyet: str = None,
    yas_grubu: str = None,
    model_kullanim: str = None,
    cekim_tipi: str = None,
    cafe_konu: str = None,
    cafe_ortam: str = None,
    cafe_isik: str = None,
    cafe_ton: str = None,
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
                "cinsiyet": cinsiyet or "",
                "yas_grubu": yas_grubu or "",
                "model_kullanim": model_kullanim or "",
                "cekim_tipi": cekim_tipi or "",
                "cafe_konu": cafe_konu or "",
                "cafe_ortam": cafe_ortam or "",
                "cafe_isik": cafe_isik or "",
                "cafe_ton": cafe_ton or "",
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


# ── Açıklama (caption) üretme ─────────────────────────────────────────────────
def generate_caption(phone: str, icerik_turu: str) -> str | None:
    """
    Backend'den AI üretimi açıklama ister.
    Mock modda örnek bir açıklama döner.
    Hata durumunda None döner.
    """
    if MOCK_MODE:
        logger.info(f"[MOCK] generate_caption({icerik_turu})")
        time.sleep(1)
        return (
            "✨ Yeni sezon, yeni başlangıçlar. "
            "Tarzını yansıt, farkını göster. 🖤\n"
            "#moda #yenisezon #stil #fashion #ootd"
        )

    try:
        r = requests.post(
            f"{BACKEND_URL}/caption",
            json={"phone": phone, "icerik_turu": icerik_turu},
            timeout=30,
        )
        r.raise_for_status()
        return r.json().get("caption")
    except Exception as e:
        logger.error(f"Caption üretme hatası: {e}")
        return None


# ── Yayına Gönder ─────────────────────────────────────────────────────────────
def publish_content(phone: str, caption: str, image_urls: list[str]) -> bool:
    """
    Finalize and publish the content to Instagram via backend.
    Returns True on success.
    """
    if MOCK_MODE:
        logger.info(f"[MOCK] publish_content for {phone}")
        time.sleep(1)
        return True

    try:
        r = requests.post(
            f"{BACKEND_URL}/publish",
            json={
                "phone": phone,
                "caption": caption,
                "image_urls": image_urls,
            },
            timeout=30,
        )
        r.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Publishing error: {e}")
        return False
