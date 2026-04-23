"""
Konuşma akışının tüm mantığı burada.

Bot akışı frontend ile birebir eşleştirilmiştir:
  1. Auth (GIRIS / BEKLE_EMAIL)
  2. CINSIYET_SECIM  — Target gender (optional, atlanabilir)
  3. YAS_SECIM       — Age group (optional, atlanabilir)
  4. ENHANCE_SECIM   — "Orijinal" veya "Yapay Zeka (Virtual Try-On)"
  5. PROMPT_YAZI     — Campaign mood / scene (optional, atlanabilir)
  6. GORSEL_BEKLE    — Fotoğraf gönder
  7. ISLEM_BEKLE     — AI üretiyor
  8. SONUC_ONAY      — Görsel onayı
  9. ACIKLAMA_ONAY   — Caption onayı
 10. PLAN_SECIM      — Şimdi paylaş / planla / taslak kaydet
 11. TARIH_YAZI      — Tarih ve saat girişi (planlama seçildiyse)
"""

import logging
import os
import re
from datetime import datetime, timezone, timedelta

from . import whatsapp as wa
from . import backend
from .states import (
    store,
    KAT_GIYIM,
    KAT_CAFE,
    GIRIS,
    BEKLE_EMAIL,
    ANA_MENU,
    CINSIYET_SECIM,
    YAS_SECIM,
    ENHANCE_SECIM,
    POST_TIPI_SECIM,
    POST_TIPI_ONAY,
    PROMPT_YAZI,
    GORSEL_BEKLE,
    ISLEM_BEKLE,
    SONUC_ONAY,
    ACIKLAMA_ONAY,
    ACIKLAMA_YAZI,
    PLAN_SECIM,
    TARIH_YAZI,
)

logger = logging.getLogger(__name__)

KAYIT_URL = os.getenv("KAYIT_URL", "https://example.com/kayit")

# ── Sabit metinler ────────────────────────────────────────────────────────────
MSG_IPTAL = (
    "İşlem iptal edildi 🚫\n"
    "Yeni bir içerik oluşturmak için herhangi bir mesaj gönder."
)
MSG_FOTO_BEKLE = "Harika! Şimdi ürün fotoğrafını gönder 📸"
MSG_BACKEND_HATA = "Görsel oluşturulamadı. Lütfen tekrar dene. 😔"
MSG_ANLAYAMADIM = "Lütfen aşağıdaki seçeneklerden birini kullan. 👇"

# ── Menü verileri ─────────────────────────────────────────────────────────────
ANA_MENU_BUTONLARI = [
    ("menu_icerik",   "İçerik oluştur 🎨"),
    ("menu_planlar",  "Planlarım 📅"),
    ("menu_istatistik", "İstatistiklerim 📊"),
]

CINSIYET_ROWS = [
    ("c_kadin",  "Kadın",   ""),
    ("c_erkek",  "Erkek",   ""),
    ("c_unisex", "Unisex",  ""),
    ("c_atla",   "Atla ↩",  "AI otomatik seçer"),
]
YAS_ROWS = [
    ("y_cocuk",    "Çocuk",    "0-12 yaş"),
    ("y_genc",     "Genç",     "13-19 yaş"),
    ("y_yetiskin", "Yetişkin", "20-54 yaş"),
    ("y_yasli",    "Yaşlı",    "55+ yaş"),
    ("y_atla",     "Atla ↩",  "AI otomatik seçer"),
]
ENHANCE_BUTONLARI = [
    ("btn_tryon",    "Yapay Zeka Sihri ✨"),
    ("btn_orijinal", "Orijinal 📷"),
]

# Post türleri: (id, Türkçe ad, API değeri, sadece tryon'da göster)
POST_TIPI_SECENEKLER = [
    ("pt_urun",    "Ürün Fotoğrafı",   "product_shot",  False),
    ("pt_manken",  "Manken Giydirme",  "model_wearing", True),
    ("pt_cekim",   "Fotoğraf Çekimi",  "photo_shoot",   False),
    ("pt_izgara",  "2×2 Izgara",       "grid",          False),
]
SONUC_BUTONLARI = [
    ("btn_begendim", "Beğendim ✅"),
    ("btn_tekrar",   "Tekrar üret 🔄"),
]
PLAN_BUTONLARI = [
    ("plan_simdi",  "Şimdi paylaş 🚀"),
    ("plan_planla", "Planla 📅"),
    ("plan_taslak", "Taslak kaydet 📝"),
]


# ── Giriş noktası ─────────────────────────────────────────────────────────────
def handle_message(msg: dict):
    phone = msg["from"].lstrip("+")
    msg_type = msg.get("type")
    session = store.get(phone)

    logger.info(f"[{phone}] state={session.state} type={msg_type}")

    # ── Global iptal komutu ────────────────────────────────────────────────────
    if msg_type == "text":
        body = msg.get("text", {}).get("body", "").strip().lower()
        if body in ("iptal", "İptal", "Iptal", "vazgeç", "sıfırla"):
            if session.state not in (GIRIS, ANA_MENU, BEKLE_EMAIL):
                store.update(phone, state=ANA_MENU)
                wa.send_text(phone, MSG_IPTAL)
                wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)
                return

    if session.state == GIRIS:
        _handle_giris(phone)
        return

    if session.state == ANA_MENU:
        if msg_type == "interactive":
            interactive = msg.get("interactive", {})
            bid = interactive.get("button_reply", {}).get("id", "")
            if bid:
                _handle_selection(phone, ANA_MENU, bid)
                return
        # Any text re-shows the main menu
        wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)
        return

    if session.state == BEKLE_EMAIL:
        if msg_type == "text":
            email = msg.get("text", {}).get("body", "").strip().lower()
            if "@" in email and "." in email:
                _handle_email_verify(phone, email)
            else:
                wa.send_text(phone, "Geçersiz e-posta adresi. Tekrar dener misin?")
        else:
            wa.send_text(phone, "Lütfen e-posta adresini metin olarak gönder. ✍️")
        return

    # List-reply states
    _LIST_ONLY = (CINSIYET_SECIM, YAS_SECIM)
    if session.state in _LIST_ONLY:
        if msg_type == "interactive":
            lid = msg.get("interactive", {}).get("list_reply", {}).get("id", "")
            if lid:
                _handle_selection(phone, session.state, lid)
                return
        wa.send_text(phone, MSG_ANLAYAMADIM)
        _resend_current_menu(phone, session.state)
        return

    # Button-reply states
    _BTN_ONLY = (ANA_MENU, ENHANCE_SECIM, POST_TIPI_ONAY, SONUC_ONAY, ACIKLAMA_ONAY, PLAN_SECIM, "TARIH_ONAY")
    if session.state in _BTN_ONLY:
        if msg_type == "interactive":
            bid = msg.get("interactive", {}).get("button_reply", {}).get("id", "")
            if bid:
                _handle_selection(phone, session.state, bid)
                return
        wa.send_text(phone, MSG_ANLAYAMADIM)
        _resend_current_menu(phone, session.state)
        return

    # Post türü çoklu seçim (numara girişi)
    if session.state == POST_TIPI_SECIM:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            _handle_post_tipi_secim(phone, body)
        else:
            wa.send_text(phone, "Lütfen numaraları yazarak seçimini belirt. ✍️")
            _resend_current_menu(phone, POST_TIPI_SECIM)
        return

    # Free-text campaign prompt (optional — "atla" veya herhangi bir metin)
    if session.state == PROMPT_YAZI:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            prompt = None if body.lower() in ("atla", "geç", "-", "") else body
            store.update(phone, user_prompt=prompt, state=GORSEL_BEKLE)
            if prompt:
                wa.send_text(phone, f"Prompt kaydedildi ✅\n\n{MSG_FOTO_BEKLE}")
            else:
                wa.send_text(phone, MSG_FOTO_BEKLE)
        else:
            wa.send_text(phone, "Lütfen metni yaz veya *atla* yaz. ✍️")
        return

    if session.state == TARIH_YAZI:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            _handle_tarih_yazi(phone, body)
        else:
            wa.send_text(phone, "Lütfen tarih ve saati metin olarak yaz. ✍️")
        return

    if session.state == ACIKLAMA_YAZI:
        if msg_type == "text":
            metin = msg.get("text", {}).get("body", "").strip()
            if metin:
                store.update(phone, son_aciklama=metin, state=ACIKLAMA_ONAY)
                _send_caption_onay(phone, metin)
            else:
                wa.send_text(phone, "Boş mesaj, açıklamayı tekrar yazar mısın?")
        else:
            wa.send_text(phone, "Lütfen açıklamayı metin olarak yaz. ✍️")
        return

    if session.state == GORSEL_BEKLE:
        if msg_type == "image":
            _handle_gorsel(phone, msg)
        else:
            wa.send_text(phone, MSG_ANLAYAMADIM)
            wa.send_text(phone, MSG_FOTO_BEKLE)
        return

    if session.state == ISLEM_BEKLE:
        wa.send_text(phone, "İşlem devam ediyor, lütfen bekle... ⏳")
        return

    wa.send_text(phone, MSG_ANLAYAMADIM)
    _resend_current_menu(phone, session.state)


# ── Auth ──────────────────────────────────────────────────────────────────────
def _handle_giris(phone: str):
    res = backend.check_user_by_phone(phone)
    if res:
        _auth_success(phone, res)
        return
    store.update(phone, state=BEKLE_EMAIL)
    wa.send_text(
        phone,
        "Hoş geldiniz! 👋\n\nDevam edebilmek için lütfen hesabınızla ilişkili *e-posta adresinizi* yazar mısınız? 📧",
    )


def _handle_email_verify(phone: str, email: str):
    res = backend.check_user_by_email(email)
    if not res:
        wa.send_text(
            phone,
            f"Üzgünüz, '{email}' adresiyle kayıtlı bir hesap bulamadık. 🚫\n\n"
            f"Kayıt olmak için:\n{KAYIT_URL}",
        )
        return
    store.update(phone, email=email)
    _auth_success(phone, res)


def _auth_success(phone: str, res: dict):
    kategori = res.get("kategori")
    industry = res.get("company_industry")
    bot_token = res.get("bot_token")
    kat_isim = "👗 Giyim" if kategori == KAT_GIYIM else "☕ Cafe / Restoran"

    store.update(
        phone,
        kategori=kategori,
        company_industry=industry,
        bot_token=bot_token,
        state=ANA_MENU,
    )
    wa.send_text(
        phone,
        f"Hoş geldiniz! 👋 Hesabınız doğrulandı ✅\n"
        f"Hesap türü: *{kat_isim}* ({industry or 'Genel'})\n\n"
        f"💡 İstediğin zaman *iptal* yazarak ana menüye dönebilirsin.",
    )
    wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)


# ── Merkezi seçim yönlendirici ────────────────────────────────────────────────
def _handle_selection(phone: str, state: str, selection: str):

    # Step 2: Gender (optional)
    if state == CINSIYET_SECIM:
        cinsiyet_map = {
            "c_kadin":  "female",
            "c_erkek":  "male",
            "c_unisex": "unisex",
            "c_atla":   None,
        }
        cinsiyet = cinsiyet_map.get(selection, "INVALID")
        if cinsiyet == "INVALID":
            _resend_current_menu(phone, state)
            return
        store.update(phone, cinsiyet=cinsiyet, state=YAS_SECIM)
        wa.send_list(
            phone,
            "Hedef kitlenizin yas grubu nedir? Atlamak icin Atla secin.",
            "Seç",
            YAS_ROWS,
        )
        return

    # Step 3: Age group (optional)
    if state == YAS_SECIM:
        yas_map = {
            "y_cocuk":    "child",
            "y_genc":     "young",
            "y_yetiskin": "adult",
            "y_yasli":    "old",
            "y_atla":     None,
        }
        yas = yas_map.get(selection, "INVALID")
        if yas == "INVALID":
            _resend_current_menu(phone, state)
            return
        store.update(phone, yas_grubu=yas, state=ENHANCE_SECIM)
        wa.send_text(
            phone,
            "Görselinizi nasıl işleyelim?\n\n"
            "✨ *Yapay Zeka Sihri* — kıyafetinizi bir Yapay Zeka ile güzelleştirin\n"
            "📷 *Orijinal* — fotoğrafınız olduğu gibi paylaşın",
        )
        wa.send_buttons(phone, "Tercihini seç:", ENHANCE_BUTONLARI)
        return

    # Step 4: Enhancement type
    if state == ENHANCE_SECIM:
        if selection == "btn_tryon":
            store.update(phone, enhancement="tryon")
        elif selection == "btn_orijinal":
            store.update(phone, enhancement="none")
        else:
            _resend_current_menu(phone, state)
            return
        _send_post_tipi_secim(phone)
        return

    # Step 4b: Post türü onayı
    if state == POST_TIPI_ONAY:
        if selection == "pt_onay_tamam":
            _post_tipi_onaylandi(phone)
        elif selection == "pt_onay_degistir":
            _send_post_tipi_secim(phone)
        else:
            _resend_current_menu(phone, state)
        return

    # Step 8: Görsel onayı
    if state == SONUC_ONAY:
        session = store.get(phone)
        if selection == "btn_begendim":
            wa.send_text(phone, "Görseller onaylandı! Açıklama oluşturuluyor... ✍️")
            caption = backend.generate_caption(
                bot_token=session.bot_token,
                cinsiyet=session.cinsiyet,
                yas_grubu=session.yas_grubu,
                user_prompt=session.user_prompt,
            )
            if not caption:
                wa.send_text(phone, "Açıklama üretilemedi, lütfen tekrar dene. 😔")
                return
            store.update(phone, son_aciklama=caption, state=ACIKLAMA_ONAY)
            _send_caption_onay(phone, caption)
        elif selection == "btn_tekrar":
            store.set_state(phone, GORSEL_BEKLE)
            wa.send_text(phone, f"Tamam! Yeni bir fotoğraf gönder 📸")
        return

    # Step 9: Caption onayı
    if state == ACIKLAMA_ONAY:
        session = store.get(phone)
        if selection == "aciklama_onayla":
            store.set_state(phone, PLAN_SECIM)
            wa.send_buttons(phone, "İçeriği ne zaman paylaşmak istersin?", PLAN_BUTONLARI)
        elif selection == "aciklama_duzenle":
            store.set_state(phone, ACIKLAMA_YAZI)
            wa.send_text(phone, "Kendi açıklamanı yaz ve gönder: ✍️")
        elif selection == "aciklama_tekrar":
            wa.send_text(phone, "Yeni açıklama oluşturuluyor... ✍️")
            caption = backend.generate_caption(
                bot_token=session.bot_token,
                cinsiyet=session.cinsiyet,
                yas_grubu=session.yas_grubu,
                user_prompt=session.user_prompt,
            )
            if not caption:
                wa.send_text(phone, "Açıklama üretilemedi, lütfen tekrar dene. 😔")
                return
            store.update(phone, son_aciklama=caption)
            _send_caption_onay(phone, caption)
        return

    # Ana menü
    if state == ANA_MENU:
        if selection == "menu_icerik":
            store.set_state(phone, CINSIYET_SECIM)
            wa.send_list(
                phone,
                "Hedef kitlenizin cinsiyeti nedir? Atlamak icin Atla secin.",
                "Seç",
                CINSIYET_ROWS,
            )
        elif selection == "menu_planlar":
            _goster_planlar(phone)
        elif selection == "menu_istatistik":
            _goster_istatistik(phone)
        return

    # Tarih onayı
    if state == "TARIH_ONAY":
        session = store.get(phone)
        if selection == "tarih_onayla":
            _paylasimi_tamamla(phone, save_as_draft=False, scheduled_at=session.son_scheduled_at)
        elif selection == "tarih_degistir":
            store.set_state(phone, TARIH_YAZI)
            wa.send_text(phone, "Yeni tarih ve saati gir (*GG.AA.YYYY SS:DD*):")
        return

    # Step 10: Paylaşım planı
    if state == PLAN_SECIM:
        if selection == "plan_simdi":
            _paylasimi_tamamla(phone, save_as_draft=False, scheduled_at=None)
        elif selection == "plan_planla":
            store.set_state(phone, TARIH_YAZI)
            wa.send_text(
                phone,
                "Ne zaman paylaşılsın?\n\n"
                "⚡ *Önerilen saatler:*\n"
                "🔥 18:00 — En yüksek etkileşim saati\n"
                "☕ 09:00 — Sabah rutini, yüksek görünürlük\n"
                "🌙 21:00 — Akşam dinlenme, geniş kitle\n\n"
                "Tarih ve saati şu formatta yaz:\n"
                "*GG.AA.YYYY SS:DD*\n\n"
                "Örnek: _25.04.2026 18:00_",
            )
        elif selection == "plan_taslak":
            _paylasimi_tamamla(phone, save_as_draft=True, scheduled_at=None)
        else:
            _resend_current_menu(phone, state)
        return

    wa.send_text(phone, MSG_ANLAYAMADIM)
    _resend_current_menu(phone, state)


# ── Tarih/saat girişi ─────────────────────────────────────────────────────────
def _handle_tarih_yazi(phone: str, body: str):
    """Kullanıcının girdiği GG.AA.YYYY SS:DD formatını parse edip planlar."""
    try:
        dt = datetime.strptime(body.strip(), "%d.%m.%Y %H:%M")
        # Kullanıcının girişini UTC olarak yorumla (basitlik için)
        dt_utc = dt.replace(tzinfo=timezone.utc)
        if dt_utc <= datetime.now(timezone.utc):
            wa.send_text(phone, "Geçmiş bir tarih girdin. Lütfen gelecekte bir tarih yaz:")
            return
        scheduled_at = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        store.update(phone, son_scheduled_at=scheduled_at)
        wa.send_text(
            phone,
            f"Planlanıyor: *{dt.strftime('%d %B %Y, %H:%M')}* ✅\nOnaylıyor musun?",
        )
        wa.send_buttons(
            phone,
            "Tarih onayı",
            [
                ("tarih_onayla", "Onayla ✅"),
                ("tarih_degistir", "Değiştir 🔄"),
            ],
        )
        store.set_state(phone, "TARIH_ONAY")
    except ValueError:
        wa.send_text(
            phone,
            "Tarih anlaşılamadı. Lütfen şu formatta tekrar yaz:\n*GG.AA.YYYY SS:DD*\n\nÖrnek: _25.04.2026 18:30_",
        )


# ── Görsel işleme (background thread'de çalışır) ─────────────────────────────
def _handle_gorsel(phone: str, msg: dict):
    session = store.get(phone)
    store.set_state(phone, ISLEM_BEKLE)

    img_bytes = wa.download_image(msg["image"]["id"])
    if not img_bytes:
        store.set_state(phone, GORSEL_BEKLE)
        wa.send_text(phone, "Fotoğrafı alamadım, lütfen tekrar gönderir misin? 📸")
        return

    wa.send_text(phone, "Fotoğrafın alındı ✅")
    wa.send_text(
        phone,
        "Yapay zeka görselini oluşturuyor... 🎨\nBu 1-2 dakika sürebilir.",
    )

    result, job_id = backend.generate_images(
        bot_token=session.bot_token,
        image_bytes=img_bytes,
        enhancement=session.enhancement or "none",
        cinsiyet=session.cinsiyet,
        yas_grubu=session.yas_grubu,
        user_prompt=session.user_prompt,
        post_types=session.secili_post_tipleri or None,
    )

    # Kullanıcı "iptal" yazmışsa state ANA_MENU'ye dönmüştür
    if store.get(phone).state == ANA_MENU:
        logger.info(f"[{phone}] Üretim tamamlandı ama kullanıcı iptal etti — sonuçlar atılıyor")
        return

    if not result:
        wa.send_text(phone, MSG_BACKEND_HATA)
        store.set_state(phone, GORSEL_BEKLE)
        return

    store.update(phone, son_gorsel_urls=result, son_job_id=job_id)
    for i, url in enumerate(result, 1):
        wa.send_image_url(
            phone, url, f"Görsel {i}/{len(result)}" if len(result) > 1 else ""
        )

    store.update(phone, state=SONUC_ONAY)
    wa.send_buttons(phone, "Görsellerin hazır! Beğendin mi?", SONUC_BUTONLARI)


# ── Yardımcılar ───────────────────────────────────────────────────────────────
def _send_caption_onay(phone: str, caption: str):
    wa.send_text(phone, f"Önerilen açıklama:\n\n{caption}")
    wa.send_buttons(
        phone,
        "Bu açıklamayı onaylıyor musun?",
        [
            ("aciklama_onayla",  "Onayla ✅"),
            ("aciklama_duzenle", "Kendim yazayım ✏️"),
            ("aciklama_tekrar",  "Tekrar üret 🔄"),
        ],
    )


def _goster_planlar(phone: str):
    session = store.get(phone)
    summary = backend.get_summary(session.bot_token)
    if not summary:
        wa.send_text(phone, "Bilgiler alınamadı. Lütfen tekrar dene. 😔")
        wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)
        return

    scheduled_count = summary.get("scheduled_count", 0)
    upcoming = summary.get("upcoming", [])
    draft_count = summary.get("draft_count", 0)
    drafts = summary.get("drafts", [])

    lines = []

    if scheduled_count == 0:
        lines.append("Planlanmış içeriğin bulunmuyor. 📭")
    else:
        lines.append(f"📅 *Planlanmış İçerikler* ({scheduled_count} adet)\n")
        for item in upcoming:
            try:
                dt = datetime.fromisoformat(item["scheduled_at"].replace("Z", "+00:00"))
                dt_str = dt.strftime("%d %b %Y, %H:%M")
            except Exception:
                dt_str = item.get("scheduled_at", "")
            caption_preview = (item.get("caption") or "")[:50]
            if len(item.get("caption") or "") > 50:
                caption_preview += "..."
            lines.append(f"🕐 {dt_str}\n_{caption_preview}_")

    if draft_count == 0:
        lines.append("\nTaslağın bulunmuyor. 📭")
    else:
        lines.append(f"\n📝 *Taslaklar* ({draft_count} adet)\n")
        for d in drafts:
            caption = (d.get("caption") or "")[:60]
            if len(d.get("caption") or "") > 60:
                caption += "..."
            lines.append(f"— _{caption or 'Açıklama yok'}_")

    wa.send_text(phone, "\n".join(lines))
    wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)


def _goster_istatistik(phone: str):
    session = store.get(phone)
    summary = backend.get_summary(session.bot_token)
    if not summary:
        wa.send_text(phone, "Bilgiler alınamadı. Lütfen tekrar dene. 😔")
        wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)
        return

    published = summary.get("published_count", 0)
    scheduled = summary.get("scheduled_count", 0)
    draft_count = summary.get("draft_count", 0)

    wa.send_text(
        phone,
        f"📊 *Hesap Özeti*\n\n"
        f"✅ Yayınlanan içerik: *{published}*\n"
        f"📅 Planlanan içerik: *{scheduled}*\n"
        f"📝 Taslak: *{draft_count}*",
    )
    wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI)


def _paylasimi_tamamla(phone: str, save_as_draft: bool = False, scheduled_at: str | None = None):
    session = store.get(phone)

    if save_as_draft:
        wa.send_text(phone, "Taslak kaydediliyor... ⏳")
    elif scheduled_at:
        wa.send_text(phone, "Planlanıyor... ⏳")
    else:
        wa.send_text(phone, "Instagram'a yükleniyor... ⏳")

    success = backend.publish_content(
        bot_token=session.bot_token,
        caption=session.son_aciklama,
        image_urls=session.son_gorsel_urls,
        job_id=session.son_job_id,
        scheduled_at=scheduled_at,
        save_as_draft=save_as_draft,
    )

    if success:
        if save_as_draft:
            wa.send_text(phone, "📝 Taslak kaydedildi! Dashboard'dan düzenleyebilirsin.")
        elif scheduled_at:
            wa.send_text(phone, "📅 Paylaşım planlandı! Dashboard'dan görebilirsin.")
        else:
            wa.send_text(phone, "✅ Paylaşım tamamlandı!\nGörselin Instagram'da yayında. 🎉")
        store.update(phone, state=ANA_MENU)
        wa.send_buttons(phone, "Başka bir şey yapmak ister misin?", ANA_MENU_BUTONLARI)
    else:
        wa.send_text(
            phone,
            "Maalesef bir hata oluştu. 😔 Lütfen biraz sonra tekrar dene.",
        )


def _send_post_tipi_secim(phone: str):
    session = store.get(phone)
    is_tryon = session.enhancement == "tryon"
    secenekler = [s for s in POST_TIPI_SECENEKLER if not s[3] or is_tryon]
    lines = ["Hangi post türlerini oluşturalım? 🎨\n"]
    for i, (_, isim, _, _) in enumerate(secenekler, 1):
        lines.append(f"{i}. {isim}")
    lines.append(
        "\nNumaraları virgülle ya da boşlukla yaz.\n"
        "Örnek: _1 3_ veya _1, 2, 3_\n\n"
        "*Tümünü seç* için *hepsi* yaz."
    )
    store.update(phone, state=POST_TIPI_SECIM)
    wa.send_text(phone, "\n".join(lines))


def _handle_post_tipi_secim(phone: str, body: str):
    session = store.get(phone)
    is_tryon = session.enhancement == "tryon"
    secenekler = [s for s in POST_TIPI_SECENEKLER if not s[3] or is_tryon]

    if body.lower() in ("hepsi", "hepsini", "tümü", "tumü", "tumu"):
        secili = [s[2] for s in secenekler]
    else:
        nums = re.findall(r"\d+", body)
        secili = []
        gecersiz = []
        for n in nums:
            idx = int(n) - 1
            if 0 <= idx < len(secenekler):
                api_val = secenekler[idx][2]
                if api_val not in secili:
                    secili.append(api_val)
            else:
                gecersiz.append(n)
        if gecersiz:
            wa.send_text(phone, f"Geçersiz numara(lar): {', '.join(gecersiz)}. Lütfen tekrar dene.")
            _send_post_tipi_secim(phone)
            return
        if not secili:
            wa.send_text(phone, "En az bir tür seçmelisin. 👇")
            _resend_current_menu(phone, POST_TIPI_SECIM)
            return

    isim_map = {s[2]: s[1] for s in POST_TIPI_SECENEKLER}
    secili_isimler = "\n".join(f"✅ {isim_map[v]}" for v in secili)
    store.update(phone, secili_post_tipleri=secili, state=POST_TIPI_ONAY)
    wa.send_buttons(
        phone,
        f"Seçilen içerik türleri:\n\n{secili_isimler}",
        [
            ("pt_onay_tamam",    "Tamamla ✅"),
            ("pt_onay_degistir", "Değiştir 🔄"),
        ],
    )


def _post_tipi_onaylandi(phone: str):
    store.set_state(phone, PROMPT_YAZI)
    wa.send_text(
        phone,
        "Sahne veya atmosfer tarif etmek ister misin? (Opsiyonel)\n\n"
        "Örnek: _dış mekan, yaz havası, altın saat ışığı_\n\n"
        "Atlamak için *atla* yaz.",
    )


def _resend_current_menu(phone: str, state: str):
    s = store.get(phone)
    {
        CINSIYET_SECIM: lambda: wa.send_list(
            phone, "Hedef cinsiyet?", "Seç", CINSIYET_ROWS
        ),
        YAS_SECIM: lambda: wa.send_list(
            phone, "Hedef yaş grubu?", "Seç", YAS_ROWS
        ),
        ENHANCE_SECIM: lambda: wa.send_buttons(
            phone, "Görsel işleme tercihini seç:", ENHANCE_BUTONLARI
        ),
        POST_TIPI_SECIM: lambda: _send_post_tipi_secim(phone),
        POST_TIPI_ONAY:  lambda: wa.send_buttons(
            phone,
            "Seçilen türleri onaylıyor musun?",
            [("pt_onay_tamam", "Tamamla ✅"), ("pt_onay_degistir", "Değiştir 🔄")],
        ),
        PROMPT_YAZI: lambda: wa.send_text(
            phone, "Sahne / atmosfer yaz ya da *atla* yaz:"
        ),
        GORSEL_BEKLE: lambda: wa.send_text(phone, MSG_FOTO_BEKLE),
        SONUC_ONAY: lambda: wa.send_buttons(
            phone, "Ne yapmak istersin?", SONUC_BUTONLARI
        ),
        ACIKLAMA_ONAY: lambda: _send_caption_onay(phone, s.son_aciklama or ""),
        ACIKLAMA_YAZI: lambda: wa.send_text(phone, "Açıklamanı yaz ve gönder: ✍️"),
        PLAN_SECIM:    lambda: wa.send_buttons(phone, "Ne zaman paylaşmak istersin?", PLAN_BUTONLARI),
        TARIH_YAZI:    lambda: wa.send_text(phone, "Tarih ve saati yaz (*GG.AA.YYYY SS:DD*):"),
        ANA_MENU:      lambda: wa.send_buttons(phone, "Ne yapmak istersin?", ANA_MENU_BUTONLARI),
    }.get(state, lambda: None)()
