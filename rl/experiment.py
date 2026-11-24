"""Run equal-budget policies and reward ablations with reproducible seeds."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


# checks whether a run folder already holds a finished run with the same settings
# a finished run has a report with every episode, and a training run also has its Q-table
# a finished run made with other settings is an error, so old results are never mixed in
def run_finished(directory, episodes, seed, max_steps, training):
    report_path = Path(directory) / "report.json"
    if not report_path.exists():
        return False
    report = json.loads(report_path.read_text())
    if len(report.get("episodes", [])) < episodes:
        return False
    if training:
        if not (Path(directory) / "q_table.npy").exists():
            return False
        if not (Path(directory) / "q_table.meta.json").exists():
            return False
    environment = report.get("config", {}).get("environment", {})
    if environment.get("seed") != seed or environment.get("max_steps") != max_steps:
        message = f"{directory} holds a finished run with other settings"
        message = message + " (seed or max-steps). Use another --output or --rerun."
        raise RuntimeError(message)
    return True


# runs one training or evaluation step of the suite, unless it already finished
class SuiteRunner:
    def __init__(self, max_steps, rerun):
        self.max_steps = max_steps
        self.rerun = rerun

    def command(self, module, *options):
        line = [sys.executable, "-m", module, "--max-steps", str(self.max_steps)]
        for option in options:
            line.append(str(option))
        subprocess.run(line, check=True)

    # options must include --seed, --episodes and --output
    def run(self, module, *options):
        options = list(options)
        seed = int(options[options.index("--seed") + 1])
        episodes = int(options[options.index("--episodes") + 1])
        output = options[options.index("--output") + 1]
        training = module == "rl.train"
        if not self.rerun:
            if run_finished(output, episodes, seed, self.max_steps, training):
                print(f"[suite] skipping finished run {output}", flush=True)
                return
        self.command(module, *options)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", nargs="+", type=int, default=[0, 1])
    p.add_argument("--episodes", type=int, default=20)
    p.add_argument(
        "--tracking-episodes",
        type=int,
        default=0,
        help="optional tracking curriculum before full-map training",
    )
    p.add_argument("--eval-episodes", type=int, default=6)
    p.add_argument("--max-steps", type=int, default=120)
    p.add_argument("--output", default="experiments/suite")
    p.add_argument("--ablations", action="store_true")
    p.add_argument(
        "--heldout",
        action="store_true",
        help="also evaluate every policy on the held-out start set",
    )
    p.add_argument(
        "--no-search-eval",
        action="store_true",
        help="also evaluate every policy with the lost-target search turned off",
    )
    p.add_argument(
        "--rerun",
        action="store_true",
        help="run every step again, even when its output folder already holds a finished run",
    )
    args = p.parse_args()
    root = Path(args.output)
    plots = []
    runner = SuiteRunner(args.max_steps, args.rerun)
    command = runner.run
    for seed in args.seeds:
        for variant, flags in [
            ("full", []),
            *(
                [
                    ("no_exploration", ["--no-exploration-bonus"]),
                    ("no_rediscovery", ["--no-rediscovery-bonus"]),
                ]
                if args.ablations
                else []
            ),
        ]:
            train = root / f"train_{variant}_seed{seed}"
            resume = []
            if args.tracking_episodes > 0:
                tracking = root / f"tracking_{variant}_seed{seed}"
                command(
                    "rl.train",
                    "--seed",
                    seed,
                    "--episodes",
                    args.tracking_episodes,
                    "--spawn-set",
                    "tracking",
                    "--epsilon-decay-episodes",
                    max(1, int(args.tracking_episodes * 0.75)),
                    "--output",
                    tracking,
                    *flags,
                )
                resume = ["--resume", tracking / "q_table.npy", "--epsilon-start", 0.3]
                plots.append(tracking)
            command(
                "rl.train",
                "--seed",
                seed,
                "--episodes",
                args.episodes,
                "--epsilon-decay-episodes",
                max(1, int(args.episodes * 0.75)),
                "--output",
                train,
                *resume,
                *flags,
            )
            evaluate = root / f"eval_{variant}_seed{seed}"
            command(
                "rl.evaluate",
                "--seed",
                seed,
                "--episodes",
                args.eval_episodes,
                "--policy",
                train / "q_table.npy",
                "--output",
                evaluate,
                *flags,
            )
            plots.extend([train, evaluate])
            # the same trained policy again, without the shared lost-target search
            if args.no_search_eval:
                nosearch_dir = root / f"eval_{variant}_nosearch_seed{seed}"
                options = ["--seed", seed, "--episodes", args.eval_episodes]
                options = options + ["--policy", train / "q_table.npy"]
                options = (
                    options + ["--output", nosearch_dir, "--no-lost-search"] + flags
                )
                command("rl.evaluate", *options)
                plots.append(nosearch_dir)
            # the same trained policy again, from the held-out starts
            if args.heldout:
                heldout_dir = root / f"eval_{variant}_heldout_seed{seed}"
                options = ["--seed", seed, "--episodes", args.eval_episodes]
                options = options + ["--policy", train / "q_table.npy"]
                options = options + ["--output", heldout_dir]
                options = options + ["--spawn-set", "heldout"] + flags
                command("rl.evaluate", *options)
                plots.append(heldout_dir)
        for policy in ("random", "rule"):
            evaluate = root / f"eval_{policy}_seed{seed}"
            command(
                "rl.evaluate",
                "--seed",
                seed,
                "--episodes",
                args.eval_episodes,
                "--policy",
                policy,
                "--output",
                evaluate,
            )
            plots.append(evaluate)
            # the same baseline again, without the shared lost-target search
            if args.no_search_eval:
                nosearch_dir = root / f"eval_{policy}_nosearch_seed{seed}"
                options = ["--seed", seed, "--episodes", args.eval_episodes]
                options = options + ["--policy", policy, "--output", nosearch_dir]
                options = options + ["--no-lost-search"]
                command("rl.evaluate", *options)
                plots.append(nosearch_dir)
            # the same baseline again, from the held-out starts
            if args.heldout:
                heldout_dir = root / f"eval_{policy}_heldout_seed{seed}"
                options = ["--seed", seed, "--episodes", args.eval_episodes]
                options = options + ["--policy", policy, "--output", heldout_dir]
                options = options + ["--spawn-set", "heldout"]
                command("rl.evaluate", *options)
                plots.append(heldout_dir)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "analysis.plot_results",
            *map(str, plots),
            "--output",
            str(root / "figures"),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
