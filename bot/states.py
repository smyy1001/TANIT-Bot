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
GIRIS = "GIRIS"  # İlk mesaj — hoşgeldin + email sor
BEKLE_EMAIL = "BEKLE_EMAIL"  # Email girişi bekleniyor
ICERIK_SECIM = "ICERIK_SECIM"  # İçerik türü seçimi bekleniyor
ADET_SECIM = "ADET_SECIM"  # Post için kaç fotoğraf? (1-5)
STIL_MENU = "STIL_MENU"  # Yapay zekaya bırak / Ben seçeceğim

# Giyim manuel alt-akışı
MANUEL_CINSIYET = "MANUEL_CINSIYET"
MANUEL_YAS = "MANUEL_YAS"
MANUEL_MODEL = "MANUEL_MODEL"
MANUEL_CEKIM = "MANUEL_CEKIM"

# Cafe/restoran manuel alt-akışı
CAFE_KONU = "CAFE_KONU"  # Ne paylaşıyorsun?
CAFE_ORTAM = "CAFE_ORTAM"  # Çekim ortamı
CAFE_ISIK = "CAFE_ISIK"  # Işık / zaman
CAFE_TON = "CAFE_TON"  # Ton / his

GORSEL_BEKLE = "GORSEL_BEKLE"
ISLEM_BEKLE = "ISLEM_BEKLE"
SONUC_ONAY = "SONUC_ONAY"
TEKRAR_MENU = "TEKRAR_MENU"
ACIKLAMA_ONAY = "ACIKLAMA_ONAY"
ACIKLAMA_YAZI = "ACIKLAMA_YAZI"

ANA_MENU = GIRIS  # geriye dönük uyumluluk


# ── Kullanıcı oturumu ─────────────────────────────────────────────────────────
@dataclass
class UserSession:
    phone: str
    state: str = GIRIS
    last_activity: float = field(default_factory=time.time)

    # Hesap bilgileri
    kategori: Optional[str] = None  # KAT_GIYIM | KAT_CAFE
    email: Optional[str] = None
    company_industry: Optional[str] = None

    # Ortak seçimler
    icerik_turu: Optional[str] = None
    foto_adet: Optional[int] = None
    stil_tercihi: Optional[str] = None  # "auto" | "manual"

    # Giyim manuel tercihleri
    cinsiyet: Optional[str] = None
    yas_grubu: Optional[str] = None
    model_kullanim: Optional[str] = None
    cekim_tipi: Optional[str] = None

    # Cafe/restoran manuel tercihleri
    cafe_konu: Optional[str] = (
        None  # "yemek" | "icecek" | "tatli" | "atmosfer" | "menu"
    )
    cafe_ortam: Optional[str] = (
        None  # "masa_ustu" | "servis" | "ic_mekan" | "dis_mekan"
    )
    cafe_isik: Optional[str] = None  # "gunduz" | "gece" | "studyo"
    cafe_ton: Optional[str] = None  # "luks" | "sicak" | "eglenceli" | "rustik"

    # Sonuç
    son_gorsel_urls: list[str] = field(default_factory=list)
    son_aciklama: Optional[str] = None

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
        """Session'ın timeout olup olmadığını kontrol et."""
        with self._lock:
            session = self._store.get(phone)
            if not session:
                return True
            return (time.time() - session.last_activity) > SESSION_TIMEOUT


store = StateStore()
