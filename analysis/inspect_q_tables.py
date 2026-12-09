"""Inspect saved Q-tables and replay the logged Q-learning updates offline.

This does not train a new policy or run Gazebo. It uses the archived poses only
to reconstruct the relative observations already available in each trace.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from rl.core.agent import ACTION_NAMES, QLearningAgent
from rl.core.geometry import world_to_robot
from rl.core.state import NONE, Observation, discretize, encode, next_last_seen, num_states


def observation(record):
    bearing, distance = world_to_robot(record['pose'], record['npc_pose'][:2])
    clear = record['clearances']
    return Observation(record['visible'], bearing if record['visible'] else None,
                       distance if record['visible'] else None,
                       clear['front'], clear['left'], clear['right'])


def inspect(directory):
    report = json.loads((directory/'report.json').read_text())
    cfg = report['config']['environment']
    saved = np.load(directory/'q_table.npy', allow_pickle=False)
    agent = QLearningAgent(num_states(cfg), cfg['alpha'], cfg['gamma'], np.random.default_rng(cfg['seed']))
    seen, pairs, states = set(), set(), {}
    state = None
    remembered = NONE
    with (directory/'trace.jsonl').open() as stream:
        for line in stream:
            record = json.loads(line)
            if record.get('event') == 'reset':
                remembered = NONE
                state = discretize(observation(record), remembered, cfg)
                continue
            assert state is not None
            index = encode(state, cfg)
            seen.add(index)
            pairs.add((index, record['action']))
            states[index] = state
            remembered = next_last_seen(state, remembered)
            new_state = discretize(observation(record), remembered, cfg)
            agent.update(index, record['action'], record['reward'], encode(new_state, cfg), record['done'])
            state = new_state
    error = float(np.max(np.abs(saved-agent.q)))
    assert np.allclose(saved, agent.q, atol=1e-9, rtol=1e-9), (directory.name, error)
    visited = sorted(seen)
    tied = [i for i in visited if np.count_nonzero(saved[i] == saved[i].max()) > 1]
    result = {'run':directory.name, 'episodes':len(report['episodes']), 'updates':agent.updates,
              'visited_decision_states':len(seen), 'state_coverage_percent':len(seen)/num_states(cfg)*100,
              'updated_state_action_pairs':len(pairs), 'nonzero_q_cells':int(np.count_nonzero(saved)),
              'all_zero_rows':int(np.count_nonzero(np.all(saved == 0, axis=1))),
              'visited_rows_with_greedy_ties':len(tied), 'max_abs_replay_error':error,
              'q_min':float(saved.min()), 'q_max':float(saved.max())}
    # Choose actual visited examples with a distinct greedy action, without
    # presenting one row as a policy-wide behavior guarantee.
    examples = []
    for visible in [1, 0]:
        candidates = [i for i in visited if states[i][0] == visible
                      and np.count_nonzero(saved[i] == saved[i].max()) == 1]
        candidates.sort(key=lambda i:float(np.ptp(saved[i])), reverse=True)
        if candidates:
            index = candidates[0]
            examples.append({'state_index':index, 'state':states[index], 'q_values':saved[index].tolist(),
                             'greedy_action':ACTION_NAMES[int(saved[index].argmax())]})
    result['examples'] = examples
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs', type=Path, default=Path('docs/final/original_runs'))
    p.add_argument('--output', type=Path, default=Path('docs/final/q_table_inspection.json'))
    args = p.parse_args()
    rows = [inspect(directory) for directory in sorted(args.runs.glob('train_*')) if directory.is_dir()]
    assert len(rows) == 6
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'inspection':'offline replay of original transitions', 'runs':rows},indent=2)+'\n',encoding='utf-8')
    with args.output.with_suffix('.csv').open('w',newline='',encoding='utf-8') as stream:
        fields = [key for key in rows[0] if key != 'examples']
        writer = csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows({key:value for key,value in row.items() if key != 'examples'} for row in rows)
    for row in rows:
        print(row['run'], 'visited states',row['visited_decision_states'], 'updates',row['updates'],
              'nonzero cells',row['nonzero_q_cells'], 'replay error',row['max_abs_replay_error'])


if __name__ == '__main__':
    main()
