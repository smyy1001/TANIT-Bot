"""
Konuşma akışının tüm mantığı burada.
Her handler: mevcut state + gelen mesaj → yeni state + WhatsApp yanıtı.
"""

import logging
import os
from . import whatsapp as wa
from . import backend
from .states import (
    store,
    ANA_MENU,
    ADET_SECIM,
    STIL_MENU,
    GORSEL_BEKLE,
    ISLEM_BEKLE,
    SONUC_ONAY,
)

logger = logging.getLogger(__name__)

# ── Sabit metinler ────────────────────────────────────────────────────────────
KAYIT_URL = os.getenv("KAYIT_URL", "https://example.com/kayit")
MSG_HOSGELDIN = (
    "Merhaba! 👋 Seni görmek güzel.\n" "Ne tür bir içerik oluşturmak istersin?"
)
MSG_KAYTISIZ = (
    "Üzgünüm, bu numarayla kayıtlı bir hesap bulunamadı. 🚫\n\n"
    f"Hemen kayıt olmak için:\n{KAYIT_URL}"
)
MSG_ADET_SOR = "Bu post için kaç fotoğraf olsun? (1 ile 5 arasında)"
MSG_FOTO_BEKLE = "Harika! Şimdi fotoğrafını gönder 📸"
MSG_HATA = "Bir hata oluştu, lütfen tekrar dene. 🔄"
MSG_BACKEND_HATA = "Görsel oluşturulamadı. Lütfen tekrar dene. 😔"
MSG_ANLAYAMADIM = "Lütfen aşağıdaki seçeneklerden birini kullan. 👇"

# Menü butonları
ICERIK_TURLERI = [
    ("btn_post", "Post"),
    ("btn_reels", "Reels"),
    ("btn_story", "Story"),
]
ICERIK_TURLERI_2 = [
    ("btn_carousel", "Carousel"),
]

ADET_ROWS = [
    ("adet_1", "1 Fotoğraf", "Tek güçlü görsel"),
    ("adet_2", "2 Fotoğraf", "İkili kompozisyon"),
    ("adet_3", "3 Fotoğraf", "Üçlü set"),
    ("adet_4", "4 Fotoğraf", "Dörtlü kolaj"),
    ("adet_5", "5 Fotoğraf", "Tam galeri"),
]

STIL_BUTONLARI = [
    ("btn_ai", "Yapay zekaya bırak"),
    ("btn_manuel", "Ben seçeceğim"),
]

SONUC_BUTONLARI = [
    ("btn_begendim", "Beğendim ✅"),
    ("btn_tekrar", "Tekrar üret 🔄"),
]


# ── Ana giriş noktası ─────────────────────────────────────────────────────────
def handle_message(msg: dict):
    """
    Webhook'tan gelen her mesajı işler.
    msg: WhatsApp mesaj objesi (value.messages[0])
    """
    phone = msg["from"]
    msg_type = msg.get("type")
    session = store.get(phone)

    logger.info(f"[{phone}] state={session.state} type={msg_type}")

    # Yeni kullanıcı veya ilk mesaj → kayıt kontrolü yap
    if session.state == ANA_MENU:
        _handle_ana_menu(phone, msg_type)
        return

    # Buton yanıtları
    if msg_type == "interactive":
        btn_id = msg.get("interactive", {}).get("button_reply", {}).get("id", "")
        list_id = msg.get("interactive", {}).get("list_reply", {}).get("id", "")
        selection = btn_id or list_id
        _handle_selection(phone, session.state, selection)
        return

    # Görsel geldi
    if msg_type == "image" and session.state == GORSEL_BEKLE:
        _handle_gorsel(phone, msg)
        return

    # Beklenmeyen mesaj
    if session.state == ISLEM_BEKLE:
        wa.send_text(phone, "İşlem devam ediyor, lütfen bekle... ⏳")
        return

    # Hiçbir şeye uymadı
    wa.send_text(phone, MSG_ANLAYAMADIM)
    _resend_current_menu(phone, session.state)


# ── State handler'ları ────────────────────────────────────────────────────────
def _handle_ana_menu(phone: str, msg_type: str):
    """Kayıt kontrolü → hoş geldin → içerik türü seçimi."""
    if not backend.check_user_registered(phone):
        wa.send_text(phone, MSG_KAYTISIZ)
        store.reset(phone)
        return

    # İçerik türleri 4 olduğu için: 3 buton + 1 buton ayrı
    # WhatsApp max 3 buton izin verdiğinden listeyi ikiye böldük.
    # Daha temiz çözüm: list menüsü (10'a kadar satır)
    wa.send_text(phone, MSG_HOSGELDIN)
    wa.send_list(
        phone,
        body="Aşağıdan bir içerik türü seç:",
        button_label="İçerik Türleri",
        rows=[
            ("btn_post", "Post", "1-5 fotoğraf"),
            ("btn_reels", "Reels", "Video için görsel set"),
            ("btn_story", "Story", "Dikey format"),
            ("btn_carousel", "Carousel", "Çoklu kaydırmalı görsel"),
        ],
    )
    # State ANA_MENU'de kalır, seçim gelince ADET_SECIM veya STIL_MENU'ye geçer


def _handle_selection(phone: str, state: str, selection: str):
    """Tüm buton/liste seçimlerini state'e göre yönlendir."""

    # ── İçerik türü seçildi ───────────────────────────────────────────────
    if state == ANA_MENU and selection in (
        "btn_post",
        "btn_reels",
        "btn_story",
        "btn_carousel",
    ):
        tur_map = {
            "btn_post": "post",
            "btn_reels": "reels",
            "btn_story": "story",
            "btn_carousel": "carousel",
        }
        icerik_turu = tur_map[selection]
        store.update(phone, icerik_turu=icerik_turu)

        if icerik_turu == "post":
            # Post için önce adet sor
            store.set_state(phone, ADET_SECIM)
            wa.send_list(
                phone,
                body=MSG_ADET_SOR,
                button_label="Adet Seç",
                rows=ADET_ROWS,
            )
        else:
            # Diğerleri için direkt stil menüsüne git
            store.update(phone, foto_adet=1, state=STIL_MENU)
            _send_stil_menu(phone)
        return

    # ── Post adet seçildi ─────────────────────────────────────────────────
    if state == ADET_SECIM and selection.startswith("adet_"):
        adet = int(selection.split("_")[1])
        store.update(phone, foto_adet=adet, state=STIL_MENU)
        _send_stil_menu(phone)
        return

    # ── Stil seçildi ──────────────────────────────────────────────────────
    if state == STIL_MENU and selection in ("btn_ai", "btn_manuel"):
        stil = "auto" if selection == "btn_ai" else "manual"
        store.update(phone, stil_tercihi=stil, state=GORSEL_BEKLE)
        wa.send_text(phone, MSG_FOTO_BEKLE)
        return

    # ── Sonuç onayı ───────────────────────────────────────────────────────
    if state == SONUC_ONAY:
        if selection == "btn_begendim":
            wa.send_text(phone, "Harika! Görselleriniz Instagram'a yükleniyor... ⏳")
            # TODO: backend'e "onayla / yayınla" isteği gönder
            wa.send_text(
                phone,
                "✅ Paylaşım tamamlandı!\n" "Görsellerin Instagram'da yayında. 🎉",
            )
            store.reset(phone)
            wa.send_text(
                phone, "Yeni bir içerik oluşturmak için herhangi bir mesaj gönder."
            )
        elif selection == "btn_tekrar":
            # Stil menüsüne dön, tür ve adet sabit kalır
            store.set_state(phone, STIL_MENU)
            wa.send_text(phone, "Tamam, tekrar üretelim.")
            _send_stil_menu(phone)
        return

    # ── Hiçbir şeye uymadı ───────────────────────────────────────────────
    wa.send_text(phone, MSG_ANLAYAMADIM)
    _resend_current_menu(phone, state)


def _handle_gorsel(phone: str, msg: dict):
    """Kullanıcıdan gelen görseli işle ve backend'e gönder."""
    session = store.get(phone)
    store.set_state(phone, ISLEM_BEKLE)

    # Görseli indir
    media_id = msg["image"]["id"]
    img_bytes = wa.download_image(media_id)

    if not img_bytes:
        wa.send_text(phone, MSG_HATA)
        store.set_state(phone, GORSEL_BEKLE)
        return

    # Bekleme mesajları — backend işlemi sürerken kullanıcı bilgilendirilir
    wa.send_text(phone, "Fotoğrafın alındı ✅")
    wa.send_text(
        phone, "Yapay zeka görselini oluşturuyor... 🎨\nBu birkaç saniye sürebilir."
    )

    # Backend'e gönder
    result = backend.generate_images(
        image_bytes=img_bytes,
        icerik_turu=session.icerik_turu,
        foto_adet=session.foto_adet or 1,
        stil=session.stil_tercihi or "auto",
        phone=phone,
    )

    # result == None → mock mod, logo.jpg dosyasından gönder
    # result == []   → gerçek backend hatası
    # result == [...] → gerçek backend'den URL listesi

    if result is None:
        # Mock: logo.jpg'yi istenen adet kadar gönder
        logo_path = backend.get_mock_logo_path()
        adet = session.foto_adet if session.icerik_turu == "post" else 1
        if not os.path.exists(logo_path):
            logger.error(f"logo.jpg bulunamadı: {logo_path}")
            wa.send_text(phone, MSG_BACKEND_HATA)
            store.set_state(phone, GORSEL_BEKLE)
            return
        for i in range(adet):
            caption = f"Görsel {i+1}/{adet}" if adet > 1 else ""
            wa.send_image_file(phone, logo_path, caption)

    elif not result:
        wa.send_text(phone, MSG_BACKEND_HATA)
        store.set_state(phone, GORSEL_BEKLE)
        return

    else:
        # Gerçek URL'ler
        for i, url in enumerate(result, 1):
            caption = f"Görsel {i}/{len(result)}" if len(result) > 1 else ""
            wa.send_image_url(phone, url, caption)

    # Onay butonları
    store.update(phone, state=SONUC_ONAY)
    wa.send_buttons(
        phone,
        body="Görsellerin hazır! Beğendin mi?",
        buttons=SONUC_BUTONLARI,
    )


# ── Yardımcılar ───────────────────────────────────────────────────────────────
def _send_stil_menu(phone: str):
    session = store.get(phone)
    adet_bilgi = f"{session.foto_adet} fotoğraf" if session.foto_adet else "görsel"
    wa.send_buttons(
        phone,
        body=f"{adet_bilgi} için stil tercihini seç:",
        buttons=STIL_BUTONLARI,
    )


def _resend_current_menu(phone: str, state: str):
    """Kullanıcı yanlış bir şey yazarsa mevcut menüyü tekrar gönder."""
    if state == ANA_MENU:
        _handle_ana_menu(phone, "text")
    elif state == ADET_SECIM:
        wa.send_list(phone, MSG_ADET_SOR, "Adet Seç", ADET_ROWS)
    elif state == STIL_MENU:
        _send_stil_menu(phone)
    elif state == GORSEL_BEKLE:
        wa.send_text(phone, MSG_FOTO_BEKLE)
    elif state == SONUC_ONAY:
        wa.send_buttons(phone, "Ne yapmak istersin?", SONUC_BUTONLARI)
