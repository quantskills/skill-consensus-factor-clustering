from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_consensus.py"


def prepare(tmp_path: Path) -> Path:
    curves = tmp_path / "curves.csv"
    subprocess.run(
        [sys.executable, str(ROOT / "examples/generate_smoke_curves.py"), "--output-file", str(curves)],
        check=True,
        text=True,
        capture_output=True,
    )
    return curves


def run_cli(tmp_path: Path, output_name: str) -> Path:
    curves = prepare(tmp_path)
    output = tmp_path / output_name
    command = [
        sys.executable,
        str(SCRIPT),
        "--curves",
        str(curves),
        "--output-dir",
        str(output),
        "--train-start",
        "2022-12-20",
        "--train-end",
        "2023-01-12",
        "--n-clusters",
        "3",
        "--random-state",
        "7",
    ]
    result = subprocess.run(command, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    return output


def test_smoke_is_deterministic_and_emits_ranked_envelope(tmp_path: Path) -> None:
    first = run_cli(tmp_path / "first", "out")
    second = run_cli(tmp_path / "second", "out")
    first_output = first / "."
    second_output = second / "."
    envelope_a = json.loads((first_output / "ranked_factor_set.json").read_text(encoding="utf-8"))
    envelope_b = json.loads((second_output / "ranked_factor_set.json").read_text(encoding="utf-8"))
    assert envelope_a["$contract"]["profile"] == "ranked-factor-set"
    stable_a = [
        {key: value for key, value in record.items() if key != "lineage"}
        for record in envelope_a["payload"]["records"]
    ]
    stable_b = [
        {key: value for key, value in record.items() if key != "lineage"}
        for record in envelope_b["payload"]["records"]
    ]
    assert stable_a == stable_b
    sha_a = envelope_a["payload"]["records"][0]["lineage"]["sources"][0]["sha256"]
    sha_b = envelope_b["payload"]["records"][0]["lineage"]["sources"][0]["sha256"]
    assert sha_a == sha_b
    assignments_a = pd.read_csv(first_output / "cluster_assignments.csv")
    assignments_b = pd.read_csv(second_output / "cluster_assignments.csv")
    pd.testing.assert_frame_equal(assignments_a, assignments_b)
    assert assignments_a["representative"].sum() == 3
    factor_order = json.loads((first_output / "factor_order.json").read_text(encoding="utf-8"))
    consensus = np.load(first_output / "consensus.npy", allow_pickle=False)
    base_labels = np.load(first_output / "base_labels.npy", allow_pickle=False)
    assert consensus.shape == (len(factor_order), len(factor_order))
    assert base_labels.shape == (8, len(factor_order))
    assert np.isfinite(consensus).all()
    assert np.allclose(consensus, consensus.T)
    assert np.allclose(np.diag(consensus), 1.0)
    assert ((consensus >= 0) & (consensus <= 1)).all()
    assert assignments_a["cluster_stability"].between(0, 1).all()
    assert assignments_a["representative_stability"].between(0, 1).all()
    metadata = json.loads((first_output / "method_metadata.json").read_text(encoding="utf-8"))
    parameters = metadata["parameters"]
    assert parameters["protocol_version"] == "1.0.0"
    assert parameters["base_method_count"] == 8
    assert parameters["base_methods"] == [
        "average_linkage", "complete_linkage", "ward", "spectral", "birch",
        "gmm", "standard_kmeans", "greedy_kmedoids",
    ]


def test_invalid_spectral_gamma_fails_the_whole_consensus(tmp_path: Path) -> None:
    curves = prepare(tmp_path)
    result = subprocess.run([
        sys.executable,
        str(SCRIPT),
        "--curves",
        str(curves),
        "--output-dir",
        str(tmp_path / "out"),
        "--train-start",
        "2022-12-20",
        "--train-end",
        "2023-01-12",
        "--n-clusters",
        "3",
        "--gamma",
        "0",
    ], text=True, capture_output=True)
    assert result.returncode == 2
    assert "gamma must be positive and finite" in result.stderr
