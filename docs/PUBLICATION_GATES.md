# Public release gates

This is an **unpublished candidate** for author review, not a published code/data deposit.

1. **Creator-team representation:** the corresponding author states that they represent the three creators for repository and software-archive coordination. No separate coauthor outreach is a gate in this project workflow. Keep names, ORCIDs and contribution descriptions accurate; any declarations required by a journal are handled through its own submission procedures.
2. **License selected:** MIT applies to the authors' original code, documentation and aggregate results in this repository (see `LICENSE`). The externally hosted IGAR dataset is not redistributed or relicensed; its Mendeley Data v3 record retains CC BY 4.0. Third-party content, if any, remains subject to its own rights. Verify the included materials before public deposit.
3. Confirm the journal's double-anonymized review requirements have been met before displaying a named creator and a public repository alongside any manuscript.
4. Verify that the repository's **entire Git history**, all branches, tags, pull-request references, and retained forks do not expose nonpublic research storage IDs, internal absolute paths, or source archives. Deleting files in a new commit does NOT remove them from older commits. Use a clean new repository or an explicitly authorized history-rewrite/migration with independent review before switching to public visibility.
5. Publish a GitHub Release only after the above gates pass. If GitHub–Zenodo automatic archiving is enabled, a Release may immediately create a public Zenodo record and DOI: treat this as a single publication action, not an unpublished synchronization.

The package intentionally omits detailed internal model/split/prediction storage pointers, archival notebooks, and raw review data. These omissions mean that full scientific recomputation is **not guaranteed**. Preserve the original research records separately in author-controlled storage.
