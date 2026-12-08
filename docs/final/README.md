# Final report and reproducibility

Public repository: https://github.com/Gjohnx/MSML642-Group-Project

Implementation revision used for this review:
`ccf7e8e675d577dbd6c7f590db934c7033e72f69`.

Final artifact tag: `msml642-final-submission-v1`. To obtain the archived
submission after cloning, run `git checkout msml642-final-submission-v1`.

## Evidence status

`data/comparison.csv` and `data/summary.csv` are the team's supplied Phase 2
results used in the final presentation. They describe seeds 0 and 1, 20 training
episodes per learned variant and seed, and six evaluation episodes per policy
and seed. Keep these separate from `docs/phase1/evidence` and
`docs/upgrade_validation`, which contain different integration experiments.

The original 16 run directories are now archived in `original_runs/`, including
all six trained Q-table pairs. They contain 120 training and 60 evaluation
episodes, with 17,833 trace records. All report summaries, aggregate CSV values
and checkpoint checksums have been verified. `archive_manifest.json` records
the source ZIP hash and hashes of all original files. `archive_validation.json`
records the checks. The historical container digest, resolved package versions
and source commit were not recorded in the supplied ZIP. The implementation
revision above has been checked for checkpoint/configuration compatibility.

## Install and demonstrate

Install Git and Docker with Compose. On Windows, use Docker Desktop with Linux
containers. From a terminal:

```sh
git clone https://github.com/Gjohnx/MSML642-Group-Project.git
cd MSML642-Group-Project
docker compose --profile demo up -d --build
```

Open http://127.0.0.1:6080/vnc.html?autoconnect=true&resize=scale.
The default demo uses rule-based policies and needs no trained weights.
Explore first, press **Chase** to start pursuit, **Stop** to halt both robots,
and **Reset** to begin another episode. The recorded demonstration is
`data/MSML642_Phase2_Demo_45s.mp4`; it is a selected rule-based run, separate from
the Q-learning comparison. It contains a cut that skips part of the approach.

## Validate the implementation

Stop the interactive controller before running another controller:

```sh
docker compose stop demo
docker compose exec sim bash -c 'cd /project && python3 -m pytest rl/tests -q'
docker compose exec sim bash -c 'source /opt/ros/jazzy/setup.bash && cd /project && python3 -m sim.task_check'
```

The first command tests ROS-free logic. The second checks the live task interface.
These are implementation checks, not additional policy evaluation results.

## Verify the archive and regenerate all figures and tables

With the `sim` container running:

```sh
docker compose exec sim bash -c 'cd /project && python3 -m analysis.verify_final_archive --output docs/final/archive_validation.json'
docker compose exec sim bash -c 'cd /project && python3 -m analysis.plot_results docs/final/original_runs/train_* docs/final/original_runs/eval_* --output docs/final/reproduced_figures'
docker compose exec sim bash -c 'cd /project && python3 -m analysis.final_report'
```

The first command verifies every original file against its checksum, recomputes
each run summary and checks episode CSVs, trace outcomes and intervention counts.
It also loads the six saved Q-tables with checksum and configuration validation.
The second recreates the learning curves, nine-panel comparison and aggregate
CSVs directly from the original per-episode reports. `original_figures/` contains
the unchanged figures/CSVs from the ZIP; `reproduced_figures/` contains the new
renders. Every CSV value matches across the two directories, allowing for
floating-point rounding. Font/rendering differences across Matplotlib versions
can change image pixels without changing the data.

The final command checks every evaluation mean and population standard deviation
against the two per-seed rows in `comparison.csv`, then writes the report's
`figures/capture_comparison.png`, `learning_curves.png` and `report_table.csv`.
No command creates synthetic per-episode reports or replacement weights.
It can also run outside Docker with Python 3.12. The figure-generation package
versions used during report preparation are listed in `analysis_requirements.txt`:

```sh
python -m pip install -r docs/final/analysis_requirements.txt
python -m analysis.verify_final_archive
python -m analysis.final_report
```

The main table averages seed-level metrics. Capture time includes successful
episodes only; detection time includes detected episodes only. Missing ratios
remain missing. Intervention rates average episode-level fractions and can
overlap. Raw returns have different definitions across reward ablations.

## Train a new run with the reported protocol

Start the simulation and run the suite in a fresh output directory:

```sh
docker compose up -d --build sim
docker compose stop demo
docker compose exec sim bash -c 'source /opt/ros/jazzy/setup.bash && cd /project && python3 -m rl.experiment --seeds 0 1 --episodes 20 --eval-episodes 6 --max-steps 120 --tracking-episodes 0 --ablations --output experiments/final_reproduction'
```

The suite trains full rewards, no exploration bonus and no rediscovery bonus,
then evaluates all three plus random and rule-based baselines. It uses three
default learner starts crossed with two NPC routes. Epsilon decreases from 1.0
to 0.05 over 15 training episodes. No tracking pretraining is requested.
There are 120 training and 60 evaluation episodes in total. The nominal action
budget is 120 x 0.25 = 30 simulation seconds; sensor synchronization and recovery
can add time. Use measured simulation times in the reports for timing metrics.

This creates a new experiment. Simulator timing means a new run need not
reproduce the historical CSV values exactly. Retain its reports and weights
under a distinct name and identify any new results separately in the report.
The command above has been checked against the source CLI, but a fresh full
Gazebo suite was not executed during preparation of this submission package.

Replot a complete suite from its original reports:

```sh
docker compose exec sim bash -c 'cd /project && python3 -m analysis.plot_results experiments/final_reproduction/train_* experiments/final_reproduction/eval_* --output experiments/final_reproduction/figures'
```

## Archived experiment for grading

The supplied `suite.zip` has been imported without changing the original file
contents. macOS `.DS_Store` files were excluded. For each seed in `0 1`, the
`docs/final/original_runs/` directory contains:

- `train_full_seedN`, `train_no_exploration_seedN`, `train_no_rediscovery_seedN`.
- `eval_full_seedN`, `eval_no_exploration_seedN`, `eval_no_rediscovery_seedN`,
  `eval_random_seedN`, `eval_rule_seedN`.
- Each run's `report.json`, `episodes.csv`, `trace.jsonl`, `config.yaml`,
  and `rewards.yaml`.
- Each training run's `q_table.npy` and `q_table.meta.json`, kept together.

The archive location avoids the `experiments/*` ignore rule. All six tables are
1,080 by 4, contain finite values and match their metadata and the current
state/action specification. They are the original Phase 2 models, rather than
the earlier smoke-test models. No external dataset, neural-network weights or
pretrained model is needed. Keep each table and its metadata file together.

To evaluate an archived full-reward table without retraining:

```sh
docker compose exec sim bash -c 'source /opt/ros/jazzy/setup.bash && cd /project && python3 -m rl.evaluate --seed 0 --episodes 6 --max-steps 120 --policy docs/final/original_runs/train_full_seed0/q_table.npy --output experiments/recheck_full_seed0'
```

For an ablated model, add its corresponding `--no-exploration-bonus` or
`--no-rediscovery-bonus` flag. Use seed 1 for its matching second-seed run.
All output paths must be new or intentionally selected for that re-evaluation.

## Record software versions and the submission revision

The Dockerfile selects Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic through the
ROS vendor packages. Apt packages and the base image tag are not digest-pinned.
Record the actual environment used for any new run:

```sh
docker compose exec sim bash -c 'python3 --version; dpkg-query -W python3-numpy python3-yaml python3-matplotlib python3-pytest ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge; gz sim --versions' > docs/final/software_versions.txt
docker compose images > docs/final/container_images.txt
```

The final artifact tag identifies this archived submission. For any subsequent
revision, use a new tag and update the report to match. Use the intended human
GitHub account and keep credentials out of repository files. The commands below
show the publication workflow, rather than commands required to run the project.

```sh
git status --short
git add README.md analysis/final_report.py analysis/verify_final_archive.py docs/final
git commit -m "Add final report and reproducibility materials"
git tag -a msml642-final-submission-v1 -m "MSML642 final submission"
git rev-parse HEAD
git push origin HEAD
git push origin msml642-final-submission-v1
```

Do not move or overwrite the submitted tag. Keep the repository public
throughout grading.
