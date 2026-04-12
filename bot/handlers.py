"""
Konuşma akışının tüm mantığı burada.
Kategori (giyim / cafe_restoran) backend'den gelir ve tüm manuel
seçim akışını belirler. Ortak akış (giriş, içerik türü, stil menüsü,
görsel işleme, sonuç, açıklama) paylaşılır.
"""

import logging
import os
from . import whatsapp as wa
from . import backend
from .states import (
    store,
    KAT_GIYIM,
    KAT_CAFE,
    GIRIS,
    BEKLE_EMAIL,
    ICERIK_SECIM,
    ANA_MENU,
    ADET_SECIM,
    STIL_MENU,
    MANUEL_CINSIYET,
    MANUEL_YAS,
    MANUEL_MODEL,
    MANUEL_CEKIM,
    CAFE_KONU,
    CAFE_ORTAM,
    CAFE_ISIK,
    CAFE_TON,
    GORSEL_BEKLE,
    ISLEM_BEKLE,
    SONUC_ONAY,
    TEKRAR_MENU,
    ACIKLAMA_ONAY,
    ACIKLAMA_YAZI,
)

logger = logging.getLogger(__name__)

# ── Sabit metinler ────────────────────────────────────────────────────────────
KAYIT_URL = os.getenv("KAYIT_URL", "https://example.com/kayit")
MSG_KAYTISIZ = (
    "Üzgünüm, bu numarayla kayıtlı bir hesap bulunamadı. 🚫\n\n"
    f"Hemen kayıt olmak için:\n{KAYIT_URL}"
)
MSG_IPTAL = (
    "İşlem iptal edildi 🚫!\n"
    "Yeni bir içerik oluşturmak için herhangi bir mesaj gönder."
)
MSG_ADET_SOR = "Bu post için kaç fotoğraf olsun? (1 ile 5 arasında)"
MSG_FOTO_BEKLE = "Harika! Şimdi fotoğrafını gönder 📸"
MSG_HATA = "Bir hata oluştu, lütfen tekrar dene. 🔄"
MSG_BACKEND_HATA = "Görsel oluşturulamadı. Lütfen tekrar dene. 😔"
MSG_ANLAYAMADIM = "Lütfen aşağıdaki seçeneklerden birini kullan. 👇"

# ── Ortak menü verileri ───────────────────────────────────────────────────────
ICERIK_ROWS = [
    ("btn_post", "Post", "1-5 fotoğraf"),
    ("btn_reels", "Reels", "Video için görsel set"),
    ("btn_story", "Story", "Dikey format"),
    ("btn_carousel", "Carousel", "Çoklu kaydırmalı görsel"),
]
ADET_ROWS = [
    ("adet_1", "1 Fotoğraf", "Tek güçlü görsel"),
    ("adet_2", "2 Fotoğraf", "İkili kompozisyon"),
    ("adet_3", "3 Fotoğraf", "Üçlü set"),
    ("adet_4", "4 Fotoğraf", "Dörtlü kolaj"),
    ("adet_5", "5 Fotoğraf", "Tam galeri"),
]
STIL_BUTONLARI = [("btn_ai", "Yapay zekaya bırak"), ("btn_manuel", "Ben seçeceğim")]
SONUC_BUTONLARI = [("btn_begendim", "Beğendim ✅"), ("btn_tekrar", "Tekrar üret 🔄")]

# ── Giyim manuel menü verileri ────────────────────────────────────────────────
CINSIYET_ROWS = [
    ("c_erkek", "Erkek", ""),
    ("c_kadin", "Kadın", ""),
    ("c_unisex", "Unisex", ""),
]
YAS_ROWS = [
    ("y_cocuk",   "Çocuk",    "0-12 yaş"),
    ("y_genc",    "Genç",     "13-19 yaş"),
    ("y_yetiskin","Yetişkin", "20-54 yaş"),
    ("y_yasli",   "Yaşlı",    "55+ yaş"),
]
MODEL_ROWS = [
    ("m_model", "Model", "İnsan modelle çekim"),
    ("m_modelsiz", "Modelsiz", "Sadece ürün"),
    ("m_her_ikisi", "Her ikisi", "Model ve modelsiz"),
]
CEKIM_ROWS = [
    ("k_studyo", "Stüdyo", "Beyaz/düz arka plan"),
    ("k_ic_mekan", "İç mekan", "Ev, ofis vb."),
    ("k_dis_mekan", "Dış mekan", "Sokak, doğa vb."),
]

# ── Cafe/restoran manuel menü verileri ────────────────────────────────────────
CAFE_KONU_ROWS = [
    ("ck_yemek", "Yemek", "Ana yemek, tabak"),
    ("ck_icecek", "İçecek", "Kahve, kokteyl vb."),
    ("ck_tatli", "Tatlı", "Pasta, tatlı tabağı"),
    ("ck_atmosfer", "Atmosfer/Mekan", "İç/dış mekan genel"),
    ("ck_menu", "Menü tanıtımı", "Yeni ürün, kampanya"),
]
CAFE_ORTAM_ROWS = [
    ("co_masa", "Masa üstü", "Flat lay çekim"),
    ("co_servis", "Servis anı", "Garson, sunum"),
    ("co_ic", "İç mekan", "Restoran / cafe içi"),
    ("co_dis", "Dış mekan", "Teras, bahçe"),
]
CAFE_ISIK_ROWS = [
    ("ci_gunduz", "Gündüz", "Doğal ışık"),
    ("ci_gece", "Gece / loş", "Ambiyans ışığı"),
    ("ci_studyo", "Stüdyo ışığı", "Flaş, softbox"),
]
CAFE_TON_ROWS = [
    ("ct_luks", "Lüks & minimal", "Sade, şık"),
    ("ct_sicak", "Sıcak & samimi", "Rahat, davetkar"),
    ("ct_eglenceli", "Eğlenceli & renkli", "Canlı, dinamik"),
    ("ct_rustik", "Rustik & doğal", "Ahşap, doğal dokular"),
]


# ── Giriş noktası ─────────────────────────────────────────────────────────────
def handle_message(msg: dict):
    phone = msg["from"]
    msg_type = msg.get("type")
    session = store.get(phone)

    logger.info(
        f"[{phone}] kat={session.kategori} state={session.state} type={msg_type}"
    )

    # ── Global iptal komutu ────────────────────────────────────────────────────
    if msg_type == "text":
        body = msg.get("text", {}).get("body", "").strip().lower()
        if body in ("iptal", "İptal", "Iptal", "vazgeç", "sıfırla"):
            if session.state != GIRIS:
                store.reset(phone)
                wa.send_text(phone, MSG_IPTAL)
                return
            # GIRIS state'indeyse zaten baştan başlıyor, iptal gereksiz

    if session.state == GIRIS:
        _handle_giris(phone)
        return

    if session.state == BEKLE_EMAIL:
        if msg_type == "text":
            email = msg.get("text", {}).get("body", "").strip().lower()
            if "@" in email and "." in email:
                _handle_email_verify(phone, email)
            else:
                wa.send_text(
                    phone, "Geçersiz bir e-posta adresi yazdınız. Tekrar dener misiniz?"
                )
        else:
            wa.send_text(phone, "Lütfen e-posta adresinizi metin olarak gönderin. ✍️")
        return

    _LIST_ONLY = (
        ICERIK_SECIM,
        ADET_SECIM,
        MANUEL_CINSIYET,
        MANUEL_YAS,
        MANUEL_MODEL,
        MANUEL_CEKIM,
        CAFE_KONU,
        CAFE_ORTAM,
        CAFE_ISIK,
        CAFE_TON,
    )
    if session.state in _LIST_ONLY:
        if msg_type == "interactive":
            lid = msg.get("interactive", {}).get("list_reply", {}).get("id", "")
            if lid:
                _handle_selection(phone, session.state, lid)
                return
        wa.send_text(phone, MSG_ANLAYAMADIM)
        _resend_current_menu(phone, session.state)
        return

    _BTN_ONLY = (STIL_MENU, TEKRAR_MENU, SONUC_ONAY, ACIKLAMA_ONAY)
    if session.state in _BTN_ONLY:
        if msg_type == "interactive":
            bid = msg.get("interactive", {}).get("button_reply", {}).get("id", "")
            if bid:
                _handle_selection(phone, session.state, bid)
                return
        wa.send_text(phone, MSG_ANLAYAMADIM)
        _resend_current_menu(phone, session.state)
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


# ── Giriş: Karşılama ve Email Sorma ───────────────────────────────────────────
def _handle_giris(phone: str):
    # Önce telefon numarası ile kontrol et (Back-end hazır olunca aktifleşecek)
    res = backend.check_user_by_phone(phone)

    if res:
        # Numara kayıtlıysa direkt devam et
        kategori = res.get("kategori")
        industry = res.get("company_industry")
        kat_isim = "👗 Giyim" if kategori == KAT_GIYIM else "☕ Cafe / Restoran"

        store.update(
            phone,
            kategori=kategori,
            company_industry=industry,
            state=ICERIK_SECIM,
        )
        wa.send_text(
            phone,
            f"Hoş geldiniz! 👋 Sizi numaranızdan tanıdık.\nHesap türü: *{kat_isim}* ({industry or 'Genel'})\n\n"
            f"💡 İstediğin zaman *iptal* yazarak süreci sıfırlayabilirsin.",
        )
        wa.send_list(
            phone, "Ne tür bir içerik oluşturmak istersin?", "İçerik Türleri", ICERIK_ROWS
        )
        return

    # Numara bulunamadıysa (veya TODO aşamasındaysa) email sor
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
            f"Üzgünüz, '{email}' adresiyle kayıtlı bir hesap bulamadık. 🚫\n\nLütfen kontrol edip tekrar yazın veya kayıt olmak için tıklayın:\n{KAYIT_URL}",
        )
        return

    kategori = res.get("kategori")
    industry = res.get("company_industry")
    kat_isim = "👗 Giyim" if kategori == KAT_GIYIM else "☕ Cafe / Restoran"

    store.update(
        phone, email=email, kategori=kategori, company_industry=industry, state=ICERIK_SECIM
    )

    wa.send_text(
        phone,
        f"Harika! Hesabınız doğrulandı ✅\nHesap türü: *{kat_isim}* ({industry or 'Genel'})\n\n"
        f"💡 İstediğin zaman *iptal* yazarak süreci sıfırlayabilirsin.",
    )
    wa.send_list(
        phone, "Ne tür bir içerik oluşturmak istersin?", "İçerik Türleri", ICERIK_ROWS
    )


# ── Merkezi seçim yönlendirici ────────────────────────────────────────────────
def _handle_selection(phone: str, state: str, selection: str):
    session = store.get(phone)

    if state == ICERIK_SECIM:
        tur = {
            "btn_post": "post",
            "btn_reels": "reels",
            "btn_story": "story",
            "btn_carousel": "carousel",
        }.get(selection)
        if not tur:
            _resend_current_menu(phone, state)
            return
        store.update(phone, icerik_turu=tur)
        if tur == "post":
            store.set_state(phone, ADET_SECIM)
            wa.send_list(phone, MSG_ADET_SOR, "Adet Seç", ADET_ROWS)
        else:
            store.update(phone, foto_adet=1, state=STIL_MENU)
            _send_stil_menu(phone)
        return

    if state == ADET_SECIM:
        adet = {"adet_1": 1, "adet_2": 2, "adet_3": 3, "adet_4": 4, "adet_5": 5}.get(
            selection
        )
        if not adet:
            _resend_current_menu(phone, state)
            return
        store.update(phone, foto_adet=adet, state=STIL_MENU)
        _send_stil_menu(phone)
        return

    if state == STIL_MENU:
        if selection == "btn_ai":
            store.update(phone, stil_tercihi="auto", state=GORSEL_BEKLE)
            wa.send_text(phone, MSG_FOTO_BEKLE)
        elif selection == "btn_manuel":
            store.update(phone, stil_tercihi="manual")
            _start_manuel(phone, session.kategori)
        return

    # Giyim manuel
    if state == MANUEL_CINSIYET:
        d = {"c_erkek": "erkek", "c_kadin": "kadin", "c_unisex": "unisex"}.get(
            selection
        )
        if d:
            store.update(phone, cinsiyet=d, state=MANUEL_YAS)
            wa.send_list(phone, "Hedef yaş grubu nedir?", "Seç", YAS_ROWS)
        return
    if state == MANUEL_YAS:
        d = {
            "y_cocuk":    "cocuk",
            "y_genc":     "genc",
            "y_yetiskin": "yetiskin",
            "y_yasli":    "yasli",
        }.get(selection)
        if d:
            store.update(phone, yas_grubu=d, state=MANUEL_MODEL)
            wa.send_list(phone, "Model kullanımı nasıl olsun?", "Seç", MODEL_ROWS)
        return
    if state == MANUEL_MODEL:
        d = {
            "m_model": "model",
            "m_modelsiz": "modelsiz",
            "m_her_ikisi": "her_ikisi",
        }.get(selection)
        if d:
            store.update(phone, model_kullanim=d, state=MANUEL_CEKIM)
            wa.send_list(phone, "Çekim tipi nedir?", "Seç", CEKIM_ROWS)
        return
    if state == MANUEL_CEKIM:
        d = {
            "k_studyo": "studyo",
            "k_ic_mekan": "ic_mekan",
            "k_dis_mekan": "dis_mekan",
        }.get(selection)
        if d:
            store.update(phone, cekim_tipi=d, state=GORSEL_BEKLE)
            s = store.get(phone)
            wa.send_text(
                phone,
                f"Tercihler kaydedildi ✅\nCinsiyet: {s.cinsiyet} | Yaş: {s.yas_grubu} | Model: {s.model_kullanim} | Çekim: {d}\n\n{MSG_FOTO_BEKLE}",
            )
        return

    # Cafe manuel
    if state == CAFE_KONU:
        d = {
            "ck_yemek": "yemek",
            "ck_icecek": "icecek",
            "ck_tatli": "tatli",
            "ck_atmosfer": "atmosfer",
            "ck_menu": "menu",
        }.get(selection)
        if d:
            store.update(phone, cafe_konu=d, state=CAFE_ORTAM)
            wa.send_list(phone, "Çekim ortamı nasıl olsun?", "Seç", CAFE_ORTAM_ROWS)
        return
    if state == CAFE_ORTAM:
        d = {
            "co_masa": "masa_ustu",
            "co_servis": "servis",
            "co_ic": "ic_mekan",
            "co_dis": "dis_mekan",
        }.get(selection)
        if d:
            store.update(phone, cafe_ortam=d, state=CAFE_ISIK)
            wa.send_list(phone, "Işık / zaman tercihin nedir?", "Seç", CAFE_ISIK_ROWS)
        return
    if state == CAFE_ISIK:
        d = {"ci_gunduz": "gunduz", "ci_gece": "gece", "ci_studyo": "studyo"}.get(
            selection
        )
        if d:
            store.update(phone, cafe_isik=d, state=CAFE_TON)
            wa.send_list(phone, "Ton ve his nasıl olsun?", "Seç", CAFE_TON_ROWS)
        return
    if state == CAFE_TON:
        d = {
            "ct_luks": "luks",
            "ct_sicak": "sicak",
            "ct_eglenceli": "eglenceli",
            "ct_rustik": "rustik",
        }.get(selection)
        if d:
            store.update(phone, cafe_ton=d, state=GORSEL_BEKLE)
            s = store.get(phone)
            wa.send_text(
                phone,
                f"Tercihler kaydedildi ✅\nKonu: {s.cafe_konu} | Ortam: {s.cafe_ortam} | Işık: {s.cafe_isik} | Ton: {d}\n\n{MSG_FOTO_BEKLE}",
            )
        return

    # Sonuç onayı
    if state == SONUC_ONAY:
        if selection == "btn_begendim":
            wa.send_text(phone, "Görseller onaylandı! Açıklama oluşturuluyor... ✍️")
            caption = backend.generate_caption(phone, session.icerik_turu)
            if not caption:
                wa.send_text(phone, "Açıklama üretilemedi, lütfen tekrar dene. 😔")
                return
            store.update(phone, son_aciklama=caption, state=ACIKLAMA_ONAY)
            _send_caption_onay(phone, caption)
        elif selection == "btn_tekrar":
            store.set_state(phone, TEKRAR_MENU)
            _send_tekrar_menu(phone)
        return

    # Açıklama onayı
    if state == ACIKLAMA_ONAY:
        if selection == "aciklama_onayla":
            _paylasimi_tamamla(phone)
        elif selection == "aciklama_duzenle":
            store.set_state(phone, ACIKLAMA_YAZI)
            wa.send_text(phone, "Kendi açıklamanı yaz ve gönder: ✍️")
        elif selection == "aciklama_tekrar":
            wa.send_text(phone, "Yeni açıklama oluşturuluyor... ✍️")
            caption = backend.generate_caption(phone, session.icerik_turu)
            if not caption:
                wa.send_text(phone, "Açıklama üretilemedi, lütfen tekrar dene. 😔")
                return
            store.update(phone, son_aciklama=caption)
            _send_caption_onay(phone, caption)
        return

    # Tekrar üret
    if state == TEKRAR_MENU:
        _sifirla = dict(
            cinsiyet=None,
            yas_grubu=None,
            model_kullanim=None,
            cekim_tipi=None,
            cafe_konu=None,
            cafe_ortam=None,
            cafe_isik=None,
            cafe_ton=None,
        )
        if selection == "tekrar_ai":
            store.update(phone, stil_tercihi="auto", state=GORSEL_BEKLE, **_sifirla)
            wa.send_text(phone, MSG_FOTO_BEKLE)
        elif selection == "tekrar_manuel":
            store.update(phone, stil_tercihi="manual", **_sifirla)
            _start_manuel(phone, session.kategori)
        elif selection == "tekrar_ayni":
            store.set_state(phone, GORSEL_BEKLE)
            wa.send_text(phone, f"Önceki tercihler korundu. {MSG_FOTO_BEKLE}")
        return

    wa.send_text(phone, MSG_ANLAYAMADIM)
    _resend_current_menu(phone, state)


# ── Görsel işleme ─────────────────────────────────────────────────────────────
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
        phone, "Yapay zeka görselini oluşturuyor... 🎨\nBu birkaç saniye sürebilir."
    )

    result = backend.generate_images(
        image_bytes=img_bytes,
        icerik_turu=session.icerik_turu,
        foto_adet=session.foto_adet or 1,
        stil=session.stil_tercihi or "auto",
        phone=phone,
        cinsiyet=session.cinsiyet,
        yas_grubu=session.yas_grubu,
        model_kullanim=session.model_kullanim,
        cekim_tipi=session.cekim_tipi,
        cafe_konu=session.cafe_konu,
        cafe_ortam=session.cafe_ortam,
        cafe_isik=session.cafe_isik,
        cafe_ton=session.cafe_ton,
    )

    if result is None:
        logo_path = backend.get_mock_logo_path()
        adet = session.foto_adet if session.icerik_turu == "post" else 1
        if not os.path.exists(logo_path):
            wa.send_text(phone, MSG_BACKEND_HATA)
            store.set_state(phone, GORSEL_BEKLE)
            return
        for i in range(adet):
            wa.send_image_file(
                phone, logo_path, f"Görsel {i+1}/{adet}" if adet > 1 else ""
            )
    elif not result:
        wa.send_text(phone, MSG_BACKEND_HATA)
        store.set_state(phone, GORSEL_BEKLE)
        return
    else:
        # Gerçek URL listesini session'a kaydet
        store.update(phone, son_gorsel_urls=result)
        for i, url in enumerate(result, 1):
            wa.send_image_url(
                phone, url, f"Görsel {i}/{len(result)}" if len(result) > 1 else ""
            )

    store.update(phone, state=SONUC_ONAY)
    wa.send_buttons(phone, "Görsellerin hazır! Beğendin mi?", SONUC_BUTONLARI)


# ── Yardımcılar ───────────────────────────────────────────────────────────────
def _start_manuel(phone: str, kategori: str):
    if kategori == KAT_CAFE:
        store.set_state(phone, CAFE_KONU)
        wa.send_list(phone, "Ne paylaşıyorsun?", "Seç", CAFE_KONU_ROWS)
    else:
        store.set_state(phone, MANUEL_CINSIYET)
        wa.send_list(phone, "Hedef kitle cinsiyeti nedir?", "Seç", CINSIYET_ROWS)


def _send_stil_menu(phone: str):
    s = store.get(phone)
    bilgi = f"{s.foto_adet} fotoğraf" if s.foto_adet else "görsel"
    wa.send_buttons(phone, f"{bilgi} için stil tercihini seç:", STIL_BUTONLARI)


def _send_tekrar_menu(phone: str):
    wa.send_buttons(
        phone,
        "Nasıl tekrar üretelim?",
        [
            ("tekrar_ai", "Yapay zekaya bırak"),
            ("tekrar_manuel", "Ben seçeceğim"),
            ("tekrar_ayni", "Aynı tercihlerle"),
        ],
    )


def _send_caption_onay(phone: str, caption: str):
    wa.send_text(phone, f"Önerilen açıklama:\n\n{caption}")
    wa.send_buttons(
        phone,
        "Bu açıklamayı onaylıyor musun?",
        [
            ("aciklama_onayla", "Onayla ✅"),
            ("aciklama_duzenle", "Kendim yazacağım ✏️"),
            ("aciklama_tekrar", "Tekrar üret 🔄"),
        ],
    )


def _paylasimi_tamamla(phone: str):
    session = store.get(phone)
    wa.send_text(phone, "Instagram'a yükleniyor... ⏳")

    success = backend.publish_content(
        phone=phone, caption=session.son_aciklama, image_urls=session.son_gorsel_urls
    )

    if success:
        wa.send_text(phone, "✅ Paylaşım tamamlandı!\nGörsellerin Instagram'da yayında. 🎉")
        store.reset(phone)
        wa.send_text(phone, "Yeni bir içerik oluşturmak için herhangi bir mesaj gönder.")
    else:
        wa.send_text(
            phone,
            "Maalesef paylaşım sırasında bir hata oluştu. 😔 Lütfen biraz sonra tekrar dene.",
        )


def _resend_current_menu(phone: str, state: str):
    s = store.get(phone)
    {
        ICERIK_SECIM: lambda: wa.send_list(
            phone, "İçerik türü seç:", "İçerik Türleri", ICERIK_ROWS
        ),
        ADET_SECIM: lambda: wa.send_list(phone, MSG_ADET_SOR, "Adet Seç", ADET_ROWS),
        STIL_MENU: lambda: _send_stil_menu(phone),
        TEKRAR_MENU: lambda: _send_tekrar_menu(phone),
        MANUEL_CINSIYET: lambda: wa.send_list(
            phone, "Hedef kitle cinsiyeti?", "Seç", CINSIYET_ROWS
        ),
        MANUEL_YAS: lambda: wa.send_list(phone, "Hedef yaş grubu?", "Seç", YAS_ROWS),
        MANUEL_MODEL: lambda: wa.send_list(
            phone, "Model kullanımı?", "Seç", MODEL_ROWS
        ),
        MANUEL_CEKIM: lambda: wa.send_list(phone, "Çekim tipi?", "Seç", CEKIM_ROWS),
        CAFE_KONU: lambda: wa.send_list(
            phone, "Ne paylaşıyorsun?", "Seç", CAFE_KONU_ROWS
        ),
        CAFE_ORTAM: lambda: wa.send_list(
            phone, "Çekim ortamı?", "Seç", CAFE_ORTAM_ROWS
        ),
        CAFE_ISIK: lambda: wa.send_list(phone, "Işık / zaman?", "Seç", CAFE_ISIK_ROWS),
        CAFE_TON: lambda: wa.send_list(phone, "Ton ve his?", "Seç", CAFE_TON_ROWS),
        GORSEL_BEKLE: lambda: wa.send_text(phone, MSG_FOTO_BEKLE),
        SONUC_ONAY: lambda: wa.send_buttons(
            phone, "Ne yapmak istersin?", SONUC_BUTONLARI
        ),
        ACIKLAMA_ONAY: lambda: _send_caption_onay(phone, s.son_aciklama or ""),
        ACIKLAMA_YAZI: lambda: wa.send_text(phone, "Açıklamanı yaz ve gönder: ✍️"),
    }.get(state, lambda: None)()