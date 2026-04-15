"""
Plagiarism Detection Engine
Extracts text from PDF/DOCX, splits into sentences, and scores each sentence
against a reference corpus using TF-IDF + cosine similarity.
"""

import os
import re
import nltk
import pdfplumber
import docx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# NLTK data download (punkt for sentence splitting)
nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)

# -----------------------------------------------------------------
# Reference corpus — a diverse collection of academic, news, and
# web-style sentences used as the "known" text database.
# The more varied and large this corpus, the better the detection.
# -----------------------------------------------------------------
CORPUS_PATH = os.path.join(os.path.dirname(__file__), "corpus", "reference.txt")


def load_corpus() -> list[str]:
    """Load reference corpus sentences from file."""
    if os.path.exists(CORPUS_PATH):
        with open(CORPUS_PATH, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        return lines
    return []


# Built-in mini-corpus fallback (used if corpus file is missing)
BUILTIN_CORPUS = [
    "Plagiarism is the act of using someone else's work without proper attribution.",
    "The internet has made it easier to copy and paste content from multiple sources.",
    "Academic integrity is a cornerstone of higher education and scholarly research.",
    "Students must cite all sources of information in their papers and assignments.",
    "Climate change is one of the most pressing issues facing the world today.",
    "Artificial intelligence is transforming industries across the globe.",
    "Machine learning models are trained on large datasets to recognize patterns.",
    "Natural language processing enables computers to understand human language.",
    "The global economy has faced considerable challenges due to geopolitical tensions.",
    "Renewable energy sources such as solar and wind power are becoming more affordable.",
    "The theory of evolution by natural selection was proposed by Charles Darwin.",
    "DNA carries the genetic information used in the development of all living organisms.",
    "The water cycle describes the continuous movement of water through the Earth's systems.",
    "Photosynthesis is the process by which plants convert sunlight into chemical energy.",
    "The laws of thermodynamics govern energy transfer in physical and chemical systems.",
    "Gravity is a fundamental force of nature that attracts objects with mass.",
    "The speed of light in a vacuum is approximately 299,792 kilometres per second.",
    "Quantum mechanics describes the behaviour of particles at the subatomic level.",
    "The human brain contains approximately 86 billion neurons.",
    "Global warming refers to the long-term rise in Earth's average surface temperature.",
    "Social media platforms have revolutionised the way people communicate and share information.",
    "E-commerce has disrupted traditional retail models around the world.",
    "Cybersecurity is critical to protecting sensitive data from unauthorised access.",
    "Cloud computing enables businesses to scale infrastructure on demand.",
    "Blockchain technology provides a decentralised ledger for recording transactions.",
    "Democracy is a system of government where citizens exercise power by voting.",
    "The United Nations was founded in 1945 to promote international peace and cooperation.",
    "Human rights are universal rights held by all people regardless of nationality or ethnicity.",
    "Economic inequality remains a significant challenge in both developed and developing nations.",
    "Education is widely regarded as the most powerful tool for social mobility.",
    "Literature allows us to explore diverse perspectives and human experiences.",
    "The Renaissance was a cultural movement that began in Italy during the 14th century.",
    "The Industrial Revolution fundamentally changed the structure of society and the economy.",
    "World War II was the deadliest conflict in human history, involving most of the world's nations.",
    "The French Revolution brought about radical political and social transformation in France.",
    "Shakespeare's plays continue to be performed and studied around the world centuries after his death.",
    "Poetry uses rhythm, imagery, and metaphor to convey deep emotional truths.",
    "A well-structured essay begins with a clear thesis statement and supporting arguments.",
    "Critical thinking involves analysing information objectively to form a reasoned judgement.",
    "Research methodology must be rigorous and reproducible to ensure valid scientific conclusions.",
    "Peer review is an essential part of the scientific publication process.",
    "Statistical analysis helps researchers identify significant patterns in data.",
    "Hypothesis testing is used to determine if results are statistically significant.",
    "The placebo effect demonstrates the powerful connection between mind and body.",
    "Vaccines have eradicated or greatly reduced the incidence of many deadly diseases.",
    "Antibiotic resistance poses a growing threat to global public health.",
    "Mental health is as important as physical health and should receive equal attention.",
    "Exercise and a balanced diet are key factors in maintaining long-term health.",
    "Sleep deprivation has been linked to a range of cognitive and physical health issues.",
    "The nervous system is responsible for coordinating sensation and body functions.",
    "Cells are the basic structural and functional units of all living organisms.",
    "Mitosis is the process by which a cell divides to produce two identical daughter cells.",
    "Enzymes are biological catalysts that speed up chemical reactions in the body.",
    "The immune system defends the body against infections and foreign invaders.",
    "Hormones are chemical messengers that regulate many physiological processes.",
    "The carbon cycle describes the movement of carbon through the atmosphere and biosphere.",
    "Ocean acidification is caused by the absorption of excess carbon dioxide from the atmosphere.",
    "Deforestation contributes to habitat loss, species extinction, and climate change.",
    "Biodiversity is essential for ecosystem stability and resilience.",
    "Sustainable development meets present needs without compromising future generations.",
    "Urban planning must consider population growth, transportation, and environmental impact.",
    "Public transportation reduces traffic congestion and lowers carbon emissions.",
    "Infrastructure investment is a key driver of long-term economic growth.",
    "Taxation policies directly influence consumer behaviour and business investment.",
    "Inflation erodes purchasing power and can destabilise an economy if left unchecked.",
    "Interest rates set by central banks influence borrowing costs and economic activity.",
    "International trade promotes specialisation and economic efficiency.",
    "Globalisation has connected markets and cultures in unprecedented ways.",
    "Multinational corporations operate across national borders and influence global markets.",
    "Supply chain disruptions can have far-reaching effects on global production.",
    "Consumer behaviour is influenced by psychology, culture, and economic conditions.",
    "Marketing strategies must adapt to changing digital landscapes and consumer preferences.",
    "Brand loyalty is built through consistent quality, trust, and customer experience.",
    "Data analytics allows companies to make more informed strategic decisions.",
    "The rise of big data has created both opportunities and ethical challenges.",
    "Privacy concerns have grown as technology companies collect vast amounts of personal data.",
    "Regulation of artificial intelligence is a growing priority for governments worldwide.",
    "Autonomous vehicles have the potential to reduce road accidents caused by human error.",
    "Space exploration has yielded technological advances with wide-ranging practical applications.",
    "The James Webb Space Telescope has provided unprecedented views of the early universe.",
    "Nanotechnology involves manipulating matter at the atomic and molecular scale.",
    "Gene editing technologies like CRISPR have transformed biomedical research.",
    "Personalised medicine tailors treatment to the individual genetic makeup of patients.",
    "Telemedicine has expanded access to healthcare in remote and underserved areas.",
    "Robotics and automation are changing the nature of work across many industries.",
    "3D printing enables rapid prototyping and customised manufacturing at low cost.",
    "The Internet of Things connects everyday devices to the internet for smarter functionality.",
    "5G technology promises faster wireless connectivity and lower latency.",
    "Cyberbullying is a serious issue affecting young people in digital environments.",
    "Digital literacy is an essential skill in the modern information-driven economy.",
    "Online misinformation spreads rapidly and can have serious societal consequences.",
    "Freedom of the press is a fundamental pillar of democratic governance.",
    "Whistleblowers play a critical role in exposing corruption and wrongdoing.",
    "Corruption undermines public trust and hinders economic development.",
    "The rule of law ensures that all individuals and institutions are accountable to the law.",
    "Gender equality promotes social justice and is linked to stronger economic performance.",
    "Child labour violates fundamental human rights and must be eliminated globally.",
    "Poverty reduction requires coordinated efforts across health, education, and economic sectors.",
    "Foreign aid can supplement domestic resources but must be managed transparently.",
    "The development of vaccines requires years of clinical trials and regulatory approval.",
    "Epidemiology studies the distribution and determinants of health events in populations.",
    "Public health interventions aim to improve health outcomes across entire communities.",
    "Nutrition science examines how food components affect the human body and health.",
    "Obesity is associated with a range of serious health conditions including diabetes and heart disease.",
    "Stress management techniques such as mindfulness can improve both mental and physical wellbeing.",
]


def build_vectorizer(corpus: list[str]):
    """Build and fit a TF-IDF vectorizer on the corpus."""
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english",
        min_df=1,
    )
    tfidf_matrix = vectorizer.fit_transform(corpus)
    return vectorizer, tfidf_matrix


def score_color(score_pct: float) -> dict:
    """Return color name + CSS class based on plagiarism percentage (new thresholds)."""
    if score_pct >= 20:
        return {"label": "Critical Plagiarized", "color": "#ff4444", "class": "level-critical"}
    elif score_pct >= 15:
        return {"label": "High Chance", "color": "#ff8800", "class": "level-high"}
    elif score_pct >= 10:
        return {"label": "Maybe Plagiarized", "color": "#f5c518", "class": "level-medium"}
    else:
        return {"label": "Original", "color": "#00c853", "class": "level-low"}


def extract_pages(file_path: str, filename: str) -> list[str]:
    """Extract text from a file, returning a list of strings (one per page)."""
    ext = os.path.splitext(filename)[1].lower()
    pages = []
    
    if ext == ".pdf":
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text(layout=True) or page.extract_text()
                if text:
                    pages.append(text)
    elif ext in (".docx", ".doc"):
        # Word doesn't have fixed pages without a layout engine, so we treat it as one page.
        doc = docx.Document(file_path)
        # We join with double newlines between paragraphs to keep visual spacing
        text = "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
        if text:
            pages.append(text)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
        
    return pages


def split_sentences(text: str) -> list[str]:
    """Split text into sentences using NLTK."""
    sentences = nltk.sent_tokenize(text)
    # Filter out very short or mostly-whitespace sentences
    return [s.strip() for s in sentences if len(s.strip()) > 20]


import html

def analyze_document(file_path: str, filename: str) -> dict:
    """
    Full pipeline: extract page by page → score → build HTML pages restoring exact format.
    """
    pages_raw = extract_pages(file_path, filename)
    if not pages_raw:
        raise ValueError("Could not extract any text from the document.")

    # 3. Load corpus
    corpus = load_corpus()
    if not corpus:
        corpus = BUILTIN_CORPUS

    # 4. Build TF-IDF model
    vectorizer, corpus_matrix = build_vectorizer(corpus)

    results = []
    scored_sentences = []
    html_pages = []
    global_s_idx = 0
    total_words = 0

    for page_num, page_text in enumerate(pages_raw):
        sentences = split_sentences(page_text)
        page_html = ""
        last_idx = 0
        
        for sentence in sentences:
            start_idx = page_text.find(sentence, last_idx)
            if start_idx == -1:
                continue
                
            # Add text before the sentence (escaped)
            page_html += html.escape(page_text[last_idx:start_idx])
            
            try:
                sent_vec = vectorizer.transform([sentence])
                sims = cosine_similarity(sent_vec, corpus_matrix)
                max_sim = float(sims.max()) * 100  # percentage
            except Exception:
                max_sim = 0.0

            meta = score_color(max_sim)
            
            # Save to global results
            results.append({
                "id": f"s-{global_s_idx}",
                "text": sentence,
                "score": round(max_sim, 1),
                "color": meta["color"],
                "label": meta["label"],
                "class": meta["class"],
            })
            scored_sentences.append((max_sim, len(sentence)))

            # If it's a plagiarized section, wrap it in our span
            if meta["class"] != "level-low":
                page_html += f'<span class="s-wrap {meta["class"]}" id="s-{global_s_idx}">{html.escape(sentence)}</span>'
            else:
                page_html += html.escape(sentence)
                
            last_idx = start_idx + len(sentence)
            global_s_idx += 1
            
        # Add remaining text in page
        page_html += html.escape(page_text[last_idx:])
        html_pages.append({
            "page_num": page_num + 1,
            "html": page_html
        })

    if not scored_sentences:
        raise ValueError("No valid sentences found in document.")

    # Overall score = weighted average
    total_weight = sum(w for _, w in scored_sentences)
    overall = sum(s * w for s, w in scored_sentences) / total_weight

    return {
        "overall_score": round(overall, 1),
        "total_sentences": global_s_idx,
        "pages": html_pages,
        "sentences_meta": {s["id"]: s for s in results}
    }
