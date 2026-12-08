"""Exercise the public demo topics while recording the real Gazebo GUI."""
import json
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

rclpy.init()
node=Node('phase2_recording_controls')
control=node.create_publisher(String,'/demo/control',10)
chase=node.create_publisher(String,'/demo/chase',10)
status={}
events=[]
started=time.monotonic()
root=Path('/project/experiments/phase2_turning')

def update(msg):
    status.update(json.loads(msg.data))

node.create_subscription(String,'/demo/status',update,10)

def wait(seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.05)

def send(command):
    publisher=chase if command=='chase' else control
    publisher.publish(String(data=command))
    events.append(dict(wall_s=round(time.monotonic()-started,3),command=command,status=dict(status)))
    print(json.dumps(events[-1]),flush=True)

try:
    wait(2)
    if control.get_subscription_count()==0 or chase.get_subscription_count()==0:
        raise RuntimeError('Demo control subscribers are not ready')
    send('reset')
    wait(6)
    send('stop')
    wait(3)
    send('reset')
    wait(4.5)
    send('chase')
    deadline=time.monotonic()+65
    while time.monotonic()<deadline:
        wait(.2)
        if status.get('mode') in ('capture','collisions','step_limit'):
            break
    events.append(dict(wall_s=round(time.monotonic()-started,3),event='chase_finished',status=dict(status)))
    print(json.dumps(events[-1]),flush=True)
    wait(5)
    send('reset')
    wait(5)
    send('stop')
    wait(3)
finally:
    (root/'control_events.json').write_text(json.dumps(events,indent=2))
    (root/'recording_complete.json').write_text(json.dumps(dict(elapsed_wall_s=time.monotonic()-started,final_status=status),indent=2))
    node.destroy_node()
    rclpy.shutdown()
