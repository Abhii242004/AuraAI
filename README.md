📄 Resume Ranking Service (Assignment Submission)

This repository contains my implementation for an AI-powered resume ranking assignment.
The goal of the assignment was to build a backend service that can ingest resumes in bulk, extract relevant information, and semantically rank candidates against a given Job Description, while clearly differentiating between listed skills and practical experience.

🚀 Problem Overview

Recruiters often receive a large number of resumes in mixed formats such as PDFs, scanned images, or screenshots.
Manually reviewing them is time-consuming and subjective.

This service automates the initial screening process by:

Preprocessing resume documents for reliable OCR

Extracting structured information

Using a local LLM to rank candidates based on semantic relevance to a Job Description

Returning an explainable ranking instead of a black-box score

🧠 High-Level Approach

API Layer (FastAPI)

Accepts a ZIP file containing resumes (PDFs or images)

Accepts a Job Description as text input

Returns ranked results as JSON

Document Preprocessing

Image resumes are denoised and enhanced using OpenCV

PDF resumes are converted to images using Poppler

OCR is performed using Tesseract for reliable text extraction

Information Extraction

Resume text is processed to identify skills and experience

Skill mentions are separated from descriptive experience text

Semantic Ranking (Local LLM)

A local LLM (via Ollama) compares resumes against the Job Description

Higher weight is given to demonstrated experience rather than keyword matches

Each candidate receives a score and a short explanation

Explainable Output

Candidates are ranked with:

Rank

Score

Matched skills

Explanation supporting the ranking

📦 Features

Supports PDF, PNG, JPG, JPEG resumes

Handles nested folders inside ZIP files

Runs fully offline using a local LLM

Explainable and human-readable ranking output

Modular and easy to extend

🛠️ Tech Stack

Backend: FastAPI

OCR: Tesseract OCR

Image Processing: OpenCV

PDF Processing: Poppler + pdf2image

LLM: Ollama (local model)

Language: Python 3.11

⚙️ System Dependencies

These must be installed separately (outside pip):

Tesseract OCR
https://github.com/UB-Mannheim/tesseract/wiki

Poppler (Windows)
https://github.com/oschwartz10612/poppler-windows/releases

Ollama (Local LLM Runtime)
https://ollama.com/
