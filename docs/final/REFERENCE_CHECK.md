# Reference verification for the revised report

All eight cited items were checked for existence and for the limited claims
actually made in the report. No fabricated reference was identified. This is a
check of bibliographic identity and citation scope, not an endorsement of every
claim made by the cited authors.

| Ref. | Verified identity and evidence | Claim supported in this report |
| --- | --- | --- |
| 1 | C. J. C. H. Watkins and P. Dayan, *Q-learning*, Machine Learning 8(3-4), 279-292, 1992. [Author-hosted original paper](https://www.gatsby.ucl.ac.uk/~dayan/papers/cjch.pdf), [DOI](https://doi.org/10.1007/BF00992698). Author names, year, volume, issue and pages match Crossref's publisher-deposited record. | Incremental action-value learning and the standard update. No claim that our partially observed task satisfies the convergence theorem. |
| 2 | R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, second edition, MIT Press, 2018. [Publisher record](https://mitpress.mit.edu/9780262039246/reinforcement-learning/), ISBN 9780262039246. | Tabular/TD learning, exploration and policy-gradient alternatives. The publisher's contents description explicitly includes tabular methods, off-policy learning and policy-gradient methods. |
| 3 | L. C. Garaffa, M. Basso, A. A. Konzen and E. P. de Freitas, *Reinforcement Learning for Mobile Robotics Exploration: A Survey*, IEEE TNNLS 34(8), 3796-3810, 2023. [DOI](https://doi.org/10.1109/TNNLS.2021.3124466), [original published paper copy](https://csc.csudh.edu/btang/seminar/multiagent/robot_rl.pdf). | Exploration, reward shaping and training difficulties. Original first page/abstract and publisher-deposited Crossref metadata checked. |
| 4 | M.-F. R. Lee and S. H. Yusuf, *Mobile Robot Navigation Using Deep Reinforcement Learning*, Processes 10(12), article 2748, 2022. [Publisher article](https://www.mdpi.com/2227-9717/10/12/2748), [DOI](https://doi.org/10.3390/pr10122748). | DQN/DDQN navigation experiments and the contrast with our compact discrete observation. No cross-environment numerical superiority claim is made. |
| 5 | V. Mnih et al., *Human-level control through deep reinforcement learning*, Nature 518, 529-533, 2015. [DOI](https://doi.org/10.1038/nature14236), [original DeepMind-hosted paper](https://storage.googleapis.com/deepmind-media/dqn/DQNNaturePaper.pdf). Metadata and original paper checked. | DQN approximates action values from high-dimensional visual inputs. It is background, not a robot-tracking result or one of our implemented baselines. |
| 6 | Gazebo, *Installing Gazebo with ROS*, Harmonic documentation. [Official version compatibility table](https://gazebosim.org/docs/harmonic/ros_installation/). | Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic form a supported combination. The report does not call this the newest available distribution. |
| 7 | J. Xiang and L. Cheng, *MSML642-Group-Project*, code repository. [Inspected implementation commit](https://github.com/Gjohnx/MSML642-Group-Project/tree/ccf7e8e675d577dbd6c7f590db934c7033e72f69). The commit and development history were checked through Git/GitHub. | This team's implementation, migration commits and source files. This is a software reference, not a peer-reviewed publication. |
| 8 | R. Raj and A. Kos, *Intelligent mobile robot navigation in unknown and complex environment using reinforcement learning technique*, Scientific Reports 14, article 22852, 2024. [Publisher article](https://www.nature.com/articles/s41598-024-72857-3), [DOI](https://doi.org/10.1038/s41598-024-72857-3). The publisher abstract and publisher-deposited Crossref record agree. | Deep Q-learning for goal navigation and obstacle avoidance. It is not described as demonstrating our moving-NPC search task. |

## Corrections and clarifications

- Restored Raj and Kos, which appeared in the proposal but was missing from the
  first report draft.
- Added the canonical Watkins/Dayan DOI and issue range.
- Garaffa et al. appeared online in 2021 and in the final August 2023 issue.
  The 2023 volume/issue citation is correct even though the DOI contains 2021.
- The IEEE landing page presented an automated-access challenge. Its metadata
  was checked against Crossref and the actual published PDF instead of treating
  that challenge as evidence that the article does not exist.
- Several Nature URLs intermittently failed through the reader. The DQN paper
  was read from DeepMind's original PDF; Raj/Kos was checked against its
  publisher abstract and matching Crossref DOI metadata.
- Every reference number occurs in the revised body, and every body reference
  number has an entry in the bibliography. No references were added merely to
  inflate the bibliography.
