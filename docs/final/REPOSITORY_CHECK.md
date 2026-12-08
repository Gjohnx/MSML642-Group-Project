# Submission checks

## Source and public access

- The repository is public: https://github.com/Gjohnx/MSML642-Group-Project.
- The inspected local and remote main branch both resolve to
  `ccf7e8e675d577dbd6c7f590db934c7033e72f69`.
- This package changes documentation and adds aggregate figure generation.
  It does not change the simulation, policy, rewards or existing experiments.

## Completed locally

- Checked the final presentation protocol against the current CLI and configs.
- Kept the supplied Phase 2 CSVs unchanged and recorded their SHA-256 hashes.
- Recomputed every evaluation mean and population standard deviation in
  `summary.csv` from the corresponding per-seed `comparison.csv` rows.
- Reconstructed the report comparison figure and numeric table.
- Imported 16 original run directories and six Q-table/metadata pairs from the
  team's `suite.zip`, preserving original bytes and excluding `.DS_Store` files.
- Verified 120 training and 60 evaluation episodes, including all 17,833 trace
  records and all checkpoint checksums and state/action specifications.
- Recomputed every original report summary from its episodes and checked every
  per-run aggregate metric against the previously supplied CSVs.
- Regenerated the learning curves, policy comparison and all aggregate tables
  from the original reports. All numeric values match the original figures' CSVs.
- Created an IEEE-style report with all requested sections and references.
- Rendered and inspected every page of the Word/PDF report.
- Ran the existing ROS-free test suite on Windows: 59 passed, 1 skipped,
  1 failed. The failure is `test_full_suite_commands`, whose test assertion
  splits paths on `/` and therefore fails on Windows backslash paths.
  No production-code failure was demonstrated by that assertion. It still
  needs a Linux/container test run; the failure has not been silently ignored.

## Outstanding before claiming full reproducibility

1. Record actual container/package versions for future runs. The historical environment
   digest was not supplied, and the current Dockerfile uses floating tags
   and apt package resolutions.
2. Run the documented live checks in Docker/Gazebo. Docker was unavailable
   during this review, so this preparation is not a fresh end-to-end run.
The revised report identifies the final artifact tag `msml642-final-submission-v2`.
This tag is separate from the implementation revision above; it includes the
original evidence, validation tools and the report.

## Revised report checks

- Completed the requested NPC, baseline, threshold/grid, design-change,
  contribution and per-person responsibility sections.
- Added every policy's collision, rediscovery, return and intervention values,
  with the exact seed-summary averaging and undefined-value treatment.
- Inspected actual Q values and decision-state coverage. Offline replay of
  all 11,996 original updates exactly reproduces all six trained tables.
- Preserved the original 122-step demonstration result and archived its separate
  800-step launch setting and trace. It remains outside the formal suite totals.
- Verified the eight references and their relevant claim scope against original
  papers, publisher pages, publisher-deposited DOI metadata and the code record.
  See REFERENCE_CHECK.md for source links and qualification of blocked URLs.
- Enlarged the comparison and demo figures to span both report columns.
