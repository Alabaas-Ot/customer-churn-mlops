import json
import math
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


def load_metadata(path):
    try:
        metadata = json.loads(path.read_text())
        metrics = metadata["metrics"]
        f1 = float(metrics["f1"])
        auc = float(metrics["roc_auc"])
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        raise ValueError(f"Invalid or incomplete metadata: {path.name}")

    if not math.isfinite(f1) or not 0 <= f1 <= 1:
        raise ValueError(f"Invalid F1 value in {path.name}")

    if not math.isfinite(auc) or not 0 <= auc <= 1:
        raise ValueError(f"Invalid ROC-AUC value in {path.name}")

    if not metadata.get("model_name") or not metadata.get("run_id"):
        raise ValueError(f"Missing model_name or run_id in {path.name}")

    return metadata


def main():
    if not CANDIDATE_MODEL.is_file() or not CANDIDATE_METADATA.is_file():
        print("REJECTED: Candidate model or metadata is missing.")
        return 1

    try:
        candidate = load_metadata(CANDIDATE_METADATA)
    except ValueError as error:
        print(f"REJECTED: {error}")
        return 1

    candidate_f1 = float(candidate["metrics"]["f1"])
    candidate_auc = float(candidate["metrics"]["roc_auc"])

    if not math.isfinite(MIN_F1_GAIN) or MIN_F1_GAIN < 0:
        print("REJECTED: MIN_F1_GAIN must be a finite non-negative number.")
        return 1

    if not math.isfinite(MAX_AUC_DROP) or MAX_AUC_DROP < 0:
        print("REJECTED: MAX_AUC_DROP must be a finite non-negative number.")
        return 1

    champion_model_exists = CHAMPION_MODEL.is_file()
    champion_metadata_exists = CHAMPION_METADATA.is_file()

    # Both champion files must exist, or neither may exist.
    if champion_model_exists != champion_metadata_exists:
        print("REJECTED: Champion model and metadata are inconsistent.")
        return 1

    # Bootstrap: accept the first model as the initial champion.
    if not champion_model_exists:
        shutil.copy2(CANDIDATE_MODEL, CHAMPION_MODEL)
        candidate["promotion"] = "initial_champion"
        CHAMPION_METADATA.write_text(json.dumps(candidate, indent=2))
        print("PROMOTED: First model accepted as the initial champion.")
        print(f"Model: {candidate['model_name']}")
        print(f"F1: {candidate_f1:.4f}")
        print(f"ROC-AUC: {candidate_auc:.4f}")
        return 0

    try:
        champion = load_metadata(CHAMPION_METADATA)
    except ValueError as error:
        print(f"REJECTED: Champion metadata is invalid. {error}")
        return 1

    champion_f1 = float(champion["metrics"]["f1"])
    champion_auc = float(champion["metrics"]["roc_auc"])

    f1_gain = candidate_f1 - champion_f1
    auc_drop = champion_auc - candidate_auc

    print("===== PROMOTION GATE =====")
    print(f"Champion F1:   {champion_f1:.4f}")
    print(f"Candidate F1:  {candidate_f1:.4f}")
    print(f"F1 gain:       {f1_gain:.4f}")
    print(f"Champion AUC:  {champion_auc:.4f}")
    print(f"Candidate AUC: {candidate_auc:.4f}")
    print(f"Minimum F1 gain required: {MIN_F1_GAIN:.4f}")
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
