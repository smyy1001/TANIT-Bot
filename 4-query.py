import requests
import base64
import json
import sys
import argparse
import random
from pathlib import Path

# =========================
# CONFIG
# =========================
API_KEY = "AIzaSyCLLI-2N7J8YFVZ3voD8oc4OwWA1e_PAZY"  # <- Put your own API key here
# AIzaSyDgpRgc5Cb - oPl3V1nBmLBHetTTUlYwfbo
# Image generation model
GEN_IMAGE_MODEL = "gemini-3-pro-image-preview"
GEN_IMAGE_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEN_IMAGE_MODEL}:generateContent?key={API_KEY}"

# Text+image model for classification (e.g., dress / tshirt / etc.)
CLASSIFY_MODEL = "gemini-2.0-flash-exp"
CLASSIFY_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{CLASSIFY_MODEL}:generateContent?key={API_KEY}"

DEFAULT_CLOTH_IMAGE = "images/test.jpeg"

# Model image lists (4 models per gender for random selection)
MODEL_IMAGES_MALE = [
    "model/model_male1.png",
    "model/model_male2.png",
    "model/model_male3.png",
    "model/model_male4.png",
]
MODEL_IMAGES_FEMALE = [
    "model/model_female1.png",
    "model/model_female2.png",
    "model/model_female3.png",
    "model/model_female4.png",
]

# Clothing classes (easily extendable)
CLASS_LABELS = ["tshirt", "dress", "pants", "jacket"]

# Gender classes for target audience
GENDER_LABELS = ["male", "female"]


# =========================
# UTILITIES
# =========================
def read_prompt(path: str) -> str:
    """Reads a prompt file and returns its content."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def encode_image(path: str) -> tuple[str, str]:
    """Encodes an image file to base64 and returns (base64, mime_type)."""
    ext = Path(path).suffix.lower()
    if ext in [".jpg", ".jpeg"]:
        mime = "image/jpeg"
    elif ext == ".png":
        mime = "image/png"
    else:
        raise ValueError(f"Unsupported image type: {ext}")
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    return encoded, mime


def generate_image(
    prompt_path: str,
    input_images: list[str],
    image_size: str,
    aspect_ratio: str,
    outfile: str,
    temperature: float = 1.0,
):
    """
    Generates a single image and saves it as outfile.
    input_images: ['path1.png', 'path2.jpg', ...]
    """

    prompt_text = read_prompt(prompt_path)

    # Prompt + görselleri parts içine koy
    parts = [{"text": prompt_text}]
    for img_path in input_images:
        b64, mime = encode_image(img_path)
        parts.append(
            {
                "inlineData": {
                    "mimeType": mime,
                    "data": b64,
                }
            }
        )

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": temperature,
            "response_modalities": ["IMAGE"],
            "imageConfig": {
                "imageSize": image_size,  # "2K" / "4K"
                "aspectRatio": aspect_ratio,  # "1:1", "4:5", ...
            },
        },
    }

    headers = {"Content-Type": "application/json"}
    resp = requests.post(GEN_IMAGE_URL, headers=headers, data=json.dumps(payload))
    data = resp.json()

    if "error" in data:
        print(f"❌ API ERROR ({outfile}):")
        print(json.dumps(data["error"], indent=2, ensure_ascii=False))
        raise SystemExit

    # İlk inlineData görseli bul
    image_b64 = None
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            if "inlineData" in p:
                image_b64 = p["inlineData"]["data"]
                break
        if image_b64:
            break

    if not image_b64:
        print(f"❌ No image returned for {outfile}")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        raise SystemExit

    img_bytes = base64.b64decode(image_b64)
    with open(outfile, "wb") as f:
        f.write(img_bytes)

    print(f"✅ Saved: {outfile}")
    return outfile


def classify_image_category(image_path: str, labels: list[str]) -> str:
    """
    Classifies which category the given image belongs to using Gemini 2.0.
    labels: class names like ['tshirt', 'dress', ...].
    The model is asked to return exactly one of these.
    """
    b64, mime = encode_image(image_path)

    # Convert class list to a string
    # Example: ["tshirt", "dress"] -> "['tshirt', 'dress']"
    labels_clean = [str(l).strip().lower() for l in labels]
    labels_str = ", ".join([f"'{l}'" for l in labels_clean])

    prompt_text = (
        "You are an image classifier for fashion e-commerce.\n"
        "You will receive one clothing image and an array of possible classes.\n"
        f"Possible classes are: [{labels_str}].\n"
        "Decide which single class best describes the MAIN clothing item in the image.\n"
        "Answer with EXACTLY one of the array elements in lowercase, no extra words, no punctuation."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt_text},
                    {
                        "inlineData": {
                            "mimeType": mime,
                            "data": b64,
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "response_modalities": ["TEXT"],
        },
    }

    headers = {"Content-Type": "application/json"}
    resp = requests.post(CLASSIFY_URL, headers=headers, data=json.dumps(payload))
    data = resp.json()

    if "error" in data:
        print("❌ CLASSIFY API ERROR:")
        print(json.dumps(data["error"], indent=2, ensure_ascii=False))
        # On error, return the first label as a fallback
        return labels_clean[0] if labels_clean else "unknown"

    text = ""
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            if "text" in p:
                text += p["text"] + " "
    text = text.strip().lower()

    # Pick the best matching label from the response
    predicted = None

    # 1) Exact match
    for label in labels_clean:
        if text == label:
            predicted = label
            break

    # 2) First label that appears as a substring
    if predicted is None:
        for label in labels_clean:
            if label in text:
                predicted = label
                break

    # 3) Fallback to the first label
    if predicted is None:
        predicted = labels_clean[0] if labels_clean else "unknown"

    print(f"🧠 Detected category for '{image_path}': {predicted} (raw: {text})")
    return predicted


def classify_image_gender(image_path: str, labels: list[str]) -> str:
    """
    Classifies the target gender/audience of a clothing item using Gemini 2.0.
    labels: ['male', 'female', 'unisex']
    Returns exactly one of these labels.
    """
    b64, mime = encode_image(image_path)

    labels_clean = [str(l).strip().lower() for l in labels]
    labels_str = ", ".join([f"'{l}'" for l in labels_clean])

    prompt_text = (
        "You are a fashion expert classifier for e-commerce.\n"
        "You will receive one clothing image.\n"
        f"Possible target audiences are: [{labels_str}].\n"
        "Decide which gender this clothing item is designed for:\n"
        "- 'male' = clearly men's clothing (men's suits, men's shirts, boxers, etc.)\n"
        "- 'female' = clearly women's clothing (dresses, skirts, bras, women's blouses, etc.)\n"
        "- 'unisex' = can be worn by both genders (basic t-shirts, hoodies, jeans, etc.)\n"
        "Answer with EXACTLY one of the array elements in lowercase, no extra words, no punctuation."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt_text},
                    {
                        "inlineData": {
                            "mimeType": mime,
                            "data": b64,
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "response_modalities": ["TEXT"],
        },
    }

    headers = {"Content-Type": "application/json"}
    resp = requests.post(CLASSIFY_URL, headers=headers, data=json.dumps(payload))
    data = resp.json()

    if "error" in data:
        print("❌ GENDER CLASSIFY API ERROR:")
        print(json.dumps(data["error"], indent=2, ensure_ascii=False))
        return "male"  # Fallback to unisex on error

    text = ""
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            if "text" in p:
                text += p["text"] + " "
    text = text.strip().lower()

    # Pick the best matching label
    predicted = None

    # 1) Exact match
    for label in labels_clean:
        if text == label:
            predicted = label
            break

    # 2) First label that appears as a substring
    if predicted is None:
        for label in labels_clean:
            if label in text:
                predicted = label
                break

    # 3) Fallback to unisex
    if predicted is None:
        predicted = "unisex"

    print(f"👤 Detected gender for '{image_path}': {predicted} (raw: {text})")
    return predicted


def generate_caption(image_path: str, category: str, gender: str) -> str:
    """
    Generates a Turkish advertisement-style social media caption for the given clothing image.
    Returns a caption string.
    """
    b64, mime = encode_image(image_path)

    # Map category to Turkish
    category_tr = {
        "dress": "elbise",
        "tshirt": "tişört",
        "pants": "pantolon",
        "jacket": "ceket",
    }.get(category, category)

    # Map gender to Turkish
    gender_tr = {
        "male": "erkek",
        "female": "kadın",
        "unisex": "unisex",
    }.get(gender, gender)

    prompt_text = (
        "Sen profesyonel bir moda markası için reklam metni yazan bir içerik üreticisisin.\n"
        "Sana bir kıyafet/outfit görseli verilecek.\n"
        f"Kıyafet kategorisi: {category_tr}\n"
        f"Hedef kitle: {gender_tr}\n\n"
        "Bu kıyafet için çekici, dikkat çekici bir Instagram reklam caption'ı oluştur.\n"
        "Kurallar:\n"
        "- TÜRKÇE yaz\n"
        "- Reklam tarzında, satış odaklı ve çekici ol\n"
        "- Kısa ve vurucu tut (2-3 cümle max)\n"
        "- Sonuna 3-5 alakalı hashtag ekle\n"
        "- Premium ve şık bir his uyandır\n"
        "- Emoji kullan ama abartma (max 2-3)\n"
        "- Stil, zarafet ve bu kıyafetin verdiği hisse odaklan\n"
        "- Potansiyel müşteriyi satın almaya teşvik et\n\n"
        "SADECE caption metnini döndür, başka hiçbir şey yazma."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt_text},
                    {
                        "inlineData": {
                            "mimeType": mime,
                            "data": b64,
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.8,
            "response_modalities": ["TEXT"],
        },
    }

    headers = {"Content-Type": "application/json"}
    resp = requests.post(CLASSIFY_URL, headers=headers, data=json.dumps(payload))
    data = resp.json()

    if "error" in data:
        print("❌ CAPTION GENERATION API ERROR:")
        print(json.dumps(data["error"], indent=2, ensure_ascii=False))
        return f"Yeni {category_tr} koleksiyonumuzu keşfedin! ✨ #moda #stil #{category_tr}"

    caption = ""
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            if "text" in p:
                caption += p["text"]

    caption = caption.strip()
    if not caption:
        caption = f"Yeni {category_tr} koleksiyonumuzu keşfedin! ✨ #moda #stil #{category_tr}"

    print(f"📝 Caption oluşturuldu")
    return caption


def save_caption(caption: str, output_path: str):
    """
    Saves the caption text to a file.
    Only saves the caption text, nothing else.
    """
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(caption)

    print(f"📄 Caption kaydedildi: {output_path}")


# =========================
# ARG PARSING
# =========================
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Image generation pipeline (product → model → IG ad → grid)"
    )
    parser.add_argument(
        "step",
        nargs="?",
        type=int,
        default=0,
        help="Pipeline step: 0=full, 1=product, 2=model+cloth, 3=IG ad, 4=grid",
    )
    parser.add_argument(
        "--cloth",
        dest="cloth_image",
        default=DEFAULT_CLOTH_IMAGE,
        help=f"Clothing/product image path (default: {DEFAULT_CLOTH_IMAGE})",
    )
    parser.add_argument(
        "--gender",
        dest="force_gender",
        default=None,
        choices=["male", "female", "unisex"],
        help="Force a specific gender (overrides auto-detection)",
    )
    return parser.parse_args()


# =========================
# PIPELINE RUNNER FUNCTION
# =========================
def run_pipeline_for_model(
    cloth_image: str,
    model_image: str,
    prompt_dir: str,
    output_dir: Path,
    gender_suffix: str,
    step: int,
):
    """
    Runs the pipeline for a specific model image.
    gender_suffix: 'male', 'female', or '' (empty for single gender runs)
    """
    # Output file names with optional gender suffix
    suffix = f"_{gender_suffix}" if gender_suffix else ""
    IMAGE1_OUT = output_dir / f"image2_product{suffix}.png"
    IMAGE2_OUT = output_dir / f"image1_model{suffix}.png"
    IMAGE3_OUT = output_dir / f"image3_instagram_ad{suffix}.png"
    IMAGE4_OUT = output_dir / f"image4_grid_overview{suffix}.png"

    results = {}

    # FULL PIPELINE MODE (1→4)
    if step == 0:
        # IMAGE 1 (only generate once for unisex, skip if suffix is 'female')
        if gender_suffix != "female":
            print(
                f"Running step 1 (product){' for ' + gender_suffix if gender_suffix else ''}..."
            )
            results["image1"] = generate_image(
                prompt_path=f"{prompt_dir}/prompt1.txt",
                input_images=[cloth_image],
                image_size="4K",
                aspect_ratio="1:1",
                outfile=str(IMAGE1_OUT),
                temperature=0.8,
            )
        else:
            # For female in unisex, use the male product image
            results["image1"] = str(output_dir / "image2_product_male.png")

        # IMAGE 2
        print(
            f"Running step 2 (model){' for ' + gender_suffix if gender_suffix else ''}..."
        )
        results["image2"] = generate_image(
            prompt_path=f"{prompt_dir}/prompt2.txt",
            input_images=[model_image, cloth_image],
            image_size="4K",
            aspect_ratio="1:1",
            outfile=str(IMAGE2_OUT),
            temperature=1.5,
        )

        # IMAGE 3 – IG post – COMMENTED OUT / DISABLED
        print("Skipping step 3 (instagram ad) – currently commented out.")
        results["image3"] = f"image3_instagram_ad{suffix}.png (commented out)"

        # IMAGE 4
        print(
            f"Running step 4 (2x2 grid){' for ' + gender_suffix if gender_suffix else ''}..."
        )
        # Use the appropriate image1 path
        img1_for_grid = (
            results["image1"]
            if gender_suffix != "female"
            else str(output_dir / "image2_product_male.png")
        )
        results["image4"] = generate_image(
            prompt_path=f"{prompt_dir}/prompt4.txt",
            input_images=[img1_for_grid, str(IMAGE2_OUT)],
            image_size="4K",
            aspect_ratio="1:1",
            outfile=str(IMAGE4_OUT),
            temperature=1.0,
        )

        return results

    # STEP 1
    if step == 1:
        results["image1"] = generate_image(
            prompt_path=f"{prompt_dir}/prompt1.txt",
            input_images=[cloth_image],
            image_size="4K",
            aspect_ratio="1:1",
            outfile=str(IMAGE1_OUT),
            temperature=0.8,
        )
        return results

    # STEP 2
    if step == 2:
        results["image2"] = generate_image(
            prompt_path=f"{prompt_dir}/prompt2.txt",
            input_images=[model_image, cloth_image],
            image_size="4K",
            aspect_ratio="1:1",
            outfile=str(IMAGE2_OUT),
            temperature=2.0,
        )
        return results

    # STEP 3 – DISABLED
    if step == 3:
        print("Step 3 (instagram ad) is currently commented out and will not run.")
        return results

    # STEP 4
    if step == 4:
        if not IMAGE1_OUT.exists():
            print(f"❌ ERROR: {IMAGE1_OUT} does not exist. Run step 1 first.")
            sys.exit(1)
        if not IMAGE2_OUT.exists():
            print(f"❌ ERROR: {IMAGE2_OUT} does not exist. Run step 2 first.")
            sys.exit(1)

        results["image4"] = generate_image(
            prompt_path=f"{prompt_dir}/prompt4.txt",
            input_images=[str(IMAGE1_OUT), str(IMAGE2_OUT)],
            image_size="4K",
            aspect_ratio="1:1",
            outfile=str(IMAGE4_OUT),
            temperature=1.0,
        )
        return results

    return results


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    args = parse_args()
    step = args.step

    CLOTH_IMAGE = args.cloth_image

    print(f"👕 Product image : {CLOTH_IMAGE}")

    # -----------------------------
    # FIRST: classify clothing image (tshirt / dress / etc.)
    # -----------------------------
    category = classify_image_category(CLOTH_IMAGE, CLASS_LABELS)
    PROMPT_DIR = f"prompts/{category}"
    print(f"📁 Using prompt directory: {PROMPT_DIR}")

    # -----------------------------
    # SECOND: classify gender (male / female / unisex)
    # -----------------------------
    if args.force_gender:
        gender = args.force_gender
        print(f"👤 Gender forced to: {gender}")
    else:
        gender = classify_image_gender(CLOTH_IMAGE, GENDER_LABELS)

    # -----------------------------
    # OUTPUT DIRECTORY PER CATEGORY
    # -----------------------------
    OUTPUT_DIR = Path("output")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # -----------------------------
    # DETERMINE MODEL IMAGE(S) BASED ON GENDER
    # Randomly select one model from the available 4 models per gender
    # -----------------------------
    if gender == "male":
        selected_model = random.choice(MODEL_IMAGES_MALE)
        model_images = [(selected_model, "")]
        print(f"🎲 Randomly selected male model: {selected_model}")
    elif gender == "female":
        selected_model = random.choice(MODEL_IMAGES_FEMALE)
        model_images = [(selected_model, "")]
        print(f"🎲 Randomly selected female model: {selected_model}")
    else:  # unisex
        selected_male = random.choice(MODEL_IMAGES_MALE)
        selected_female = random.choice(MODEL_IMAGES_FEMALE)
        model_images = [
            (selected_male, "male"),
            (selected_female, "female"),
        ]
        print(f"🎲 Randomly selected models (unisex):")
        print(f"   - Male: {selected_male}")
        print(f"   - Female: {selected_female}")

    # -----------------------------
    # RUN PIPELINE FOR EACH MODEL
    # -----------------------------
    all_results = []
    for model_img, suffix in model_images:
        print(f"\n{'='*50}")
        if suffix:
            print(f"🚀 Running pipeline for {suffix.upper()} model...")
        else:
            print(f"🚀 Running pipeline...")
        print(f"{'='*50}")

        results = run_pipeline_for_model(
            cloth_image=CLOTH_IMAGE,
            model_image=model_img,
            prompt_dir=PROMPT_DIR,
            output_dir=OUTPUT_DIR,
            gender_suffix=suffix,
            step=step,
        )
        all_results.append((suffix or gender, results))

    # -----------------------------
    # PRINT SUMMARY
    # -----------------------------
    print("\n🎉 PIPELINE COMPLETED SUCCESSFULLY!")
    for run_name, results in all_results:
        print(f"\n📦 Results for {run_name}:")
        for key, value in results.items():
            print(f"   {key}: {value}")

    # -----------------------------
    # GENERATE SINGLE CAPTION FOR ALL IMAGES
    # -----------------------------
    print("\n" + "=" * 50)
    print("📝 Caption oluşturuluyor...")
    print("=" * 50)

    # Find the best image to generate caption from (prefer grid image)
    caption_image = None
    caption_gender = gender

    for run_name, results in all_results:
        # Prefer image4 (grid) for caption generation
        if "image4" in results and "commented out" not in str(results["image4"]):
            if Path(results["image4"]).exists():
                caption_image = results["image4"]
                caption_gender = run_name
                break
        # Fallback to image2 (model)
        elif "image2" in results and Path(results["image2"]).exists():
            caption_image = results["image2"]
            caption_gender = run_name

    # Generate and save single caption
    if caption_image:
        caption = generate_caption(caption_image, category, caption_gender)
        captions_file = OUTPUT_DIR / "caption.txt"
        save_caption(caption, str(captions_file))
        print(f"\n✅ Caption kaydedildi: {captions_file}")
    else:
        print("\n⚠️ Caption oluşturmak için görsel bulunamadı.")

    sys.exit(0)
