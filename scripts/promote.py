import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models"

CANDIDATE_MODEL = MODEL_DIR / "best_model.joblib"
CANDIDATE_METADATA = MODEL_DIR / "best_model.json"

CHAMPION_MODEL = MODEL_DIR / "champion.joblib"
CHAMPION_METADATA = MODEL_DIR / "champion.json"

MIN_F1_GAIN = float(os.getenv("MIN_F1_GAIN", "0.01"))
MAX_AUC_DROP = float(os.getenv("MAX_AUC_DROP", "0.01"))


def main():
    if not CANDIDATE_MODEL.exists() or not CANDIDATE_METADATA.exists():
        print("REJECTED: Candidate model or metadata is missing.")
        return 1

    candidate = json.loads(CANDIDATE_METADATA.read_text())
    candidate_f1 = candidate["metrics"]["f1"]
    candidate_auc = candidate["metrics"]["roc_auc"]

    # Bootstrap: accept the first model as the initial champion.
    if not CHAMPION_MODEL.exists() or not CHAMPION_METADATA.exists():
        shutil.copy2(CANDIDATE_MODEL, CHAMPION_MODEL)
        candidate["promotion"] = "initial_champion"
        CHAMPION_METADATA.write_text(json.dumps(candidate, indent=2))
        print("PROMOTED: First model accepted as the initial champion.")
        print(f"Model: {candidate['model_name']}")
        print(f"F1: {candidate_f1:.4f}")
        print(f"ROC-AUC: {candidate_auc:.4f}")
        return 0

    champion = json.loads(CHAMPION_METADATA.read_text())
    champion_f1 = champion["metrics"]["f1"]
    champion_auc = champion["metrics"]["roc_auc"]

    f1_gain = candidate_f1 - champion_f1
    auc_drop = champion_auc - candidate_auc

    print("===== PROMOTION GATE =====")
    print(f"Champion F1:   {champion_f1:.4f}")
    print(f"Candidate F1:  {candidate_f1:.4f}")
    print(f"F1 gain:       {f1_gain:.4f}")
    print(f"Champion AUC:  {champion_auc:.4f}")
    print(f"Candidate AUC: {candidate_auc:.4f}")
    print(f"Maximum AUC drop allowed: {MAX_AUC_DROP:.4f}")

    if f1_gain < MIN_F1_GAIN:
        print(f"REJECTED: F1 improvement is below {MIN_F1_GAIN:.4f}.")
        return 1

    if auc_drop > MAX_AUC_DROP:
        print(f"REJECTED: ROC-AUC dropped by more than {MAX_AUC_DROP:.4f}.")
        return 1

    shutil.copy2(CANDIDATE_MODEL, CHAMPION_MODEL)
    candidate["promotion"] = "promoted"
    candidate["previous_champion_run_id"] = champion.get("run_id")
    CHAMPION_METADATA.write_text(json.dumps(candidate, indent=2))

    print("PROMOTED: Candidate passed all promotion checks.")
    print(f"New champion: {candidate['model_name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
