"""Explore-then-chase demo.

The robot explores with the explore Q-table until someone clicks the "Chase"
button in Gazebo, then switches to the trained chase Q-table and chases the NPC.

    python3 -m rl.demo --explore-table experiments/explore_seed0/q_table.npy \\
                       --chase-table experiments/stage2_seed0/q_table.npy

The button publishes on /demo/chase. The same signal can be sent from a terminal:

    ros2 topic pub --once /demo/chase std_msgs/msg/String "{data: chase}"

--chase-after N switches automatically after N steps (for headless runs and recordings).
"""

import argparse
import json
import signal
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from rl.core.agent import ACTION_NAMES, QLearningAgent, checkpoint_spec
from rl.core.baselines import RuleBasedTracker
from rl.core.explore import CHASE, EXPLORE, ExploreThenChase, num_explore_states
from rl.core.state import NONE, num_states

# ROS topics of the Gazebo button panel
CHASE_TOPIC = "/demo/chase"
CONTROL_TOPIC = "/demo/control"
MODE_TOPIC = "/demo/mode"
STATUS_TOPIC = "/demo/status"

# Stop and Reset both end the current demo episode
END_COMMANDS = ("stop", "reset")

STATUS_EVERY_STEPS = 10
STATUS_PERIOD_S = 0.5


# runs the demo loop until capture, too many collisions, or the step limit
# chase_requested() returns True once the Chase button has been pressed
# get_odometry returns the robot's (x, y) from wheel odometry
# returns a summary dict, and calls log(dict) once per step if given
# on_mode(mode) is called when the mode changes, on_status(dict) after every step
# command_requested() returns "stop" or "reset" once that button was pressed, else None
def run_demo(
    env,
    controller,
    get_odometry,
    chase_requested,
    max_steps,
    log=None,
    on_mode=None,
    command_requested=None,
    on_status=None,
):
    obs = env.reset()
    controller.reset()
    if on_mode is not None:
        on_mode(EXPLORE)
    x, y = get_odometry()
    controller.observe_odometry(x, y)
    first_obs, info = env.observe()
    clear = info["clearances"]

    steps = 0
    seen_while_exploring = obs.npc_visible
    termination = "step_limit"
    shielded_steps = 0
    recovery_events = 0
    search_steps = 0
    started_sim = info.get("sim_s", 0)
    while steps < max_steps:
        command = latest_command(command_requested)
        if command in END_COMMANDS:
            termination = command
            break
        if controller.mode == EXPLORE and chase_requested():
            controller.request_chase(steps)
            if on_mode is not None:
                on_mode(CHASE)
            print(
                f"[demo] step {steps}: Chase pressed, switching to chase mode",
                flush=True,
            )

        # the lost-target search will choose this step's action instead of the policy
        searching = False
        if controller.mode == CHASE and not obs.npc_visible:
            if controller.last_seen != NONE:
                searching = controller.cfg.get("lost_search_enabled", True)
        action = controller.choose_action(obs, clear)
        obs, info = env.step(action)
        if info.get("shielded", False):
            shielded_steps += 1
        if info.get("recovery_executed", False):
            recovery_events += 1
        x, y = get_odometry()
        controller.observe_odometry(x, y)
        clear = info["clearances"]
        steps += 1
        if searching:
            search_steps += 1
        status = {}
        status["mode"] = controller.mode
        status["visible"] = obs.npc_visible
        status["steps"] = steps
        status["collisions"] = info["collisions"]
        status["sim_elapsed_s"] = info.get("sim_s", 0) - started_sim
        status["shielded_steps"] = shielded_steps
        status["recovery_events"] = recovery_events
        status["search_steps"] = search_steps
        if on_status is not None:
            on_status(status)
        if controller.mode == EXPLORE and obs.npc_visible:
            seen_while_exploring = True

        if log is not None:
            record = {}
            record["step"] = steps
            record["mode"] = controller.mode
            record["action"] = ACTION_NAMES[action]
            record["visible"] = obs.npc_visible
            record["pose"] = info["pose"]
            record["npc_pose"] = info["npc_pose"]
            record["new_collision"] = info["new_collision"]
            for key in status:
                record[key] = status[key]
            log(record)
        if steps % STATUS_EVERY_STEPS == 0:
            print(
                f"[demo] step {steps} mode={controller.mode} "
                f"npc_visible={obs.npc_visible} collisions={info['collisions']}",
                flush=True,
            )

        command = latest_command(command_requested)
        if command in END_COMMANDS:
            termination = command
            break
        # touching the NPC while exploring does not count as a capture
        if info["captured"] and controller.mode == CHASE:
            termination = "capture"
            break
        if info["termination"] == "collisions":
            termination = "collisions"
            break

    env.stop()
    summary = {}
    summary["termination"] = termination
    summary["steps"] = steps
    summary["switch_step"] = controller.switch_step
    summary["chase_steps"] = None
    if controller.switch_step is not None:
        summary["chase_steps"] = steps - controller.switch_step
    summary["npc_seen_while_exploring"] = seen_while_exploring
    summary["explore_cells"] = len(controller.areas.visited)
    summary["shielded_steps"] = shielded_steps
    summary["recovery_events"] = recovery_events
    summary["search_steps"] = search_steps
    summary["shielded_rate"] = 0.0
    summary["search_override_rate"] = 0.0
    if steps:
        summary["shielded_rate"] = shielded_steps / steps
        summary["search_override_rate"] = search_steps / steps
    return summary


# returns the pending Stop/Reset command, or None when there is no command source
def latest_command(command_requested):
    if command_requested is None:
        return None
    return command_requested()


# remembers whether the Chase button was pressed, fed by the ROS subscription
class ChaseButton:
    def __init__(self, chase_after=None):
        self.pressed = False
        self.chase_after = chase_after
        self.checks = 0
        self.command = None
        self.interrupt = None

    # Chase button message from /demo/chase
    def receive(self, msg):
        if msg.data.strip().lower() == "chase":
            self.pressed = True

    # Stop or Reset message from /demo/control, also stops the robot mid-action
    def receive_control(self, msg):
        command = msg.data.strip().lower()
        if command in END_COMMANDS:
            self.command = command
            if self.interrupt is not None:
                self.interrupt()

    # the latest Stop/Reset command, None if none was pressed since the last reset
    def current_command(self):
        return self.command

    def reset(self):
        self.pressed = False
        self.checks = 0
        self.command = None

    # checked once per step by run_demo
    def requested(self):
        self.checks += 1
        if self.chase_after is not None and self.checks > self.chase_after:
            self.pressed = True
        return self.pressed


# writes one JSON line per demo step to trace.jsonl
class TraceWriter:
    def __init__(self, file):
        self.file = file

    # writes one record as a JSON line
    def log(self, record):
        self.file.write(json.dumps(record) + "\n")
        self.file.flush()


# keeps the demo mode and status and publishes them for the Gazebo panel
class DemoStatus:
    def __init__(self, mode_pub, status_pub, String, explore_policy, chase_policy):
        self.mode_pub = mode_pub
        self.status_pub = status_pub
        self.String = String
        self.mode = "idle"
        self.status = {}
        self.status["explore_policy"] = explore_policy
        self.status["chase_policy"] = chase_policy

    # publishes the mode and the status, after changing the mode if one is given
    # the ROS timer calls it without a mode every STATUS_PERIOD_S
    def publish_mode(self, value=None):
        if value is not None:
            self.mode = value
        self.mode_pub.publish(self.String(data=self.mode))
        message = {}
        for key in self.status:
            message[key] = self.status[key]
        message["mode"] = self.mode
        self.status_pub.publish(self.String(data=json.dumps(message)))

    # merges the latest per-step status from run_demo
    def update(self, value):
        for key in value:
            self.status[key] = value[key]

    # clears the per-episode counters before a new episode
    def reset_counts(self):
        self.status["steps"] = 0
        self.status["collisions"] = 0
        self.status["visible"] = False
        self.status["sim_elapsed_s"] = 0


# turns Ctrl-C or a stop signal into the Stop button, so the robot halts cleanly
class ExitHandler:
    def __init__(self, button, String):
        self.button = button
        self.String = String
        self.exiting = False
        self.env = None

    # signal handler for SIGINT and SIGTERM
    def request_exit(self, signum, frame):
        self.exiting = True
        self.button.receive_control(self.String(data="stop"))
        # before the environment exists there is nothing to stop, so exit at once
        if self.env is None:
            raise KeyboardInterrupt


# loads the chase policy: a Q-table path, or "rule" for the rule-based tracker
def load_chase_policy(name, cfg, rng):
    if name == "rule":
        return RuleBasedTracker()
    chase_spec = checkpoint_spec(cfg, "chase")
    agent = QLearningAgent(
        num_states(cfg), cfg["alpha"], cfg["gamma"], rng, metadata=chase_spec
    )
    agent.load(name)
    if agent.q.shape != (num_states(cfg), 4):
        raise ValueError(
            "Chase Q-table shape does not match the chase state configuration"
        )
    return agent


# command line options
def parser():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--config", default="rl/config/qlearning.yaml")
    p.add_argument("--explore-config", default="rl/config/explore.yaml")
    p.add_argument(
        "--explore-table", default="rule", help="explore q_table.npy, or 'rule'"
    )
    p.add_argument("--chase-table", default="rule", help="chase q_table.npy, or 'rule'")
    p.add_argument(
        "--interactive", action="store_true", help="wait for Reset after each episode"
    )
    p.add_argument(
        "--spawn", nargs=3, type=float, default=None, metavar=("X", "Y", "YAW")
    )
    p.add_argument("--route", default=None)
    p.add_argument("--max-steps", type=int, default=None)
    p.add_argument(
        "--chase-after",
        type=int,
        default=None,
        help="press Chase automatically after N steps",
    )
    p.add_argument("--no-lost-search", action="store_true")
    p.add_argument("--output", default=None)
    return p


# loads both Q-tables, starts the ROS node and runs the demo in Gazebo
def run(args):
    cfg = yaml.safe_load(Path(args.config).read_text())
    explore_cfg = yaml.safe_load(Path(args.explore_config).read_text())
    max_steps = args.max_steps
    if max_steps is None:
        max_steps = explore_cfg["demo_max_steps"]
    chase_after_invalid = args.chase_after is not None and args.chase_after < 0
    if max_steps < 1 or chase_after_invalid:
        raise ValueError(
            "max-steps must be positive and chase-after must be non-negative"
        )
    # the environment's own step limit must not end the demo early
    cfg["max_steps"] = max_steps + 1
    cfg["lost_search_enabled"] = not args.no_lost_search
    if args.spawn is not None:
        cfg["spawns"] = [args.spawn]
    if args.route:
        cfg["routes"] = [args.route]

    rng = np.random.default_rng(0)
    count = num_explore_states(cfg, explore_cfg)
    if args.explore_table == "rule":
        explore_agent = RuleBasedTracker()
    else:
        explore_spec = checkpoint_spec(cfg, "explore", explore_cfg)
        explore_agent = QLearningAgent(
            count,
            explore_cfg["alpha"],
            explore_cfg["gamma"],
            rng,
            metadata=explore_spec,
        )
        explore_agent.load(args.explore_table)
    chase_policy = load_chase_policy(args.chase_table, cfg, rng)
    controller = ExploreThenChase(explore_agent, chase_policy, cfg, explore_cfg)

    output = args.output
    if output is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output = f"experiments/{stamp}_demo"
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)

    import rclpy
    from rclpy.node import Node
    from rclpy.signals import SignalHandlerOptions
    from std_msgs.msg import String

    from rl.ros.env import ChaseEnv
    from rl.ros.odometry import OdometryReader

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = Node("explore_then_chase_demo")
    button = ChaseButton(args.chase_after)
    node.create_subscription(String, CHASE_TOPIC, button.receive, 10)
    node.create_subscription(String, CONTROL_TOPIC, button.receive_control, 10)
    mode_pub = node.create_publisher(String, MODE_TOPIC, 10)
    status_pub = node.create_publisher(String, STATUS_TOPIC, 10)
    demo_status = DemoStatus(
        mode_pub, status_pub, String, args.explore_table, args.chase_table
    )
    node.create_timer(STATUS_PERIOD_S, demo_status.publish_mode)

    env = None
    exit_handler = ExitHandler(button, String)
    previous_handlers = {}
    for sig in (signal.SIGINT, signal.SIGTERM):
        previous_handlers[sig] = signal.signal(sig, exit_handler.request_exit)
    started = time.monotonic()
    try:
        odometry = OdometryReader(node)
        env = ChaseEnv(node, cfg)
        exit_handler.env = env
        button.interrupt = env.interrupt
        print(
            f"[demo] exploring; click Chase in Gazebo (or publish on {CHASE_TOPIC})",
            flush=True,
        )
        # in interactive mode each Reset starts a new episode, until the program is stopped
        episode = 0
        while True:
            button.reset()
            demo_status.reset_counts()
            trace_name = "trace.jsonl"
            if episode > 0:
                trace_name = f"trace_{episode:03d}.jsonl"
            with (output / trace_name).open("w") as trace:
                summary = run_demo(
                    env,
                    controller,
                    odometry.xy,
                    button.requested,
                    max_steps,
                    TraceWriter(trace).log,
                    on_mode=demo_status.publish_mode,
                    command_requested=button.current_command,
                    on_status=demo_status.update,
                )
            summary["elapsed_wall_s"] = round(time.monotonic() - started, 3)
            summary_text = json.dumps(summary, indent=1)
            (output / f"summary_{episode:03d}.json").write_text(summary_text)
            (output / "summary.json").write_text(summary_text)
            env.close()
            demo_status.publish_mode(summary["termination"])
            print(summary_text, flush=True)
            if not args.interactive or exit_handler.exiting:
                break
            while button.command != "reset" and not exit_handler.exiting:
                rclpy.spin_once(node, timeout_sec=0.05)
            if exit_handler.exiting:
                break
            episode += 1
    finally:
        demo_status.publish_mode("idle")
        if env is not None:
            env.close()
            rclpy.spin_once(node, timeout_sec=0.05)
        node.destroy_node()
        rclpy.try_shutdown()
        for sig in previous_handlers:
            signal.signal(sig, previous_handlers[sig])


# only one controller may drive the simulation at a time
def main():
    from rl.ros.control_lock import exclusive_control

    args = parser().parse_args()
    with exclusive_control("demo"):
        run(args)


if __name__ == "__main__":
    main()
