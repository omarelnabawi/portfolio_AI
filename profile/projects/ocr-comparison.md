---
slug: ocr-comparison
title: Multi-Engine OCR Comparison Tool
repo: https://github.com/omarelnabawi/Text-detection-with-Python
status: Completed
last_push: 2026-02
stack: [Python, Tesseract, EasyOCR, OpenCV, Streamlit]
---
## What it is
A tool that compares the Tesseract and EasyOCR engines on images and PDFs behind one web interface.

## What is built (verified in the repository)
- Modular model wrappers (`models/pytesseract_model.py`, `models/easyocr_model.py`) so engines are interchangeable.
- A Streamlit web app for real-time text extraction from images and PDFs, and export of the extracted text to a Word document (per the README).
- A project structure and README with a link to a tutorial episode it accompanies.

## Limits (stated in the README)
The models work for English text only.
