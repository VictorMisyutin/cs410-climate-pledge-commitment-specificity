import csv
import json
import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

try:
    from datasets import load_dataset as download_dataset
except ImportError:
    download_dataset = None


ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((Path(__file__).parent / "config.json").read_text())
MODEL_PATH = ROOT / "outputs" / "models" / "specificity.joblib"
SEED_PATH = ROOT / "data" / "seed" / "seed.csv"

CUE_PATTERNS = {}

for cue_name, cue_settings in CONFIG["cues"].items():
    CUE_PATTERNS[cue_name] = re.compile(cue_settings["pattern"], re.I)


def find_cues(sentence):

    cues_found = {}

    for cue_name, pattern in CUE_PATTERNS.items():

        matches = [match.group(0) for match in pattern.finditer(sentence)]

        if matches:
            cues_found[cue_name] = matches[:3]

    return cues_found


def rule_score(cues_found):

    total = CONFIG["rule_base"]

    for cue_name, matches in cues_found.items():

        weight = CONFIG["cues"][cue_name]["weight"]
        total = total + weight * min(len(matches), 2)

    return max(0.0, min(1.0, total))


def split_rows(rows):

    texts = []
    labels = []

    for row in rows:
        texts.append(row["text"])
        labels.append(int(row["label"]) == 1)

    return texts, labels


def load_dataset():

    if download_dataset is not None:

        try:
            dataset = download_dataset("climatebert/climate_specificity")
            train_texts, train_labels = split_rows(dataset["train"])
            test_texts, test_labels = split_rows(dataset["test"])

            return train_texts, train_labels, test_texts, test_labels, "climatebert/climate_specificity"

        except Exception:
            pass

    seed_rows = list(csv.DictReader(open(SEED_PATH)))
    shuffled_order = np.random.RandomState(0).permutation(len(seed_rows))
    
    cutoff = int(len(seed_rows) * 0.75)

    train_rows = [seed_rows[number] for number in shuffled_order[:cutoff]]
    test_rows = [seed_rows[number] for number in shuffled_order[cutoff:]]

    train_texts, train_labels = split_rows(train_rows)
    test_texts, test_labels = split_rows(test_rows)

    return train_texts, train_labels, test_texts, test_labels, "bundled seed set"


def train():

    train_texts, train_labels, test_texts, test_labels, source = load_dataset()

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit(train_texts)
    classifier = LogisticRegression(max_iter=2000, C=4.0).fit(vectorizer.transform(train_texts), train_labels)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump((vectorizer, classifier), MODEL_PATH)

    guesses = classifier.predict(vectorizer.transform(test_texts))
    share_specific = np.mean(test_labels)

    return {
        "source": source,
        "n_train": len(train_texts),
        "n_test": len(test_texts),
        "accuracy": accuracy_score(test_labels, guesses),
        "majority_baseline": max(share_specific, 1 - share_specific),
    }


def model_chance_specific(sentence):

    if not MODEL_PATH.exists():
        train()

    vectorizer, classifier = joblib.load(MODEL_PATH)
    chances = classifier.predict_proba(vectorizer.transform([sentence]))

    return float(chances[0, 1])



def explain(cues_found):

    specific_signs = []
    vague_signs = []

    for cue_name, matches in cues_found.items():

        label = CONFIG["cues"][cue_name]["label"]
        weight = CONFIG["cues"][cue_name]["weight"]
        description = f"{label} ({', '.join(matches)})"

        if weight > 0:
            specific_signs.append(description)

        if weight < 0:
            vague_signs.append(description)

    parts = []

    if specific_signs: parts.append("Specific: " + "; ".join(specific_signs))
    
    if vague_signs: parts.append("Vague: " + "; ".join(vague_signs))
    
    if not parts: return "No numbers, dates or hedging words found."

    return " | ".join(parts)



def score_sentence(sentence):

    cues_found = find_cues(sentence)

    model_weight = CONFIG["model_weight"]
    model_part = model_weight * model_chance_specific(sentence)
    
    rule_part = (1 - model_weight) * rule_score(cues_found)
    final_score = model_part + rule_part

    label = "vague"

    if final_score >= CONFIG["specific_threshold"]:
        label = "specific"

    return {"label": label, "score": round(final_score, 3), "explanation": explain(cues_found)}

