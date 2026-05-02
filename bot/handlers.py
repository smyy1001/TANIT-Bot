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
from zoneinfo import ZoneInfo

# Tüm planlama Türkiye saati (TRT, UTC+3) ile yorumlanır.
TR_TZ = ZoneInfo("Europe/Istanbul")

from . import whatsapp as wa
from . import backend
from .i18n import t, DEFAULT_LANG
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
    CAFE_OUTPUT_SECIM,
    CAFE_OUTPUT_ONAY,
    CAFE_ASPECT_SECIM,
)

logger = logging.getLogger(__name__)

KAYIT_URL = os.getenv("KAYIT_URL", "https://example.com/kayit")

# ── Dil algılama ──────────────────────────────────────────────────────────────
# Kullanıcı bu kelimeleri yazarsa İngilizceye geçilir.
_ENGLISH_TRIGGERS = {"İngilizce", "ingilizce", "English", "english", "Eng", "eng", "en", "En", "switch to english", "language english"}
# Bu kelimeleri yazarsa Türkçeye geçilir.
_TURKISH_TRIGGERS = {"Turkish", "Türkish", "turkish", "türkish", "türkce","turkçe", "türkce", "türkçe", "Türkçe", "Turkce", "turkce", "tr", "Tr", "türkçe devam", "switch to turkish"}


def _detect_lang_switch(body: str) -> str | None:
    """Dil değiştirme isteği varsa 'en' veya 'tr' döndür, yoksa None."""
    b = body.strip().lower()
    if b in _ENGLISH_TRIGGERS:
        return "en"
    if b in _TURKISH_TRIGGERS:
        return "tr"
    return None


# ── Menü verileri (dile bağımlı kısımlar handler içinde t() ile üretiliyor) ──

# Post türleri: (id, i18n_key, API değeri, sadece tryon'da göster)
POST_TIPI_SECENEKLER = [
    ("pt_urun",    "post_tipi_urun",    "product_shot",  False),
    ("pt_manken",  "post_tipi_manken",  "model_wearing", True),
    ("pt_cekim",   "post_tipi_cekim",   "photo_shoot",   False),
    ("pt_sirt",    "post_tipi_sirt",    "back_shot",     True),
    ("pt_reklam",  "post_tipi_reklam",  "ad_post",       True),
    ("pt_izgara",  "post_tipi_izgara",  "grid",          False),
]

# Cafe output türleri: (id, i18n_isim_key, i18n_desc_key, API değeri)
CAFE_OUTPUT_SECENEKLER = [
    ("co_studio",     "cafe_output_studio",  "cafe_output_studio_desc",  "studio"),
    ("co_malzemeler", "cafe_output_malzeme", "cafe_output_malzeme_desc", "ingredients"),
    ("co_yasamtarzi", "cafe_output_yasam",   "cafe_output_yasam_desc",   "in_use"),
]


def _ana_menu_butonlari(lang: str):
    return [
        ("menu_icerik",      t(lang, "menu_icerik_btn")),
        ("menu_planlar",     t(lang, "menu_planlar_btn")),
        ("menu_istatistik",  t(lang, "menu_istatistik_btn")),
    ]


def _sonuc_butonlari(lang: str):
    return [
        ("btn_begendim", t(lang, "begendim")),
        ("btn_tekrar",   t(lang, "tekrar_uret")),
    ]


def _plan_butonlari(session) -> list[tuple[str, str]]:
    lang = session.lang
    full = [
        ("plan_simdi",  t(lang, "plan_simdi_btn")),
        ("plan_planla", t(lang, "plan_planla_btn")),
        ("plan_taslak", t(lang, "plan_taslak_btn")),
    ]
    draft_only = [("plan_taslak", t(lang, "plan_taslak_btn"))]
    return full if session.has_instagram_account else draft_only


def _cinsiyet_rows(lang: str):
    return [
        ("c_kadin",  t(lang, "cinsiyet_kadin"),  ""),
        ("c_erkek",  t(lang, "cinsiyet_erkek"),  ""),
        ("c_unisex", t(lang, "cinsiyet_unisex"), ""),
        ("c_atla",   t(lang, "cinsiyet_atla"),   t(lang, "cinsiyet_atla_desc")),
    ]


def _yas_rows(lang: str):
    return [
        ("y_cocuk",    t(lang, "yas_cocuk"),    t(lang, "yas_cocuk_desc")),
        ("y_genc",     t(lang, "yas_genc"),     t(lang, "yas_genc_desc")),
        ("y_yetiskin", t(lang, "yas_yetiskin"), t(lang, "yas_yetiskin_desc")),
        ("y_yasli",    t(lang, "yas_yasli"),    t(lang, "yas_yasli_desc")),
        ("y_atla",     t(lang, "yas_atla"),     t(lang, "yas_atla_desc")),
    ]


def _cafe_onay_butonlari(lang: str):
    return [
        ("co_onay_tamam",    t(lang, "onayla")),
        ("co_onay_degistir", t(lang, "degistir")),
    ]


# ── Giriş noktası ─────────────────────────────────────────────────────────────
def handle_message(msg: dict):
    phone = msg["from"].lstrip("+")
    msg_type = msg.get("type")
    session = store.get(phone)
    lang = session.lang

    logger.info(f"[{phone}] state={session.state} type={msg_type} lang={lang}")

    # ── Global komutlar ───────────────────────────────────────────────────────
    if msg_type == "text":
        body = msg.get("text", {}).get("body", "").strip()
        body_lower = body.lower()

        # Dil değiştirme — her state'te çalışır
        new_lang = _detect_lang_switch(body_lower)
        if new_lang and new_lang != lang:
            store.update(phone, lang=new_lang)
            lang = new_lang
            msg_key = "dil_degisti_en" if new_lang == "en" else "dil_degisti_tr"
            wa.send_text(phone, t(lang, msg_key))
            # Mevcut menüyü tekrar göster
            if session.state not in (GIRIS, BEKLE_EMAIL):
                _resend_current_menu(phone, session.state)
            return

        # İptal
        _CANCEL_WORDS = {"iptal", "ıptal", "İptal", "iptal", "vazgeç", "cancel"}
        if body_lower in {w.lower() for w in _CANCEL_WORDS}:
            if session.state not in (GIRIS, ANA_MENU, BEKLE_EMAIL):
                store.update(phone, state=ANA_MENU)
                wa.send_text(phone, t(lang, "msg_iptal"))
                wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
                return

        # Yardım
        _HELP_WORDS = {"yardım", "yardim", "help", "yardım al"}
        if body_lower in _HELP_WORDS:
            wa.send_text(phone, t(lang, "msg_yardim"))
            if session.state == ANA_MENU:
                wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
            return

    if session.state == GIRIS:
        _handle_giris(phone, msg, lang)
        return

    if session.state == ANA_MENU:
        if msg_type == "interactive":
            interactive = msg.get("interactive", {})
            bid = interactive.get("button_reply", {}).get("id", "")
            if bid:
                _handle_selection(phone, ANA_MENU, bid)
                return
        wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
        return

    if session.state == BEKLE_EMAIL:
        if msg_type == "text":
            email = msg.get("text", {}).get("body", "").strip().lower()
            if "@" in email and "." in email:
                _handle_email_verify(phone, email, lang)
            else:
                wa.send_text(phone, t(lang, "gecersiz_email"))
        else:
            wa.send_text(phone, t(lang, "email_text_only"))
        return

    # List-reply states
    _LIST_ONLY = (CINSIYET_SECIM, YAS_SECIM)
    if session.state in _LIST_ONLY:
        if msg_type == "interactive":
            lid = msg.get("interactive", {}).get("list_reply", {}).get("id", "")
            if lid:
                _handle_selection(phone, session.state, lid)
                return
        wa.send_text(phone, t(lang, "msg_anlayamadim"))
        _resend_current_menu(phone, session.state)
        return

    # Button-reply states
    _BTN_ONLY = (
        ANA_MENU, POST_TIPI_ONAY, SONUC_ONAY, ACIKLAMA_ONAY, PLAN_SECIM,
        CAFE_OUTPUT_ONAY, "TARIH_ONAY",
    )
    if session.state in _BTN_ONLY:
        if msg_type == "interactive":
            bid = msg.get("interactive", {}).get("button_reply", {}).get("id", "")
            if bid:
                _handle_selection(phone, session.state, bid)
                return
        wa.send_text(phone, t(lang, "msg_anlayamadim"))
        _resend_current_menu(phone, session.state)
        return

    # Post türü çoklu seçim (numara girişi)
    if session.state == POST_TIPI_SECIM:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            _handle_post_tipi_secim(phone, body)
        else:
            wa.send_text(phone, t(lang, "post_tipi_text_only"))
            _resend_current_menu(phone, POST_TIPI_SECIM)
        return

    # Cafe output çoklu seçim (numara girişi)
    if session.state == CAFE_OUTPUT_SECIM:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            _handle_cafe_output_secim(phone, body)
        else:
            wa.send_text(phone, t(lang, "cafe_output_text_only"))
            _resend_current_menu(phone, CAFE_OUTPUT_SECIM)
        return

    # Free-text campaign prompt (optional)
    if session.state == PROMPT_YAZI:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            _SKIP_WORDS = {"atla", "geç", "skip", "-", ""}
            prompt = None if body.lower() in _SKIP_WORDS else body

            if session.kategori == KAT_CAFE:
                store.update(phone, user_prompt=prompt, food_aspect_preset="square")
                if prompt:
                    wa.send_text(phone, t(lang, "prompt_kaydedildi"))
                _send_cafe_output_secim(phone)
            else:
                store.update(phone, user_prompt=prompt, state=GORSEL_BEKLE)
                if prompt:
                    wa.send_text(phone, t(lang, "prompt_kaydedildi") + "\n\n" + t(lang, "msg_foto_bekle"))
                else:
                    wa.send_text(phone, t(lang, "msg_foto_bekle"))
        else:
            wa.send_text(phone, t(lang, "prompt_text_only"))
        return

    if session.state == TARIH_YAZI:
        if msg_type == "text":
            body = msg.get("text", {}).get("body", "").strip()
            _handle_tarih_yazi(phone, body)
        else:
            wa.send_text(phone, t(lang, "tarih_text_only"))
        return

    if session.state == ACIKLAMA_YAZI:
        if msg_type == "text":
            metin = msg.get("text", {}).get("body", "").strip()
            if metin:
                store.update(phone, son_aciklama=metin, state=ACIKLAMA_ONAY)
                _send_caption_onay(phone, metin)
            else:
                wa.send_text(phone, t(lang, "aciklama_bos"))
        else:
            wa.send_text(phone, t(lang, "aciklama_text_only"))
        return

    if session.state == GORSEL_BEKLE:
        if msg_type == "image":
            _handle_gorsel(phone, msg)
        else:
            wa.send_text(phone, t(lang, "msg_anlayamadim"))
            wa.send_text(phone, t(lang, "msg_foto_bekle"))
        return

    if session.state == ISLEM_BEKLE:
        wa.send_text(phone, t(lang, "uretim_devam"))
        return

    wa.send_text(phone, t(lang, "msg_anlayamadim"))
    _resend_current_menu(phone, session.state)


# ── Auth ──────────────────────────────────────────────────────────────────────
def _handle_giris(phone: str, msg: dict, lang: str):
    """İlk mesaj — önce dil kontrolü yap, sonra backend auth."""
    if msg.get("type") == "text":
        body = msg.get("text", {}).get("body", "").strip().lower()
        new_lang = _detect_lang_switch(body)
        if new_lang:
            store.update(phone, lang=new_lang)
            lang = new_lang

    res = backend.check_user_by_phone(phone)
    if res:
        _auth_success(phone, res)
        return

    store.update(phone, state=BEKLE_EMAIL)
    wa.send_text(phone, t(lang, "bekle_email_prompt"))


def _handle_email_verify(phone: str, email: str, lang: str):
    res = backend.check_user_by_email(email)
    if not res:
        wa.send_text(phone, t(lang, "hesap_bulunamadi", email=email, url=KAYIT_URL))
        return
    store.update(phone, email=email)
    _auth_success(phone, res)


def _auth_success(phone: str, res: dict):
    session = store.get(phone)
    lang = session.lang
    kategori = res.get("kategori")
    industry = res.get("company_industry")
    bot_token = res.get("bot_token")
    has_ig = bool(res.get("has_instagram_account", False))
    kat_isim = t(lang, "kat_giyim") if kategori == KAT_GIYIM else t(lang, "kat_cafe")

    store.update(
        phone,
        kategori=kategori,
        company_industry=industry,
        bot_token=bot_token,
        has_instagram_account=has_ig,
        state=ANA_MENU,
    )
    wa.send_text(phone, t(lang, "auth_success", kat_isim=kat_isim, industry=industry or "Genel"))
    if not has_ig:
        wa.send_text(phone, t(lang, "msg_no_instagram"))
    wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))


# ── Merkezi seçim yönlendirici ────────────────────────────────────────────────
def _handle_selection(phone: str, state: str, selection: str):
    session = store.get(phone)
    lang = session.lang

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
        wa.send_list(phone, t(lang, "yas_soru"), t(lang, "cinsiyet_sec"), _yas_rows(lang))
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
        store.update(phone, yas_grubu=yas, enhancement="tryon")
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
        if selection == "btn_begendim":
            wa.send_text(phone, t(lang, "aciklama_uretiliyor"))
            caption = backend.generate_caption(
                bot_token=session.bot_token,
                cinsiyet=session.cinsiyet,
                yas_grubu=session.yas_grubu,
                user_prompt=session.user_prompt,
            )
            if not caption:
                wa.send_text(phone, t(lang, "aciklama_uretildi"))
                return
            store.update(phone, son_aciklama=caption, state=ACIKLAMA_ONAY)
            _send_caption_onay(phone, caption)
        elif selection == "btn_tekrar":
            store.set_state(phone, GORSEL_BEKLE)
            wa.send_text(phone, t(lang, "yeni_foto_gonder"))
        return

    # Step 9: Caption onayı
    if state == ACIKLAMA_ONAY:
        if selection == "aciklama_onayla":
            store.set_state(phone, PLAN_SECIM)
            if not session.has_instagram_account:
                wa.send_text(phone, t(lang, "msg_no_instagram"))
            wa.send_buttons(phone, t(lang, "plan_soru"), _plan_butonlari(session))
        elif selection == "aciklama_duzenle":
            store.set_state(phone, ACIKLAMA_YAZI)
            wa.send_text(phone, t(lang, "aciklama_yaz_prompt"))
        elif selection == "aciklama_tekrar":
            wa.send_text(phone, t(lang, "aciklama_yeniden"))
            caption = backend.generate_caption(
                bot_token=session.bot_token,
                cinsiyet=session.cinsiyet,
                yas_grubu=session.yas_grubu,
                user_prompt=session.user_prompt,
            )
            if not caption:
                wa.send_text(phone, t(lang, "aciklama_uretildi"))
                return
            store.update(phone, son_aciklama=caption)
            _send_caption_onay(phone, caption)
        return

    # Ana menü
    if state == ANA_MENU:
        if selection == "menu_icerik":
            _start_content_flow(phone)
        elif selection == "menu_planlar":
            _goster_planlar(phone)
        elif selection == "menu_istatistik":
            _goster_istatistik(phone)
        return

    # Cafe / restoran: çıktı türleri seçim onayı
    if state == CAFE_OUTPUT_ONAY:
        if selection == "co_onay_tamam":
            _run_cafe_generation(phone)
        elif selection == "co_onay_degistir":
            _send_cafe_output_secim(phone)
        else:
            _resend_current_menu(phone, state)
        return

    # Tarih onayı
    if state == "TARIH_ONAY":
        if selection == "tarih_onayla":
            _paylasimi_tamamla(phone, save_as_draft=False, scheduled_at=session.son_scheduled_at)
        elif selection == "tarih_degistir":
            store.set_state(phone, TARIH_YAZI)
            wa.send_text(phone, t(lang, "tarih_yeniden"))
        return

    # Step 10: Paylaşım planı
    if state == PLAN_SECIM:
        if selection in ("plan_simdi", "plan_planla") and not session.has_instagram_account:
            wa.send_text(phone, t(lang, "msg_no_instagram_at_publish"))
            wa.send_buttons(phone, t(lang, "plan_soru"), _plan_butonlari(session))
            return
        if selection == "plan_simdi":
            _paylasimi_tamamla(phone, save_as_draft=False, scheduled_at=None)
        elif selection == "plan_planla":
            store.set_state(phone, TARIH_YAZI)
            wa.send_text(phone, t(lang, "plan_tarih_soru"))
        elif selection == "plan_taslak":
            _paylasimi_tamamla(phone, save_as_draft=True, scheduled_at=None)
        else:
            _resend_current_menu(phone, state)
        return

    wa.send_text(phone, t(lang, "msg_anlayamadim"))
    _resend_current_menu(phone, state)


# ── Tarih/saat girişi ─────────────────────────────────────────────────────────
def _handle_tarih_yazi(phone: str, body: str):
    """Kullanıcının girdiği GG.AA.YYYY SS:DD formatını Türkiye saati olarak yorumla."""
    lang = store.get(phone).lang
    try:
        dt_naive = datetime.strptime(body.strip(), "%d.%m.%Y %H:%M")
        dt_tr = dt_naive.replace(tzinfo=TR_TZ)
        dt_utc = dt_tr.astimezone(timezone.utc)
        if dt_utc <= datetime.now(timezone.utc):
            wa.send_text(phone, t(lang, "tarih_gecmis"))
            return
        scheduled_at = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        store.update(phone, son_scheduled_at=scheduled_at)
        wa.send_text(phone, t(lang, "tarih_onay", dt=dt_naive.strftime("%d %B %Y, %H:%M")))
        wa.send_buttons(
            phone,
            t(lang, "tarih_onay_baslik"),
            [
                ("tarih_onayla",  t(lang, "tarih_onayla_btn")),
                ("tarih_degistir", t(lang, "tarih_degistir_btn")),
            ],
        )
        store.set_state(phone, "TARIH_ONAY")
    except ValueError:
        wa.send_text(phone, t(lang, "tarih_format_hata"))


# ── Görsel işleme ─────────────────────────────────────────────────────────────
def _handle_gorsel(phone: str, msg: dict):
    session = store.get(phone)
    lang = session.lang

    img_bytes = wa.download_image(msg["image"]["id"])
    if not img_bytes:
        wa.send_text(phone, t(lang, "foto_alinamadi"))
        return

    if session.kategori == KAT_CAFE:
        store.update(phone, pending_image_bytes=img_bytes, state=PROMPT_YAZI)
        wa.send_text(phone, t(lang, "foto_alindi"))
        wa.send_text(phone, t(lang, "prompt_soru_cafe"))
        return

    # Giyim akışı
    store.set_state(phone, ISLEM_BEKLE)
    wa.send_text(phone, t(lang, "foto_alindi"))
    wa.send_text(phone, t(lang, "uretim_basliyor"))
    result, job_id = backend.generate_images(
        bot_token=session.bot_token,
        image_bytes=img_bytes,
        enhancement=session.enhancement or "none",
        cinsiyet=session.cinsiyet,
        yas_grubu=session.yas_grubu,
        user_prompt=session.user_prompt,
        post_types=session.secili_post_tipleri or None,
    )

    if store.get(phone).state == ANA_MENU:
        logger.info(f"[{phone}] {t(lang, 'gorsel_iptal_edildi')}")
        return

    if not result:
        wa.send_text(phone, t(lang, "msg_backend_hata"))
        store.set_state(phone, GORSEL_BEKLE)
        return

    store.update(phone, son_gorsel_urls=result, son_job_id=job_id)
    for i, url in enumerate(result, 1):
        label = t(lang, "gorsel_label", i=i, total=len(result)) if len(result) > 1 else ""
        wa.send_image_url(phone, url, label)

    store.update(phone, state=SONUC_ONAY)
    wa.send_buttons(phone, t(lang, "gorsel_hazirlandi"), _sonuc_butonlari(lang))


def _run_cafe_generation(phone: str):
    session = store.get(phone)
    lang = session.lang
    img_bytes = session.pending_image_bytes
    if not img_bytes:
        wa.send_text(phone, t(lang, "cafe_foto_yok"))
        store.set_state(phone, GORSEL_BEKLE)
        wa.send_text(phone, t(lang, "msg_foto_bekle"))
        return

    store.set_state(phone, ISLEM_BEKLE)
    wa.send_text(phone, t(lang, "uretim_basliyor"))

    result, job_id, category = backend.generate_food_images(
        bot_token=session.bot_token,
        image_bytes=img_bytes,
        post_types=session.secili_food_post_tipleri or None,
        aspect_preset=session.food_aspect_preset or "square",
    )
    if category:
        logger.info(f"[{phone}] Food kategori tespit edildi: {category}")

    store.update(phone, pending_image_bytes=None)

    if store.get(phone).state == ANA_MENU:
        logger.info(f"[{phone}] {t(lang, 'gorsel_iptal_edildi')}")
        return

    if not result:
        wa.send_text(phone, t(lang, "msg_backend_hata"))
        store.set_state(phone, ANA_MENU)
        wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
        return

    store.update(phone, son_gorsel_urls=result, son_job_id=job_id)
    for i, url in enumerate(result, 1):
        label = t(lang, "gorsel_label", i=i, total=len(result)) if len(result) > 1 else ""
        wa.send_image_url(phone, url, label)

    store.update(phone, state=SONUC_ONAY)
    wa.send_buttons(phone, t(lang, "gorsel_hazirlandi"), _sonuc_butonlari(lang))


# ── Yardımcılar ───────────────────────────────────────────────────────────────
def _start_content_flow(phone: str):
    session = store.get(phone)
    lang = session.lang
    if session.kategori == KAT_CAFE:
        store.update(
            phone,
            secili_food_post_tipleri=[],
            food_aspect_preset=None,
            user_prompt=None,
            pending_image_bytes=None,
            state=GORSEL_BEKLE,
        )
        wa.send_text(phone, t(lang, "cafe_basliyor"))
        wa.send_text(phone, t(lang, "msg_foto_bekle"))
        return

    # Default: giyim akışı
    store.set_state(phone, CINSIYET_SECIM)
    wa.send_list(phone, t(lang, "cinsiyet_soru"), t(lang, "cinsiyet_sec"), _cinsiyet_rows(lang))


def _send_cafe_output_secim(phone: str):
    session = store.get(phone)
    lang = session.lang
    lines = [t(lang, "cafe_output_soru")]
    for i, (_, isim_key, desc_key, _api) in enumerate(CAFE_OUTPUT_SECENEKLER, 1):
        lines.append(f"{i}. {t(lang, isim_key)} — _{t(lang, desc_key)}_")
    lines.append(t(lang, "cafe_output_format"))
    store.set_state(phone, CAFE_OUTPUT_SECIM)
    wa.send_text(phone, "\n".join(lines))


def _handle_cafe_output_secim(phone: str, body: str):
    session = store.get(phone)
    lang = session.lang
    _ALL_WORDS = {"hepsi", "hepsini", "tümü", "tumü", "tumu", "all"}
    if body.lower() in _ALL_WORDS:
        secili = [s[3] for s in CAFE_OUTPUT_SECENEKLER]
    else:
        nums = re.findall(r"\d+", body)
        secili = []
        gecersiz = []
        for n in nums:
            idx = int(n) - 1
            if 0 <= idx < len(CAFE_OUTPUT_SECENEKLER):
                api_val = CAFE_OUTPUT_SECENEKLER[idx][3]
                if api_val not in secili:
                    secili.append(api_val)
            else:
                gecersiz.append(n)
        if gecersiz:
            wa.send_text(phone, t(lang, "cafe_output_gecersiz", nums=", ".join(gecersiz)))
            _send_cafe_output_secim(phone)
            return
        if not secili:
            wa.send_text(phone, t(lang, "cafe_output_en_az_bir"))
            _resend_current_menu(phone, CAFE_OUTPUT_SECIM)
            return

    isim_map = {s[3]: t(lang, s[1]) for s in CAFE_OUTPUT_SECENEKLER}
    secili_isimler = "\n".join(f"✅ {isim_map[v]}" for v in secili)
    store.update(phone, secili_food_post_tipleri=secili, state=CAFE_OUTPUT_ONAY)
    wa.send_buttons(
        phone,
        t(lang, "cafe_output_onay_soru", secili=secili_isimler),
        _cafe_onay_butonlari(lang),
    )


def _send_caption_onay(phone: str, caption: str):
    lang = store.get(phone).lang
    wa.send_text(phone, t(lang, "aciklama_oneriyor", caption=caption))
    wa.send_buttons(
        phone,
        t(lang, "aciklama_onayla_soru"),
        [
            ("aciklama_onayla",  t(lang, "aciklama_onayla_btn")),
            ("aciklama_duzenle", t(lang, "aciklama_duzenle_btn")),
            ("aciklama_tekrar",  t(lang, "aciklama_tekrar_btn")),
        ],
    )


def _goster_planlar(phone: str):
    session = store.get(phone)
    lang = session.lang
    summary = backend.get_summary(session.bot_token)
    if not summary:
        wa.send_text(phone, t(lang, "planlar_hata"))
        wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
        return

    has_ig = bool(summary.get("has_instagram_account", session.has_instagram_account))
    if has_ig != session.has_instagram_account:
        store.update(phone, has_instagram_account=has_ig)

    scheduled_count = summary.get("scheduled_count", 0)
    upcoming = summary.get("upcoming", [])
    draft_count = summary.get("draft_count", 0)
    drafts = summary.get("drafts", [])

    lines = []

    lines.append(t(lang, "planlar_baslik_planlanan"))
    if scheduled_count == 0:
        lines.append(t(lang, "planlar_planlanan_bos"))
    else:
        lines.append(t(lang, "planlar_planlanan_var", count=scheduled_count))
        for i, item in enumerate(upcoming, 1):
            try:
                dt_utc = datetime.fromisoformat(item["scheduled_at"].replace("Z", "+00:00"))
                dt_tr = dt_utc.astimezone(TR_TZ)
                dt_str = dt_tr.strftime("%d %b %Y, %H:%M") + " (TR)"
            except Exception:
                dt_str = item.get("scheduled_at", "")
            caption_preview = (item.get("caption") or "")[:60]
            if len(item.get("caption") or "") > 60:
                caption_preview += "..."
            lines.append(
                f"*{i}.* 🕐 {dt_str}\n   _{caption_preview or t(lang, 'planlar_aciklama_yok')}_"
            )

    lines.append(t(lang, "planlar_baslik_taslak"))
    if draft_count == 0:
        lines.append(t(lang, "planlar_taslak_bos"))
    else:
        lines.append(t(lang, "planlar_taslak_var", count=draft_count))
        for i, d in enumerate(drafts, 1):
            caption = (d.get("caption") or "")[:60]
            if len(d.get("caption") or "") > 60:
                caption += "..."
            lines.append(f"*{i}.* _{caption or t(lang, 'planlar_aciklama_yok')}_")

    wa.send_text(phone, "\n".join(lines))
    wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))


def _goster_istatistik(phone: str):
    session = store.get(phone)
    lang = session.lang

    if not session.has_instagram_account:
        wa.send_text(phone, t(lang, "istatistik_no_ig"))
        wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
        return

    insights = backend.get_insights(session.bot_token)
    if insights is None:
        wa.send_text(phone, t(lang, "istatistik_hata"))
        wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
        return

    if not insights.get("available"):
        wa.send_text(phone, t(lang, "istatistik_no_permission"))
        wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))
        return

    def _fmt(val) -> str:
        return str(val) if val is not None else "-"

    username = insights.get("username")
    baslik = t(lang, "istatistik_baslik") + (f" — @{username}" if username else "")
    icerik = t(
        lang,
        "istatistik_icerik",
        followers=_fmt(insights.get("followers_count")),
        follows=_fmt(insights.get("follows_count")),
        media=_fmt(insights.get("media_count")),
        profile_views=_fmt(insights.get("profile_views_30d")),
        reach=_fmt(insights.get("reach_30d")),
        interactions=_fmt(insights.get("total_interactions_30d")),
        engaged=_fmt(insights.get("accounts_engaged_30d")),
    )
    wa.send_text(phone, f"{baslik}\n\n{icerik}")
    wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang))


def _paylasimi_tamamla(phone: str, save_as_draft: bool = False, scheduled_at: str | None = None):
    session = store.get(phone)
    lang = session.lang

    if save_as_draft:
        wa.send_text(phone, t(lang, "publish_taslak"))
    elif scheduled_at:
        wa.send_text(phone, t(lang, "publish_planlaniyor"))
    else:
        wa.send_text(phone, t(lang, "publish_yukleniyor"))

    success, error_code = backend.publish_content(
        bot_token=session.bot_token,
        caption=session.son_aciklama,
        image_urls=session.son_gorsel_urls,
        job_id=session.son_job_id,
        scheduled_at=scheduled_at,
        save_as_draft=save_as_draft,
    )

    if success:
        if save_as_draft:
            wa.send_text(phone, t(lang, "publish_ok_taslak"))
        elif scheduled_at:
            wa.send_text(phone, t(lang, "publish_ok_planla"))
        else:
            wa.send_text(phone, t(lang, "publish_ok_simdi"))
        store.update(phone, state=ANA_MENU, has_instagram_account=session.has_instagram_account)
        wa.send_buttons(phone, t(lang, "publish_devam_soru"), _ana_menu_butonlari(lang))
        return

    if error_code == backend.PUBLISH_ERROR_INSTAGRAM_MISSING:
        store.update(phone, has_instagram_account=False, state=PLAN_SECIM)
        wa.send_text(phone, t(lang, "msg_no_instagram_at_publish"))
        wa.send_buttons(
            phone,
            t(lang, "publish_soru"),
            [("plan_taslak", t(lang, "plan_taslak_btn"))],
        )
        return

    wa.send_text(phone, t(lang, "publish_hata"))


def _send_post_tipi_secim(phone: str):
    session = store.get(phone)
    lang = session.lang
    is_tryon = session.enhancement == "tryon"
    secenekler = [s for s in POST_TIPI_SECENEKLER if not s[3] or is_tryon]
    lines = [t(lang, "post_tipi_soru")]
    for i, (_, isim_key, _, _) in enumerate(secenekler, 1):
        lines.append(f"{i}. {t(lang, isim_key)}")
    lines.append(t(lang, "post_tipi_format"))
    store.update(phone, state=POST_TIPI_SECIM)
    wa.send_text(phone, "\n".join(lines))


def _handle_post_tipi_secim(phone: str, body: str):
    session = store.get(phone)
    lang = session.lang
    is_tryon = session.enhancement == "tryon"
    secenekler = [s for s in POST_TIPI_SECENEKLER if not s[3] or is_tryon]

    _ALL_WORDS = {"hepsi", "hepsini", "tümü", "tumü", "tumu", "all"}
    if body.lower() in _ALL_WORDS:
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
            wa.send_text(phone, t(lang, "post_tipi_gecersiz", nums=", ".join(gecersiz)))
            _send_post_tipi_secim(phone)
            return
        if not secili:
            wa.send_text(phone, t(lang, "post_tipi_en_az_bir"))
            _resend_current_menu(phone, POST_TIPI_SECIM)
            return

    isim_map = {s[2]: t(lang, s[1]) for s in POST_TIPI_SECENEKLER}
    secili_isimler = "\n".join(f"✅ {isim_map[v]}" for v in secili)
    store.update(phone, secili_post_tipleri=secili, state=POST_TIPI_ONAY)
    wa.send_buttons(
        phone,
        t(lang, "post_tipi_onay_soru", secili=secili_isimler),
        [
            ("pt_onay_tamam",    t(lang, "onayla")),
            ("pt_onay_degistir", t(lang, "degistir")),
        ],
    )


def _post_tipi_onaylandi(phone: str):
    lang = store.get(phone).lang
    store.set_state(phone, PROMPT_YAZI)
    wa.send_text(phone, t(lang, "prompt_soru_giyim"))


def _resend_current_menu(phone: str, state: str):
    s = store.get(phone)
    lang = s.lang
    {
        CINSIYET_SECIM: lambda: wa.send_list(
            phone, t(lang, "resend_cinsiyet"), t(lang, "cinsiyet_sec"), _cinsiyet_rows(lang)
        ),
        YAS_SECIM: lambda: wa.send_list(
            phone, t(lang, "resend_yas"), t(lang, "cinsiyet_sec"), _yas_rows(lang)
        ),
        POST_TIPI_SECIM: lambda: _send_post_tipi_secim(phone),
        POST_TIPI_ONAY: lambda: wa.send_buttons(
            phone,
            t(lang, "resend_post_tipi_onay"),
            [
                ("pt_onay_tamam",    t(lang, "onayla")),
                ("pt_onay_degistir", t(lang, "degistir")),
            ],
        ),
        PROMPT_YAZI: lambda: wa.send_text(phone, t(lang, "resend_prompt")),
        GORSEL_BEKLE: lambda: wa.send_text(phone, t(lang, "msg_foto_bekle")),
        SONUC_ONAY: lambda: wa.send_buttons(
            phone, t(lang, "gorsel_hazirlandi"), _sonuc_butonlari(lang)
        ),
        ACIKLAMA_ONAY: lambda: _send_caption_onay(phone, s.son_aciklama or ""),
        ACIKLAMA_YAZI: lambda: wa.send_text(phone, t(lang, "resend_aciklama_yaz")),
        PLAN_SECIM:    lambda: wa.send_buttons(phone, t(lang, "resend_plan"), _plan_butonlari(s)),
        TARIH_YAZI:    lambda: wa.send_text(phone, t(lang, "resend_tarih")),
        ANA_MENU:      lambda: wa.send_buttons(phone, t(lang, "ana_menu_soru"), _ana_menu_butonlari(lang)),
        CAFE_OUTPUT_SECIM: lambda: _send_cafe_output_secim(phone),
        CAFE_OUTPUT_ONAY:  lambda: wa.send_buttons(
            phone, t(lang, "resend_cafe_onay"), _cafe_onay_butonlari(lang)
        ),
    }.get(state, lambda: None)()
