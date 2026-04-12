## WhatsApp Bot — Project Summary

### What this is
A WhatsApp Business API bot built with Flask that handles multi-step conversations via menus (no typing required), processes user photos through an AI backend, and manages an Instagram publishing flow.

### Stack
- Python + Flask, in-memory state (thread-safe), WhatsApp Cloud API v24.0
- `MOCK_MODE=true` env flag — no real backend needed for testing

### File structure
```
app.py              ← Flask entry point, webhook handler
bot/
  __init__.py
  states.py         ← State constants + UserSession dataclass + StateStore
  handlers.py       ← All conversation logic
  whatsapp.py       ← All WA API calls (send_text, send_buttons, send_list, send_image_*)
  backend.py        ← Backend client (mock-aware)
.env
requirements.txt    ← flask, python-dotenv, requests, Pillow
```

### Conversation flow
```
User sends any message
  → check_user_registered(phone) → returns "giyim" | "cafe_restoran" | None
  → None: send registration link, stop
  → category saved to session

ICERIK_SECIM   list menu:  Post / Reels / Story / Carousel
ADET_SECIM     list menu:  1-5 photos  (Post only)
STIL_MENU      2 buttons:  "Yapay zekaya bırak" / "Ben seçeceğim"

if "Ben seçeceğim":
  giyim →    MANUEL_CINSIYET → MANUEL_YAS → MANUEL_MODEL → MANUEL_CEKIM
  cafe  →    CAFE_KONU → CAFE_ORTAM → CAFE_ISIK → CAFE_TON

GORSEL_BEKLE   wait for image → download (30s timeout, 2 retries)
ISLEM_BEKLE    send to backend, receive URLs → send images to user
SONUC_ONAY     2 buttons: "Beğendim ✅" / "Tekrar üret 🔄"

if "Tekrar üret":
  TEKRAR_MENU  3 buttons: "Yapay zekaya bırak" / "Ben seçeceğim" / "Aynı tercihlerle"

if "Beğendim":
  → generate_caption() from backend
  ACIKLAMA_ONAY  3 buttons: "Onayla ✅" / "Kendim yazacağım ✏️" / "Tekrar üret 🔄"
  if "Kendim yazacağım": ACIKLAMA_YAZI → user types free text → back to ACIKLAMA_ONAY
  if "Onayla": publish to Instagram → reset session
```

### Backend API contract (what needs to be built)

| Endpoint | Method | Description |
|---|---|---|
| `/check-user` | GET | `?phone=...` → `{"kategori": "giyim"}` or 404 |
| `/generate` | POST | multipart: `image` file + fields below → `{"urls": ["https://..."]}` |
| `/caption` | POST | JSON `{"phone", "icerik_turu"}` → `{"caption": "..."}` |

POST `/generate` fields: `phone, icerik_turu, foto_adet, stil, cinsiyet, yas_grubu, model_kullanim, cekim_tipi, cafe_konu, cafe_ortam, cafe_isik, cafe_ton`

### Key env variables
```
WHATSAPP_ACCESS_TOKEN=
WHATSAPP_PHONE_NUMBER_ID=
BACKEND_URL=http://localhost:8000
MOCK_MODE=true          # set false when backend is ready
MOCK_KATEGORI=giyim     # or cafe_restoran, for local testing
KAYIT_URL=https://...   # registration page link
```

### Session details
- In-memory, thread-safe via `threading.Lock()`
- 10-minute timeout (auto-reset on next message)
- `store.reset(phone)` called after successful publish
- `UserSession` holds: `kategori, icerik_turu, foto_adet, stil_tercihi` + all manual preference fields + `son_gorsel_url, son_aciklama`

### What's mocked (MOCK_MODE=true)
- Registration check → always returns `MOCK_KATEGORI`
- Image generation → 2s sleep → sends `logo.jpg` (same dir as `app.py`) N times
- Caption → 1s sleep → returns a hardcoded sample caption

### What's NOT done yet (your TODO list)
- `_paylasimi_tamamla()` → needs real backend publish call (has `son_aciklama` + image URLs)
- `/check-user` real integration
- `/generate` real integration  
- `/caption` real integration