from pathlib import Path

from extract import extract_sentences, is_commitment
from scoring import score_sentence

REPORTS_DIR = Path(__file__).resolve().parents[1] / "data" / "reports"
saved_results = {}



def get_rating(score):

    if score >= 60:
        return "Mostly specific", "good"

    if score >= 40:
        return "Mixed", "mid"

    return "Mostly vague", "bad"



def make_company_name(pdf_path):

    name = pdf_path.stem.replace("_", " ").title()

    name = name.replace(" (Sustainabilityreports.Com)", "")
    name = name.replace("Tcfd", "TCFD")

    return name



def analyze_pdf(pdf_path):

    pdf_path = Path(pdf_path)
    sentences = extract_sentences(pdf_path)

    commitments = []

    for page_number, sentence in sentences:

        if is_commitment(sentence):
            commitments.append({"page": page_number, "text": sentence, **score_sentence(sentence)})
            

    commitment_count = len(commitments)
    specific_count = 0
    score_total = 0


    for commitment in commitments:

        score_total = score_total + commitment["score"]

        if commitment["label"] == "specific":
            specific_count = specific_count + 1
            

    report_score = 0
    percent_specific = 0


    if commitment_count > 0:
        report_score = round(100 * score_total / commitment_count, 1)
        
        percent_specific = round(100 * specific_count / commitment_count, 1)

    rating, color = get_rating(report_score)


    return {
        "company": make_company_name(pdf_path),
        "filename": pdf_path.name,
        "n_sentences": len(sentences),
        "n_commitments": commitment_count,
        "n_specific": specific_count,
        "pct_specific": percent_specific,
        "specificity_score": report_score,
        "rating": rating,
        "tone": color,
        "commitments": commitments,
    }


def get_score(report):

    return report["specificity_score"]


def all_reports():

    for pdf_path in sorted(REPORTS_DIR.glob("*.pdf")):

        last_changed = pdf_path.stat().st_mtime
        old_result = saved_results.get(pdf_path)

        if old_result is None or old_result[0] != last_changed:
            saved_results[pdf_path] = (last_changed, analyze_pdf(pdf_path))

    reports = []

    for last_changed, report in saved_results.values():
        reports.append(report)

    return sorted(reports, key=get_score, reverse=True)

