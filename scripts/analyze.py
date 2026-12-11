import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pipeline
import scoring


if not scoring.MODEL_PATH.exists():

    print("Training classifier...")
    print(json.dumps(scoring.train(), indent=2))


(ROOT / "outputs").mkdir(exist_ok=True)


for report in pipeline.all_reports():

    file_name = Path(report["filename"]).stem
    (ROOT / "outputs" / f"{file_name}.json").write_text(json.dumps(report, indent=1))

    print(f"{report['company']:34s} commitments={report['n_commitments']:3d} specific={report['pct_specific']}% score={report['specificity_score']} ({report['rating']})")

