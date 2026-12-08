"""Derive the revised report's full tables and case evidence from archived runs."""
import argparse
import csv
import json
from pathlib import Path
from statistics import fmean, pstdev

POLICIES = ['full', 'no_exploration', 'no_rediscovery', 'random', 'rule']
METRICS = ['capture_rate', 'detection_rate', 'mean_sim_s_to_first_detection',
           'mean_sim_s_to_capture', 'mean_collisions', 'rediscovery_rate',
           'mean_return', 'mean_shielded_rate', 'mean_search_override_rate', 'mean_recovery_events']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('docs/final'))
    args = parser.parse_args()
    all_results = {}
    cases = []
    for policy in POLICIES:
        reports = [json.loads((args.root/'original_runs'/f'eval_{policy}_seed{seed}'/'report.json').read_text())
                   for seed in (0, 1)]
        episodes = [episode for report in reports for episode in report['episodes']]
        metrics = {}
        for metric in METRICS:
            values = [report['summary'][metric] for report in reports if report['summary'][metric] is not None]
            metrics[metric] = {'mean':fmean(values) if values else None,
                               'population_std':pstdev(values) if values else None,
                               'defined_seeds':len(values)}
        totals = {'episodes':len(episodes), 'captures':sum(e['captured'] for e in episodes),
                  'detected_episodes':sum(e['first_detection_step'] is not None for e in episodes),
                  'captured_without_detection':sum(e['captured'] and e['first_detection_step'] is None for e in episodes),
                  'collisions':sum(e['collisions'] for e in episodes),
                  'loss_events':sum(e['losses'] for e in episodes),
                  'rediscoveries':sum(e['rediscoveries'] for e in episodes),
                  'recovery_events':sum(e['recovery_events'] for e in episodes),
                  'capture_counts_by_seed':[sum(e['captured'] for e in report['episodes']) for report in reports],
                  'by_route':{route:{'captures':sum(e['captured'] for e in episodes if e['route']==route),
                                    'detected':sum(e['first_detection_step'] is not None for e in episodes if e['route']==route),
                                    'episodes':sum(e['route']==route for e in episodes)}
                              for route in ('workshop_visit','corridor_loop')}}
        all_results[policy] = {'totals':totals, 'metrics':metrics}
        for seed, report in enumerate(reports):
            for episode in report['episodes']:
                cases.append({'run':f'eval_{policy}_seed{seed}', **episode})
    (args.root/'report_details.json').write_text(json.dumps({'policies':all_results,'episodes':cases},indent=2)+'\n',encoding='utf-8')
    with (args.root/'figures'/'full_evaluation_metrics.csv').open('w',newline='',encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['policy','captures','detected_episodes','total_collisions','total_losses','total_rediscoveries']+
                        [f'{m}_{s}' for m in METRICS for s in ['mean','std','defined_seeds']])
        for policy, result in all_results.items():
            totals=result['totals']
            row=[policy,totals['captures'],totals['detected_episodes'],totals['collisions'],totals['loss_events'],totals['rediscoveries']]
            row += [result['metrics'][m][s] for m in METRICS for s in ['mean','population_std','defined_seeds']]
            writer.writerow(row)
    for policy, result in all_results.items():
        print(policy, result['totals'])


if __name__ == '__main__':
    main()
