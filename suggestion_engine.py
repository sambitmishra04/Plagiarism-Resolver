"""
Suggestion Engine — AI-powered rewrite suggestions for plagiarized sentences.
Uses Google Gemini API if GEMINI_API_KEY is set, otherwise uses a simple
rule-based paraphrase helper.
"""

import os
import re

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")


def get_suggestion(sentence: str) -> str:
    """
    Return an alternative rewritten version of the given sentence.
    Tries Gemini first; falls back to rule-based paraphrase.
    """
    if GEMINI_API_KEY:
        return _gemini_suggest(sentence)
    return _rule_based_suggest(sentence)


def _gemini_suggest(sentence: str) -> str:
    """Use Google Gemini to paraphrase the sentence."""
    try:
        import google.generativeai as genai

        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = (
            "You are an academic writing assistant. The following sentence has been "
            "flagged for plagiarism. Rewrite it in a completely original way that "
            "preserves the same meaning but uses different vocabulary, structure, and "
            "phrasing. Return ONLY the rewritten sentence — no explanations.\n\n"
            f'Sentence: "{sentence}"'
        )
        response = model.generate_content(prompt)
        result = response.text.strip().strip('"').strip("'")
        return result if result else _rule_based_suggest(sentence)
    except Exception as e:
        return _rule_based_suggest(sentence)


# ---------------------------------------------------------------------------
# Rule-based fallback paraphraser
# Applies synonym substitutions and structural transformations to produce a
# visually different version of the sentence. Not perfect but works offline.
# ---------------------------------------------------------------------------
SYNONYM_MAP = {
    "is": "serves as",
    "are": "represent",
    "was": "had been",
    "were": "had been",
    "use": "employ",
    "uses": "employs",
    "used": "employed",
    "show": "demonstrate",
    "shows": "demonstrates",
    "showed": "demonstrated",
    "important": "crucial",
    "significant": "noteworthy",
    "large": "substantial",
    "small": "minimal",
    "increase": "rise",
    "increases": "rises",
    "decrease": "decline",
    "decreases": "declines",
    "help": "assist",
    "helps": "assists",
    "make": "render",
    "makes": "renders",
    "find": "discover",
    "found": "discovered",
    "study": "investigation",
    "studies": "investigations",
    "result": "outcome",
    "results": "outcomes",
    "provide": "offer",
    "provides": "offers",
    "allow": "enable",
    "allows": "enables",
    "cause": "lead to",
    "causes": "leads to",
    "problem": "challenge",
    "problems": "challenges",
    "solution": "resolution",
    "solutions": "resolutions",
    "different": "distinct",
    "various": "diverse",
    "many": "numerous",
    "most": "the majority of",
    "also": "furthermore",
    "however": "nevertheless",
    "because": "given that",
    "although": "even though",
    "therefore": "consequently",
    "often": "frequently",
    "always": "invariably",
    "never": "at no point",
    "very": "considerably",
    "highly": "exceptionally",
    "clearly": "evidently",
    "simply": "straightforwardly",
    "generally": "broadly speaking",
    "specifically": "in particular",
    "quickly": "rapidly",
    "slowly": "gradually",
    "easily": "effortlessly",
    "well": "effectively",
    "new": "novel",
    "old": "longstanding",
    "good": "beneficial",
    "bad": "detrimental",
    "need": "require",
    "needs": "requires",
    "think": "believe",
    "thinks": "believes",
    "know": "recognise",
    "knows": "recognises",
    "suggest": "propose",
    "suggests": "proposes",
    "include": "encompass",
    "includes": "encompasses",
}


def _rule_based_suggest(sentence: str) -> str:
    """
    Apply synonym substitutions to produce a surface-level paraphrase.
    Adds an introductory phrase to further distinguish the rewrite.
    """
    intros = [
        "In other words, ",
        "To put it differently, ",
        "From another perspective, ",
        "It is worth noting that ",
        "As an alternative expression, ",
        "Broadly speaking, ",
        "One might rephrase this as: ",
    ]

    # Tokenise and substitute
    words = re.findall(r"\w+|[^\w\s]|\s+", sentence)
    rewritten = []
    for word in words:
        lower = word.lower()
        if lower in SYNONYM_MAP:
            # Preserve capitalisation
            replacement = SYNONYM_MAP[lower]
            if word[0].isupper():
                replacement = replacement.capitalize()
            rewritten.append(replacement)
        else:
            rewritten.append(word)

    result = "".join(rewritten)

    # Pick intro based on sentence hash for variety
    intro = intros[hash(sentence) % len(intros)]

    # Lower-case first char of the main sentence when adding intro
    if result and result[0].isupper():
        result = result[0].lower() + result[1:]

    return intro + result
