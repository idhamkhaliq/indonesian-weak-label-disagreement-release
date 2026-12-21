import hashlib
import numpy as np
from scipy.special import xlogy
from sklearn.metrics import average_precision_score
TIE_BREAK_SALT = 'IGAR_ESWA06_E01_V1'

def class_structure_entropy(p):

    return -np.sum(
        xlogy(p, p),
        axis=1
    )


def class_structure_jsd(p, q):

    midpoint = (p + q) / 2.0

    score = (
        class_structure_entropy(midpoint)
        - (
            class_structure_entropy(p)
            + class_structure_entropy(q)
        ) / 2.0
    )

    assert np.isfinite(score).all()

    assert np.min(score) >= -1e-10
    assert np.max(score) <= np.log(2) + 1e-10

    return np.clip(score, 0.0, np.log(2))


def class_structure_conditional_polar(p):

    polar = p[:, [0, 2]].copy()

    mass = polar.sum(axis=1)

    assert np.isfinite(mass).all()
    assert (mass > 0).all(), (
        "STOP: Undefined conditional polar probability"
    )

    return polar / mass[:, None]


def class_structure_rank_metrics(
    condition,
    seed_label,
    rows,
    scores
):

    y = rows["disagreement"].to_numpy(
        dtype=np.int64
    )

    scores = np.asarray(
        scores,
        dtype=np.float64
    )

    assert len(scores) == len(y)
    assert np.isfinite(scores).all()
    assert set(np.unique(y)) == {0, 1}

    n = len(y)
    budget = max(1, int(np.floor(n * 0.10)))

    tie_keys = np.array([
        hashlib.sha256(
            f"{TIE_BREAK_SALT}:{row_id}".encode("utf-8")
        ).hexdigest()
        for row_id in rows["row_id"]
    ])

    order = np.lexsort(
        (tie_keys, -scores)
    )

    selected = order[:budget]

    detected = int(y[selected].sum())

    prevalence = float(y.mean())
    precision = float(detected / budget)
    recall = float(detected / y.sum())

    agreement_mean = float(
        scores[y == 0].mean()
    )

    disagreement_mean = float(
        scores[y == 1].mean()
    )

    cutoff = float(
        scores[order[budget - 1]]
    )

    return {
        "condition": condition,
        "seed": str(seed_label),
        "n": n,
        "budget": budget,
        "disagreement_n": int(y.sum()),
        "prevalence": prevalence,
        "detected": detected,
        "precision_at_10pct": precision,
        "average_precision": float(
            average_precision_score(y, scores)
        ),
        "recall_at_10pct": recall,
        "lift_at_10pct": precision / prevalence,
        "mean_jsd_agreement": agreement_mean,
        "mean_jsd_disagreement": disagreement_mean,
        "jsd_contrast": (
            disagreement_mean - agreement_mean
        ),
        "cutoff_score": cutoff,
        "cutoff_tie_n": int(
            np.sum(scores == cutoff)
        )
    }


