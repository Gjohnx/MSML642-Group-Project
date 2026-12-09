"""Create the team's IEEE-style final report from verified project evidence."""

from pathlib import Path
import csv
import json
import shutil

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'final'
FIG = OUT / 'figures'
COMMIT = 'ccf7e8e675d577dbd6c7f590db934c7033e72f69'
SUBMISSION_TAG = 'msml642-final-2026-12-09'

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.5), Inches(11)
section.top_margin = Inches(0.75)
section.bottom_margin = Inches(1.0)
section.left_margin = section.right_margin = Inches(0.625)
section.header_distance = section.footer_distance = Inches(0.3)

for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Caption']:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    for attr in ['asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme']:
        style.element.get_or_add_rPr().rFonts.attrib.pop(qn('w:' + attr), None)
normal = doc.styles['Normal']
normal.font.size = Pt(10)
normal.paragraph_format.line_spacing = 1.0
normal.paragraph_format.space_after = Pt(3)
normal.paragraph_format.first_line_indent = Inches(0.14)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.widow_control = True
for name in ['Heading 1', 'Heading 2']:
    s = doc.styles[name]
    s.font.size = Pt(10)
    s.font.bold = name == 'Heading 1'
    s.font.italic = name == 'Heading 2'
    s.paragraph_format.first_line_indent = Inches(0)
    s.paragraph_format.space_before = Pt(9 if name == 'Heading 1' else 6)
    s.paragraph_format.space_after = Pt(4)
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if name == 'Heading 1' else WD_ALIGN_PARAGRAPH.LEFT
doc.styles['Caption'].font.size = Pt(8)
doc.styles['Caption'].font.italic = False
doc.styles['Caption'].font.bold = False
doc.styles['Caption'].paragraph_format.first_line_indent = Inches(0)
doc.styles['Caption'].paragraph_format.space_after = Pt(6)

def para(text, boldlead=None):
    p = doc.add_paragraph()
    if boldlead:
        p.add_run(boldlead).bold = True
    p.add_run(text)
    return p

def heading(text):
    return doc.add_paragraph(text, 'Heading 1')

def sub(text):
    return doc.add_paragraph(text, 'Heading 2')

def caption(text):
    p = doc.add_paragraph(text, 'Caption')
    return p

def figure(name, text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / name), width=Inches(3.5))
    caption(text)

def table(headers, rows, widths, title):
    p = caption(title)
    p.paragraph_format.keep_with_next = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    tPr = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for side in ['top', 'bottom', 'insideH']:
        el = OxmlElement('w:' + side)
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), '4')
        el.set(qn('w:color'), '808080')
        borders.append(el)
    tPr.append(borders)
    for c, width in zip(t.columns, widths): c.width = Inches(width)
    for cell, value in zip(t.rows[0].cells, headers): cell.text = value
    repeat = OxmlElement('w:tblHeader')
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for values in rows:
        for cell, value in zip(t.add_row().cells, values): cell.text = str(value)
    for i, row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for j, cell in enumerate(row.cells):
            cell.width = Inches(widths[j])
            for p in cell.paragraphs:
                p.paragraph_format.first_line_indent = Inches(0)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.keep_with_next = i < len(t.rows) - 1
                for r in p.runs:
                    r.font.name = 'Times New Roman'
                    r.font.size = Pt(8)
                    r.bold = i == 0
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t

# One full-width title block followed by a conventional two-column body.
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = Inches(0)
p.paragraph_format.space_after = Pt(8)
r = p.add_run('Interactive Robotic Search and Tracking\nUsing Q-Learning in Gazebo')
r.font.size = Pt(22)
p = doc.add_paragraph('Jianjiong Xiang and Linfeng Cheng')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = Inches(0)
p.paragraph_format.space_after = Pt(3)
p = doc.add_paragraph('MSML642 Final Project, University of Maryland, College Park')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = Inches(0)
p.paragraph_format.space_after = Pt(4)
p = doc.add_paragraph('Public GitHub repository: https://github.com/Gjohnx/MSML642-Group-Project')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = Inches(0)
for r in p.runs: r.font.size = Pt(9)

body = doc.add_section(WD_SECTION_START.CONTINUOUS)
cols = body._sectPr.xpath('./w:cols')[0]
cols.set(qn('w:num'), '2')
cols.set(qn('w:space'), '180')

para('We built an interactive robot search-and-tracking task in a 16 by 12 m indoor Gazebo environment. A user starts pursuit with a Chase control, while Stop and Reset keep episodes repeatable. The robot uses local lidar readings and a limited-range target detector. We compare tabular Q-learning, two reward ablations, random actions, and a rule-based tracker. In a two-seed evaluation, full rewards produced 6 captures in 12 episodes, compared with 4 for the rule-based tracker and 3 for random actions. The rule-based tracker was faster in successful episodes, taking 10.32 simulation seconds compared with 16.85 for full rewards. A selected rule-based demonstration also shows a turn through a doorway followed by capture. These results support a working interactive prototype and an initial policy comparison. The small evaluation budget and shared search and safety routines limit what we can conclude about the learned policy alone.', 'Abstract—')
para('Mobile robotics, Q-learning, Gazebo, ROS 2, target tracking, interactive simulation.', 'Index Terms—')


SUBMISSION_TAG = 'msml642-final-2026-12-09'
details = json.loads((OUT/'report_details.json').read_text())['policies']
inspection = json.loads((OUT/'q_table_inspection.json').read_text())['runs']
keys = ['full','no_exploration','no_rediscovery','random','rule']
names = ['Full rewards','No exploration','No rediscovery','Random','Rule based']

def stat(key, metric, scale=1, digits=2):
    entry = details[key]['metrics'][metric]
    if entry['mean'] is None:
        return 'N/A'
    value = f"{entry['mean']*scale:.{digits}f}"
    if entry['defined_seeds'] == 1:
        return value + '*'
    return value + ' ± ' + f"{entry['population_std']*scale:.{digits}f}"

def code(text):
    p = para(text)
    p.paragraph_format.first_line_indent = Inches(0)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in p.runs: run.font.size = Pt(8)
    return p

def wide_figure(name, text):
    full = doc.add_section(WD_SECTION_START.CONTINUOUS)
    full._sectPr.xpath('./w:cols')[0].set(qn('w:num'),'1')
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG/name),width=Inches(7.25))
    caption(text)
    resumed = doc.add_section(WD_SECTION_START.CONTINUOUS)
    resumed._sectPr.xpath('./w:cols')[0].set(qn('w:num'),'2')
    resumed._sectPr.xpath('./w:cols')[0].set(qn('w:space'),'180')

def equation(prefix, suffix, subscript=None):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    math_para = OxmlElement('m:oMathPara')
    math = OxmlElement('m:oMath')
    def run(parent,text):
        r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);parent.append(r)
    run(math,prefix)
    if subscript:
        s=OxmlElement('m:sSub');e=OxmlElement('m:e');run(e,'max');sub_e=OxmlElement('m:sub');run(sub_e,subscript)
        s.append(e);s.append(sub_e);math.append(s)
    run(math,suffix)
    math_para.append(math);p._p.append(math_para)

heading('I. INTRODUCTION')
para('Searching for a moving target combines two different problems. Before detection, the robot must explore with incomplete information. After detection, it must steer toward a target that can disappear behind a partition or leave its field of view. A controller that follows a visible target well can still fail because it never finds that target. This distinction motivated our indoor search-and-tracking task.')
para('We built the project as an interactive chase experience. A blue differential-drive robot searches for a patrolling orange/red NPC. A person decides when pursuit starts and can stop or reset the scene. The intended completion criterion is a repeatable, understandable interaction and a measured policy comparison. We did not define project completion as capturing the NPC in every possible run.')
para('Our questions are: (1) can the integrated environment support controlled exploration, pursuit and repeated resets; (2) how does a small tabular Q-learner compare with random actions and a hand-written tracker under the same observations and intervention routines; and (3) what changes when the new-region or rediscovery reward is removed? Capture frequency, detection and capture time, collisions and assistance counters measure different parts of these questions.')
para('The proposal suggested applications such as a toy chasing another moving toy, a bounded police-and-thief game, indoor search and target following. These scenarios motivate the user-controlled chase and reacquisition behavior. All experiments here are simulated. The implemented NPC follows a fixed patrol and does not evade the learner.')
para('The project contribution is the Gazebo/ROS integration, pursuit interface, local-observation RL task and reproducible comparison [7]. We adapted applicable HW3 code, then added task-specific state, reward, sensing and evaluation logic. The following sections describe both the implemented system and the changes from the original plan.')

heading('II. LITERATURE SURVEY AND METHOD CHOICE')
para('Watkins and Dayan present Q-learning as an off-policy action-value learning method [1]. Sutton and Barto explain temporal-difference updates, epsilon-greedy exploration and policy-gradient alternatives [2]. A table is practical here because we deliberately encode only 1,080 states and four actions. The stored values can be inspected and the logged updates replayed, which we actually do in Section V. This does not remove partial observability: different physical situations can share the same encoded state.')
para('Garaffa et al. survey reinforcement learning for mobile robot exploration, including reward shaping, exploration and training difficulties [3]. Their discussion motivates measuring discovery separately from following a target that is already visible. Our new-region bonus rewards broader coverage, while the rediscovery bonus rewards reacquiring a previously observed target. We compare ablations of both terms rather than assuming that either improves performance.')
para('Lee and Yusuf study deep RL for mobile robot navigation, including DQN and DDQN [4]. Mnih et al. show how a neural action-value function can handle high-dimensional visual input [5]. Those approaches are useful context, but our task uses a small discrete observation vector rather than image input. DQN would add network and optimization choices to a short experiment.')
para('Raj and Kos investigate deep Q-learning for goal-directed mobile robot navigation and obstacle avoidance in an unknown environment [8]. Their study connects navigation rewards and epsilon-greedy learning with a robot control task. Our experiment focuses on finding and reacquiring a moving, scripted NPC with a local detector, and also requires an explicit user-controlled pursuit interface. We do not claim a direct performance comparison with their environment or a new learning algorithm.')
table(['Method considered','Reason for its role'],[
    ['Tabular Q-learning','Chosen: compact discrete state, no network fitting, inspectable values and reusable course learning code.'],
    ['DQN','Considered for larger observations; deferred because network tuning and replay add work beyond the short discrete experiment.'],
    ['Policy-gradient methods','Considered as an alternative to value learning; deferred because the current action/state design makes a small table sufficient to test the question.'],
    ['Rule-based tracker','Implemented baseline: exposes what explicit target-following and local obstacle rules can achieve.'],
    ['Uniform random actions','Implemented baseline: measures the task outcome with no learned action preference.'],
], [1.05,2.45], 'TABLE I. METHOD CHOICE AND BASELINE ROLES')
para('The study therefore asks a limited empirical question about this interface, map and training budget. It does not establish that tabular learning is preferable to deep RL in general. The random and rule-based controllers are evaluation baselines, not alternative NPC behaviors.')

heading('III. METHODOLOGY')
sub('A. World, robots and the NPC controller')
para('Gazebo contains a 16 by 12 m facility with a central corridor and four connected areas. Walls, doorways, a corridor barrier and fixtures such as crates, drums and a workbench participate in physics and lidar sensing (Fig. 1). The blue robot is the learner. The orange/red NPC is another differential-drive robot controlled by a scripted patrol node, not by Q-learning, the random baseline or the rule-based tracking baseline.')
figure('map.png','Fig. 1. Gazebo environment. Doorway gaps, partitions and collidable fixtures create turns and target occlusions within the 16 by 12 m map.')
para('Both NPC routes use a nominal forward speed of 0.15 m/s. The waypoint controller updates at 20 Hz, turns toward the next waypoint with angular velocity clipped to ±0.8 rad/s, moves forward only when heading error is below 0.35 rad, and advances to the next waypoint within 0.16 m. It responds to pause and route/reset commands but does not react to the learner by escaping.')
table(['Route','Waypoint loop (x, y), meters'],[
    ['corridor_loop','(−6.5, −1.6), (5.5, −1.6), (5.5, 1.75), (−6.5, 1.75)'],
    ['workshop_visit','(−1.0, 1.6), (2.9, 1.6), (2.9, 3.4), (1.0, 3.4), (2.9, 3.4), (2.9, 1.6)'],
], [1.02,2.48], 'TABLE II. FIXED NPC PATROL ROUTES')
para('ROS 2 connects Gazebo sensor topics to the Python environment and publishes velocity commands. The container uses Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic, a supported ROS/Gazebo pairing [6]. The scene, topic bridge and routes are provided in sim/room.sdf, sim/bridge.yaml and sim/npc_routes.yaml.')
sub('B. Observations and their numerical encoding')
para('The learner has a 360-degree lidar with 360 horizontal samples and a 6 m maximum range. Its target detector has a separate 4 m range and 90-degree field of view. When the NPC passes these limits and occlusion checks, the environment exposes a visible flag, robot-relative bearing and distance. Otherwise the NPC bearing and distance are absent. Ground-truth poses and static geometry support this simulated sensing interface, reward bookkeeping, resets and capture checks; they are not Q-table inputs.')
table(['Parameter','Implemented value'],[
    ['Obstacle levels','Near: d < 0.4 m; medium: 0.4 ≤ d < 1.0 m; far: d ≥ 1.0 m.'],
    ['Visible NPC distance','Near: d < 1.0 m; medium: 1.0 ≤ d < 2.5 m; far: d ≥ 2.5 m.'],
    ['Visible NPC bearing','Front: |bearing| ≤ 15°; left: > 15°; right: < −15°.'],
    ['Lidar sectors','Front centered at 0° with ±25°; left/right at ±90° with ±30°. Rear supports safety.'],
    ['Target detector','4 m range, ±45° bearing, 0.3 m lidar occlusion margin; static-map visibility check.'],
    ['Reward coverage grid','2 m cells over the 16 by 12 m world, giving an 8 by 6 coarse grid.'],
    ['Demo exploration memory','1 m odometry cells, separate from the 2 m environment-side reward grid.'],
], [1.03,2.47], 'TABLE III. CORE SENSING, BIN AND GRID PARAMETERS')
para('The discrete tuple is (visibility, target direction, target distance, last-seen direction, front obstacle, left obstacle, right obstacle). When the NPC is invisible, direction and distance collapse to one case. The last-seen field has left, front, right and unknown values. Thus the encoder has (1 + 3 × 3) × 3³ × 4 = 1,080 rows. It has no full-map input, current hidden NPC location or absolute pose. The environment-side region reward and the demo’s odometry memory are distinct from this pursuit-policy state.')
sub('C. Actions and Q-learning')
para('The four primitive actions are forward, turn left, turn right and stop. Forward sends 0.35 m/s, turns send ±0.6 rad/s with zero forward velocity, and stop sends zero velocity. Each requests 0.25 simulation seconds. The learner is faster than the 0.15 m/s NPC so it can close a gap after finding it. This advantage does not solve search, turning or occlusion.')
para('The learning rate is α = 0.1 and the discount factor is γ = 0.95. Starting from a zero table, each logged transition uses the one-step Q-learning target [1]:')
equation('y = r + γ ', ' Q(s′, a′)', 'a′')
equation('Q(s, a) ← Q(s, a) + α [y − Q(s, a)]', '')
para('For a terminal transition, y = r. Training is epsilon-greedy, with epsilon decreasing linearly from 1.0 to 0.05 over 15 episodes and remaining at 0.05 afterward. Evaluation uses zero epsilon, with uniform random tie-breaking among maximum-valued actions. A seeded NumPy generator controls these random decisions. Each saved table contains 1,080 × 4 float64 values and has matching configuration/checksum metadata.')
sub('D. Exact definitions of the five learner policies')
para('Full-reward Q-learning uses all reward terms in Table IV. The no-exploration variant disables only the +0.2 first-visit region bonus. The no-rediscovery variant disables only the +2 eligible rediscovery bonus. The three variants share the same state/action encoding, update rule, training budget, detector and support routines. Their learned tables are evaluated separately.')
para('RandomPolicy samples uniformly from {forward, turn left, turn right, stop} at each policy decision, so each has probability 1/4. It does not use the state to select its requested action and has no training stage or learned table. Its final commands can still be replaced by shared lost-target search or suppressed by the safety shield. A capture by this controller stack is not evidence that a learned pursuit rule exists.')
para('RuleBasedTracker is also untrained. It chooses the more open side from the left/right obstacle levels, breaking equal-clearance ties to the left. With a visible NPC on the left or right, it turns in that direction. With the NPC in front, it moves forward if the front is not near, or if the NPC itself is near; otherwise it turns toward the open side. Without a visible NPC, a near front obstacle causes an open-side turn. Otherwise it turns toward a remembered left/right target direction when available, or moves forward. The common search routine normally takes over after a target loss, so these last-seen fallback rules are not always the action that reaches the robot.')
para('Neither RandomPolicy nor RuleBasedTracker controls the NPC. They replace the blue learner’s policy in a comparison against the three learned variants. The methods are implemented in rl/core/baselines.py, while the NPC waypoint controller is sim/npc_patrol.py.')
sub('E. Rewards, interventions and capture')
table(['Event','Reward'],[
    ['First visit to a coarse 2 m region','+0.2, once per region per episode'],
    ['First detection / eligible rediscovery','+5 / +2'],
    ['Consecutive visible approach','clip(dprevious − dcurrent, −1, 1)'],
    ['Lose target / each subsequent lost step','−1 / −0.05'],
    ['Collision / capture / every step','−5 / +30 / −0.02'],
], [1.8,1.7], 'TABLE IV. REWARD TERMS AND ABLATIONS')
para('Rediscovery shaping requires at least five lost steps and allows at most three rewards per episode. Distance shaping requires visibility in consecutive observations. The reset observation can earn the initial region/detection reward, but no arbitrary action receives credit for that initial observation. Region and first-detection bookkeeping prevents repeated payment for the same event.')
para('After a previously seen target disappears, LostTargetSearch can replace the policy action. It scans toward the last-seen side for up to 20 steps, then explores using a 1.0 m front-clearance threshold and open-side turns. The safety layer can suppress unsafe forward movement using the robot width of 0.33 m and clearance margin of 0.12 m. Collision recovery stops, backs up by at most 0.20 m at 0.10 m/s if rear clearance permits, and turns 35 degrees toward an open side. These are interventions around the policy, not additional Q-learning actions.')
para('Capture is an unobstructed robot-to-NPC distance of at most 0.5 m in the static collision map. It does not require that the NPC be inside the front detector at that moment. An episode ends on capture, three separate collisions or the step limit. Separate collision events require contact to clear before another collision is counted. We log policy requests and support interventions so outcomes can be interpreted as those of the complete controller stack.')
sub('F. Control loop and interaction')
figure('architecture.png','Fig. 2. Control loop. Search can replace a requested policy action, and safety/recovery can change the physical command. The next sensor observation closes the loop.')
para('The demo starts with exploration. Pressing Chase switches to pursuit, Stop halts both robots, and Reset starts another episode in exploration mode. Exploration uses local obstacles and odometry-based coverage memory and ignores the NPC as a pursuit objective until Chase. Training and formal evaluation instead start the search-and-pursuit policy automatically after each reset; they do not wait for a Chase button. Target detection and search are still needed when the NPC is hidden. The default demo selects rule-based exploration and tracking. A controller lock prevents training and demo processes from commanding the robot simultaneously. The GUI reports mode, policies, visibility, collisions, action count and simulation time.')

heading('IV. CONTRIBUTIONS, REUSE AND DESIGN CHANGES')
sub('A. Repositories and reused components')
para('The public project repository is Gjohnx/MSML642-Group-Project [7]. Reused components came from our MSML642 HW3 course work. The repository history records their migration in commit 603b740 and later adaptation in ad3e190. Table V identifies the current files and project-specific changes. ROS 2/Gazebo and their bridge packages provide the underlying middleware and simulation dependencies.')
table(['Project files','Reuse and project-specific work'],[
    ['rl/core/geometry.py; behaviors.py','Adapted local coordinate/lidar helpers and navigation/recovery patterns to the pursuit interface and rear-clearance checks.'],
    ['rl/core/agent.py; state.py','Reused/refined tabular action-value and discrete-control structure; added pursuit encoding, hidden-target memory and checkpoint compatibility.'],
    ['rl/core/rewards.py; baselines.py','Task reward bookkeeping, ablation switches and explicit random/rule pursuit baselines.'],
    ['rl/ros/env.py; detector.py','Gazebo reset/step interface, local detector, occlusion/capture checks and intervention reporting.'],
    ['sim/room.sdf; npc_patrol.py; npc_routes.yaml','Custom indoor world, two-robot setup and fixed NPC patrol behavior.'],
    ['sim/gui/; rl/demo.py','Chase/Stop/Reset panel and explore-then-pursue interaction with controller locking.'],
    ['rl/experiment.py; analysis/','Equal-budget suite, saved evidence, plotting, archive checks and offline Q-table inspection.'],
], [1.15,2.35], 'TABLE V. CODE PROVENANCE AND CONCRETE CONTRIBUTIONS')
para('This table describes module-level adaptation and additions, not a claim that every line in those files was newly written. Scene/setup work is recorded in 40ea023, task integration in bea61fe, the Chase GUI in 9d33bbf, interaction/validation in d24a0b4 and suite restart handling in ccf7e8e. These locators make the changes reviewable in the repository history.')
sub('B. Changes from the proposal and early prototype')
table(['Change','Reason and resulting scope'],[
    ['Explicit Chase, Stop and Reset','Added an exploration stage and user control over when pursuit begins; retained the original search-and-track task.'],
    ['NPC and learner speed tuning; final speeds 0.15 and 0.35 m/s','Adjusted speeds to reduce training turnaround. Equal-speed pursuit took longer in early development; the final 0.20 m/s speed advantage lets the learner close the gap after detection. Captures still require search, steering and a clear path.'],
    ['Full 360-degree lidar','Expanded obstacle sensing; the Q-table still uses front/left/right bins and rear rays support safety.'],
    ['20 training episodes per run; 120-step cap','Used a short experiment instead of the 2,000-episode default configuration. This bounds runtime and limits convergence claims.'],
    ['Rediscovery reward restrictions','Required five lost steps and capped paid rediscoveries at three to limit rapid visibility-bonus cycling.'],
    ['Separate 800-step video demonstration','Allowed the selected turning interaction to finish. It is excluded from the 120-step RL comparison.'],
], [1.15,2.35], 'TABLE VI. EXPLICIT DESIGN AND EXPERIMENT CHANGES')
para('The final map remains the 16 by 12 m facility; we did not invoke the proposal’s smaller-map fallback. Optional tracking pretraining is implemented, but the reported suite does not use it. The active-escape and multi-agent extensions remain future work. Increasing time may allow more capture attempts, but our results do not establish eventual capture with probability one.')
sub('C. Team responsibilities')
para('Jianjiong Xiang was responsible for the HW3 migration and RL method implementation, including state/reward and baseline refinements, training/evaluation tooling and experimental result collection. Linfeng Cheng was responsible for the Gazebo/ROS environment and Docker setup, interactive controls, Demo recording and presentation, and participated in validation and report preparation. Integration testing and report review were shared.')

heading('V. EXPERIMENTS, RESULTS AND INSPECTION')
sub('A. Experimental protocol and counting units')
table(['Quantity','Meaning and value'],[
    ['Train per variant/seed','20 episodes, epsilon 1.0 to 0.05 over 15 episodes; no resumed table or tracking pretraining.'],
    ['Total training','3 learned variants × 2 seeds × 20 = 120 episodes, stored in six training runs.'],
    ['Evaluate per policy/seed','6 episodes; all 5 policies × 2 seeds × 6 = 60 evaluation episodes.'],
    ['Per-episode action cap','120 control steps in both training and evaluation. This is not 120 training episodes for each model.'],
    ['Recorded rule demo','Separate 800-step cap; one selected run captured after 122 steps: 9 exploration + 113 pursuit.'],
], [1.05,2.45], 'TABLE VII. EPISODES, ACTION STEPS AND DEMO COUNTS')
para('Seeds are 0 and 1. The three learner spawns are (0, 0, 0), (−3, −1.5, 0) and (1, 1.5, 3.14159), where yaw is in radians. Evaluation pairs these with both NPC routes once per seed. The two untrained baselines have no 20-episode learning stage. All evaluations share the detector, action definitions, search, safety and recovery configuration.')
para('The nominal action-duration budget is 120 × 0.25 = 30 simulation seconds. It is a step limit, not a strict elapsed-time timeout. Sensor synchronization and recovery add time: many 120-step episodes took about 37 s, and the one evaluation with a collision took 38.62 s. We use measured simulation time from each reset, not wall-clock recording duration, for the timing metrics.')
para('The 16 archived runs contain 120 training and 60 evaluation episodes. report.json, episodes.csv, trace.jsonl, config.yaml and rewards.yaml are retained for each run, with q_table.npy and matching metadata for all six training runs. The archived summaries and figures have been independently reconstructed from those original records.')
sub('B. Metric definitions and uncertainty')
para('Capture rate is the fraction of evaluation episodes meeting the proximity/visibility-map condition. Detection rate is the fraction with at least one front-detector observation. First-detection time is conditional on detection; capture time is conditional on capture. Failed episodes do not contribute an artificial time value. The main means average the two seed-level summaries, so conditional capture time is not necessarily the pooled mean of all successful episodes.')
para('For each seed, rediscovery rate is the number of invisible-to-visible reacquisitions after first detection divided by target-loss events. It counts brief reacquisitions, while reward eligibility separately requires at least five lost steps. A seed with zero losses has an undefined ratio. We average only defined ratios and report the number of contributing seeds. N/A therefore means no defined ratio, not a 0% recovery rate.')
para('Collision counts are separate contact events. Shield and shared-search percentages first form a fraction of steps per episode and then average episodes and seeds. Their counters can overlap. Recovery events are reported per episode and as totals. Mean episode return includes each policy’s reward definition; cross-ablation return differences are not a common task-performance measure. Tables VIII–X report population standard deviation across the two seeds, not a confidence interval over episodes.')
sub('C. Training behavior')
figure('learning_curves.png','Fig. 3. Five-episode moving averages during training. Lines are means across two seeds and bands are the range, not confidence intervals. Return definitions differ across reward ablations.')
para('Training remains variable after only 20 episodes. The no-rediscovery variant sometimes has a higher recent training capture rate, while full rewards has the largest evaluation capture count. A final moving-average point is not a stable ranking or evidence of convergence. The direct Q-table coverage check below provides another way to see the limited training exposure.')
sub('D. Complete evaluation results')
rows=[]
for key,name in zip(keys,names):
    t=details[key]['totals']
    rows.append([name,f"{t['captures']}/12",stat(key,'capture_rate',100,1),stat(key,'mean_sim_s_to_capture')])
table(['Policy','Count','Capture %','Capture s'],rows,[1.0,.45,.95,1.1], 'TABLE VIII. CAPTURE OUTCOMES (MEAN ± SEED SD)')
rows=[]
for key,name in zip(keys,names):
    t=details[key]['totals']
    rows.append([name,f"{t['detected_episodes']}/12",stat(key,'mean_sim_s_to_first_detection'),stat(key,'rediscovery_rate',100,1)])
table(['Policy','Seen','Detect s','Rediscovery %'],rows,[.95,.55,.95,1.05], 'TABLE IX. DETECTION AND REDISCOVERY (MEAN ± SEED SD)')
para('The full-reward rediscovery entry has an asterisk because only seed 1 has loss events: 90.91% from 20 reacquisitions and 22 losses. Its displayed seed spread is therefore not estimable. The rule-based tracker has zero losses in both seeds, so its rediscovery rate is N/A. The other rediscovery percentages average both seed-specific ratios rather than pooling their event counts.')
rows=[]
for key,name in zip(keys,names):
    t=details[key]['totals']
    rows.append([name,str(t['collisions']),stat(key,'mean_collisions',1,3),stat(key,'mean_return')])
table(['Policy','Total hits','Hits/episode','Return'],rows,[.95,.5,.95,1.1], 'TABLE X. COLLISIONS AND ALL POLICY RETURNS')
rows=[]
for key,name in zip(keys,names):
    t=details[key]['totals']
    rows.append([name,stat(key,'mean_shielded_rate',100,2),stat(key,'mean_search_override_rate',100,2),str(t['recovery_events'])])
table(['Policy','Shield %','Search %','Recoveries'],rows,[.95,.85,.85,.85], 'TABLE XI. SUPPORT INTERVENTIONS AND TOTAL RECOVERIES')
para('Recovery totals in Table XI are 0, 0, 1, 0 and 0; dividing by 12 gives the corresponding mean recoveries per episode. The no-rediscovery result is 0.083 ± 0.083 across seeds. The remaining policies have zero in both seeds. This accounts for the recovery metric without treating an intervention as an extra policy action.')
wide_figure('capture_comparison_large.png','Fig. 4. Enlarged main evaluation comparison, spanning both columns. Capture counts use all 12 episodes per policy; time bars use successful episodes only. Exact values and seed spreads are in Table VIII.')
para('Full rewards captured 6/12, compared with 4/12 without the exploration bonus, 5/12 without rediscovery, 3/12 for random and 4/12 for rule based. The rule-based tracker was faster on successes, 10.32 s versus 16.85 s for full rewards. Exploration and rediscovery bonuses may encourage search or reacquisition rather than the shortest route to capture. The full-reward mean also includes a different set of successful episodes, including three corridor captures versus none for rule based. These are plausible explanations for the longer conditional capture time, not evidence that the bonuses caused it. Full rewards was not slower than every variant: no rediscovery averaged 17.94 s. With two seeds, capture frequency and successful-run speed remain separate preliminary results.')
para('All strategies except no rediscovery recorded zero collisions; that variant had one collision and one recovery across 12 episodes. The common support stack contributes to these low counts. Random and rule-based returns are 6.88 ± 2.26 and 10.96 ± 0.04, respectively. Returns under the two ablated reward definitions should not be read as directly comparable to the full score.')
sub('E. Observed failure cases and capture interpretation')
table(['Policy','Workshop','Corridor'],[[name,f"{details[key]['totals']['by_route']['workshop_visit']['captures']}/6",f"{details[key]['totals']['by_route']['corridor_loop']['captures']}/6"] for key,name in zip(keys,names)],[1.5,1.,1.], 'TABLE XII. CAPTURES BY NPC ROUTE ACROSS BOTH SEEDS')
para('The route breakdown exposes a limitation hidden by the overall averages. The rule-based tracker captured 4/6 workshop episodes but 0/6 corridor episodes, and never detected the NPC in any corridor episode. In eval_rule_seed0 episode 3 it used shielding on 83/120 steps, and seed 1 used 85/120 on the same scenario. This is consistent with a local controller failing to search around the corridor geometry; the logs alone do not identify a unique cause.')
para('The learned policy also fails in distinct ways. In eval_full_seed0 episode 1 it never detects the target within 120 steps. In eval_full_seed1 episode 1 it detects at step 2, loses sight once and does not reacquire it, while shared search handles 106/120 steps. In that seed’s episode 4, 17 losses and 17 reacquisitions still end at the step cap without capture. A high rediscovery ratio can therefore coexist with unstable visibility and unsuccessful pursuit.')
para('Three of the 22 captures across all policies occur without any prior front-detector observation: one each for full rewards, no exploration and random. These outcomes satisfy the implemented unobstructed-distance capture rule, which does not require front visibility, but do not demonstrate deliberate detected-target pursuit. A patrolling NPC can create an incidental close encounter. We retain those events in the reported metric and propose an additional active-pursuit measure for future experiments instead of changing the success definition after observing the results.')
sub('F. Actual Q-table inspection and replay')
rows=[]
for r in inspection:
    label=r['run'].replace('train_','').replace('no_exploration','No explor.').replace('no_rediscovery','No redisc.').replace('full','Full').replace('_seed',' s')
    rows.append([label,str(r['visited_decision_states']),f"{r['state_coverage_percent']:.2f}",str(r['nonzero_q_cells']),str(r['updates'])])
table(['Model','Rows seen','Seen %','Q cells','Updates'],rows,[1.05,.55,.55,.65,.7], 'TABLE XIII. INSPECTED STATE COVERAGE AND Q UPDATES')
para('We inspected the saved values rather than relying only on the convenience of a table. Each model visited 66–97 decision-state rows, or 6.11–8.98% of the 1,080-row encoding. This fraction describes the encoding, not the unknown number of physically reachable states. Between 983 and 1,014 rows remain entirely zero. Zero rows produce random greedy ties, so evaluation does not imply a meaningful learned preference in every encoded situation.')
para('We reconstructed relative observations and last-seen memory from the original training traces and replayed all 11,996 logged Q updates using α = 0.1, γ = 0.95 and terminal handling from the implementation. All six replayed tables exactly match their saved arrays, with maximum absolute difference 0. This is an offline check of the recorded learning updates, not fresh training, a new rollout or proof of policy optimality.')
examples=[('Full s0',inspection[0]['examples'][1]),('Full s1',inspection[1]['examples'][1]),('No explor. s0',inspection[2]['examples'][0])]
table(['Model','ID','F','L','R','Stop'],[[label,str(e['state_index']),*[f'{v:.3f}' for v in e['q_values']]] for label,e in examples],[1.0,.35,.53,.54,.54,.54], 'TABLE XIV. EXAMPLES OF ACTUAL SAVED Q VALUES')
para('Row 107 is an invisible-target state with unknown last-seen direction and far front/left/right obstacle bins. Full rewards seed 0 favors right (1.107), while seed 1 favors left (0.940). Thus the same broad search state has seed-dependent preferences. In no-exploration seed 0, row 533 describes a visible near target in front, last seen in front, with far front/left and medium right clearance. Stop has value 5.640, above forward at 0.022. The stored table is therefore not a universal “always drive toward the NPC” rule. Moving-target encounters, state aliasing and the short training history can matter; this isolated row does not establish their causal contribution.')
sub('G. Separate recorded interaction')
para('The video is an interface/steering demonstration with rule-based exploration and rule-based pursuit, not a Q-learning training run. It uses the selected spawn (−6.6, 1.6, 0), workshop_visit and an 800-step cap. The captured run takes 122 control steps: 9 exploration and 113 pursuit. This separate run contributes no training or evaluation episodes to the formal suite. Its 800-step cap differs from the suite’s 120-step-per-episode limit.')
wide_figure('turn_sequence_large.png','Fig. 5. Enlarged recorded interaction, spanning both columns: (A) the orange NPC turns toward the doorway; (B) the blue learner adjusts its heading; (C) the learner follows through the doorway. The rule-based demo uses an 800-step cap, separate from the 120-step RL suite.')
para('The learner changes heading by about 77.8 degrees and finishes at a 0.494 m gap, with zero reported collisions and no recovery events. The 45 s clip skips part of the approach. The control requests use the same public ROS topics as the GUI. The trace and exact launch arguments are archived in docs/final/demo_evidence. This selected success supports an interaction demonstration and does not estimate overall reliability.')

heading('VI. CODE SUBMISSION AND REPRODUCIBILITY')
para('Public GitHub repository: https://github.com/Gjohnx/MSML642-Group-Project. Final report/artifact release tag: ' + SUBMISSION_TAG + '. Setup and reproduction instructions: docs/final/README.md. These three items identify the public grading package. The implementation base inspected for this report is ' + COMMIT + '.').alignment=WD_ALIGN_PARAGRAPH.LEFT
para('Clone the tagged version rather than relying on the default branch while the report PR remains open. The package contains all source/configuration files, Docker/Compose setup, the 16 original run directories and six trained Q-table/metadata pairs. No external dataset or pretrained neural model is required. Docker specifies Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic; the separate analysis dependency file records versions used to regenerate the report figures.')
code('git clone --branch '+SUBMISSION_TAG+' \\\nhttps://github.com/Gjohnx/MSML642-Group-Project.git\ncd MSML642-Group-Project\ndocker compose --profile demo up -d --build')
para('Open the noVNC GUI at http://127.0.0.1:6080/vnc.html?autoconnect=true&resize=scale. Stop the demo controller before training or evaluation. Run the following module inside the sim container after sourcing /opt/ros/jazzy/setup.bash; the guide gives exact Docker wrappers and saved-table evaluation commands:')
code('python3 -m rl.experiment --seeds 0 1 \\\n--episodes 20 --eval-episodes 6 \\\n--max-steps 120 --tracking-episodes 0 \\\n--ablations --output experiments/final_reproduction')
para('For offline reconstruction, analysis.verify_final_archive checks original hashes, episode/report consistency and table metadata. analysis.report_details regenerates the full metric tables and case evidence, and analysis.inspect_q_tables repeats the Q-value/coverage inspection and update replay. analysis.plot_results reconstructs original learning curves and comparisons; analysis.final_report generates the readable report figures. The new commands do not fabricate original reports or modify trained tables.')
para('The selected video setup is also reproducible: after stopping the default demo, run rl.demo with --interactive --explore-table rule --chase-table rule --spawn -6.6 1.6 0 --route workshop_visit --max-steps 800, then operate Chase/Stop/Reset. The guide includes the recorded control script. Exact wall-clock behavior can differ across machines, so this reproduces the setup rather than promising identical video frames.')
para('The original archive did not record a source commit, historical image digest or resolved apt versions. Configurations, checkpoint compatibility and exact update replay establish consistency with the inspected learning implementation, but cannot retroactively identify every historical runtime component. We provide the frozen code/artifact tag and keep this limitation explicit. No fresh full Gazebo suite was run as part of the offline archive review. Future experiments should record the code hash, image digest and software versions at launch.')

heading('VII. CONCLUSION AND FUTURE WORK')
para('The project delivers a controllable Gazebo search-and-tracking experience and a short, reproducible baseline comparison. Full rewards has the largest capture count in this sample; the rule-based tracker is faster when successful. Per-route failures, helper usage, sparse Q-table coverage and captures without front detection show why those aggregate numbers do not establish a universally successful pursuit policy. The 122-step recorded rule demo and the 120-step formal experiment are separate settings.')
para('The next evaluation should use more seeds, longer training, held-out learner starts and runs with shared search disabled. It should report active pursuit separately from incidental proximity capture and measure target-visible duration or sustained tracking, in addition to rediscovery events. Repeated resets, doorway occlusions and corridor search failures deserve targeted tests. These experiments are proposed, not completed results.')
para('The proposal’s longer-term extensions are to let the NPC actively escape using rules, and later train both pursuer and evader with multi-agent reinforcement learning. A physical interactive toy or indoor following application would additionally need real sensing and hardware testing. The current simulated detector, local state and fixed-route NPC provide a course-project platform for exploring those directions, not a validated deployed system.')

heading('REFERENCES')
refs=[
    '[1] C. J. C. H. Watkins and P. Dayan, “Q-learning,” Machine Learning, vol. 8, nos. 3–4, pp. 279–292, 1992. doi: 10.1007/BF00992698.',
    '[2] R. S. Sutton and A. G. Barto, Reinforcement Learning: An Introduction, 2nd ed. MIT Press, 2018. https://mitpress.mit.edu/9780262039246/reinforcement-learning/',
    '[3] L. C. Garaffa, M. Basso, A. A. Konzen, and E. P. de Freitas, “Reinforcement Learning for Mobile Robotics Exploration: A Survey,” IEEE Trans. Neural Netw. Learn. Syst., vol. 34, no. 8, pp. 3796–3810, 2023. doi: 10.1109/TNNLS.2021.3124466.',
    '[4] M.-F. R. Lee and S. H. Yusuf, “Mobile Robot Navigation Using Deep Reinforcement Learning,” Processes, vol. 10, no. 12, art. 2748, 2022. doi: 10.3390/pr10122748.',
    '[5] V. Mnih et al., “Human-level control through deep reinforcement learning,” Nature, vol. 518, pp. 529–533, 2015. doi: 10.1038/nature14236.',
    '[6] Gazebo, “Installing Gazebo with ROS,” Gazebo Harmonic documentation. https://gazebosim.org/docs/harmonic/ros_installation/',
    '[7] J. Xiang and L. Cheng, “MSML642-Group-Project,” source repository, inspected implementation revision ccf7e8e. https://github.com/Gjohnx/MSML642-Group-Project/tree/'+COMMIT,
    '[8] R. Raj and A. Kos, “Intelligent mobile robot navigation in unknown and complex environment using reinforcement learning technique,” Scientific Reports, vol. 14, art. 22852, 2024. doi: 10.1038/s41598-024-72857-3.',
]
for text in refs:
    p=para(text);p.paragraph_format.first_line_indent=Inches(-.15);p.paragraph_format.left_indent=Inches(.15)
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    for r in p.runs:r.font.size=Pt(8)
end=doc.add_section(WD_SECTION_START.CONTINUOUS)
end._sectPr.xpath('./w:cols')[0].set(qn('w:num'),'1')
doc.core_properties.title='Interactive Robotic Search and Tracking Using Q-Learning in Gazebo'
doc.core_properties.author='Jianjiong Xiang and Linfeng Cheng'
doc.core_properties.subject='MSML642 final project report'
doc.save(OUT/'MSML642_Final_Report.docx')
print('Revised report:',OUT/'MSML642_Final_Report.docx')
print('Body words:',sum(len(p.text.split()) for p in doc.paragraphs))
