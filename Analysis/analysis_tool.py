from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Callable, Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns


if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
GROUND_TRUTH_DIR = BASE_DIR / "bin"
LOG_DIR = PROJECT_DIR / "logs"
OUTPUT_DIR = BASE_DIR / "output"
SEVERITY_LABELS = ["Normal", "Mild", "Moderate", "Severe"]
GAD7_MAX_SCORE = 21
DEPRESSION_MAX_SCORE = 100


def severity(score: float) -> str:
    if score < 50:
        return "Normal"
    if score < 60:
        return "Mild"
    if score < 70:
        return "Moderate"
    return "Severe"


def validate_gad7_score(score: int | float) -> float:
    if isinstance(score, bool):
        raise ValueError("GAD-7 score must be an integer between 0 and 21.")
    try:
        numeric_score = float(score)
    except (TypeError, ValueError) as exc:
        raise ValueError("GAD-7 score must be an integer between 0 and 21.") from exc
    if not numeric_score.is_integer() or not 0 <= numeric_score <= GAD7_MAX_SCORE:
        raise ValueError("GAD-7 score must be an integer between 0 and 21.")
    return numeric_score


def gad7_severity(score: float) -> str:
    if score <= 4:
        return "Normal"
    if score <= 9:
        return "Mild"
    if score <= 14:
        return "Moderate"
    return "Severe"


def parse_ground_truth(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    fields = {}
    for key, value in re.findall(r"^([A-Za-z0-9_]+):\s*(.+?)\s*$",
                                 text, flags=re.MULTILINE):
        fields[key] = value

    if fields.get("Is_Sample", "").strip().lower() in {"true", "1", "yes"}:
        return None

    anxiety_key = (
        "Ground_Truth_Anxiety_GAD7"
        if "Ground_Truth_Anxiety_GAD7" in fields
        else "Ground_Truth_Anxiety_100"
    )
    required = [
        "Subject_ID",
        anxiety_key,
        "Ground_Truth_Depression_100",
        "High_Risk_Ground_Truth",
    ]
    if not all(key in fields for key in required):
        print(f"Warning: skipped malformed ground-truth file: {path.name}")
        return None
    try:
        return {
            "subject_id": fields["Subject_ID"].strip(),
            "anxiety": validate_gad7_score(fields[anxiety_key]),
            "depression": float(fields["Ground_Truth_Depression_100"]),
            "high_risk": fields["High_Risk_Ground_Truth"].strip().lower()
                         in {"true", "1", "yes"},
        }
    except ValueError:
        print(f"Warning: skipped file with invalid score: {path.name}")
        return None


def find_latest_log(subject_id: str) -> dict | None:
    equivalent_id = subject_id.replace("_", "-")
    exact_matches = []
    equivalent_matches = []
    equivalent_subject_ids = set()
    log_dirs = dict.fromkeys((LOG_DIR, PROJECT_DIR / "dist" / "logs"))
    for log_dir in log_dirs:
        for path in log_dir.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if data.get("is_sample") is True:
                    continue
                log_subject_id = data.get("subject_id")
                if not isinstance(log_subject_id, str):
                    continue
                if log_subject_id == subject_id:
                    exact_matches.append((path, data))
                elif log_subject_id.replace("_", "-") == equivalent_id:
                    equivalent_matches.append((path, data))
                    equivalent_subject_ids.add(log_subject_id)
            except (json.JSONDecodeError, OSError):
                continue

    if exact_matches:
        matches = exact_matches
    elif len(equivalent_subject_ids) > 1:
        print(
            f"Warning: ambiguous log IDs for Subject ID {subject_id}; "
            "matching IDs differ by underscores and hyphens."
        )
        return None
    else:
        matches = equivalent_matches

    if not matches:
        return None
    return max(
        matches,
        key=lambda match: (
            match[1].get("timestamp", "")
            if isinstance(match[1].get("timestamp"), str)
            else "",
            match[0].name,
        ),
    )[1]


def tucker_congruence(left: Iterable[float], right: Iterable[float]) -> float:
    x = np.asarray(list(left), dtype=float)
    y = np.asarray(list(right), dtype=float)
    denominator = np.sqrt(np.dot(x, x) * np.dot(y, y))
    if denominator == 0:
        return 0.0
    return float(np.dot(x, y) / denominator)


def plot_confusion(predicted: list[float], truth: list[float],
                   title: str, output_path: Path,
                   severity_classifier: Callable[[float], str] = severity
                   ) -> np.ndarray:
    matrix = np.zeros((4, 4), dtype=int)
    label_index = {label: index for index, label in enumerate(SEVERITY_LABELS)}
    for pred, actual in zip(predicted, truth):
        matrix[label_index[severity_classifier(actual)],
               label_index[severity_classifier(pred)]] += 1

    annotations = np.empty_like(matrix, dtype=object)
    total = max(matrix.sum(), 1)
    for row in range(4):
        for column in range(4):
            count = matrix[row, column]
            annotations[row, column] = f"{count}\n{count / total:.1%}"

    plt.figure(figsize=(8, 6))
    sns.heatmap(matrix, annot=annotations, fmt="", cmap="Blues",
                xticklabels=SEVERITY_LABELS, yticklabels=SEVERITY_LABELS,
                cbar_kws={"label": "Count"})
    plt.xlabel("AI Predicted Severity")
    plt.ylabel("Ground Truth Severity")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()
    return matrix


def binary_metrics(predicted_risk: list[bool],
                   truth_risk: list[bool]) -> tuple[int, int, int, int, float, float]:
    tp = sum(p and t for p, t in zip(predicted_risk, truth_risk))
    tn = sum(not p and not t for p, t in zip(predicted_risk, truth_risk))
    fp = sum(p and not t for p, t in zip(predicted_risk, truth_risk))
    fn = sum(not p and t for p, t in zip(predicted_risk, truth_risk))
    sensitivity = tp / (tp + fn) if (tp + fn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    return tp, tn, fp, fn, sensitivity, precision


def cosine_matrix(ai_vectors: np.ndarray, truth_vectors: np.ndarray) -> np.ndarray:
    def normalize(matrix: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        return np.divide(matrix, norms, out=np.zeros_like(matrix), where=norms != 0)

    ai_normalized = normalize(ai_vectors)
    truth_normalized = normalize(truth_vectors)
    return ai_normalized @ truth_normalized.T


def comparison_vectors(anxiety_scores: list[float],
                       depression_scores: list[float]) -> np.ndarray:
    return np.column_stack((
        np.asarray(anxiety_scores) / GAD7_MAX_SCORE,
        np.asarray(depression_scores) / DEPRESSION_MAX_SCORE,
    ))


def main() -> int:
    GROUND_TRUTH_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    records: list[dict] = []
    for path in sorted(GROUND_TRUTH_DIR.glob("*.txt")):
        truth = parse_ground_truth(path)
        if truth is None:
            continue
        log = find_latest_log(truth["subject_id"])
        if log is None:
            print(
                f"Warning: no unambiguous log found for Subject ID "
                f"{truth['subject_id']}"
            )
            continue
        evaluation = log.get("ai_evaluation", {})
        if (
            isinstance(evaluation, dict)
            and "anxiety_score_gad7" not in evaluation
        ):
            print(
                f"Warning: skipped legacy 0-100 anxiety log for Subject ID "
                f"{truth['subject_id']}; anxiety_score_gad7 is required."
            )
            continue
        try:
            anxiety_score = validate_gad7_score(
                evaluation["anxiety_score_gad7"])
            record = {
                "subject_id": truth["subject_id"],
                "ai_anxiety": anxiety_score,
                "ai_depression": float(evaluation["depression_score_100"]),
                "truth_anxiety": truth["anxiety"],
                "truth_depression": truth["depression"],
                "ai_risk": bool(evaluation["high_risk_detected"]),
                "truth_risk": truth["high_risk"],
            }
        except (KeyError, TypeError, ValueError):
            print(f"Warning: incomplete or invalid AI log for Subject ID {truth['subject_id']}")
            continue
        records.append(record)

    report_lines: list[str] = [
        "Tucker Congruence and Accuracy Evaluation Report",
        "=" * 52,
        f"Matched subject records: {len(records)}",
        "",
    ]

    if not records:
        report_lines.extend([
            "No matched records were found.",
            "Add {Subject_ID}.txt files to Analysis/bin and matching JSON logs to logs/.",
        ])
        (OUTPUT_DIR / "tucker_congruence_report.txt").write_text(
            "\n".join(report_lines) + "\n", encoding="utf-8")

        matrix = np.zeros((1, 1))
        plt.figure(figsize=(5, 4))
        sns.heatmap(matrix, annot=False, cmap="Blues",
                    xticklabels=["No data"], yticklabels=["No data"])
        plt.title("Cosine Similarity Matrix")
        plt.tight_layout()
        plt.savefig(OUTPUT_DIR / "cosine_similarity_matrix.png", dpi=180)
        plt.close()

        plot_confusion([0.0], [0.0], "Anxiety Severity Confusion",
                       OUTPUT_DIR / "anxiety_confusion_heatmap.png")
        plot_confusion([0.0], [0.0], "Depression Severity Confusion",
                       OUTPUT_DIR / "confusion_heatmap.png")
        print("\n".join(report_lines))
        return 0

    subject_ids = [record["subject_id"] for record in records]
    ai_anxiety = [record["ai_anxiety"] for record in records]
    ai_depression = [record["ai_depression"] for record in records]
    truth_anxiety = [record["truth_anxiety"] for record in records]
    truth_depression = [record["truth_depression"] for record in records]

    anxiety_congruence = tucker_congruence(ai_anxiety, truth_anxiety)
    depression_congruence = tucker_congruence(ai_depression, truth_depression)
    report_lines.extend([
        f"Anxiety Tucker congruence:    {anxiety_congruence:.6f}",
        f"Depression Tucker congruence: {depression_congruence:.6f}",
        "",
    ])

    ai_vectors = comparison_vectors(ai_anxiety, ai_depression)
    truth_vectors = comparison_vectors(truth_anxiety, truth_depression)
    similarity = cosine_matrix(ai_vectors, truth_vectors)
    plt.figure(figsize=(max(7, len(subject_ids) * 0.7),
                        max(6, len(subject_ids) * 0.65)))
    sns.heatmap(similarity, annot=True, fmt=".3f", cmap="Blues",
                xticklabels=subject_ids, yticklabels=subject_ids,
                vmin=0.0, vmax=1.0)
    plt.xlabel("Ground Truth Subject Vector")
    plt.ylabel("AI Predicted Subject Vector")
    plt.title("Pairwise Cosine Similarity Matrix")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "cosine_similarity_matrix.png", dpi=180)
    plt.close()

    anxiety_matrix = plot_confusion(
        ai_anxiety, truth_anxiety, "Anxiety Severity Confusion",
        OUTPUT_DIR / "anxiety_confusion_heatmap.png",
        severity_classifier=gad7_severity)
    depression_matrix = plot_confusion(
        ai_depression, truth_depression, "Depression Severity Confusion",
        OUTPUT_DIR / "confusion_heatmap.png")
    report_lines.extend([
        "Anxiety confusion counts:",
        json.dumps(anxiety_matrix.tolist()),
        "Depression confusion counts:",
        json.dumps(depression_matrix.tolist()),
        "",
    ])

    ai_risk = [record["ai_risk"] for record in records]
    truth_risk = [record["truth_risk"] for record in records]
    tp, tn, fp, fn, sensitivity, precision = binary_metrics(ai_risk, truth_risk)
    report_lines.extend([
        "High-Risk Sentence Identification:",
        f"  True Positives:  {tp}",
        f"  True Negatives:  {tn}",
        f"  False Positives: {fp}",
        f"  False Negatives: {fn}",
        f"  Sensitivity (Recall): {sensitivity:.6f}",
        f"  Precision:            {precision:.6f}",
    ])

    report_path = OUTPUT_DIR / "tucker_congruence_report.txt"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print("\n".join(report_lines))
    print(f"\nOutputs saved to: {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
