# Coverage of final report feedback

| Feedback | Revised report location and evidence |
| --- | --- |
| Random and rule-based baselines not defined | Section III-D specifies uniform action probabilities, the rule branches and how shared interventions affect both baselines. |
| NPC behavior unclear | Section III-A and Table II define the separate fixed-waypoint NPC controller and both patrol routes. |
| Missing distances, bearings, obstacle bins and grid sizes | Table III gives all thresholds, detector limits, sectors, 2 m reward cells and separate 1 m demo odometry cells. |
| Missing collisions, rediscovery and baseline returns | Tables VIII-XI give every policy's task results, detection/rediscovery, collision totals, returns and helper metrics. Undefined rediscovery stays N/A. |
| Ambiguous experiment sizes | Table VII separates 20 episodes per learned run, 120 total training episodes, 60 evaluations and the 120-step per-episode cap. |
| 122 vs 120 contradiction | Section V-G separates the original 800-step rule demo from the formal suite. Its original 122 = 9 exploration + 113 pursuit steps are preserved. |
| No actual Q-table inspection | Section V-F and Tables XIII-XIV give measured coverage, actual Q values, seed-dependent preferences and exact replay of 11,996 updates. See analysis.inspect_q_tables. |
| Missing proposal reference | Section II restores Raj and Kos [8]. REFERENCE_CHECK.md records all eight verification results. |
| Missing applications and future directions | Introduction restores the motivating applications. Section VII discusses held-out/search-disabled tests, active escape, multi-agent learning and physical interaction as future work. |
| Design changes hidden | Table VI lists interface, speed/sensing, budget, shaping and separate-demo changes explicitly. |
| Code reuse too vague | Table V identifies modules, adapted components and task-specific changes, with migration/development commits. |
| Missing personal contributions | Section IV-C states the confirmed Jianjiong/Linfeng responsibilities and shared validation/report work. |
| Figures too small | Main comparison and demonstration are now full-width Figures 4 and 5, with readable labels. Numeric tables provide exact values. |
| Incomplete failure analysis | Section V-E names original run/episode examples and separates incidental proximity captures from detected-target pursuit. |
| Main branch lacks submission files | Clone instructions explicitly select msml642-final-2026-12-09 while PR #1 is open. The v1 tag is retained. |

The revised report preserves the recorded experiment results. The additional
inspection is offline analysis of the existing archive, not a new training run.

Additional clarification: Section III-F distinguishes automatic training/evaluation startup from the demo Chase button. Section V-D discusses possible reasons for conditional capture-time differences without claiming a demonstrated causal reward effect.
