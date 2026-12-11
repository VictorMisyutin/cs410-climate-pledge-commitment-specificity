import json
import re
from pathlib import Path

from pypdf import PdfReader

CONFIG = json.loads((Path(__file__).parent / "config.json").read_text())


TOPIC_WORDS = re.compile(r"\b(?:" + "|".join(CONFIG["topic_terms"]) + ")", re.I)
COMPANY_WORDS = re.compile(r"\b(?:" + "|".join(CONFIG["company_words"]) + r")\b", re.I)
PLEDGE_PATTERNS = re.compile("|".join(CONFIG["commitment_patterns"]), re.I)
ACTION_START = re.compile(r"^\s*(?:" + "|".join(CONFIG["action_stems"]) + r")(?:e|es|ing)?\b", re.I)
EXCLUDED_PATTERNS = re.compile("|".join(CONFIG["exclude_patterns"]), re.I)


def clean_text(text):

    text = re.sub(r"Downloaded from.*", "", text)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[•▪●]", ". ", text)

    for broken_text, fixed_text in CONFIG["fixes"].items():
        text = text.replace(broken_text, fixed_text)

    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"((?:19|20)\d\d)\.\d(?=\s+[A-Z])", r"\1.", text)

    return text



def extract_sentences(pdf_path):

    sentences_found = []
    already_seen = set()

    pdf = PdfReader(str(pdf_path))

    for page_number, page in enumerate(pdf.pages, start=1):

        page_text = clean_text(page.extract_text())

        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", page_text):

            sentence = sentence.strip(" .;,")

            word_count = len(sentence.split())
            letter_count = sum(character.isalpha() for character in sentence)

            good_length = 6 <= word_count <= 80
            mostly_letters = letter_count > 0.6 * len(sentence)
            is_new = sentence.lower() not in already_seen


            if good_length and mostly_letters and is_new:
                already_seen.add(sentence.lower())
                sentences_found.append((page_number, sentence))

    return sentences_found



def is_commitment(sentence):

    starts_with_action = bool(ACTION_START.match(sentence))
    about_environment = bool(TOPIC_WORDS.search(sentence))
    mentions_company = bool(COMPANY_WORDS.search(sentence))
    has_pledge_words = bool(PLEDGE_PATTERNS.search(sentence))
    is_excluded = bool(EXCLUDED_PATTERNS.search(sentence))

    has_subject = mentions_company or starts_with_action
    has_pledge = has_pledge_words or starts_with_action

    return about_environment and has_subject and has_pledge and not is_excluded

