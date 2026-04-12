"""
Kullanıcı durumları ve state yönetimi.
In-memory, thread-safe.
"""

import threading
from dataclasses import dataclass
from typing import Optional

# ── Kategoriler ───────────────────────────────────────────────────────────────
KAT_GIYIM = "giyim"
KAT_CAFE = "cafe_restoran"

# ── State sabitleri ───────────────────────────────────────────────────────────
GIRIS = "GIRIS"  # İlk mesaj — kayıt kontrolü + menü göster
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

    # Hesap kategorisi (backend'den gelir)
    kategori: Optional[str] = None  # KAT_GIYIM | KAT_CAFE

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
    son_gorsel_url: Optional[str] = None
    son_aciklama: Optional[str] = None

    hata_sayaci: int = 0


# ── Thread-safe state deposu ──────────────────────────────────────────────────
class StateStore:
    def __init__(self):
        self._store: dict[str, UserSession] = {}
        self._lock = threading.Lock()

    def get(self, phone: str) -> UserSession:
        with self._lock:
            if phone not in self._store:
                self._store[phone] = UserSession(phone=phone)
            return self._store[phone]

    def update(self, phone: str, **kwargs):
        with self._lock:
            session = self._store.setdefault(phone, UserSession(phone=phone))
            for key, value in kwargs.items():
                setattr(session, key, value)

    def set_state(self, phone: str, state: str):
        self.update(phone, state=state)

    def reset(self, phone: str):
        with self._lock:
            self._store[phone] = UserSession(phone=phone)


store = StateStore()
