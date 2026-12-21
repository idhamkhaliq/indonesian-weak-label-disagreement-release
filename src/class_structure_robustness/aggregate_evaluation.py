# ============================================================
# PROJECT : Weak-label disagreement study
# STAGE   : Class-structure evaluation
# CELL    : 05
# PURPOSE : Three-Seed Aggregate Evaluation
# TRAINING: NONE
# ============================================================

import numpy as np
import pandas as pd
import json

print("=" * 72)
print("Class-structure evaluation | CELL 05")
print("THREE-SEED AGGREGATE EVALUATION")
print("=" * 72)

# ============================================================
# 01. VERIFY COMPLETED TRAINING EVIDENCE
# ============================================================

assert RUN_ID == "run_20261218T043332Z_87e3ec85"

assert sha256_file(COHORT_PATH) == EXPECTED_COHORT_SHA256

assert sha256_file(training_completion_path) == (
    "9b06be61d02bb9a08282f3e39305c4c66"
    "1e8424e3abdf4eb003c6b2e2f1a4a35"
)

assert sha256_file(pilot_checkpoint_path) == (
    "f4a8bc3cf28fbf97bee0c076985712a7b"
    "316d0ccaf74ccc9bd5c601779827466"
)

assert sha256_file(seed123["checkpoint_path"]) == (
    "b23902b8ef6cf959730b5890ae8ee7ff0a"
    "36de73e61b8be17ebc2defa888aa8d"
)

assert sha256_file(seed2026["checkpoint_path"]) == (
    "fe1d26033cdaac943efd5c8a4babcecfa"
    "36cd9f3bce17d673368d35e47727920"
)

assert sha256_file(CLASS_STRUCTURE_RESULTS_PATH) == (
    "2c6241e7f4524cd85fbba4b584b524781"
    "98ebc340a5ab270b27d402687fde1ab"
)

assert len(polar_test) == 15385
assert int(polar_test["disagreement"].sum()) == 2638
assert AUDIT_BUDGET == 1538

assert set(PILOT_OUTPUTS) == {"R", "V"}
assert set(REMAINING_SEED_OUTPUTS) == {123, 2026}

print("[PASS] ALL_SIX_TRAINING_RUNS")
print("[PASS] FROZEN_INPUTS")
print("[PASS] TRAINING_CHECKPOINTS")

# ============================================================
# 02. CREATE SEPARATE FINAL EVALUATION DIRECTORY
# ============================================================

FINAL_EVAL_DIR = RUN_DIR / "final_evaluation"

assert not FINAL_EVAL_DIR.exists(), (
    "STOP: Final evaluation directory already exists."
)

FINAL_EVAL_DIR.mkdir(exist_ok=False)

FINAL_EVAL_PATHS = {}

for name in [
    "config",
    "code",
    "results",
    "logs",
    "manifests",
    "checkpoints"
]:
    path = FINAL_EVAL_DIR / name
    path.mkdir(exist_ok=False)
    FINAL_EVAL_PATHS[name] = path

print("[PASS] NO_OVERWRITE")

# ============================================================
# 03. FREEZE AGGREGATION PROTOCOL
# ============================================================

evaluation_protocol = {
    "stage": "Class-structure evaluation",
    "run_id": RUN_ID,
    "seeds": [42, 123, 2026],
    "aggregation": "arithmetic_mean_of_row_level_jsd",
    "primary_comparison": "C3_vs_C1",
    "secondary_comparison": "C3_vs_C2",
    "primary_metric": "precision_at_10pct",
    "secondary_metrics": [
        "average_precision",
        "jsd_contrast"
    ],
    "polar_test_n": 15385,
    "polar_disagreement_n": 2638,
    "audit_budget": 1538,
    "tie_break_salt": TIE_BREAK_SALT,
    "jsd_log_base": "natural",
    "training_runs_added": 0,
    "test_driven_tuning": False,
    "uncertainty_analysis": "not_executed_in_cell05",
    "created_utc": utc_now()
}

evaluation_protocol_path = (
    FINAL_EVAL_PATHS["config"]
    / "final_evaluation_protocol.json"
)

save_json_verified(
    evaluation_protocol_path,
    evaluation_protocol
)

evaluation_protocol_remote = class_structure_verify_remote(
    evaluation_protocol_path
)

# ============================================================
# 04. RECONSTRUCT C3 FROM PERSISTED PREDICTIONS
# ============================================================

SEED_OUTPUT_MAP = {
    42: PILOT_OUTPUTS,
    123: seed123["outputs"],
    2026: seed2026["outputs"]
}

C3_SCORES = {}
classification_records = []
prediction_provenance = []

expected_row_ids = (
    polar_test["row_id"].astype(str).to_numpy()
)

for seed in [42, 123, 2026]:

    probabilities = {}

    for pathway in ["R", "V"]:

        output = SEED_OUTPUT_MAP[seed][pathway]
        record = output["record"]

        prediction_ref = record["prediction_remote"]

        prediction_bytes = (
            service.files()
            .get_media(fileId=prediction_ref["file_id"])
            .execute()
        )

        import hashlib
        import io

        observed_hash = hashlib.sha256(
            prediction_bytes
        ).hexdigest()

        assert observed_hash == prediction_ref["sha256"]

        pred = pd.read_parquet(
            io.BytesIO(prediction_bytes)
        )

        assert len(pred) == 15385
        assert pred["row_id"].is_unique

        assert np.array_equal(
            pred["row_id"].astype(str).to_numpy(),
            expected_row_ids
        )

        p = pred[[
            "p_negative",
            "p_positive"
        ]].to_numpy(dtype=np.float64)

        assert p.shape == (15385, 2)
        assert np.isfinite(p).all()
        assert (p >= 0).all()

        assert np.allclose(
            p.sum(axis=1),
            1.0,
            atol=1e-5
        )

        p = p / p.sum(axis=1, keepdims=True)

        assert np.allclose(
            p,
            output["probabilities"],
            atol=1e-6,
            rtol=0
        )

        target_column = {
            "R": "rating_binary_target",
            "V": "vader_binary_target"
        }[pathway]

        assert np.array_equal(
            pred["target"].to_numpy(),
            polar_test[target_column].to_numpy()
        )

        probabilities[pathway] = p

        report = record["classification_report"]

        classification_records.append({
            "seed": seed,
            "pathway": pathway,
            "accuracy": float(report["accuracy"]),
            "macro_f1": float(
                report["macro avg"]["f1-score"]
            ),
            "negative_f1": float(
                report["negative"]["f1-score"]
            ),
            "positive_f1": float(
                report["positive"]["f1-score"]
            )
        })

        prediction_provenance.append({
            "seed": seed,
            "pathway": pathway,
            "file_id": prediction_ref["file_id"],
            "sha256": observed_hash,
            "rows": len(pred),
            "row_alignment": "PASS"
        })

        print(
            "[PASS] REMOTE_PREDICTION:",
            pathway,
            seed
        )

    C3_SCORES[seed] = class_structure_jsd(
        probabilities["R"],
        probabilities["V"]
    )

print("[PASS] SIX_BINARY_PREDICTIONS_RECONSTRUCTED")

# ============================================================
# 05. REPRODUCE ALL PER-SEED C3 METRICS
# ============================================================

c3_per_seed_records = []

expected_detected = {
    42: 1272,
    123: 1288,
    2026: 1284
}

expected_ap = {
    42: 0.7467905493781256,
    123: 0.7504756188655909,
    2026: 0.7497084242924777
}

for seed in [42, 123, 2026]:

    metrics = class_structure_rank_metrics(
        "C3",
        seed,
        polar_test,
        C3_SCORES[seed]
    )

    assert metrics["detected"] == expected_detected[seed]

    assert np.isclose(
        metrics["average_precision"],
        expected_ap[seed],
        atol=1e-6,
        rtol=0
    )

    c3_per_seed_records.append(metrics)

    print("[PASS] C3_SEED_REPRODUCED:", seed)

c3_per_seed = pd.DataFrame(c3_per_seed_records)

# ============================================================
# 06. AGGREGATE ROW-LEVEL JSD SCORES
# ============================================================

FINAL_AGGREGATE_SCORES = {}

for condition in ["C0", "C1", "C2"]:

    FINAL_AGGREGATE_SCORES[condition] = np.mean(
        np.stack([
            condition_scores[condition][seed]
            for seed in [42, 123, 2026]
        ]),
        axis=0
    )

FINAL_AGGREGATE_SCORES["C3"] = np.mean(
    np.stack([
        C3_SCORES[seed]
        for seed in [42, 123, 2026]
    ]),
    axis=0
)

aggregate_records = []

for condition in ["C0", "C1", "C2", "C3"]:

    rows = (
        historical_test
        if condition == "C0"
        else polar_test
    )

    metrics = class_structure_rank_metrics(
        condition,
        "aggregate",
        rows,
        FINAL_AGGREGATE_SCORES[condition]
    )

    aggregate_records.append(metrics)

final_aggregate = pd.DataFrame(
    aggregate_records
)

# Historical aggregate reproduction.

expected_historical_detected = {
    "C0": 2179,
    "C1": 1223,
    "C2": 1308
}

for condition, expected in (
    expected_historical_detected.items()
):

    observed = final_aggregate.loc[
        final_aggregate["condition"] == condition,
        "detected"
    ].iloc[0]

    assert int(observed) == expected

print("[PASS] HISTORICAL_AGGREGATES_REPRODUCED")

metric_columns = [
    "condition",
    "n",
    "budget",
    "disagreement_n",
    "prevalence",
    "detected",
    "precision_at_10pct",
    "average_precision",
    "recall_at_10pct",
    "lift_at_10pct",
    "jsd_contrast"
]

print("\n[FINAL AGGREGATE COMPARISON]")

print(
    final_aggregate[metric_columns]
    .round(6)
    .to_string(index=False)
)

# ============================================================
# 07. PER-SEED DESCRIPTIVE STATISTICS
# ============================================================

historical_per_seed = historical_benchmark[
    historical_benchmark["seed"]
    .astype(str)
    .isin(["42", "123", "2026"])
].copy()

final_per_seed = pd.concat(
    [
        historical_per_seed,
        c3_per_seed
    ],
    ignore_index=True
)

assert len(final_per_seed) == 12

summary_metrics = [
    "precision_at_10pct",
    "average_precision",
    "recall_at_10pct",
    "lift_at_10pct",
    "jsd_contrast"
]

seed_summary = (
    final_per_seed
    .groupby("condition")[summary_metrics]
    .agg(["mean", "std", "min", "max"])
)

seed_summary.columns = [
    f"{metric}_{statistic}"
    for metric, statistic in seed_summary.columns
]

seed_summary = seed_summary.reset_index()

print("\n[PER-SEED DESCRIPTIVE SUMMARY]")

print(
    seed_summary.round(6).to_string(index=False)
)

# ============================================================
# 08. MATCHED AGGREGATE DIFFERENCES
# ============================================================

aggregate_index = final_aggregate.set_index(
    "condition"
)

difference_records = []

for reference in ["C1", "C2"]:

    record = {
        "comparison": f"C3_vs_{reference}"
    }

    for metric in ["detected"] + summary_metrics:

        record[f"delta_{metric}"] = float(
            aggregate_index.loc["C3", metric]
            -
            aggregate_index.loc[reference, metric]
        )

    difference_records.append(record)

aggregate_differences = pd.DataFrame(
    difference_records
)

print("\n[MATCHED AGGREGATE DIFFERENCES]")

print(
    aggregate_differences
    .round(6)
    .to_string(index=False)
)

# ============================================================
# 09. CLASSIFICATION PERFORMANCE SUMMARY
# ============================================================

final_classification = pd.DataFrame(
    classification_records
)

assert len(final_classification) == 6

classification_summary = (
    final_classification
    .groupby("pathway")[[
        "accuracy",
        "macro_f1",
        "negative_f1",
        "positive_f1"
    ]]
    .agg(["mean", "std"])
)

classification_summary.columns = [
    f"{metric}_{statistic}"
    for metric, statistic
    in classification_summary.columns
]

classification_summary = (
    classification_summary.reset_index()
)

print("\n[BINARY CLASSIFICATION PERFORMANCE]")

print(
    final_classification
    .round(6)
    .to_string(index=False)
)

# ============================================================
# 10. PERSIST ROW-LEVEL AGGREGATION
# ============================================================

final_rows = polar_test[[
    "row_id",
    "duplicate_group_id",
    "disagreement"
]].copy()

for condition in ["C1", "C2", "C3"]:

    for seed in [42, 123, 2026]:

        scores = (
            C3_SCORES[seed]
            if condition == "C3"
            else condition_scores[condition][seed]
        )

        final_rows[
            f"{condition}_jsd_seed{seed}"
        ] = scores

    final_rows[
        f"{condition}_jsd_aggregate"
    ] = FINAL_AGGREGATE_SCORES[condition]

assert len(final_rows) == 15385
assert final_rows["row_id"].is_unique

# ============================================================
# 11. SAVE AND VERIFY SCIENTIFIC ARTIFACTS
# ============================================================

csv_artifacts = {
    "final_aggregate.csv": final_aggregate,
    "final_per_seed.csv": final_per_seed,
    "seed_descriptive_summary.csv": seed_summary,
    "aggregate_differences.csv": aggregate_differences,
    "binary_classification.csv": final_classification,
    "classification_summary.csv": classification_summary
}

FINAL_EVAL_REMOTE = {}

for filename, dataframe in csv_artifacts.items():

    path = FINAL_EVAL_PATHS["results"] / filename

    dataframe.to_csv(
        path,
        index=False,
        mode="x"
    )

    FINAL_EVAL_REMOTE[filename] = (
        class_structure_verify_remote(path)
    )

    print("[PASS] REMOTE_ARTIFACT:", filename)

final_rows_path = (
    FINAL_EVAL_PATHS["results"]
    / "final_polar_row_level.parquet"
)

assert not final_rows_path.exists()

final_rows.to_parquet(
    final_rows_path,
    index=False
)

FINAL_EVAL_REMOTE[final_rows_path.name] = (
    class_structure_verify_remote(final_rows_path)
)

provenance_path = (
    FINAL_EVAL_PATHS["manifests"]
    / "binary_prediction_provenance.json"
)

save_json_verified(
    provenance_path,
    {
        "run_id": RUN_ID,
        "predictions": prediction_provenance,
        "created_utc": utc_now()
    }
)

FINAL_EVAL_REMOTE[provenance_path.name] = (
    class_structure_verify_remote(provenance_path)
)

FINAL_EVAL_REMOTE[evaluation_protocol_path.name] = (
    evaluation_protocol_remote
)

# Preserve exact executed Cell 05 source.

cell05_source_path = (
    FINAL_EVAL_PATHS["code"]
    / "aggregate_evaluation.py"
)

with open(
    cell05_source_path,
    "x",
    encoding="utf-8"
) as f:
    f.write(In[-1])

FINAL_EVAL_REMOTE[cell05_source_path.name] = (
    class_structure_verify_remote(cell05_source_path)
)

# ============================================================
# 12. FINAL INTEGRITY GUARDS
# ============================================================

assert sha256_file(COHORT_PATH) == EXPECTED_COHORT_SHA256

assert sha256_file(training_completion_path) == (
    "9b06be61d02bb9a08282f3e39305c4c66"
    "1e8424e3abdf4eb003c6b2e2f1a4a35"
)

assert sha256_file(CLASS_STRUCTURE_RESULTS_PATH) == (
    "2c6241e7f4524cd85fbba4b584b524781"
    "98ebc340a5ab270b27d402687fde1ab"
)

print("[PASS] FROZEN_EVIDENCE_UNCHANGED")

# ============================================================
# 13. SAVE FINAL EVALUATION CHECKPOINT
# ============================================================

final_eval_checkpoint = {
    "stage": "Class-structure evaluation",
    "cell": "05",
    "status": "AGGREGATE_SCIENTIFIC_COMPLETE",
    "run_id": RUN_ID,
    "seeds": [42, 123, 2026],
    "training_runs_completed": 6,
    "additional_training_runs": 0,
    "aggregate_results": (
        final_aggregate.to_dict("records")
    ),
    "matched_differences": (
        aggregate_differences.to_dict("records")
    ),
    "remote_artifacts": FINAL_EVAL_REMOTE,
    "binary_prediction_remote_readback": "PASS",
    "historical_aggregate_reproduction": "PASS",
    "model_weights_remote_byte_verification": "PENDING",
    "statistical_uncertainty": "NOT_ESTIMATED",
    "created_utc": utc_now()
}

final_eval_checkpoint_path = (
    FINAL_EVAL_PATHS["checkpoints"]
    / "CLASS_STRUCTURE_CELL05_CHECKPOINT.json"
)

final_eval_checkpoint_hash = save_json_verified(
    final_eval_checkpoint_path,
    final_eval_checkpoint
)

final_eval_checkpoint_remote = class_structure_verify_remote(
    final_eval_checkpoint_path
)

# ============================================================
# 14. FINAL REPORT
# ============================================================

print("\n" + "=" * 72)
print("Class-structure evaluation | CELL 05 FINAL REPORT")
print("=" * 72)

print("RUN_ID:", RUN_ID)
print("SEEDS:", [42, 123, 2026])
print("TOTAL_TRAINING_RUNS: 6/6")
print("ADDITIONAL_TRAINING_RUNS: 0")
print("BINARY_PREDICTIONS_REMOTE_VERIFIED: 6/6")
print("HISTORICAL_AGGREGATES_REPRODUCED: PASS")

print("\n[C3 AGGREGATE METRICS]")

for metric in [
    "detected",
    "precision_at_10pct",
    "average_precision",
    "recall_at_10pct",
    "lift_at_10pct",
    "jsd_contrast"
]:

    print(
        metric.upper() + ":",
        aggregate_index.loc["C3", metric]
    )

print("\nREMOTE_ARTIFACTS_VERIFIED:",
      len(FINAL_EVAL_REMOTE))

print("AGGREGATE_RESULTS_FILE_ID:",
      FINAL_EVAL_REMOTE[
          "final_aggregate.csv"
      ]["file_id"])

print("AGGREGATE_RESULTS_SHA256:",
      FINAL_EVAL_REMOTE[
          "final_aggregate.csv"
      ]["sha256"])

print("CHECKPOINT_FILE_ID:",
      final_eval_checkpoint_remote["file_id"])

print("CHECKPOINT_SHA256:",
      final_eval_checkpoint_hash)

print("FROZEN_EVIDENCE_UNCHANGED: PASS")
print("MODEL_WEIGHTS_REMOTE_VERIFICATION: PENDING")
print("STATISTICAL_UNCERTAINTY: NOT_ESTIMATED")
print("CLASS_STRUCTURE_CELL05_STATUS: AGGREGATE_SCIENTIFIC_COMPLETE")

print("=" * 72)