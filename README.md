## Project Overview

`restaurant_ws` is an autonomous mobile robot (AMR) simulation built on **ROS 2** and **Gazebo (Ignition/Harmonic)** that models an end-to-end indoor restaurant delivery system. The project demonstrates how a differential-drive robot (**TurtleBot3**) autonomously localizes, plans collision-free paths, and navigates between a kitchen staging area and dining tables in a structured indoor environment using the **Nav2** navigation stack.

The goal of this simulation is to replicate the core software architecture of real-world hospitality and service robots—bridging 3D physics simulation, sensor-to-ROS 2 communication, autonomous navigation, and programmatic task execution.

---

## System Architecture

The workspace is structured around a single ROS 2 package (`restaurant_sim`) divided into four functional layers:

### 1. Simulation Environment (`worlds/restaurant.sdf`, `models/Cafe/`)
- **Physics & Scene:** `restaurant.sdf` defines the Gazebo world, lighting, ground plane, and physics engine parameters, loading the custom 3D `Cafe` environment model.
- **Spatial Layout:** The environment simulates realistic indoor hospitality constraints—narrow aisles, static obstacles (tables, chairs, walls), and distinct service zones—requiring accurate obstacle inflation and path planning rather than open-space point-to-point movement.

### 2. Robot Description & Sensor Interface (`urdf/tb3_ign.xacro`)
- **Kinematics:** Models a differential-drive TurtleBot3 platform using Xacro macros for clean, modular URDF generation.
- **Simulation Plugins:** Integrates Gazebo-to-ROS 2 plugins for differential drive actuation (`/cmd_vel` to wheel velocities), odometry publishing (`/odom`), and onboard perception (2D LiDAR `/scan` and TF transforms) required for localization and obstacle avoidance.

### 3. Autonomous Navigation Stack (`config/nav2_params.yaml`)
- **Localization:** Uses AMCL (Adaptive Monte Carlo Localization) to estimate the robot's 2D pose within the restaurant map using LiDAR scan matching and odometry.
- **Path Planning & Control:** Configures Nav2's global planner (computing optimal routes across the restaurant floor) and local controller (executing smooth velocity commands while avoiding dynamic or unmapped obstacles).
- **Costmaps:** Defines both global and local costmap layers, including inflation radii tuned for navigating safely around tight table and chair clearances.
- **Recovery Behaviors:** Handles navigation edge cases (e.g., blocked aisles or stuck states) using Nav2 behavior trees (spin, backup, clear costmaps).

### 4. Task & Goal Dispatch (`scripts/send_goal.py`)
- **Programmatic Navigation:** Acts as the high-level mission controller, interfacing directly with the Nav2 `NavigateToPose` action server.
- **Automated Delivery Workflow:** Translates target dining locations (table coordinates and orientations) into ROS 2 `PoseStamped` goals, monitors navigation feedback/status, and handles sequential or queued delivery routing without manual RViz2 clicking.

---

## End-to-End Operational Pipeline

1. **System Bring-Up (`launch/restaurant.launch.py`):** Launches the Gazebo server/client with `restaurant.sdf`, parses `tb3_ign.xacro` into `/robot_description`, spawns the TurtleBot3 into the scene, and establishes the `ros_gz_bridge` topics and TF tree.
2. **Localization & Mapping:** The robot aligns its live LiDAR scans (`/scan`) against the restaurant map to establish the `map -> odom -> base_link` transform chain.
3. **Goal Execution (`send_goal.py`):** The dispatch script sends target coordinates (`x, y, yaw`) to Nav2.
4. **Path Execution:** Nav2 computes the global trajectory, updates the local costmap in real time, and outputs velocity commands to `/cmd_vel` until the robot reaches the target pose within tolerance.
