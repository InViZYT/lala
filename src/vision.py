import os
import json
import base64
import requests
from dotenv import load_dotenv

load_dotenv()

TARGET_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "target_images")

def evaluate_cat_images(candidate_image_paths: list[str], text_description: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY not found in environment.")
        return {"is_match": False, "confidence": "NONE", "reason": "No API Key"}

    # Load reference images
    ref_images = []
    if os.path.exists(TARGET_IMAGES_DIR):
        for file in os.listdir(TARGET_IMAGES_DIR):
            if file.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                ref_images.append(os.path.join(TARGET_IMAGES_DIR, file))

    if not ref_images:
        print("No target images found in target_images/ folder.")
        return {"is_match": False, "confidence": "NONE", "reason": "No target images"}

    parts = []
    parts.append({"text": "Reference images of the lost cat Lala:"})
    for ref_path in ref_images:
        try:
            with open(ref_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode("utf-8")
                parts.append({
                    "inlineData": {
                        "mimeType": "image/png",
                        "data": img_data
                    }
                })
        except Exception as e:
            print(f"Error loading reference image {ref_path}: {e}")

    parts.append({"text": "Candidate found cat images for comparison:"})
    for cand_path in candidate_image_paths:
        if os.path.exists(cand_path):
            try:
                with open(cand_path, 'rb') as f:
                    img_data = base64.b64encode(f.read()).decode("utf-8")
                    mime = "image/png" if cand_path.lower().endswith('.png') else "image/jpeg"
                    parts.append({
                        "inlineData": {
                            "mimeType": mime,
                            "data": img_data
                        }
                    })
            except Exception as e:
                print(f"Error loading candidate image {cand_path}: {e}")

    parts.append({"text": f"Candidate Text Description from Shelter/Post: {text_description}"})

    prompt = """
    You are a professional animal identification expert. Your task is to determine if a newly found cat matches the lost cat named "Lala" shown in the reference images.

    Lost Cat Profile:
    - Breed: Scottish Fold (folded ears, round flat face, wide round eyes)
    - Color/Pattern: Color-point / Seal-point (creamy white body with dark mask on face, dark ears, dark paws, and dark tail)
    - Eye Color: Bright blue eyes
    - Weight: 2.1 to 3.0 kg (a relatively small cat)
    - Age: 8 months to 2 years (approx. 8 to 24 months). If the text description indicates the cat is a young kitten (e.g., 1-5 months) or an older adult cat (3+ years), it is NOT a match.
    - Key distinguishing features: Folded ears close to the head, light body, dark points, blue eyes.
    - Possible signs of surgery: Shaved fur on belly/legs/neck, stitches, medical bandages, pet suit, or a plastic cone collar.

    Compare the reference images of Lala with the newly found cat images and analyze the text description.
    You must output a JSON object containing:
    {
      "is_match": true/false,
      "confidence": "HIGH" | "MEDIUM" | "LOW" | "NONE",
      "reason": "Explain your detailed reasoning. Mention specific visual matching/mismatching attributes such as ears (folded vs straight), fur pattern, eye color, or presence of medical accessories/shaved areas."
    }
    """
    parts.append({"text": prompt})

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent"
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": api_key
    }
    payload = {
        "contents": [{
            "parts": parts
        }],
        "generationConfig": {
            "responseMimeType": "application/json"
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            print(f"Error from Gemini API: {response.status_code} - {response.text}")
            return {"is_match": False, "confidence": "NONE", "reason": f"API error status {response.status_code}"}
        
        resp_json = response.json()
        text_response = resp_json["candidates"][0]["content"]["parts"][0]["text"]
        result = json.loads(text_response)
        return result
    except Exception as e:
        print(f"Error during Gemini API call: {e}")
        return {"is_match": False, "confidence": "NONE", "reason": f"API error: {e}"}
