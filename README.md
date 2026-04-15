# Turnitin V1 – TF-IDF & Cosine Similarity

## Overview
This application is an AI-powered Document Analysis tool that behaves similarly to Turnitin. It detects potential plagiarism on a strict sentence-by-sentence basis by mapping overlapping terminology against a known reference corpus, and can suggest completely original AI rewrites using the Google Gemini API.

## How to Run the Program
1. **Requirements:** Ensure Python 3 is installed.
2. **Install Dependencies:** Run the following command in the terminal to install required libraries:
   ```bash
   pip install -r requirements.txt
   ```
3. **Start the Server:** Execute the main application file:
   ```bash
   python3 app.py
   ```
4. **Access the UI:** Open `http://localhost:5005` in your web browser. 
5. *(Optional)* Provide a Gemini API key via the `GEMINI_API_KEY` system environment variable if you want the rewrite-suggestions to be heavily AI-assisted. Otherwise, the app falls back to a built-in rule-based synonym rewriter.

## How It Works Underneath
### NLP Workflow & Data Processing
1. **Extraction:** When a `.pdf` or `.docx` file is uploaded via the interface, the backend (`plagiarism_engine.py`) reads the binary layout data natively.
2. **Sentence Segmentation:** The raw text is passed to the Natural Language Toolkit (`NLTK`) to aggressively tokenise and split the raw text into a list of parsed, logical sentences, simultaneously discarding fragments less than 20 characters automatically.

### Algorithm Explained: TF-IDF + Cosine Similarity
This version detects plagiarism mechanically via **Scikit-Learn** using a robust standard for lexical similarity.
- **TF-IDF Vectorisation:** (Term Frequency - Inverse Document Frequency). The system maps our underlying "Reference Corpus" (a text file comprising known academic materials and encyclopedic sentences) into a mathematical matrix. Words that are highly common across all texts get de-weighted, whilst rare, highly-specific words unique to specific contexts are severely weighted.
- **Cosine Angle Comparison:** For every single sentence the user uploads, a 1-dimensional "vector" is mathematically drawn against the training matrix. The "angle" of difference between the user's sentence and the closest corpus sentence is recorded as a percentage overlap (`sims.max()`).
- **Verdict Scoring:** 
  - `>= 20% match` guarantees the sentence was deliberately copied. (Coloured Red).
  - `>= 15% match` highlights a highly probable plagiarism risk. (Coloured Orange).
  - `< 10% match` is flagged as Original work.

### UI Stack
The entire user interface is natively rendered via Flask in Python and styled with pure CSS. The highlight overlays are mathematically matched across the raw extracted texts to ensure 100% visual structural integrity using pre-wrapped boundary layouts.
