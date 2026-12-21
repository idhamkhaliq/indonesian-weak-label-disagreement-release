
import hashlib
import numpy as np
import pandas as pd

from scipy.special import xlogy
from sklearn.metrics import average_precision_score


def entropy(p):
    return -np.sum(xlogy(p, p), axis=1)


def paired_jsd(p, q):
    m = (p + q) / 2.0

    result = (
        entropy(m)
        - (entropy(p) + entropy(q)) / 2.0
    )

    if np.any(result < -1e-10):
        raise ValueError("Negative JSD beyond tolerance")

    return np.maximum(result, 0.0)


def validate_inputs(cohort, predictions, config):

    seeds = config["seeds"]
    tolerance = config["probability_tolerance"]

    required_columns = {
        "row_id",
        "duplicate_group_id",
        "split",
        "rating_target",
        "vader_target",
        "disagreement"
    }

    assert required_columns.issubset(cohort.columns)

    assert cohort["row_id"].notna().all()
    assert cohort["row_id"].is_unique
    assert cohort["split"].notna().all()

    observed_splits = {
        str(k): int(v)
        for k, v in cohort["split"].value_counts().items()
    }

    assert observed_splits == config["expected_splits"], (
        f"Unexpected split counts: {observed_splits}"
    )

    assert cohort["duplicate_group_id"].notna().all()

    group_split_counts = (
        cohort.groupby("duplicate_group_id")["split"]
        .nunique()
    )

    assert group_split_counts.max() == 1, (
        "Duplicate group crosses frozen splits"
    )

    test = (
        cohort.loc[cohort["split"] == "test"]
        .copy()
        .sort_values("row_id")
        .reset_index(drop=True)
    )

    assert len(test) == 22500

    for col in [
        "rating_target",
        "vader_target",
        "disagreement"
    ]:
        assert test[col].notna().all()

    assert set(test["rating_target"].unique()) <= {0, 1, 2}
    assert set(test["vader_target"].unique()) <= {0, 1, 2}
    assert set(test["disagreement"].unique()) == {0, 1}

    expected_disagreement = (
        test["rating_target"] != test["vader_target"]
    ).astype(int)

    assert np.array_equal(
        test["disagreement"].to_numpy(),
        expected_disagreement.to_numpy()
    ), "Disagreement outcome inconsistent with weak labels"

    test_ids = pd.Index(test["row_id"])

    probability_columns = [
        "p_negative",
        "p_neutral",
        "p_positive"
    ]

    probabilities = {}
    diagnostics = []

    for source in ["R", "V"]:
        for seed in seeds:

            table = predictions[(source, seed)]

            assert table["row_id"].notna().all()
            assert table["row_id"].is_unique

            ids = pd.Index(table["row_id"])

            assert len(ids) == len(test_ids)
            assert len(test_ids.difference(ids)) == 0
            assert len(ids.difference(test_ids)) == 0

            aligned = (
                table.set_index("row_id")
                .loc[test_ids]
            )

            p = aligned[probability_columns].to_numpy(
                dtype=np.float64
            )

            assert p.shape == (22500, 3)
            assert np.isfinite(p).all()
            assert (p >= 0).all()
            assert (p <= 1).all()

            sums = p.sum(axis=1)

            max_sum_error = float(
                np.max(np.abs(sums - 1.0))
            )

            assert max_sum_error <= tolerance, (
                f"Invalid probability sums: {source}, {seed}"
            )

            # Correct only floating-point summation drift.
            p = p / sums[:, None]

            probabilities[(source, seed)] = p

            diagnostics.append({
                "source": source,
                "seed": seed,
                "rows": len(p),
                "max_probability_sum_error": max_sum_error,
                "test_row_alignment": "PASS",
                "probability_validation": "PASS"
            })

    return test, probabilities, diagnostics


def run_benchmark(test, probabilities, config):

    seeds = config["seeds"]
    budget = config["audit_budget"]

    y = test["disagreement"].to_numpy(dtype=int)

    n = len(y)
    positives = int(y.sum())
    prevalence = positives / n

    assert 0 < positives < n
    assert budget == int(n * config["audit_fraction"])

    jsd_by_seed = np.stack([
        paired_jsd(
            probabilities[("R", seed)],
            probabilities[("V", seed)]
        )
        for seed in seeds
    ])

    assert np.max(jsd_by_seed) <= np.log(2) + 1e-10

    scores = {
        "M01_Cross_Source_JSD":
            jsd_by_seed.mean(axis=0),

        "M02_Rating_Entropy":
            np.mean([
                entropy(probabilities[("R", seed)])
                for seed in seeds
            ], axis=0),

        "M03_VADER_Entropy":
            np.mean([
                entropy(probabilities[("V", seed)])
                for seed in seeds
            ], axis=0),

        "M04_Rating_Low_Confidence":
            1.0 - np.mean([
                probabilities[("R", seed)].max(axis=1)
                for seed in seeds
            ], axis=0),

        "M05_VADER_Low_Confidence":
            1.0 - np.mean([
                probabilities[("V", seed)].max(axis=1)
                for seed in seeds
            ], axis=0)
    }

    tie_keys = np.array([
        hashlib.sha256(
            (
                config["tie_break_salt"]
                + "|"
                + str(row_id)
            ).encode("utf-8")
        ).hexdigest()
        for row_id in test["row_id"]
    ])

    records = []

    row_results = test[
        ["row_id", "duplicate_group_id", "disagreement"]
    ].copy()

    for method, score in scores.items():

        assert np.isfinite(score).all()

        order = np.lexsort((tie_keys, -score))
        selected = order[:budget]

        true_positives = int(y[selected].sum())

        precision = true_positives / budget
        recall = true_positives / positives

        selected_mask = np.zeros(n, dtype=bool)
        selected_mask[selected] = True

        row_results[method + "_score"] = score
        row_results[method + "_selected"] = selected_mask

        records.append({
            "method": method,
            "result_type": "observed",
            "n_reviews": n,
            "screening_budget": budget,
            "disagreement_detected": true_positives,
            "average_precision": float(
                average_precision_score(y, score)
            ),
            "precision_at_10pct": precision,
            "recall_at_10pct": recall,
            "lift_over_random": precision / prevalence
        })

    records.append({
        "method": "M06_Random_Reference",
        "result_type": "analytical_reference",
        "n_reviews": n,
        "screening_budget": budget,
        "disagreement_detected": budget * prevalence,
        "average_precision": prevalence,
        "precision_at_10pct": prevalence,
        "recall_at_10pct": budget / n,
        "lift_over_random": 1.0
    })

    results = pd.DataFrame(records)

    summary = {
        "n_reviews": n,
        "n_disagreement": positives,
        "n_agreement": n - positives,
        "disagreement_prevalence": prevalence,
        "screening_budget": budget,
        "random_expected_disagreement_detected":
            budget * prevalence
    }

    return results, row_results, summary
