import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

TARGET_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "target_images")

def evaluate_cat_images(candidate_image_paths: list[str], text_description: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY not found in environment.")
        return {"is_match": False, "confidence": "NONE", "reason": "No API Key"}

    client = genai.Client(api_key=api_key)

    # Load reference images
    contents = []
    contents.append("Reference images of the lost cat Lala:")
    
    ref_images = []
    if os.path.exists(TARGET_IMAGES_DIR):
        for file in os.listdir(TARGET_IMAGES_DIR):
            if file.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                ref_images.append(os.path.join(TARGET_IMAGES_DIR, file))

    if not ref_images:
        print("No target images found in target_images/ folder.")
        return {"is_match": False, "confidence": "NONE", "reason": "No target images"}

    for ref_path in ref_images:
        try:
            with open(ref_path, 'rb') as f:
                img_data = f.read()
            mime = "image/png" if ref_path.lower().endswith('.png') else "image/jpeg"
            contents.append(types.Part.from_bytes(
                data=img_data,
                mime_type=mime
            ))
        except Exception as e:
            print(f"Error loading reference image {ref_path}: {e}")

    contents.append("Candidate found cat images for comparison:")
    for cand_path in candidate_image_paths:
        if os.path.exists(cand_path):
            try:
                with open(cand_path, 'rb') as f:
                    img_data = f.read()
                mime = "image/png" if cand_path.lower().endswith('.png') else "image/jpeg"
                contents.append(types.Part.from_bytes(
                    data=img_data,
                    mime_type=mime
                ))
            except Exception as e:
                print(f"Error loading candidate image {cand_path}: {e}")

    contents.append(f"Candidate Text Description from Shelter/Post: {text_description}")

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
    contents.append(prompt)

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            )
        )
        
        result = json.loads(response.text)
        return result
    except Exception as e:
        print(f"Error during Gemini API call: {e}")
        return {"is_match": False, "confidence": "NONE", "reason": f"API error: {e}"}
