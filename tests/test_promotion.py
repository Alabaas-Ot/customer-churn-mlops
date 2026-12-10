import json

import pytest

from scripts import promote


def create_metadata(model_name, run_id, f1, auc):
    return {
        "model_name": model_name,
        "run_id": run_id,
        "metrics": {
            "f1": f1,
            "roc_auc": auc,
        },
    }


@pytest.fixture
def setup_gate(tmp_path, monkeypatch):
    model_dir = tmp_path / "models"
    model_dir.mkdir()

    paths = {
        "CANDIDATE_MODEL": model_dir / "best_model.joblib",
        "CANDIDATE_METADATA": model_dir / "best_model.json",
        "CHAMPION_MODEL": model_dir / "champion.joblib",
        "CHAMPION_METADATA": model_dir / "champion.json",
    }

    for name, path in paths.items():
        monkeypatch.setattr(promote, name, path)

    paths["CANDIDATE_MODEL"].write_bytes(b"candidate-model")

    def write_candidate(f1=0.60, auc=0.80):
        metadata = create_metadata("candidate", "candidate-run", f1, auc)
        paths["CANDIDATE_METADATA"].write_text(json.dumps(metadata))

    def write_champion(f1=0.50, auc=0.79):
        paths["CHAMPION_MODEL"].write_bytes(b"champion-model")
        metadata = create_metadata("champion", "champion-run", f1, auc)
        paths["CHAMPION_METADATA"].write_text(json.dumps(metadata))

    return paths, write_candidate, write_champion


def test_first_model_is_promoted(setup_gate):
    paths, write_candidate, _ = setup_gate
    write_candidate()

    result = promote.main()

    assert result == 0
    assert paths["CHAMPION_MODEL"].read_bytes() == b"candidate-model"

    metadata = json.loads(paths["CHAMPION_METADATA"].read_text())
    assert metadata["promotion"] == "initial_champion"


def test_rejects_candidate_without_enough_f1_gain(setup_gate):
    paths, write_candidate, write_champion = setup_gate
    write_candidate(f1=0.505, auc=0.80)
    write_champion(f1=0.50, auc=0.79)

    result = promote.main()

    assert result == 1
    assert paths["CHAMPION_MODEL"].read_bytes() == b"champion-model"


def test_promotes_candidate_with_enough_gain(setup_gate):
    paths, write_candidate, write_champion = setup_gate
    write_candidate(f1=0.60, auc=0.80)
    write_champion(f1=0.50, auc=0.79)

    result = promote.main()

    assert result == 0

    metadata = json.loads(paths["CHAMPION_METADATA"].read_text())
    assert metadata["promotion"] == "promoted"
    assert metadata["previous_champion_run_id"] == "champion-run"


def test_rejects_incomplete_champion(setup_gate):
    paths, write_candidate, _ = setup_gate
    write_candidate()
    paths["CHAMPION_MODEL"].write_bytes(b"old-model")

    result = promote.main()

    assert result == 1
    assert not paths["CHAMPION_METADATA"].exists()


def test_rejects_invalid_candidate_metrics(setup_gate):
    paths, _, write_champion = setup_gate
    write_champion()

    invalid_metadata = create_metadata(
        "candidate", "candidate-run", 1.5, 0.80
    )
    paths["CANDIDATE_METADATA"].write_text(json.dumps(invalid_metadata))

    result = promote.main()

    assert result == 1
