#!/usr/bin/env python3
import rclpy
import math
import time
import threading
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from geometry_msgs.msg import PoseStamped

# ==========================================
# 1. WAYPOINT DATABASE (UPDATED)
# ==========================================
LOCATIONS = {
    "home":    {"x": -4.000, "y":  0.000, "yaw": 0.0}, 
    "kitchen": {"x": -3.050, "y":  5.000, "yaw": 0.0},
    "t1":      {"x": -1.100, "y": -3.290, "yaw": 0.0},
    "t2":      {"x": -1.060, "y": -6.180, "yaw": 0.0},
    "t3":      {"x":  1.190, "y": -3.130, "yaw": 0.0},
    "t4":      {"x":  1.490, "y": -5.900, "yaw": 0.0},
    "t5":      {"x": -1.060, "y": -9.120, "yaw": 0.0},
    "t6":      {"x":  1.580, "y": -9.050, "yaw": 0.0},
}

# ==========================================
# 2. QUEUE SYSTEM
# ==========================================
order_queue = []    
delivery_queue = [] 
current_state = "IDLE"

def get_quaternion_from_euler(yaw_degrees):
    yaw_radians = math.radians(yaw_degrees)
    q_z = math.sin(yaw_radians / 2.0)
    q_w = math.cos(yaw_radians / 2.0)
    return q_z, q_w

def create_pose(navigator, loc_name):
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = LOCATIONS[loc_name]["x"]
    pose.pose.position.y = LOCATIONS[loc_name]["y"]
    qz, qw = get_quaternion_from_euler(LOCATIONS[loc_name]["yaw"])
    pose.pose.orientation.z = qz
    pose.pose.orientation.w = qw
    return pose

def execute_navigation(navigator, pose, location_name):
    global current_state
    current_state = f"MOVING TO {location_name.upper()}"
    print(f"\n[ACTION] {current_state}...")
    navigator.goToPose(pose)

    while not navigator.isTaskComplete():
        time.sleep(0.5) 

    result = navigator.getResult()
    return result == TaskResult.SUCCEEDED

# ==========================================
# 3. BACKGROUND INPUT LISTENER (THREAD)
# ==========================================
def terminal_listener():
    global order_queue, delivery_queue
    print("\n--- RESTAURANT CONTROL SYSTEM ---")
    print("Commands:")
    print("  'O1' to 'O6' -> New Order from Table 1-6")
    print("  'K1' to 'K6' -> Food Ready in Kitchen for Table 1-6")
    print("---------------------------------\n")
    
    while True:
        cmd = input().strip().upper()
        if len(cmd) == 2 and cmd[1] in "123456":
            table_id = f"t{cmd[1]}"
            if cmd[0] == 'O':
                if table_id not in order_queue and table_id not in delivery_queue:
                    order_queue.append(table_id)
                    print(f"\n[SYSTEM] Table {cmd[1]} added to ORDER Queue. (Total: {len(order_queue)})")
                else:
                    print(f"\n[SYSTEM] Table {cmd[1]} is already in a queue.")
            elif cmd[0] == 'K':
                if table_id not in delivery_queue:
                    delivery_queue.append(table_id)
                    print(f"\n[SYSTEM] Table {cmd[1]} added to DELIVERY Priority Queue. (Total: {len(delivery_queue)})")
        else:
            print("[ERROR] Invalid command. Use O1-O6 or K1-K6.")

# ==========================================
# 4. MAIN ROBOT LOGIC
# ==========================================
def main():
    rclpy.init()
    navigator = BasicNavigator()
    navigator.waitUntilNav2Active()
    print("Nav2 Active.")

    input_thread = threading.Thread(target=terminal_listener, daemon=True)
    input_thread.start()

    global current_state
    at_home = True

    while rclpy.ok():
        if len(delivery_queue) > 0:
            at_home = False
            target_table = delivery_queue.pop(0)
            
            kitchen_pose = create_pose(navigator, "kitchen")
            if execute_navigation(navigator, kitchen_pose, "Kitchen"):
                print("[SYSTEM] Picking up food. Waiting 3s...")
                time.sleep(3)
                
                table_pose = create_pose(navigator, target_table)
                if execute_navigation(navigator, table_pose, f"{target_table} (Delivery)"):
                    print(f"[SYSTEM] Food delivered to {target_table}.")
                    
        elif len(order_queue) > 0:
            at_home = False
            target_table = order_queue.pop(0)
            table_pose = create_pose(navigator, target_table)
            
            if execute_navigation(navigator, table_pose, f"{target_table} (Take Order)"):
                print(f"[SYSTEM] Order taken from {target_table}. Sending to Kitchen via network...")
                time.sleep(2) 
                
        else:
            if not at_home:
                home_pose = create_pose(navigator, "home")
                if execute_navigation(navigator, home_pose, "Home Base"):
                    at_home = True
                    current_state = "IDLE & RECHARGING"
                    print("\n[SYSTEM] All tasks clear. Robot parked at Home.")
            
            time.sleep(1) 

    rclpy.shutdown()

if __name__ == '__main__':
    main()
