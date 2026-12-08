"""Verify archived training evidence and reconstruct report aggregates.

Run from the repository root: python -m analysis.verify_final_archive
Requires NumPy and PyYAML, but no ROS or running simulator.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import yaml

from rl.core.agent import QLearningAgent, checkpoint_spec
from rl.core.state import num_states
from rl.evaluate import summarize


def equivalent(actual, expected, location):
    if expected is None:
        assert actual is None, location
    elif isinstance(expected, bool):
        assert actual is expected, location
    elif isinstance(expected, (int, float)):
        assert actual is not None and math.isclose(float(actual), expected, rel_tol=1e-9, abs_tol=1e-7), location
    else:
        assert actual == expected, location


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('docs/final'))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    repository = root.parents[1]
    manifest = json.loads((root/'archive_manifest.json').read_text())
    for name, expected in manifest['files'].items():
        file = (repository/name).resolve()
        assert file.is_relative_to(repository), name
        assert hashlib.sha256(file.read_bytes()).hexdigest() == expected, name
    with (root/'data/comparison.csv').open(newline='', encoding='utf-8-sig') as stream:
        comparison = {row['run']: row for row in csv.DictReader(stream)}
    expected_names = {f'{stage}_{policy}_seed{seed}' for seed in (0, 1)
                      for stage, policies in [('train', ('full', 'no_exploration', 'no_rediscovery')),
                                              ('eval', ('full', 'no_exploration', 'no_rediscovery', 'random', 'rule'))]
                      for policy in policies}
    run_directories = {directory.name: directory for directory in (root/'original_runs').iterdir() if directory.is_dir()}
    assert set(run_directories) == expected_names == set(comparison)
    counts = {'runs': 0, 'training_episodes': 0, 'evaluation_episodes': 0,
              'checkpoint_pairs': 0, 'trace_rows': 0, 'evaluation_collisions': 0,
              'evaluation_captures': {}}
    current = yaml.safe_load((repository/'rl/config/qlearning.yaml').read_text())
    summaries = {}
    for name, directory in sorted(run_directories.items()):
        report = json.loads((directory/'report.json').read_text())
        config = yaml.safe_load((directory/'config.yaml').read_text())
        rewards = yaml.safe_load((directory/'rewards.yaml').read_text())
        assert config == report['config']['environment'], name
        assert rewards == report['config']['rewards'], name
        seed = int(name[-1])
        training = name.startswith('train_')
        policy = name.split('_', 1)[1].rsplit('_seed', 1)[0]
        expected_episodes = 20 if training else 6
        assert config['seed'] == seed and config['episodes'] == expected_episodes
        assert config['max_steps'] == 120 and config['action_duration_s'] == 0.25
        assert config['actions']['forward']['linear'] == 0.35
        assert config['spawns'] == current['spawns'] and config['routes'] == current['routes']
        assert config['detector'] == current['detector']
        assert config['lost_search_enabled'] is True
        assert rewards['new_region_enabled'] == (policy != 'no_exploration')
        assert rewards['rediscovery_enabled'] == (policy != 'no_rediscovery')
        if training:
            assert config['epsilon'] == {'start': 1.0, 'end': 0.05, 'decay_episodes': 15}
            assert '--resume' not in report['command'] and '--spawn-set' not in report['command']
            agent = QLearningAgent(num_states(config), config['alpha'], config['gamma'],
                                   np.random.default_rng(seed), metadata=checkpoint_spec(config, 'chase'))
            agent.load(directory/'q_table.npy')
            assert agent.q.shape == (1080, 4) and np.isfinite(agent.q).all()
            assert checkpoint_spec(config, 'chase') == checkpoint_spec(current, 'chase')
            counts['checkpoint_pairs'] += 1
        episodes = report['episodes']
        assert len(episodes) == expected_episodes
        recomputed = summarize(episodes)
        for metric, expected in report['summary'].items():
            equivalent(recomputed[metric], expected, f'{name}:summary:{metric}')
        for metric, value in comparison[name].items():
            if metric == 'run':
                continue
            equivalent(None if value == '' else float(value), report['summary'][metric], f'{name}:CSV:{metric}')
        with (directory/'episodes.csv').open(newline='') as stream:
            csv_rows = list(csv.DictReader(stream))
        assert len(csv_rows) == len(episodes)
        for i, (row, episode) in enumerate(zip(csv_rows, episodes)):
            for field, expected in episode.items():
                value = row[field]
                if expected is None:
                    value = None if value == '' else value
                elif isinstance(expected, bool):
                    assert value in ('True', 'False')
                    value = value == 'True'
                equivalent(value, expected, f'{name}:episode_csv:{i}:{field}')

        traces = {i: [] for i in range(expected_episodes)}
        with (directory/'trace.jsonl').open() as stream:
            for line in stream:
                record = json.loads(line)
                traces[record['episode']].append(record)
                counts['trace_rows'] += 1
        for i, episode in enumerate(episodes):
            records = traces[i]
            reset, steps = records[0], records[1:]
            assert reset['event'] == 'reset' and reset['step'] == 0
            assert len(steps) == episode['steps']
            assert [row['step'] for row in steps] == list(range(1, len(steps)+1))
            assert steps[-1]['done'] is True
            equivalent(steps[-1]['captured'], episode['captured'], name+':trace_capture')
            equivalent(steps[-1]['collisions'], episode['collisions'], name+':trace_collisions')
            equivalent(steps[-1]['termination'], episode['termination'], name+':trace_termination')
            equivalent(sum(row['reward'] for row in records), episode['episode_return'], name+':trace_return')
            equivalent(reset['sim_s'], episode['first_sim_s'], name+':trace_first_time')
            equivalent(steps[-1]['sim_s'], episode['last_sim_s'], name+':trace_last_time')
            equivalent(sum(bool(row['shielded']) for row in steps), episode['shielded_steps'], name+':trace_shield')
            equivalent(sum(bool(row['recovery_executed']) for row in steps), episode['recovery_events'], name+':trace_recovery')
            seen_memory, previous_visible, search_steps = False, reset['visible'], 0
            for row in steps:
                search_steps += int(not previous_visible and seen_memory)
                seen_memory = seen_memory or previous_visible
                previous_visible = row['visible']
            equivalent(search_steps, episode['search_steps'], name+':trace_search')
            detected = next((row for row in records if row['visible']), None)
            equivalent(None if detected is None else detected['step'], episode['first_detection_step'], name+':trace_detection')
        counts['runs'] += 1
        counts['training_episodes' if training else 'evaluation_episodes'] += len(episodes)
        if not training:
            counts['evaluation_captures'][policy] = counts['evaluation_captures'].get(policy, 0) + sum(row['captured'] for row in episodes)
            counts['evaluation_collisions'] += sum(row['collisions'] for row in episodes)
        summaries[name] = report['summary']
    for filename in ('comparison.csv', 'summary.csv'):
        assert (root/'original_figures'/filename).read_bytes() == (root/'data'/filename).read_bytes()
    result = {'status': 'passed', 'counts': counts,
              'checks': ['archive file hashes', 'saved configs and reward ablations',
                         'checkpoint checksums, finite values and current encoding compatibility',
                         'episode CSVs against original reports', 'all report summaries recomputed',
                         'all per-run CSV metrics', 'trace lengths, returns, outcomes and intervention counts',
                         'trace first detections and timing endpoints', 'original aggregate CSV byte equality'],
              'limitations': ['No fresh Gazebo rollout performed by this validator.',
                              'Historical container image digest and resolved package versions were not included in suite.zip.',
                              'Run reports do not record a source commit; compatibility is checked against the inspected implementation.']}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
