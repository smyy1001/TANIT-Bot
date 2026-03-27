"""
Kullanıcı durumları ve state yönetimi.
In-memory, thread-safe.
"""

import threading
from dataclasses import dataclass, field
from typing import Optional

# ── State sabitleri ──────────────────────────────────────────────────────────
ANA_MENU       = "ANA_MENU"        # Karşılama + içerik türü seçimi
ADET_SECIM     = "ADET_SECIM"      # Post için kaç fotoğraf? (1-5)
STIL_MENU      = "STIL_MENU"       # Yapay zekaya bırak / Ben seçeceğim
GORSEL_BEKLE   = "GORSEL_BEKLE"    # Kullanıcıdan fotoğraf bekleniyor
ISLEM_BEKLE    = "ISLEM_BEKLE"     # Backend işlemi sürüyor
SONUC_ONAY     = "SONUC_ONAY"      # Sonuç gösterildi, onay bekleniyor


# ── Kullanıcı oturumu ────────────────────────────────────────────────────────
@dataclass
class UserSession:
    phone: str
    state: str = ANA_MENU

    # Kullanıcının seçimleri
    icerik_turu: Optional[str] = None   # "post" | "reels" | "story" | "carousel"
    foto_adet: Optional[int] = None     # 1-5 (sadece post için)
    stil_tercihi: Optional[str] = None  # "auto" | "manual"

    # Son üretilen görselin URL'i (tekrar üret durumunda yeniden kullanılabilir)
    son_gorsel_url: Optional[str] = None

    # Hata sayacı (takılma önleme)
    hata_sayaci: int = 0


# ── Thread-safe state deposu ─────────────────────────────────────────────────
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
        """Birden fazla alanı atomik olarak günceller."""
        with self._lock:
            session = self._store.setdefault(phone, UserSession(phone=phone))
            for key, value in kwargs.items():
                setattr(session, key, value)

    def set_state(self, phone: str, state: str):
        self.update(phone, state=state)

    def reset(self, phone: str):
        """Oturumu tamamen sıfırlar (başa döner)."""
        with self._lock:
            self._store[phone] = UserSession(phone=phone)


# Uygulama genelinde tek instance
store = StateStore()
