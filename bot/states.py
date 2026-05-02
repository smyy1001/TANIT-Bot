"""
Kullanıcı durumları ve state yönetimi.
In-memory, thread-safe.
"""

import time
import logging
import threading
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

# ── Session timeout (saniye) ──────────────────────────────────────────────────
SESSION_TIMEOUT = 600  # 10 dakika

# ── Kategoriler ───────────────────────────────────────────────────────────────
KAT_GIYIM = "giyim"
KAT_CAFE = "cafe_restoran"

# ── State sabitleri ───────────────────────────────────────────────────────────
# Akış (frontend ile birebir):
#   1. Karşılama / auth
#   2. CINSIYET_SECIM  — Gender (optional, "atla" seçeneği var)
#   3. YAS_SECIM       — Age group (optional, "atla" seçeneği var)
#   4. ENHANCE_SECIM   — Enhancement: "Orijinal" vs "Yapay Zeka (Virtual Try-On)"
#   5. PROMPT_YAZI     — Campaign mood / scene (optional free text, "atla" yazılabilir)
#   6. GORSEL_BEKLE    — Fotoğraf gönder
#   7. ISLEM_BEKLE     — AI üretimi devam ediyor
#   8. SONUC_ONAY      — Görselleri beğendin mi?
#   9. ACIKLAMA_ONAY   — Açıklamayı onayla / düzenle / tekrar üret
#  10. Publish → reset

GIRIS          = "GIRIS"           # İlk mesaj — karşılama + auth
BEKLE_EMAIL    = "BEKLE_EMAIL"     # Email girişi bekleniyor
ANA_MENU       = "ANA_MENU"        # Ana menü: içerik üret / planlarım / istatistik

CINSIYET_SECIM = "CINSIYET_SECIM"  # [giyim] Target gender (optional)
YAS_SECIM      = "YAS_SECIM"       # [giyim] Age group (optional)
ENHANCE_SECIM  = "ENHANCE_SECIM"   # Enhancement type seçimi
PROMPT_YAZI    = "PROMPT_YAZI"     # Campaign mood / scene free text (optional)

# Cafe / restoran kategorisi için ayrı soru akışı
CAFE_OUTPUT_SECIM = "CAFE_OUTPUT_SECIM"  # studio/ingredients/in_use multi-select (numara girişi)
CAFE_OUTPUT_ONAY  = "CAFE_OUTPUT_ONAY"   # Seçilen output'ların onayı
CAFE_ASPECT_SECIM = "CAFE_ASPECT_SECIM"  # Instagram post (4:5) vs Story (9:16)

# Geriye dönük uyumluluk — eski isimlerin kullanıldığı yerler kırılmasın diye
CAFE_SORU_1 = CAFE_OUTPUT_SECIM
CAFE_SORU_2 = CAFE_ASPECT_SECIM

POST_TIPI_SECIM = "POST_TIPI_SECIM"   # Post türü numara girişi
POST_TIPI_ONAY  = "POST_TIPI_ONAY"   # Seçilen türlerin onayı (Tamamla / Değiştir)

GORSEL_BEKLE   = "GORSEL_BEKLE"    # Fotoğraf bekleniyor
ISLEM_BEKLE    = "ISLEM_BEKLE"     # AI üretimi devam ediyor
SONUC_ONAY     = "SONUC_ONAY"      # Görsel onayı
ACIKLAMA_ONAY  = "ACIKLAMA_ONAY"   # Caption onayı
ACIKLAMA_YAZI  = "ACIKLAMA_YAZI"   # Kullanıcı kendi yazıyor
PLAN_SECIM     = "PLAN_SECIM"      # Şimdi paylaş / planla / taslak
TARIH_YAZI     = "TARIH_YAZI"      # Tarih/saat girişi (planlama için)



# ── Kullanıcı oturumu ─────────────────────────────────────────────────────────
@dataclass
class UserSession:
    phone: str
    state: str = GIRIS
    last_activity: float = field(default_factory=time.time)

    # Hesap bilgileri
    kategori: Optional[str] = None
    email: Optional[str] = None
    company_industry: Optional[str] = None
    bot_token: Optional[str] = None
    has_instagram_account: bool = False  # False → publish/schedule disabled, only draft allowed

    # Hedef kitle (frontend Upload step — hepsi optional)
    cinsiyet: Optional[str] = None   # "female" | "male" | "unisex" | None
    yas_grubu: Optional[str] = None  # "child" | "young" | "adult" | "old" | None

    # Görsel geliştirme (frontend Enhance step)
    enhancement: Optional[str] = None  # "none" | "tryon"
    user_prompt: Optional[str] = None  # Campaign mood / scene (optional free text)
    secili_post_tipleri: list[str] = field(default_factory=list)  # Seçilen post türleri

    # Cafe / restoran (food pipeline) tercihleri
    secili_food_post_tipleri: list[str] = field(default_factory=list)  # studio/ingredients/in_use altkümesi
    food_aspect_preset: Optional[str] = None  # "square" (1:1) | "landscape" (4:3) — Story cafe akışında yok
    pending_image_bytes: Optional[bytes] = None  # Cafe akışında foto önce alınır, üretim sonra olur

    # Sonuç
    son_gorsel_urls: list[str] = field(default_factory=list)
    son_job_id: Optional[str] = None
    son_aciklama: Optional[str] = None
    son_scheduled_at: Optional[str] = None  # ISO-8601 UTC, planlama seçilince set edilir

    lang: str = "tr"  # "tr" | "en" — kullanıcı tercih ettiğinde değişir

    hata_sayaci: int = 0


# ── Thread-safe state deposu ──────────────────────────────────────────────────
class StateStore:
    def __init__(self):
        self._store: dict[str, UserSession] = {}
        self._lock = threading.Lock()

    def get(self, phone: str) -> UserSession:
        with self._lock:
            if phone in self._store:
                session = self._store[phone]
                elapsed = time.time() - session.last_activity
                if elapsed > SESSION_TIMEOUT:
                    logger.info(
                        f"[{phone}] Session timeout ({elapsed:.0f}s > {SESSION_TIMEOUT}s) → sıfırlanıyor"
                    )
                    self._store[phone] = UserSession(phone=phone)
                    return self._store[phone]
                return session
            self._store[phone] = UserSession(phone=phone)
            return self._store[phone]

    def update(self, phone: str, **kwargs):
        with self._lock:
            session = self._store.setdefault(phone, UserSession(phone=phone))
            session.last_activity = time.time()
            for key, value in kwargs.items():
                setattr(session, key, value)

    def set_state(self, phone: str, state: str):
        self.update(phone, state=state)

    def reset(self, phone: str):
        with self._lock:
            self._store[phone] = UserSession(phone=phone)

    def is_expired(self, phone: str) -> bool:
        with self._lock:
            session = self._store.get(phone)
            if not session:
                return True
            return (time.time() - session.last_activity) > SESSION_TIMEOUT


store = StateStore()
