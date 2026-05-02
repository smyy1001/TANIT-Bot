"""
Dil desteği — Türkçe (varsayılan) ve İngilizce.

Kullanım:
    from .i18n import t, lang_buttons
    t(session.lang, "msg_iptal")
"""

LANGS = ("tr", "en")
DEFAULT_LANG = "tr"

_STRINGS: dict[str, dict[str, str]] = {
    # ── Global ───────────────────────────────────────────────────────────────
    "msg_iptal": {
        "tr": "İşlem iptal edildi 🚫\nYeni bir içerik oluşturmak için herhangi bir mesaj gönder.",
        "en": "Action cancelled 🚫\nSend any message to start over.",
    },
    "msg_anlayamadim": {
        "tr": "Lütfen aşağıdaki seçeneklerden birini kullan. 👇",
        "en": "Please use one of the options below. 👇",
    },
    "msg_foto_bekle": {
        "tr": "Harika! Şimdi ürün fotoğrafını gönder 📸",
        "en": "Great! Now send your product photo 📸",
    },
    "msg_backend_hata": {
        "tr": "Görsel oluşturulamadı. Lütfen tekrar dene. 😔",
        "en": "Image generation failed. Please try again. 😔",
    },
    "msg_no_instagram": {
        "tr": (
            "⚠️ Instagram hesabın bağlı değil.\n\n"
            "İçerik üretebilir ve taslak olarak kaydedebilirsin, ancak *Şimdi paylaş* "
            "ve *Planla* seçenekleri Instagram hesabını profilinden bağlayana kadar "
            "kullanılamaz."
        ),
        "en": (
            "⚠️ Your Instagram account is not connected.\n\n"
            "You can create content and save it as a draft, but *Post now* "
            "and *Schedule* are unavailable until you connect your Instagram account from your profile."
        ),
    },
    "msg_no_instagram_at_publish": {
        "tr": (
            "⚠️ Bu içerik paylaşılamaz çünkü Instagram hesabın bağlı değil.\n\n"
            "Profilinden Instagram hesabını bağladıktan sonra tekrar dene. "
            "İstersen şimdi taslak olarak kaydedebilirim."
        ),
        "en": (
            "⚠️ This content cannot be posted because your Instagram account is not connected.\n\n"
            "Connect your Instagram account from your profile and try again. "
            "I can save it as a draft for now."
        ),
    },
    # ── Auth ─────────────────────────────────────────────────────────────────
    "giris_hosgeldin": {
        "tr": (
            "Merhaba! 👋 *TANIT WhatsApp Botu*'na hoş geldiniz.\n\n"
            "🌐 Dil seçimi / Language selection:\n"
            "• *Türkçe* için herhangi bir mesaj gönder\n"
            "• Type *english* to switch to English"
        ),
        "en": (
            "Hello! 👋 Welcome to the *TANIT WhatsApp Bot*.\n\n"
            "🌐 Language / Dil:\n"
            "• Type *english* to continue in English\n"
            "• *Türkçe* için herhangi bir mesaj gönder"
        ),
    },
    "bekle_email_prompt": {
        "tr": "Hoş geldiniz! 👋\n\nDevam edebilmek için lütfen hesabınızla ilişkili *e-posta adresinizi* yazar mısınız? 📧",
        "en": "Welcome! 👋\n\nPlease enter the *email address* associated with your account to continue. 📧",
    },
    "gecersiz_email": {
        "tr": "Geçersiz e-posta adresi. Tekrar dener misin?",
        "en": "Invalid email address. Please try again.",
    },
    "email_text_only": {
        "tr": "Lütfen e-posta adresini metin olarak gönder. ✍️",
        "en": "Please send your email address as text. ✍️",
    },
    "hesap_bulunamadi": {
        "tr": "Üzgünüz, '{email}' adresiyle kayıtlı bir hesap bulamadık. 🚫\n\nKayıt olmak için:\n{url}",
        "en": "Sorry, no account found for '{email}'. 🚫\n\nTo register:\n{url}",
    },
    "auth_success": {
        "tr": (
            "Hoş geldiniz! 👋 Hesabınız doğrulandı ✅\n"
            "Hesap türü: *{kat_isim}* ({industry})\n\n"
            "💡 *Yardım* yazarak kullanım kılavuzunu tekrar görüntüleyebilirsiniz.\n"
            "💡 *İptal* yazarak ana menüye dönebilirsiniz.\n"
            "💡 Herhangi bir noktada *İngilizce* ya da *Türkçe* yazarak dil değiştirebilirsiniz."
        ),
        "en": (
            "Welcome! 👋 Account verified ✅\n"
            "Account type: *{kat_isim}* ({industry})\n\n"
            "💡 Type *help* to see the user guide again.\n"
            "💡 Type *cancel* to return to the main menu.\n"
            "💡 At any given moment you can switch languages by typing *English* or *Turkish*."
        ),
    },
    "kat_giyim": {
        "tr": "👗 Giyim",
        "en": "👗 Fashion",
    },
    "kat_cafe": {
        "tr": "☕ Cafe / Restoran",
        "en": "☕ Cafe / Restaurant",
    },
    # ── Ana menü ─────────────────────────────────────────────────────────────
    "ana_menu_soru": {
        "tr": "Ne yapmak istersin?",
        "en": "What would you like to do?",
    },
    "menu_icerik_btn": {
        "tr": "İçerik Oluştur 🎨",
        "en": "Create Content 🎨",
    },
    "menu_planlar_btn": {
        "tr": "Planlarım 📅",
        "en": "My Plans 📅",
    },
    "menu_istatistik_btn": {
        "tr": "İstatistiklerim 📊",
        "en": "My Stats 📊",
    },
    # ── Giyim akışı ──────────────────────────────────────────────────────────
    "cinsiyet_soru": {
        "tr": "Hedef kitlenizin cinsiyeti nedir? Atlamak icin Atla secin.",
        "en": "What is your target audience's gender? Select Skip to skip.",
    },
    "cinsiyet_sec": {
        "tr": "Seç",
        "en": "Select",
    },
    "yas_soru": {
        "tr": "Hedef kitlenizin yas grubu nedir? Atlamak icin Atla secin.",
        "en": "What is your target audience's age group? Select Skip to skip.",
    },
    "cinsiyet_kadin": {"tr": "Kadın", "en": "Female"},
    "cinsiyet_erkek": {"tr": "Erkek", "en": "Male"},
    "cinsiyet_unisex": {"tr": "Unisex", "en": "Unisex"},
    "cinsiyet_atla": {"tr": "Atla ↩", "en": "Skip ↩"},
    "cinsiyet_atla_desc": {"tr": "AI otomatik seçer", "en": "AI picks automatically"},
    "yas_cocuk": {"tr": "Çocuk", "en": "Child"},
    "yas_cocuk_desc": {"tr": "0-12 yaş", "en": "Ages 0-12"},
    "yas_genc": {"tr": "Genç", "en": "Young"},
    "yas_genc_desc": {"tr": "13-19 yaş", "en": "Ages 13-19"},
    "yas_yetiskin": {"tr": "Yetişkin", "en": "Adult"},
    "yas_yetiskin_desc": {"tr": "20-54 yaş", "en": "Ages 20-54"},
    "yas_yasli": {"tr": "Yaşlı", "en": "Senior"},
    "yas_yasli_desc": {"tr": "55+ yaş", "en": "Ages 55+"},
    "yas_atla": {"tr": "Atla ↩", "en": "Skip ↩"},
    "yas_atla_desc": {"tr": "AI otomatik seçer", "en": "AI picks automatically"},
    "enhance_tryon": {"tr": "Yapay Zeka Sihri ✨", "en": "AI Magic ✨"},
    "enhance_orijinal": {"tr": "Orijinal 📷", "en": "Original 📷"},
    "post_tipi_urun": {"tr": "Ürün Fotoğrafı", "en": "Product Shot"},
    "post_tipi_manken": {"tr": "Manken Giydirme", "en": "Model Wearing"},
    "post_tipi_cekim": {"tr": "Fotoğraf Çekimi", "en": "Photo Shoot"},
    "post_tipi_sirt": {"tr": "Sırt Çekimi", "en": "Back Shot"},
    "post_tipi_reklam": {"tr": "Reklam Postu", "en": "Ad Post"},
    "post_tipi_izgara": {"tr": "2×2 Izgara", "en": "2×2 Grid"},
    "post_tipi_soru": {
        "tr": "Hangi post türlerini oluşturalım? 🎨\n",
        "en": "Which post types would you like to generate? 🎨\n",
    },
    "post_tipi_format": {
        "tr": "\nNumaraları virgülle ya da boşlukla yaz.\nÖrnek: _1 3_ veya _1, 2, 3_\n\n*Tümünü seç* için *hepsi* yaz.",
        "en": "\nType numbers separated by spaces or commas.\nExample: _1 3_ or _1, 2, 3_\n\n*Type *all* to select all.",
    },
    "post_tipi_gecersiz": {
        "tr": "Geçersiz numara(lar): {nums}. Lütfen tekrar dene.",
        "en": "Invalid number(s): {nums}. Please try again.",
    },
    "post_tipi_en_az_bir": {
        "tr": "En az bir tür seçmelisin. 👇",
        "en": "Please select at least one type. 👇",
    },
    "post_tipi_text_only": {
        "tr": "Lütfen numaraları yazarak seçimini belirt. ✍️",
        "en": "Please type numbers to make your selection. ✍️",
    },
    "post_tipi_onay_soru": {
        "tr": "Seçilen içerik türleri:\n\n{secili}",
        "en": "Selected post types:\n\n{secili}",
    },
    "onayla": {"tr": "Onayla ✅", "en": "Confirm ✅"},
    "degistir": {"tr": "Değiştir 🔄", "en": "Change 🔄"},
    "prompt_soru_giyim": {
        "tr": "Sahne veya atmosfer tarif etmek ister misin? (Opsiyonel)\n\nÖrnek: _dış mekan, yaz havası, altın saat ışığı_\n\nAtlamak için *atla* yaz.",
        "en": "Would you like to describe a scene or mood? (Optional)\n\nExample: _outdoor, summer vibe, golden hour_\n\nType *skip* to continue.",
    },
    "prompt_soru_cafe": {
        "tr": "Sahne veya atmosfer tarif etmek ister misin? (Opsiyonel)\n\nÖrnek: _sıcak ışık, ahşap masa, sabah kahvaltısı_\n\nAtlamak için *atla* yaz.",
        "en": "Would you like to describe a scene or mood? (Optional)\n\nExample: _warm light, wooden table, morning breakfast_\n\nType *skip* to continue.",
    },
    "prompt_text_only": {
        "tr": "Lütfen metni yaz veya *atla* yaz. ✍️",
        "en": "Please type your description or type *skip*. ✍️",
    },
    "prompt_kaydedildi": {
        "tr": "Prompt kaydedildi ✅",
        "en": "Prompt saved ✅",
    },
    # ── Görsel / üretim ──────────────────────────────────────────────────────
    "foto_alindi": {
        "tr": "Fotoğrafın alındı ✅",
        "en": "Photo received ✅",
    },
    "foto_alinamadi": {
        "tr": "Fotoğrafı alamadım, lütfen tekrar gönderir misin? 📸",
        "en": "Couldn't receive the photo, could you send it again? 📸",
    },
    "uretim_basliyor": {
        "tr": "Yapay zeka görselini oluşturuyor... 🎨\nBu 1-2 dakika sürebilir.",
        "en": "AI is generating your visuals... 🎨\nThis may take 1-2 minutes.",
    },
    "uretim_devam": {
        "tr": "İşlem devam ediyor, lütfen bekle... ⏳",
        "en": "Still processing, please wait... ⏳",
    },
    "gorsel_iptal_edildi": {
        "tr": "Üretim tamamlandı ama kullanıcı iptal etti — sonuçlar atılıyor",
        "en": "Generation completed but user cancelled — discarding results",
    },
    "gorsel_hazirlandi": {
        "tr": "Görsellerin hazır! Beğendin mi?",
        "en": "Your visuals are ready! Do you like them?",
    },
    "gorsel_label": {
        "tr": "Görsel {i}/{total}",
        "en": "Image {i}/{total}",
    },
    "begendim": {"tr": "Beğendim ✅", "en": "Love it ✅"},
    "tekrar_uret": {"tr": "Tekrar üret 🔄", "en": "Regenerate 🔄"},
    "yeni_foto_gonder": {
        "tr": "Tamam! Yeni bir fotoğraf gönder 📸",
        "en": "Ok! Send a new photo 📸",
    },
    # ── Caption ──────────────────────────────────────────────────────────────
    "aciklama_uretiliyor": {
        "tr": "Görseller onaylandı! Açıklama oluşturuluyor... ✍️",
        "en": "Visuals approved! Generating caption... ✍️",
    },
    "aciklama_yeniden": {
        "tr": "Yeni açıklama oluşturuluyor... ✍️",
        "en": "Generating new caption... ✍️",
    },
    "aciklama_uretildi": {
        "tr": "Açıklama üretilemedi, lütfen tekrar dene. 😔",
        "en": "Caption generation failed, please try again. 😔",
    },
    "aciklama_oneriyor": {
        "tr": "Önerilen açıklama:\n\n{caption}",
        "en": "Suggested caption:\n\n{caption}",
    },
    "aciklama_onayla_soru": {
        "tr": "Bu açıklamayı onaylıyor musun?",
        "en": "Do you approve this caption?",
    },
    "aciklama_onayla_btn": {"tr": "Onayla ✅", "en": "Approve ✅"},
    "aciklama_duzenle_btn": {"tr": "Kendim yazayım ✏️", "en": "Write my own ✏️"},
    "aciklama_tekrar_btn": {"tr": "Tekrar üret 🔄", "en": "Regenerate 🔄"},
    "aciklama_yaz_prompt": {
        "tr": "Kendi açıklamanı yaz ve gönder: ✍️",
        "en": "Write your own caption and send it: ✍️",
    },
    "aciklama_bos": {
        "tr": "Boş mesaj, açıklamayı tekrar yazar mısın?",
        "en": "Empty message, please write your caption again.",
    },
    "aciklama_text_only": {
        "tr": "Lütfen açıklamayı metin olarak yaz. ✍️",
        "en": "Please write your caption as text. ✍️",
    },
    # ── Paylaşım planı ───────────────────────────────────────────────────────
    "plan_soru": {
        "tr": "İçeriği ne zaman paylaşmak istersin?",
        "en": "When would you like to share this content?",
    },
    "plan_simdi_btn": {"tr": "Şimdi paylaş 🚀", "en": "Post now 🚀"},
    "plan_planla_btn": {"tr": "Planla 📅", "en": "Schedule 📅"},
    "plan_taslak_btn": {"tr": "Taslak kaydet 📝", "en": "Save as draft 📝"},
    "plan_tarih_soru": {
        "tr": (
            "Ne zaman paylaşılsın?\n\n"
            "⚡ *Önerilen saatler:*\n"
            "🔥 18:00 — En yüksek etkileşim saati\n"
            "☕ 09:00 — Sabah rutini, yüksek görünürlük\n"
            "🌙 21:00 — Akşam dinlenme, geniş kitle\n\n"
            "Tarih ve saati şu formatta yaz:\n"
            "*GG.AA.YYYY SS:DD*\n\n"
            "Örnek: _25.04.2026 18:00_"
        ),
        "en": (
            "When should it be posted?\n\n"
            "⚡ *Recommended times:*\n"
            "🔥 18:00 — Peak engagement hour\n"
            "☕ 09:00 — Morning routine, high visibility\n"
            "🌙 21:00 — Evening wind-down, broad audience\n\n"
            "Enter date and time in this format:\n"
            "*DD.MM.YYYY HH:MM*\n\n"
            "Example: _25.04.2026 18:00_"
        ),
    },
    "tarih_gecmis": {
        "tr": "Geçmiş bir tarih girdin. Lütfen gelecekte bir tarih yaz:",
        "en": "That date is in the past. Please enter a future date:",
    },
    "tarih_format_hata": {
        "tr": "Tarih anlaşılamadı. Lütfen şu formatta tekrar yaz:\n*GG.AA.YYYY SS:DD*\n\nÖrnek: _25.04.2026 18:30_",
        "en": "Couldn't parse the date. Please use this format:\n*DD.MM.YYYY HH:MM*\n\nExample: _25.04.2026 18:30_",
    },
    "tarih_onay": {
        "tr": "Planlanıyor: *{dt}* (Türkiye saati) ✅\nOnaylıyor musun?",
        "en": "Scheduling: *{dt}* (Turkey time) ✅\nDo you confirm?",
    },
    "tarih_onay_baslik": {"tr": "Tarih onayı", "en": "Confirm date"},
    "tarih_onayla_btn": {"tr": "Onayla ✅", "en": "Confirm ✅"},
    "tarih_degistir_btn": {"tr": "Değiştir 🔄", "en": "Change 🔄"},
    "tarih_text_only": {
        "tr": "Lütfen tarih ve saati metin olarak yaz. ✍️",
        "en": "Please type the date and time as text. ✍️",
    },
    "tarih_yeniden": {
        "tr": "Yeni tarih ve saati gir (*GG.AA.YYYY SS:DD*):",
        "en": "Enter a new date and time (*DD.MM.YYYY HH:MM*):",
    },
    # ── Publish sonuçları ────────────────────────────────────────────────────
    "publish_yukleniyor": {
        "tr": "Instagram'a yükleniyor... ⏳",
        "en": "Uploading to Instagram... ⏳",
    },
    "publish_planlaniyor": {
        "tr": "Planlanıyor... ⏳",
        "en": "Scheduling... ⏳",
    },
    "publish_taslak": {
        "tr": "Taslak kaydediliyor... ⏳",
        "en": "Saving draft... ⏳",
    },
    "publish_ok_taslak": {
        "tr": "📝 Taslak kaydedildi! Dashboard'dan düzenleyebilirsin.",
        "en": "📝 Draft saved! You can edit it from your dashboard.",
    },
    "publish_ok_planla": {
        "tr": "📅 Paylaşım planlandı! Dashboard'dan görebilirsin.",
        "en": "📅 Post scheduled! You can see it in your dashboard.",
    },
    "publish_ok_simdi": {
        "tr": "✅ Paylaşım tamamlandı!\nGörselin Instagram'da yayında. 🎉",
        "en": "✅ Posted successfully!\nYour image is live on Instagram. 🎉",
    },
    "publish_devam_soru": {
        "tr": "Başka bir şey yapmak ister misin?",
        "en": "Would you like to do something else?",
    },
    "publish_hata": {
        "tr": "Maalesef bir hata oluştu. 😔 Lütfen biraz sonra tekrar dene.",
        "en": "Something went wrong. 😔 Please try again shortly.",
    },
    "publish_soru": {
        "tr": "İçeriği ne yapmak istersin?",
        "en": "What would you like to do with this content?",
    },
    # ── Planlarım ────────────────────────────────────────────────────────────
    "planlar_baslik_planlanan": {
        "tr": "━━━ 📅 *PLANLANMIŞ İÇERİKLER* ━━━",
        "en": "━━━ 📅 *SCHEDULED POSTS* ━━━",
    },
    "planlar_planlanan_bos": {
        "tr": "Planlanmış içeriğin bulunmuyor. 📭",
        "en": "You have no scheduled posts. 📭",
    },
    "planlar_planlanan_var": {
        "tr": "Instagram'da belirli bir tarihte yayınlanmak üzere zamanlanmış {count} içeriğin var.\n",
        "en": "You have {count} post(s) scheduled to publish on Instagram.\n",
    },
    "planlar_aciklama_yok": {
        "tr": "Açıklama yok",
        "en": "No caption",
    },
    "planlar_baslik_taslak": {
        "tr": "\n━━━ 📝 *TASLAKLAR* ━━━",
        "en": "\n━━━ 📝 *DRAFTS* ━━━",
    },
    "planlar_taslak_bos": {
        "tr": "Kaydedilmiş taslağın bulunmuyor. 📭",
        "en": "You have no saved drafts. 📭",
    },
    "planlar_taslak_var": {
        "tr": "Henüz yayın tarihi belirlenmemiş, düzenlemeye devam edebileceğin {count} taslağın var.\n",
        "en": "You have {count} draft(s) without a scheduled date, ready to continue editing.\n",
    },
    "planlar_hata": {
        "tr": "Bilgiler alınamadı. Lütfen tekrar dene. 😔",
        "en": "Couldn't fetch your data. Please try again. 😔",
    },
    # ── İstatistikler ────────────────────────────────────────────────────────
    "istatistik_no_ig": {
        "tr": (
            "📊 *İstatistikler*\n\n"
            "Instagram hesabın henüz bağlı değil.\n\n"
            "İstatistiklerini görmek için profil sayfandan Instagram Business hesabını bağla. 🔗"
        ),
        "en": (
            "📊 *Stats*\n\n"
            "Your Instagram account is not connected yet.\n\n"
            "Connect your Instagram Business account from your profile to see stats. 🔗"
        ),
    },
    "istatistik_hata": {
        "tr": "Bilgiler alınamadı. Lütfen tekrar dene. 😔",
        "en": "Couldn't fetch stats. Please try again. 😔",
    },
    "istatistik_no_permission": {
        "tr": (
            "📊 *İstatistikler*\n\n"
            "Instagram hesabın bağlı değil ya da istatistik izni verilmemiş.\n\n"
            "Profil sayfandan Instagram Business hesabını bağla. 🔗"
        ),
        "en": (
            "📊 *Stats*\n\n"
            "Instagram is not connected or stats permission is missing.\n\n"
            "Connect your Instagram Business account from your profile. 🔗"
        ),
    },
    "istatistik_baslik": {
        "tr": "📊 *İstatistikler*",
        "en": "📊 *Stats*",
    },
    "istatistik_icerik": {
        "tr": (
            "👥 Takipçi: *{followers}*\n"
            "➡️ Takip: *{follows}*\n"
            "🖼 Gönderi: *{media}*\n\n"
            "_Son 30 gün:_\n"
            "👁 Profil ziyareti: *{profile_views}*\n"
            "📡 Erişim: *{reach}*\n"
            "💬 Etkileşim: *{interactions}*\n"
            "🤝 Etkileşen hesap: *{engaged}*"
        ),
        "en": (
            "👥 Followers: *{followers}*\n"
            "➡️ Following: *{follows}*\n"
            "🖼 Posts: *{media}*\n\n"
            "_Last 30 days:_\n"
            "👁 Profile visits: *{profile_views}*\n"
            "📡 Reach: *{reach}*\n"
            "💬 Interactions: *{interactions}*\n"
            "🤝 Engaged accounts: *{engaged}*"
        ),
    },
    # ── Cafe akışı ───────────────────────────────────────────────────────────
    "cafe_basliyor": {
        "tr": "Cafe / restoran içeriği oluşturuyoruz ☕",
        "en": "Creating cafe / restaurant content ☕",
    },
    "cafe_output_soru": {
        "tr": "Hangi görsel türlerini oluşturalım? 🎨\n",
        "en": "Which visual types would you like to generate? 🎨\n",
    },
    "cafe_output_studio": {
        "tr": "Stüdyo Çekimi",
        "en": "Studio Shot",
    },
    "cafe_output_studio_desc": {
        "tr": "Stilize zeminde premium ürün çekimi",
        "en": "Premium product shot on styled surface",
    },
    "cafe_output_malzeme": {
        "tr": "Malzemeler",
        "en": "Ingredients",
    },
    "cafe_output_malzeme_desc": {
        "tr": "Ürün + ham malzemelerle flat-lay",
        "en": "Flat-lay with hero + raw ingredients",
    },
    "cafe_output_yasam": {
        "tr": "Yaşam Tarzı",
        "en": "Lifestyle",
    },
    "cafe_output_yasam_desc": {
        "tr": "Yaşam tarzı — eller / cafe atmosferi",
        "en": "Lifestyle — hands / cafe ambiance",
    },
    "cafe_output_format": {
        "tr": "\nNumaraları virgülle ya da boşlukla yaz.\nÖrnek: _1 3_ veya _1, 2, 3_\n\n*Tümünü seç* için *hepsi* yaz.",
        "en": "\nType numbers separated by spaces or commas.\nExample: _1 3_ or _1, 2, 3_\n\n*Type *all* to select all.",
    },
    "cafe_output_gecersiz": {
        "tr": "Geçersiz numara(lar): {nums}. Lütfen tekrar dene.",
        "en": "Invalid number(s): {nums}. Please try again.",
    },
    "cafe_output_en_az_bir": {
        "tr": "En az bir tür seçmelisin. 👇",
        "en": "Please select at least one type. 👇",
    },
    "cafe_output_text_only": {
        "tr": "Lütfen numaraları yazarak seçimini belirt. ✍️",
        "en": "Please type numbers to make your selection. ✍️",
    },
    "cafe_output_onay_soru": {
        "tr": "Seçilen görsel türleri:\n\n{secili}",
        "en": "Selected visual types:\n\n{secili}",
    },
    "cafe_foto_yok": {
        "tr": "Fotoğraf bulunamadı, baştan başlayalım 📸",
        "en": "Photo not found, let's start over 📸",
    },
    # ── Resend menü fallback'leri ────────────────────────────────────────────
    "resend_cinsiyet": {
        "tr": "Hedef cinsiyet?",
        "en": "Target gender?",
    },
    "resend_yas": {
        "tr": "Hedef yaş grubu?",
        "en": "Target age group?",
    },
    "resend_post_tipi_onay": {
        "tr": "Seçilen türleri onaylıyor musun?",
        "en": "Confirm your selected types?",
    },
    "resend_prompt": {
        "tr": "Sahne / atmosfer yaz ya da *atla* yaz:",
        "en": "Describe the scene / mood or type *skip*:",
    },
    "resend_aciklama_yaz": {
        "tr": "Açıklamanı yaz ve gönder: ✍️",
        "en": "Write and send your caption: ✍️",
    },
    "resend_plan": {
        "tr": "Ne zaman paylaşmak istersin?",
        "en": "When would you like to share?",
    },
    "resend_tarih": {
        "tr": "Tarih ve saati yaz (*GG.AA.YYYY SS:DD*):",
        "en": "Enter date and time (*DD.MM.YYYY HH:MM*):",
    },
    "resend_cafe_onay": {
        "tr": "Seçilen türleri onaylıyor musun?",
        "en": "Confirm your selected types?",
    },
    # ── Yardım ───────────────────────────────────────────────────────────────
    "msg_yardim": {
        "tr": """\
📖 *TANIT WhatsApp Botu — Kullanım Kılavuzu*

*Ana Menü*
Herhangi bir mesaj gönderdiğinde ana menü açılır:
• 🎨 *İçerik oluştur* — Yeni bir post üret ve paylaş
• 📅 *Planlarım* — Planlanmış içeriklerini ve taslaklarını gör
• 📊 *İstatistiklerim* — Instagram hesap istatistiklerini gör

━━━━━━━━━━━━━━━━━━━━━━
👗 *Giyim İçerik Akışı*

1. Hedef kitleni seç → cinsiyet + yaş grubu (atlanabilir)
2. Post türlerini seç → numara yaz, örnek: _1 3_ veya _hepsi_
3. Sahne / atmosfer tanımla → opsiyonel, *atla* yazarak geçebilirsin
4. Ürün fotoğrafını gönder 📸
5. Yapay zeka görseli oluşturur (1–2 dk) → beğen ya da tekrar üret
6. Açıklamayı onayla, düzenle ya da yeniden üret
7. Paylaş: *Şimdi*, *Planla* veya *Taslak kaydet*

━━━━━━━━━━━━━━━━━━━━━━
☕ *Cafe / Restoran İçerik Akışı*

1. Ürün fotoğrafını gönder 📸
2. Sahne tarif et → opsiyonel, *atla* yazarak geçebilirsin
3. Görsel türlerini seç → Stüdyo / Malzemeler / Yaşam Tarzı
4. Yapay zeka üretir → beğen ya da tekrar üret
5. Açıklama → onay / düzenleme / yeniden üretim
6. Paylaş: *Şimdi*, *Planla* veya *Taslak kaydet*

━━━━━━━━━━━━━━━━━━━━━━
📅 *Planlama*
Tarih ve saati şu formatta yaz: *GG.AA.YYYY SS:DD*
Örnek: _25.05.2026 18:00_
⚡ En iyi paylaşım saatleri: 09:00 · 18:00 · 21:00

━━━━━━━━━━━━━━━━━━━━━━
⌨️ *Hızlı Komutlar*
• *iptal* — aktif işlemi durdur, ana menüye dön
• *yardım* — bu kılavuzu tekrar göster

❓ Sorun mu var? → support@tanit.app\
""",
        "en": """\
📖 *TANIT WhatsApp Bot — User Guide*

*Main Menu*
Send any message to open the main menu:
• 🎨 *Create content* — Generate and publish a new post
• 📅 *My plans* — View scheduled posts and drafts
• 📊 *My stats* — View your Instagram account statistics

━━━━━━━━━━━━━━━━━━━━━━
👗 *Fashion Content Flow*

1. Select target audience → gender + age group (optional)
2. Choose post types → type numbers, e.g. _1 3_ or _all_
3. Describe scene / mood → optional, type *skip* to continue
4. Send your product photo 📸
5. AI generates visuals (1–2 min) → approve or regenerate
6. Approve, edit or regenerate the caption
7. Share: *Now*, *Schedule* or *Save as draft*

━━━━━━━━━━━━━━━━━━━━━━
☕ *Cafe / Restaurant Content Flow*

1. Send your product photo 📸
2. Describe the scene → optional, type *skip* to continue
3. Choose visual types → Studio / Ingredients / Lifestyle
4. AI generates visuals → approve or regenerate
5. Caption → approve / edit / regenerate
6. Share: *Now*, *Schedule* or *Save as draft*

━━━━━━━━━━━━━━━━━━━━━━
📅 *Scheduling*
Enter date and time in this format: *DD.MM.YYYY HH:MM*
Example: _25.05.2026 18:00_
⚡ Best posting times: 09:00 · 18:00 · 21:00

━━━━━━━━━━━━━━━━━━━━━━
⌨️ *Quick Commands*
• *cancel* — stop current action, return to main menu
• *help* — show this guide again

❓ Need help? → support@tanit.app\
""",
    },
    # ── Dil seçimi ───────────────────────────────────────────────────────────
    "dil_degisti_en": {
        "tr": "Language set to *English* 🇬🇧",
        "en": "Language set to *English* 🇬🇧",
    },
    "dil_degisti_tr": {
        "tr": "Dil *Türkçe* olarak ayarlandı 🇹🇷",
        "en": "Dil *Türkçe* olarak ayarlandı 🇹🇷",
    },
}


def t(lang: str, key: str, **kwargs) -> str:
    """Verilen dilde çeviriyi döndür. Eksikse TR fallback, o da yoksa key döner."""
    lang = lang if lang in LANGS else DEFAULT_LANG
    row = _STRINGS.get(key, {})
    text = row.get(lang) or row.get(DEFAULT_LANG) or key
    return text.format(**kwargs) if kwargs else text
