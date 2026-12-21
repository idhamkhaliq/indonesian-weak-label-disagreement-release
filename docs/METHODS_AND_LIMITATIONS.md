# Methods, interpretation, and frozen result boundaries

## Primary questions

RQ1 quantifies the empirical disagreement between rating-derived (R) and translation-mediated VADER-derived (V) three-class weak targets in 617,722 application reviews. Agreement = 362,308 (58.65%), disagreement = 255,414 (41.35%); Cohen's kappa approximately 0.334. Neither source is an independently adjudicated human label.

RQ2 compares paired IndoBERT models supervised using R versus V labels on a fixed 150,000-review cohort with cluster-aware train/validation/test 105,000/22,500/22,500 and fixed seeds 42, 123, 2026. Frozen mean Jensen-Shannon divergence between model predictions: weak-target agreement subset approximately 0.05190023; weak-target disagreement subset approximately 0.40646891. Cluster-robust association difference approximately 0.35456868, SE 0.00610784, 95% CI [0.34259663, 0.36654073]. Differences are ASSOCIATIONS expected to a degree from conflicting supervision signals; no demonstrated novel causal mechanism or gold-label superiority.

## Post-result exploratory checks

Screening comparisons (E01/E02): E01/E02 rank examples of ALREADY-KNOWN weak-target disagreement, not ground-truth errors. Screening scores/AP cannot demonstrate independently validated error detection or a real human-annotation cost benefit.

Class-structure comparisons (C1/C2/C3): C1/C2/C3 compare multi-class and polar variants on matched polar test subset n=15,385, with existing frozen evaluation outputs under results/class_structure_robustness. C3 retrains and changes both sample/task definition and prediction dimensionality; these results cannot isolate a causal effect of removing the neutral class.

## Evidence caveats

All numerical CSVs are copied from the preserved experiment archive (not recomputed for this snapshot). Some `src/primary` source material is partial helper/extract code requiring historical notebooks, datasets and environment. No one-command independent training, tokenization/inference or exact predicted-probability reproduction is claimed. A valid reviewer can inspect formulas and comparative aggregate outputs but cannot fully replicate model weights or case-level results from the present ZIP alone.
