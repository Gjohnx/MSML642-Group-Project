"""Tests for resuming the experiment suite and for the plot labels.

Run from the repo root:  python3 -m pytest rl/tests
"""

import json

import pytest

import rl.experiment as experiment
from analysis.plot_results import METRICS, base_policy, display_name, policy_key

SEED = 1
MAX_STEPS = 300


# writes a report.json like rl.runner does, with the given number of episodes
def write_report(directory, episodes, seed=SEED, max_steps=MAX_STEPS):
    directory.mkdir(parents=True, exist_ok=True)
    environment = {}
    environment["seed"] = seed
    environment["max_steps"] = max_steps
    report = {}
    report["config"] = {"environment": environment}
    report["episodes"] = []
    for i in range(episodes):
        report["episodes"].append({"episode": i})
    (directory / "report.json").write_text(json.dumps(report))


# writes the Q-table pair a finished training run leaves behind
def write_table(directory):
    (directory / "q_table.npy").write_bytes(b"table")
    (directory / "q_table.meta.json").write_text("{}")


# records the commands SuiteRunner would run instead of running them
class FakeSubprocess:
    def __init__(self):
        self.calls = []

    def run(self, line, check):
        self.calls.append(line)


# finished-run check


def test_missing_or_partial_runs_are_not_finished(tmp_path):
    run = tmp_path / "eval_rule_seed1"
    assert not experiment.run_finished(run, 6, SEED, MAX_STEPS, False)
    write_report(run, 4)
    assert not experiment.run_finished(run, 6, SEED, MAX_STEPS, False)
    write_report(run, 6)
    assert experiment.run_finished(run, 6, SEED, MAX_STEPS, False)


def test_training_run_also_needs_its_q_table(tmp_path):
    run = tmp_path / "train_full_seed1"
    write_report(run, 20)
    assert not experiment.run_finished(run, 20, SEED, MAX_STEPS, True)
    write_table(run)
    assert experiment.run_finished(run, 20, SEED, MAX_STEPS, True)


def test_finished_run_with_other_settings_is_an_error(tmp_path):
    run = tmp_path / "eval_rule_seed1"
    write_report(run, 6, max_steps=120)
    with pytest.raises(RuntimeError, match="other settings"):
        experiment.run_finished(run, 6, SEED, MAX_STEPS, False)
    write_report(run, 6, seed=0)
    with pytest.raises(RuntimeError, match="other settings"):
        experiment.run_finished(run, 6, SEED, MAX_STEPS, False)


# suite runner


def test_suite_runner_skips_finished_runs(tmp_path, monkeypatch):
    fake = FakeSubprocess()
    monkeypatch.setattr(experiment.subprocess, "run", fake.run)
    done = tmp_path / "eval_rule_seed1"
    todo = tmp_path / "eval_random_seed1"
    write_report(done, 6)
    runner = experiment.SuiteRunner(MAX_STEPS, rerun=False)
    runner.run("rl.evaluate", "--seed", SEED, "--episodes", 6, "--output", done)
    runner.run("rl.evaluate", "--seed", SEED, "--episodes", 6, "--output", todo)
    assert len(fake.calls) == 1
    assert str(todo) in fake.calls[0]
    assert fake.calls[0][3:5] == ["--max-steps", str(MAX_STEPS)]


def test_suite_runner_rerun_runs_everything(tmp_path, monkeypatch):
    fake = FakeSubprocess()
    monkeypatch.setattr(experiment.subprocess, "run", fake.run)
    done = tmp_path / "eval_rule_seed1"
    write_report(done, 6, max_steps=120)
    runner = experiment.SuiteRunner(MAX_STEPS, rerun=True)
    runner.run("rl.evaluate", "--seed", SEED, "--episodes", 6, "--output", done)
    assert len(fake.calls) == 1


def test_full_suite_commands(tmp_path, monkeypatch):
    fake = FakeSubprocess()
    monkeypatch.setattr(experiment.subprocess, "run", fake.run)
    argv = ["experiment", "--seeds", "1", "--episodes", "5", "--tracking-episodes", "3"]
    argv = argv + ["--ablations", "--heldout", "--no-search-eval"]
    argv = argv + ["--output", str(tmp_path)]
    monkeypatch.setattr(experiment.sys, "argv", argv)
    experiment.main()
    outputs = []
    for line in fake.calls:
        if "--output" in line:
            outputs.append(line[line.index("--output") + 1])
    names = []
    for output in outputs:
        names.append(output.split("/")[-1])
    # 3 variants x (tracking, train, eval, no-search, held-out) + 2 baselines x 3, then the plots
    assert len(fake.calls) == 3 * 5 + 2 * 3 + 1
    assert "eval_full_nosearch_seed1" in names
    assert "eval_rule_nosearch_seed1" in names
    for line in fake.calls:
        if "--output" not in line:
            continue
        output = line[line.index("--output") + 1]
        if output.endswith("_nosearch_seed1"):
            assert "--no-lost-search" in line
        else:
            assert "--no-lost-search" not in line


# plot labels


def test_plot_labels_for_stages_and_markers():
    assert policy_key("tracking_full_seed0") == "tracking_full"
    assert base_policy("tracking_full") == "full"
    assert base_policy("rule_nosearch") == "rule"
    assert base_policy("no_rediscovery_heldout") == "no_rediscovery"
    assert display_name("tracking_full") == "Q-learning, full rewards (tracking stage)"
    assert display_name("rule_nosearch") == "Rule-based (no lost-target search)"
    assert display_name("random_heldout") == "Random (held-out starts)"


def test_plots_include_intervention_rates():
    keys = []
    for metric, title, fmt, limit in METRICS:
        keys.append(metric)
    assert "mean_shielded_rate" in keys
    assert "mean_search_override_rate" in keys
    assert "mean_recovery_events" in keys
