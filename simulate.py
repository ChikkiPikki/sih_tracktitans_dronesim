"""
Drone Swarm Simulation - Main Script
=====================================
This is the main simulation file that integrates all modules for the drone swarm system.

Features:
- Support for friendly and hostile drones
- Integration with RL agent for controlling friendly drones
- Centralized API server for web and programmatic control
- Velocity-limited kinematic motion (no dynamics)
- Test scenario support
- MuJoCo physics simulation with offscreen rendering
- WebRTC video streaming for drone cameras
- GUI for drone configuration

Architecture:
- src/drone_types.py: Drone classes and types
- src/api_server.py: REST API for drone control
- src/rl_agent.py: RL agent interface
- src/video_client.py: Video stream access
- src/test_scenarios.py: Predefined test scenarios
- simulate.py: Main simulation loop (this file)

Usage:
    python simulate.py --gui                          # Launch GUI mode
    python simulate.py --config config/config_new.json # Load from config
    python simulate.py --scenario hostile_patrol      # Load test scenario
    python simulate.py --list-scenarios               # List all scenarios

Author: SIH Track Titans
Date: 2025
"""

import mujoco
import mujoco.viewer
import numpy as np
import cv2
import time
import tkinter as tk
from tkinter import simpledialog, filedialog
import json
import argparse
import os
import logging
import threading

from src.drone_types import Drone, DroneType, DroneManager
from src.api_server import APIServer
from src.test_scenarios import get_scenario, list_scenarios

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FrameProvider:
    """
    Provides video frames for drones.
    Thread-safe frame storage and retrieval.
    """
    
    def __init__(self):
        self.frames = {}
        self.lock = threading.Lock()
    
    def set_frame(self, drone_id: int, frame: np.ndarray):
        """Store a frame for a drone"""
        with self.lock:
            self.frames[drone_id] = frame.copy() if frame is not None else None
    
    def get_frame(self, drone_id: int) -> np.ndarray:
        """Get the latest frame for a drone"""
        with self.lock:
            return self.frames.get(drone_id, None)


class DroneGUI(tk.Tk):
    """
    GUI for configuring drones before simulation starts.
    Supports adding friendly and hostile drones.
    """
    
    def __init__(self):
        super().__init__()
        self.title("Drone Swarm Configuration")
        self.geometry("600x600")
        self.drone_manager = DroneManager()
        
        # Header
        tk.Label(self, text="Drone Swarm Simulator", font=("Arial", 18, "bold")).pack(pady=10)
        
        # Buttons
        button_frame = tk.Frame(self)
        button_frame.pack(pady=10)
        
        tk.Button(button_frame, text="Add Friendly Drone", command=lambda: self.add_drone(DroneType.FRIENDLY), 
                  width=18, height=2, bg="#38ef7d", fg="white").grid(row=0, column=0, padx=5)
        tk.Button(button_frame, text="Add Hostile Drone", command=lambda: self.add_drone(DroneType.HOSTILE), 
                  width=18, height=2, bg="#f45c43", fg="white").grid(row=0, column=1, padx=5)
        
        tk.Button(self, text="Load from Config", command=self.load_config, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Save to Config", command=self.save_config, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Load Test Scenario", command=self.load_scenario, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Start Simulation", command=self.start_sim, width=20, height=2, 
                  bg="#667eea", fg="white").pack(pady=20)
        
        # Status
        self.status = tk.Label(self, text="No drones added", font=("Arial", 10))
        self.status.pack(pady=10)
        
        # Drone list
        tk.Label(self, text="Configured Drones:", font=("Arial", 10, "bold")).pack()
        self.drone_listbox = tk.Listbox(self, width=70, height=12)
        self.drone_listbox.pack(pady=5)
    
    def add_drone(self, drone_type: DroneType):
        """Add a drone through GUI input"""
        try:
            drone_id = len(self.drone_manager.drones)
            default_x = drone_id * 1.0
            
            x = float(simpledialog.askstring("Input", f"X position (default {default_x}):", parent=self) or str(default_x))
            y = float(simpledialog.askstring("Input", "Y position (default 0):", parent=self) or "0")
            z = float(simpledialog.askstring("Input", "Z position (default 0.5):", parent=self) or "0.5")
            fov = float(simpledialog.askstring("Input", "Camera FOV (deg) (default 60):", parent=self) or "60")
            cam_roll = float(simpledialog.askstring("Input", "Camera roll (deg) (default 0):", parent=self) or "0")
            cam_pitch = float(simpledialog.askstring("Input", "Camera pitch (deg) (default 0):", parent=self) or "0")
            cam_yaw = float(simpledialog.askstring("Input", "Camera yaw (deg) (default 0):", parent=self) or "0")
            
            drone = Drone(
                id=drone_id,
                drone_type=drone_type,
                position=np.array([x, y, z]),
                camera_params=[fov, cam_roll, cam_pitch, cam_yaw]
            )
            drone.set_target_position([x, y, z])
            
            self.drone_manager.add_drone(drone)
            self.update_display()
        except (ValueError, TypeError) as e:
            self.status.config(text=f"Invalid input: {str(e)}")
    
    def load_config(self):
        """Load configuration from JSON file"""
        filepath = filedialog.askopenfilename(
            title="Select Config File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filepath:
            try:
                with open(filepath, 'r') as f:
                    config = json.load(f)
                
                self.drone_manager.drones.clear()
                
                # Load drones from config
                drones_data = config.get("drones", [])
                for drone_data in drones_data:
                    drone = Drone.from_dict(drone_data)
                    self.drone_manager.add_drone(drone)
                
                self.update_display()
                self.status.config(text=f"Loaded {len(drones_data)} drones from {os.path.basename(filepath)}")
            except Exception as e:
                self.status.config(text=f"Error loading config: {str(e)}")
    
    def save_config(self):
        """Save configuration to JSON file"""
        filepath = filedialog.asksaveasfilename(
            title="Save Config File",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filepath:
            try:
                config = self.drone_manager.to_dict()
                with open(filepath, 'w') as f:
                    json.dump(config, f, indent=2)
                self.status.config(text=f"Saved config to {os.path.basename(filepath)}")
            except Exception as e:
                self.status.config(text=f"Error saving config: {str(e)}")
    
    def load_scenario(self):
        """Load a test scenario"""
        scenarios = list_scenarios()
        scenario_name = simpledialog.askstring(
            "Load Scenario",
            f"Available scenarios:\n" + "\n".join(scenarios) + "\n\nEnter scenario name:",
            parent=self
        )
        
        if scenario_name:
            scenario = get_scenario(scenario_name)
            if scenario:
                self.drone_manager.drones.clear()
                scenario.setup(self.drone_manager)
                self.update_display()
                self.status.config(text=f"Loaded scenario: {scenario.name}")
            else:
                self.status.config(text=f"Scenario '{scenario_name}' not found")
    
    def update_display(self):
        """Update the drone list display"""
        self.drone_listbox.delete(0, tk.END)
        for drone in self.drone_manager.drones:
            info = (f"Drone {drone.id} [{drone.drone_type.value.upper()}]: "
                   f"pos=[{drone.position[0]:.2f}, {drone.position[1]:.2f}, {drone.position[2]:.2f}] "
                   f"cam_fov={drone.camera_params[0]:.1f}°")
            self.drone_listbox.insert(tk.END, info)
        
        friendly_count = len(self.drone_manager.get_friendly_drones())
        hostile_count = len(self.drone_manager.get_hostile_drones())
        self.status.config(text=f"{len(self.drone_manager.drones)} drone(s): {friendly_count} friendly, {hostile_count} hostile")
    
    def start_sim(self):
        """Start the simulation"""
        if len(self.drone_manager.drones) == 0:
            self.status.config(text="Add at least one drone first!")
            return
        self.destroy()


def generate_scene_xml(drone_manager: DroneManager, output_path="description/scene_generated.xml"):
    """
    Generate MuJoCo XML scene from drone manager.
    
    Args:
        drone_manager: DroneManager containing all drones
        output_path: Path to save the generated XML
    
    Returns:
        Path to the generated XML file
    """
    xml_content = '''<mujoco model="Multi-Drone Scene">
  <compiler autolimits="true" assetdir="assets" angle="degree"/>
  <option timestep="0.01" density="1.225" viscosity="1.8e-5" gravity="0 0 0"/>
  <statistic center="0 0 0.1" extent="0.6" meansize=".05"/>
  <visual>
    <headlight diffuse="0.6 0.6 0.6" ambient="0.3 0.3 0.3" specular="0 0 0"/>
    <rgba haze="0.15 0.25 0.35 1"/>
    <global azimuth="-20" elevation="-20" ellipsoidinertia="true"/>
  </visual>
'''
    
    # Generate default classes for each drone
    xml_content += '  <default>\n'
    for drone in drone_manager.drones:
        i = drone.id
        xml_content += f'''    <default class="x2_{i}">
      <geom mass="0"/>
      <default class="visual_{i}">
        <geom group="2" type="mesh" contype="0" conaffinity="0"/>
      </default>
      <default class="collision_{i}">
        <geom group="3" type="box"/>
        <default class="rotor_{i}">
          <geom type="ellipsoid" size=".13 .13 .01"/>
        </default>
      </default>
      <site group="5"/>
    </default>
'''
    xml_content += '  </default>\n\n'
    
    # Assets
    xml_content += '''  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.3 0.5 0.7" rgb2="0 0 0" width="512" height="3072"/>
    <texture type="2d" name="groundplane" builtin="checker" mark="edge" rgb1="0.2 0.3 0.4" rgb2="0.1 0.2 0.3"
      markrgb="0.8 0.8 0.8" width="300" height="300"/>
    <material name="groundplane" texture="groundplane" texuniform="true" texrepeat="5 5" reflectance="0.2"/>
    <texture type="2d" file="X2_lowpoly_texture_SpinningProps_1024.png"/>
    <material name="phong3SG" texture="X2_lowpoly_texture_SpinningProps_1024"/>
    <material name="friendly_material" rgba="0.2 0.8 0.3 1"/>
    <material name="hostile_material" rgba="0.9 0.2 0.2 1"/>
    <material name="invisible" rgba="0 0 0 0"/>
    <mesh file="X2_lowpoly.obj" scale="0.01 0.01 0.01"/>
  </asset>
  <worldbody>
    <light pos="0 0 1.5" dir="0 0 -1" directional="true"/>
    <geom name="floor" size="0 0 0.05" type="plane" material="groundplane"/>
'''
    
    # Generate drone bodies
    for drone in drone_manager.drones:
        i = drone.id
        pos = drone.position
        cam_fov, cam_roll, cam_pitch, cam_yaw = drone.camera_params
        
        # Calculate camera orientation
        import math
        roll_rad = math.radians(cam_roll)
        pitch_rad = math.radians(cam_pitch)
        yaw_rad = math.radians(cam_yaw)
        
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        
        # Rotation matrix for camera orientation
        x_axis_x = cy * cp * 0 + (cy * sp * sr - sy * cr) * (-1) + (cy * sp * cr + sy * sr) * 0
        x_axis_y = sy * cp * 0 + (sy * sp * sr + cy * cr) * (-1) + (sy * sp * cr - cy * sr) * 0
        x_axis_z = -sp * 0 + cp * sr * (-1) + cp * cr * 0
        
        z_axis_x = cy * cp * 0 + (cy * sp * sr - sy * cr) * 0 + (cy * sp * cr + sy * sr) * 1
        z_axis_y = sy * cp * 0 + (sy * sp * sr + cy * cr) * 0 + (sy * sp * cr - cy * sr) * 1
        z_axis_z = -sp * 0 + cp * sr * 0 + cp * cr * 1
        
        xyaxes_str = f"{x_axis_x:.6f} {x_axis_y:.6f} {x_axis_z:.6f} {z_axis_x:.6f} {z_axis_y:.6f} {z_axis_z:.6f}"
        
        # Choose material based on drone type
        material = "friendly_material" if drone.drone_type == DroneType.FRIENDLY else "hostile_material"
        
        xml_content += f'''    <light name="spotlight_{i}" mode="targetbodycom" target="x2_{i}" pos="{pos[0]} {pos[1]-1} {pos[2]+2}"/>
    <body name="x2_{i}" pos="{pos[0]} {pos[1]} {pos[2]}" quat="0.7071 0.7071 0 0" childclass="x2_{i}" mocap="true">
      <camera name="cam{i}" pos="0.2 0 0.04" xyaxes="{xyaxes_str}" mode="fixed" fovy="{cam_fov}"/>
      <site name="imu_{i}" pos="0 0 .02"/>
      <geom material="{material}" mesh="X2_lowpoly" class="visual_{i}" quat="1 0 0 0"/>
      <geom class="collision_{i}" size=".06 .027 .02" pos=".04 0 .02"/>
      <geom class="collision_{i}" size=".06 .027 .02" pos=".04 0 .06"/>
      <geom class="collision_{i}" size=".05 .027 .02" pos="-.07 0 .065"/>
      <geom class="collision_{i}" size=".023 .017 .01" pos="-.137 .008 .065" quat="1 0 0 0"/>
      <geom name="rotor1_{i}" class="rotor_{i}" pos="-.14 -.18 .05" mass=".25"/>
      <geom name="rotor2_{i}" class="rotor_{i}" pos="-.14 .18 .05" mass=".25"/>
      <geom name="rotor3_{i}" class="rotor_{i}" pos=".14 .18 .08" mass=".25"/>
      <geom name="rotor4_{i}" class="rotor_{i}" pos=".14 -.18 .08" mass=".25"/>
      <geom size=".16 .04 .02" pos="0 0 0.02" type="ellipsoid" mass=".325" class="visual_{i}" material="invisible"/>
      <site name="thrust1_{i}" pos="-.14 -.18 .05"/>
      <site name="thrust2_{i}" pos="-.14 .18 .05"/>
      <site name="thrust3_{i}" pos=".14 .18 .08"/>
      <site name="thrust4_{i}" pos=".14 -.18 .08"/>
    </body>
'''
    
    xml_content += '  </worldbody>\n\n'
    
    # Sensors
    xml_content += '  <sensor>\n'
    for drone in drone_manager.drones:
        i = drone.id
        xml_content += f'''    <gyro name="body_gyro_{i}" site="imu_{i}"/>
    <accelerometer name="body_linacc_{i}" site="imu_{i}"/>
    <framequat name="body_quat_{i}" objtype="site" objname="imu_{i}"/>
'''
    xml_content += '  </sensor>\n\n'
    xml_content += '</mujoco>\n'
    
    # Save XML
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        f.write(xml_content)
    
    logger.info(f"Generated XML with {len(drone_manager.drones)} drones: {output_path}")
    return output_path


def run_simulation(drone_manager: DroneManager, xml_path: str, scenario=None):
    """
    Run the main simulation loop.
    
    Args:
        drone_manager: DroneManager containing all drones
        xml_path: Path to the MuJoCo XML scene file
        scenario: Optional test scenario to run
    """
    # Load MuJoCo model
    model = mujoco.MjModel.from_xml_path(xml_path)
    data = mujoco.MjData(model)
    
    # Setup offscreen rendering
    logger.info("Initializing offscreen rendering...")
    from mujoco import GLContext
    gl_ctx = GLContext(640, 480)
    gl_ctx.make_current()
    ctx = mujoco.MjrContext(model, mujoco.mjtFontScale.mjFONTSCALE_150)
    scn = mujoco.MjvScene(model, maxgeom=10000)
    opt = mujoco.MjvOption()
    
    # Launch viewer
    viewer_handle = mujoco.viewer.launch_passive(model, data)
    
    # Setup cameras
    camera_ids = []
    for drone in drone_manager.drones:
        cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, f"cam{drone.id}")
        camera_ids.append((drone.id, cam_id))
        if cam_id == -1:
            logger.warning(f"Camera 'cam{drone.id}' not found in model")
    
    # Setup mocap bodies
    mocap_ids = {}
    for drone in drone_manager.drones:
        body_name = f"x2_{drone.id}"
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body_name)
        if body_id != -1:
            mocap_id = model.body_mocapid[body_id]
            if mocap_id != -1:
                mocap_ids[drone.id] = mocap_id
    
    # Setup frame provider and API server
    frame_provider = FrameProvider()
    api_server = APIServer(drone_manager, frame_provider)
    api_server.start()
    
    # Rendering setup
    width, height = 640, 480
    viewport = mujoco.MjrRect(0, 0, width, height)
    
    logger.info("Starting simulation loop...")
    logger.info("Close the MuJoCo viewer window or press 'q' in any OpenCV window to quit")
    logger.info("Web GUI available at http://localhost:5000")
    logger.info("Enhanced web GUI available at http://localhost:5000")
    
    last_render_time = 0
    render_interval = 1.0 / 30.0  # 30 FPS
    
    # Start scenario if provided
    if scenario:
        scenario.start()
        logger.info(f"Running scenario: {scenario.name}")
    
    try:
        while viewer_handle.is_running():
            step_start = time.time()
            
            # Update scenario behavior
            if scenario:
                scenario.update(drone_manager, model.opt.timestep)
            
            # Update drone physics (velocity-limited kinematic motion)
            drone_manager.update_all(model.opt.timestep)
            
            # Update MuJoCo mocap bodies
            for drone in drone_manager.drones:
                if drone.id in mocap_ids:
                    mocap_id = mocap_ids[drone.id]
                    data.mocap_pos[mocap_id] = drone.position
                    data.mocap_quat[mocap_id] = drone.orientation
            
            # Step simulation
            mujoco.mj_step(model, data)
            viewer_handle.sync()
            
            # Render camera feeds
            current_time = time.time()
            if current_time - last_render_time >= render_interval:
                last_render_time = current_time
                
                for drone_id, cam_id in camera_ids:
                    if cam_id == -1:
                        continue
                    
                    # Setup camera
                    cam = mujoco.MjvCamera()
                    cam.type = mujoco.mjtCamera.mjCAMERA_FIXED
                    cam.fixedcamid = cam_id
                    
                    # Render
                    mujoco.mjv_updateScene(model, data, opt, None, cam, mujoco.mjtCatBit.mjCAT_ALL, scn)
                    mujoco.mjr_render(viewport, scn, ctx)
                    
                    # Read pixels
                    rgb_buffer = np.zeros((height, width, 3), dtype=np.uint8)
                    mujoco.mjr_readPixels(rgb_buffer, None, viewport, ctx)
                    img = np.flipud(rgb_buffer)
                    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                    
                    # Store frame
                    frame_provider.set_frame(drone_id, img)
                    
                    # Display in OpenCV window
                    drone = drone_manager.get_drone(drone_id)
                    window_name = f"Drone {drone_id} [{drone.drone_type.value.upper()}] POV"
                    cv2.imshow(window_name, img)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            # Maintain timestep
            elapsed = time.time() - step_start
            if elapsed < model.opt.timestep:
                time.sleep(model.opt.timestep - elapsed)
    
    except KeyboardInterrupt:
        logger.info("\nSimulation interrupted by user")
    finally:
        cv2.destroyAllWindows()
        viewer_handle.close()
        gl_ctx.free()
        logger.info("Simulation ended.")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Refactored Multi-Drone MuJoCo Simulation')
    parser.add_argument('--config', '-c', type=str, help='Path to configuration JSON file')
    parser.add_argument('--scenario', '-s', type=str, help='Load test scenario by name')
    parser.add_argument('--gui', '-g', action='store_true', help='Launch GUI mode (default if no config/scenario)')
    parser.add_argument('--list-scenarios', action='store_true', help='List available test scenarios')
    args = parser.parse_args()
    
    # List scenarios if requested
    if args.list_scenarios:
        print("Available test scenarios:")
        for scenario_name in list_scenarios():
            scenario = get_scenario(scenario_name)
            print(f"  - {scenario_name}: {scenario.description}")
        return
    
    drone_manager = DroneManager()
    scenario = None
    
    # Load configuration
    if args.scenario:
        # Load test scenario
        logger.info(f"Loading test scenario: {args.scenario}")
        scenario = get_scenario(args.scenario)
        if scenario:
            scenario.setup(drone_manager)
        else:
            logger.error(f"Scenario '{args.scenario}' not found")
            return
    elif args.config:
        # Load from config file
        logger.info(f"Loading configuration from: {args.config}")
        try:
            with open(args.config, 'r') as f:
                config = json.load(f)
            
            # Check if it's a scenario config or drone config
            if "scenario_name" in config:
                # It's a scenario config
                scenario_name = config["scenario_name"]
                scenario = get_scenario(scenario_name)
                if scenario:
                    scenario.setup(drone_manager)
                else:
                    # Load drones from config manually
                    for drone_data in config.get("drones", []):
                        drone = Drone.from_dict(drone_data)
                        drone_manager.add_drone(drone)
            else:
                # Old format config
                drones_data = config.get("drones", [])
                if not drones_data:
                    # Very old format with drone_positions and camera_params
                    positions = config.get("drone_positions", [])
                    cameras = config.get("camera_params", [])
                    for i, (pos, cam) in enumerate(zip(positions, cameras)):
                        drone = Drone(
                            id=i,
                            drone_type=DroneType.FRIENDLY,
                            position=np.array(pos),
                            camera_params=cam
                        )
                        drone.set_target_position(pos)
                        drone_manager.add_drone(drone)
                else:
                    for drone_data in drones_data:
                        drone = Drone.from_dict(drone_data)
                        drone_manager.add_drone(drone)
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return
    else:
        # Launch GUI
        logger.info("Launching GUI mode...")
        gui = DroneGUI()
        gui.mainloop()
        drone_manager = gui.drone_manager
    
    # Check if we have drones
    if len(drone_manager.drones) == 0:
        logger.error("No drones configured. Exiting.")
        return
    
    # Generate XML and run simulation
    logger.info(f"\nStarting simulation with {len(drone_manager.drones)} drone(s)...")
    logger.info(f"  Friendly: {len(drone_manager.get_friendly_drones())}")
    logger.info(f"  Hostile: {len(drone_manager.get_hostile_drones())}")
    
    xml_path = generate_scene_xml(drone_manager)
    run_simulation(drone_manager, xml_path, scenario)


if __name__ == "__main__":
    main()
