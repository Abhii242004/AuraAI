import zipfile
import tempfile
import os
import uuid
import re

import cv2
import pytesseract
import ollama

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image
from pdf2image import convert_from_path

app = FastAPI(title="Resume Ranking API")

# ---------------- CONFIG ----------------
# Set these explicitly for Windows
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\Program Files\poppler-24.02.0\Library\bin"

# Ensure pytesseract points to correct tesseract.exe
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# ---------------- IMAGE PREPROCESSING ----------------
def preprocess_image(image_path: str) -> str:
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return image_path
    img = cv2.GaussianBlur(img, (5, 5), 0)
    _, img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    processed_path = image_path.replace(".", "_processed.")
    cv2.imwrite(processed_path, img)
    return processed_path

# ---------------- OCR ----------------
def extract_text(image_path: str) -> str:
    img = Image.open(image_path)
    return pytesseract.image_to_string(img)

# ---------------- PDF → IMAGE ----------------
def pdf_to_images(pdf_path: str, output_dir: str):
    images = convert_from_path(pdf_path, poppler_path=POPPLER_PATH)
    image_paths = []
    for i, img in enumerate(images):
        img_path = os.path.join(output_dir, f"{uuid.uuid4()}.png")
        img.save(img_path, "PNG")
        image_paths.append(img_path)
    return image_paths

# ---------------- SKILL EXTRACTION ----------------
def extract_skills(text: str):
    skills_db = [
        "python", "fastapi", "django", "javascript", "react",
        "sql", "mongodb", "docker", "aws", "rest", "opencv"
    ]
    found = []
    text_lower = text.lower()
    for skill in skills_db:
        if skill in text_lower:
            found.append(skill.title())
    return found

# ---------------- LLM SCORING ----------------
def score_with_llm(resume_text: str, job_description: str):
    prompt = f"""
You are a strict technical recruiter.

Job Description:
{job_description}

Resume:
{resume_text}

Return:
- Score out of 100
- Short explanation focusing on real experience vs skill listing
"""
    response = ollama.chat(
        model="llama3.2:1b",
        messages=[
            {"role": "system", "content": "Prefer hands-on experience over keywords."},
            {"role": "user", "content": prompt}
        ]
    )
    content = response["message"]["content"]
    score_match = re.search(r"(\d{2,3})", content)
    score = int(score_match.group(1)) if score_match else 60
    return score, content.strip()

# ---------------- API ENDPOINT ----------------
@app.post("/rank-candidates")
async def rank_candidates(
    resumes_zip: UploadFile = File(...),
    job_description: str = Form(...)
):
    candidates = []
    processed_any = False

    with tempfile.TemporaryDirectory() as temp_dir:
        zip_path = os.path.join(temp_dir, resumes_zip.filename)
        with open(zip_path, "wb") as f:
            f.write(await resumes_zip.read())

        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(temp_dir)

        # recursive scan for files
        for root, _, files in os.walk(temp_dir):
            for file_name in files:
                file_path = os.path.join(root, file_name)

                # IMAGE FILES
                if file_name.lower().endswith((".png", ".jpg", ".jpeg")):
                    processed_any = True
                    processed_img = preprocess_image(file_path)
                    resume_text = extract_text(processed_img)

                # PDF FILES
                elif file_name.lower().endswith(".pdf"):
                    processed_any = True
                    try:
                        image_paths = pdf_to_images(file_path, temp_dir)
                    except Exception as e:
                        print(f"Error converting PDF {file_name}: {e}")
                        continue
                    resume_text = ""
                    for img_path in image_paths:
                        processed_img = preprocess_image(img_path)
                        resume_text += extract_text(processed_img)

                else:
                    continue

                if not resume_text.strip():
                    continue

                skills = extract_skills(resume_text)
                score, explanation = score_with_llm(resume_text, job_description)

                candidates.append({
                    "candidate_id": str(uuid.uuid4()),
                    "resume_file": file_name,
                    "score": score,
                    "skills_match": skills,
                    "experience_explanation": explanation
                })

    if not processed_any:
        raise HTTPException(
            status_code=400,
            detail="No valid resume files found. Upload images or PDFs."
        )

    if not candidates:
        raise HTTPException(
            status_code=400,
            detail="Resumes found but text extraction failed."
        )

    # sort & rank
    candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)
    for idx, candidate in enumerate(candidates, start=1):
        candidate["rank"] = idx

    return JSONResponse({
        "job_description": job_description,
        "ranked_candidates": candidates
    })