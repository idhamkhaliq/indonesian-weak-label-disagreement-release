# Archived identifiers and deterministic fidelity

The public-facing package deliberately uses descriptive names rather than destination-journal abbreviations or numbered manuscript labels. Directory and file names are a presentation layer and do not define any experimental result. The archived source code and outputs remain preserved under author control.

**One methodological exception:** three screening/robustness protocol JSON files contain a literal `tie_break_salt` and one diagnostic code file declares the same constant. Its bytes contain a historical project abbreviation. This is a **fixed, non-secret, reproducibility parameter**, not a journal endorsement or a research storage identifier. Replacing it would change tie-breaking hashes, potentially affect cutoff ordering, and invalidate an exact comparison. The value is therefore intentionally preserved unchanged.

The class-structure aggregate script is a context-dependent archival cell export: its filenames, printed stage labels and an external variable label have been renamed, but it is **not** a standalone executable reproduction. No model training, inference, data processing or recalculation took place while preparing this naming derivative.

For a double-anonymized journal submission, use the separate anonymized package; this named software snapshot is not an anonymous-review artifact.
