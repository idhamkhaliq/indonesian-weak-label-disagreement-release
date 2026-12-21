
import hashlib
import numpy as np
import pandas as pd

from scipy.special import xlogy
from sklearn.metrics import average_precision_score


def entropy(p):
    return -np.sum(xlogy(p, p), axis=1)


def jsd(p, q):
    m = (p + q) / 2

    d = entropy(m) - (
        entropy(p) + entropy(q)
    ) / 2

    assert np.min(d) >= -1e-10

    return np.maximum(d, 0)


def total_variation(p, q):
    return 0.5 * np.abs(p - q).sum(axis=1)


def hellinger(p, q):
    return np.sqrt(
        0.5 * np.square(
            np.sqrt(p) - np.sqrt(q)
        ).sum(axis=1)
    )


def run_e02(test, probabilities, config):

    seeds = config["seeds"]
    budget = config["screening_budget"]

    y = test["disagreement"].to_numpy(dtype=int)

    n = len(y)
    positives = int(y.sum())
    prevalence = positives / n

    r_entropy = np.mean([
        entropy(probabilities[("R", s)])
        for s in seeds
    ], axis=0)

    v_entropy = np.mean([
        entropy(probabilities[("V", s)])
        for s in seeds
    ], axis=0)

    r_low_conf = 1 - np.mean([
        probabilities[("R", s)].max(axis=1)
        for s in seeds
    ], axis=0)

    v_low_conf = 1 - np.mean([
        probabilities[("V", s)].max(axis=1)
        for s in seeds
    ], axis=0)

    scores = {
        "M01_Cross_Source_JSD":
            np.mean([
                jsd(
                    probabilities[("R", s)],
                    probabilities[("V", s)]
                )
                for s in seeds
            ], axis=0),

        "M07_Dual_Mean_Entropy":
            (r_entropy + v_entropy) / 2,

        "M08_Dual_Max_Entropy":
            np.maximum(r_entropy, v_entropy),

        "M09_Dual_Mean_Low_Confidence":
            (r_low_conf + v_low_conf) / 2,

        "M10_Dual_Max_Low_Confidence":
            np.maximum(r_low_conf, v_low_conf),

        "M11_Hard_Disagreement_Rate":
            np.mean([
                probabilities[("R", s)].argmax(axis=1)
                !=
                probabilities[("V", s)].argmax(axis=1)
                for s in seeds
            ], axis=0),

        "M12_Total_Variation":
            np.mean([
                total_variation(
                    probabilities[("R", s)],
                    probabilities[("V", s)]
                )
                for s in seeds
            ], axis=0),

        "M13_Hellinger":
            np.mean([
                hellinger(
                    probabilities[("R", s)],
                    probabilities[("V", s)]
                )
                for s in seeds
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
        [
            "row_id",
            "duplicate_group_id",
            "disagreement"
        ]
    ].copy()

    for method, score in scores.items():

        assert np.isfinite(score).all()

        order = np.lexsort((tie_keys, -score))

        selected = order[:budget]

        detected = int(y[selected].sum())

        selected_mask = np.zeros(n, dtype=bool)
        selected_mask[selected] = True

        precision = detected / budget

        row_results[method + "_score"] = score
        row_results[method + "_selected"] = selected_mask

        records.append({
            "method": method,
            "n_reviews": n,
            "screening_budget": budget,
            "disagreement_detected": detected,
            "average_precision": float(
                average_precision_score(y, score)
            ),
            "precision_at_10pct": precision,
            "recall_at_10pct": detected / positives,
            "lift_over_random": precision / prevalence,
            "n_unique_scores": int(
                np.unique(score).size
            ),
            "cutoff_score": float(
                score[order[budget - 1]]
            ),
            "cutoff_tie_count": int(
                np.sum(
                    score == score[order[budget - 1]]
                )
            )
        })

    return pd.DataFrame(records), row_results
