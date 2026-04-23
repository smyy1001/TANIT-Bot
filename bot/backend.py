"""
Harici backend ile iletişim.
Tüm çağrılar gerçek backend endpointlerine gider.
Bot token, check_user_by_phone / check_user_by_email'den alınır ve
sonraki tüm çağrılarda kullanılır.

Görsel URL'leri: backend presigned URL döner. Eğer bir URL "minio://"
ile başlıyorsa doğrudan Minio'dan presigned URL üretilir.
"""

import logging
import os
import time
from datetime import timedelta

import requests
from minio import Minio

logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Minio bağlantı bilgileri (wp_bot/.env'den okunur)
_MINIO_ENDPOINT  = os.getenv("MINIO_ENDPOINT",   "localhost:9000")
_MINIO_ACCESS    = os.getenv("MINIO_ACCESS_KEY",  "minioadmin")
_MINIO_SECRET    = os.getenv("MINIO_SECRET_KEY",  "minioadmin")
_MINIO_BUCKET    = os.getenv("MINIO_BUCKET",      "tanit-media")
_MINIO_USE_SSL   = os.getenv("MINIO_USE_SSL", "false").lower() == "true"
_PRESIGN_SECONDS = 3600  # 1 saat


def _minio_client() -> Minio:
    return Minio(
        _MINIO_ENDPOINT,
        access_key=_MINIO_ACCESS,
        secret_key=_MINIO_SECRET,
        secure=_MINIO_USE_SSL,
    )


def _resolve_url(raw_url: str) -> str:
    """'minio://bucket/key' formatını presigned HTTP URL'ye çevirir."""
    if not raw_url.startswith("minio://"):
        return raw_url
    try:
        path = raw_url[len("minio://"):]
        bucket, _, key = path.partition("/")
        client = _minio_client()
        url = client.presigned_get_object(
            bucket, key, expires=timedelta(seconds=_PRESIGN_SECONDS)
        )
        return url
    except Exception as e:
        logger.error(f"Minio presigned URL hatası ({raw_url}): {e}")
        return raw_url


# ── Kayıt kontrolü ────────────────────────────────────────────────────────────

def check_user_by_phone(phone: str) -> dict | None:
    try:
        r = requests.get(
            f"{BACKEND_URL}/api/users/check-phone",
            params={"phone": phone},
            timeout=5,
        )
        if r.status_code == 200:
            data = r.json()
            return {
                "kategori":         data.get("kategori", "giyim"),
                "company_industry": data.get("company_industry"),
                "bot_token":        data.get("bot_token"),
            }
        return None
    except Exception as e:
        logger.error(f"Telefon kontrolü hatası: {e}")
        return None


def check_user_by_email(email: str) -> dict | None:
    try:
        r = requests.get(
            f"{BACKEND_URL}/api/users/check",
            params={"email": email},
            timeout=5,
        )
        if r.status_code == 200:
            data = r.json()
            return {
                "kategori":         data.get("kategori", "giyim"),
                "company_industry": data.get("company_industry"),
                "bot_token":        data.get("bot_token"),
            }
        return None
    except Exception as e:
        logger.error(f"Kayıt kontrolü hatası: {e}")
        return None


# ── Hesap özeti ───────────────────────────────────────────────────────────────

def get_summary(bot_token: str) -> dict | None:
    try:
        r = requests.get(
            f"{BACKEND_URL}/api/bot/summary",
            headers={"Authorization": f"Bearer {bot_token}"},
            timeout=10,
        )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error(f"Summary hatası: {e}")
        return None


# ── Caption üretme ────────────────────────────────────────────────────────────

def generate_caption(
    bot_token: str,
    cinsiyet: str | None = None,
    yas_grubu: str | None = None,
    user_prompt: str | None = None,
) -> str | None:
    """Backend'den AI üretimi açıklama ister."""
    try:
        r = requests.post(
            f"{BACKEND_URL}/api/bot/caption",
            json={
                "cinsiyet":    cinsiyet,
                "yas_grubu":   yas_grubu,
                "user_prompt": user_prompt,
            },
            headers={"Authorization": f"Bearer {bot_token}"},
            timeout=30,
        )
        r.raise_for_status()
        return r.json().get("caption")
    except Exception as e:
        logger.error(f"Caption üretme hatası: {e}")
        return None


# ── Görsel üretme ─────────────────────────────────────────────────────────────

_GENERATE_POLL_INTERVAL = 5    # saniye
_GENERATE_TIMEOUT       = 180  # saniye


def generate_images(
    bot_token: str,
    image_bytes: bytes,
    enhancement: str = "none",   # "none" | "tryon"
    cinsiyet: str | None = None,
    yas_grubu: str | None = None,
    user_prompt: str | None = None,
    post_types: list[str] | None = None,
) -> tuple[list[str], str | None]:
    """
    Görselleri backend'de üretir.

    1. POST /api/bot/generate ile işi başlatır.
    2. GET /api/bot/generate/{job_id} ile polling yapar (5s aralıkla, maks 180s).
    3. COMPLETED olunca URL listesini resolve eder ve (urls, job_id) döner.
       FAILED veya timeout'ta ([], None) döner.

    URL resolution: backend presigned URL verirse doğrudan kullanılır;
    "minio://..." formatındaysa Minio'dan presigned URL üretilir.
    """
    headers = {"Authorization": f"Bearer {bot_token}"}

    # 1. İşi başlat
    try:
        form_data = {
            "enhancement": enhancement,
            "cinsiyet":    cinsiyet or "",
            "yas_grubu":   yas_grubu or "",
            "user_prompt": user_prompt or "",
        }
        if post_types:
            form_data["post_types"] = ",".join(post_types)
        r = requests.post(
            f"{BACKEND_URL}/api/bot/generate",
            data=form_data,
            files={"image": ("photo.jpg", image_bytes, "image/jpeg")},
            headers=headers,
            timeout=30,
        )
        r.raise_for_status()
        job_id = r.json().get("job_id")
        if not job_id:
            logger.error("generate_images: backend job_id dönmedi")
            return [], None
        logger.info(f"generate_images: iş başlatıldı job_id={job_id}")
    except Exception as e:
        logger.error(f"generate_images başlatma hatası: {e}")
        return [], None

    # 2. Polling
    deadline = time.time() + _GENERATE_TIMEOUT
    while time.time() < deadline:
        time.sleep(_GENERATE_POLL_INTERVAL)
        try:
            poll = requests.get(
                f"{BACKEND_URL}/api/bot/generate/{job_id}",
                headers=headers,
                timeout=10,
            )
            poll.raise_for_status()
            data = poll.json()
            job_status = data.get("status", "")
            logger.info(f"generate_images polling job_id={job_id} status={job_status}")

            if job_status == "COMPLETED":
                raw_urls = data.get("urls", [])
                # Resolve minio:// URIs to presigned HTTP URLs directly
                urls = [_resolve_url(u) for u in raw_urls]
                if not urls:
                    logger.warning("generate_images: iş tamamlandı ama URL yok")
                return urls, job_id

            if job_status == "FAILED":
                logger.error(f"generate_images: iş başarısız job_id={job_id}")
                return [], None

            # PENDING veya PROCESSING — polling devam eder

        except Exception as e:
            logger.error(f"generate_images polling hatası: {e}")
            return [], None

    logger.error(f"generate_images: zaman aşımı ({_GENERATE_TIMEOUT}s) job_id={job_id}")
    return [], None


# ── Yayına gönder ─────────────────────────────────────────────────────────────

def publish_content(
    bot_token: str,
    caption: str,
    image_urls: list[str],
    job_id: str | None = None,
    scheduled_at: str | None = None,  # ISO-8601 UTC string, e.g. "2026-04-22T18:00:00Z"
    save_as_draft: bool = False,
) -> bool:
    try:
        r = requests.post(
            f"{BACKEND_URL}/api/bot/publish",
            json={
                "caption":      caption,
                "image_urls":   image_urls,
                "job_id":       job_id,
                "scheduled_at": scheduled_at,
                "save_as_draft": save_as_draft,
            },
            headers={"Authorization": f"Bearer {bot_token}"},
            timeout=180,  # carousel publish can take >30s (per-image poll + parent poll)
        )
        r.raise_for_status()
        return r.json().get("success", False)
    except Exception as e:
        logger.error(f"Publishing error: {e}")
        return False
