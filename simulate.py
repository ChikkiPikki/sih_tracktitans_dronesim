import mujoco
import mujoco.viewer
import numpy as np
import cv2
import time
import tkinter as tk
from tkinter import simpledialog
import json
import argparse
import os

# ----------------------------
# GUI to specify drones & cameras
# ----------------------------
class DroneGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Drone Spawner")
        self.geometry("500x500")

        self.drone_positions = []
        self.camera_params = []

        # Title
        tk.Label(self, text="Multi-Drone Simulator", font=("Arial", 16, "bold")).pack(pady=10)
        
        # Buttons
        tk.Button(self, text="Add Drone", command=self.add_drone, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Load from Config", command=self.load_config, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Save to Config", command=self.save_config, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Start Simulation", command=self.start_sim, width=20, height=2, bg="green", fg="white").pack(pady=20)
        
        # Status
        self.status = tk.Label(self, text="No drones added", font=("Arial", 10))
        self.status.pack(pady=10)
        
        # Drone list
        tk.Label(self, text="Drones:", font=("Arial", 10, "bold")).pack()
        self.drone_listbox = tk.Listbox(self, width=60, height=8)
        self.drone_listbox.pack(pady=5)

    def add_drone(self):
        try:
            x = float(simpledialog.askstring("Input", "Drone X position:", parent=self) or "0")
            y = float(simpledialog.askstring("Input", "Drone Y position:", parent=self) or "0")
            z = float(simpledialog.askstring("Input", "Drone Z position:", parent=self) or "0.3")

            fov = float(simpledialog.askstring("Input", "Camera FOV (deg):", parent=self) or "60")
            cam_yaw = float(simpledialog.askstring("Input", "Camera yaw (deg):", parent=self) or "0")
            cam_pitch = float(simpledialog.askstring("Input", "Camera pitch (deg):", parent=self) or "0")

            self.drone_positions.append([x, y, z])
            self.camera_params.append([fov, cam_yaw, cam_pitch])

            self.update_display()
        except (ValueError, TypeError):
            self.status.config(text="Invalid input! Using defaults.")

    def load_config(self):
        from tkinter import filedialog
        filepath = filedialog.askopenfilename(
            title="Select Config File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filepath:
            try:
                with open(filepath, 'r') as f:
                    config = json.load(f)
                self.drone_positions = config.get("drone_positions", [])
                self.camera_params = config.get("camera_params", [])
                self.update_display()
                self.status.config(text=f"Loaded config from {os.path.basename(filepath)}")
            except Exception as e:
                self.status.config(text=f"Error loading config: {str(e)}")

    def save_config(self):
        from tkinter import filedialog
        filepath = filedialog.asksaveasfilename(
            title="Save Config File",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filepath:
            try:
                config = {
                    "drone_positions": self.drone_positions,
                    "camera_params": self.camera_params
                }
                with open(filepath, 'w') as f:
                    json.dump(config, f, indent=2)
                self.status.config(text=f"Saved config to {os.path.basename(filepath)}")
            except Exception as e:
                self.status.config(text=f"Error saving config: {str(e)}")

    def update_display(self):
        self.drone_listbox.delete(0, tk.END)
        for i, (pos, cam) in enumerate(zip(self.drone_positions, self.camera_params)):
            info = f"Drone {i}: pos=[{pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f}] cam_fov={cam[0]:.1f}°"
            self.drone_listbox.insert(tk.END, info)
        self.status.config(text=f"{len(self.drone_positions)} drone(s) configured")

    def start_sim(self):
        if len(self.drone_positions) == 0:
            self.status.config(text="Add at least one drone first!")
            return
        self.destroy()


# ----------------------------
# Function to load config from file
# ----------------------------
def load_config_file(config_path):
    """Load drone configuration from JSON file."""
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        drone_positions = config.get("drone_positions", [])
        camera_params = config.get("camera_params", [])
        
        if len(drone_positions) != len(camera_params):
            print("Warning: Mismatch between drone positions and camera params")
            min_len = min(len(drone_positions), len(camera_params))
            drone_positions = drone_positions[:min_len]
            camera_params = camera_params[:min_len]
        
        print(f"Loaded {len(drone_positions)} drones from config file")
        return drone_positions, camera_params
    
    except FileNotFoundError:
        print(f"Error: Config file '{config_path}' not found")
        return None, None
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config file: {e}")
        return None, None
    except Exception as e:
        print(f"Error loading config: {e}")
        return None, None


# ----------------------------
# Function to generate complete XML from scratch
# ----------------------------
def generate_scene_xml(drone_positions, camera_params, output_path="description/scene_generated.xml"):
    """
    Generate a complete MuJoCo XML file with multiple drones from scratch.
    Each drone gets unique names to avoid conflicts.
    """
    
    # Start building the XML
    xml_content = '''<mujoco model="Multi-Drone Scene">
  <compiler autolimits="true" assetdir="assets"/>
  
  <option timestep="0.01" density="1.225" viscosity="1.8e-5"/>

  <statistic center="0 0 0.1" extent="0.6" meansize=".05"/>

  <visual>
    <headlight diffuse="0.6 0.6 0.6" ambient="0.3 0.3 0.3" specular="0 0 0"/>
    <rgba haze="0.15 0.25 0.35 1"/>
    <global azimuth="-20" elevation="-20" ellipsoidinertia="true"/>
  </visual>

'''

    # Add default classes for all drones
    xml_content += '  <default>\n'
    for i in range(len(drone_positions)):
        xml_content += f'''    <default class="x2_{i}">
      <geom mass="0"/>
      <motor ctrlrange="0 13"/>
      <mesh scale="0.01 0.01 0.01"/>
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

    # Add shared assets (textures, materials, meshes - only defined once)
    xml_content += '''  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.3 0.5 0.7" rgb2="0 0 0" width="512" height="3072"/>
    <texture type="2d" name="groundplane" builtin="checker" mark="edge" rgb1="0.2 0.3 0.4" rgb2="0.1 0.2 0.3"
      markrgb="0.8 0.8 0.8" width="300" height="300"/>
    <material name="groundplane" texture="groundplane" texuniform="true" texrepeat="5 5" reflectance="0.2"/>
    
    <texture type="2d" file="X2_lowpoly_texture_SpinningProps_1024.png"/>
    <material name="phong3SG" texture="X2_lowpoly_texture_SpinningProps_1024"/>
    <material name="invisible" rgba="0 0 0 0"/>
    <mesh file="X2_lowpoly.obj"/>
  </asset>

'''

    # Start worldbody
    xml_content += '''  <worldbody>
    <light pos="0 0 1.5" dir="0 0 -1" directional="true"/>
    <geom name="floor" size="0 0 0.05" type="plane" material="groundplane"/>

'''

    # Add each drone
    for i, pos in enumerate(drone_positions):
        cam_fov, cam_yaw, cam_pitch = camera_params[i]
        
        xml_content += f'''    <light name="spotlight_{i}" mode="targetbodycom" target="x2_{i}" pos="{pos[0]} {pos[1]-1} {pos[2]+2}"/>
    <body name="x2_{i}" pos="{pos[0]} {pos[1]} {pos[2]}" childclass="x2_{i}">
      <freejoint/>
      <camera name="cam{i}" pos="0 0 0.5" mode="trackcom" fovy="{cam_fov}" xyaxes="1 0 0 0 1 0"/>
      <site name="imu_{i}" pos="0 0 .02"/>
      <geom material="phong3SG" mesh="X2_lowpoly" class="visual_{i}" quat="0 0 1 1"/>
      <geom class="collision_{i}" size=".06 .027 .02" pos=".04 0 .02"/>
      <geom class="collision_{i}" size=".06 .027 .02" pos=".04 0 .06"/>
      <geom class="collision_{i}" size=".05 .027 .02" pos="-.07 0 .065"/>
      <geom class="collision_{i}" size=".023 .017 .01" pos="-.137 .008 .065" quat="1 0 0 1"/>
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

    # Add actuators for all drones
    xml_content += '  <actuator>\n'
    for i in range(len(drone_positions)):
        xml_content += f'''    <motor class="x2_{i}" name="thrust1_{i}" site="thrust1_{i}" gear="0 0 1 0 0 -.0201"/>
    <motor class="x2_{i}" name="thrust2_{i}" site="thrust2_{i}" gear="0 0 1 0 0  .0201"/>
    <motor class="x2_{i}" name="thrust3_{i}" site="thrust3_{i}" gear="0 0 1 0 0  .0201"/>
    <motor class="x2_{i}" name="thrust4_{i}" site="thrust4_{i}" gear="0 0 1 0 0 -.0201"/>
'''
    xml_content += '  </actuator>\n\n'

    # Add sensors for all drones
    xml_content += '  <sensor>\n'
    for i in range(len(drone_positions)):
        xml_content += f'''    <gyro name="body_gyro_{i}" site="imu_{i}"/>
    <accelerometer name="body_linacc_{i}" site="imu_{i}"/>
    <framequat name="body_quat_{i}" objtype="site" objname="imu_{i}"/>
'''
    xml_content += '  </sensor>\n\n'

    # Close mujoco tag
    xml_content += '</mujoco>\n'

    # Write to file
    with open(output_path, "w") as f:
        f.write(xml_content)
    
    print(f"Generated XML with {len(drone_positions)} drones: {output_path}")
    return output_path


# ----------------------------
# Main simulation & camera loop
# ----------------------------
def run_simulation_and_cameras(xml_path, drone_count):
    model = mujoco.MjModel.from_xml_path(xml_path)
    data = mujoco.MjData(model)

    print("Initializing offscreen rendering...")
    
    # Create offscreen rendering context (no viewer window)
    from mujoco import GLContext
    gl_ctx = GLContext(640, 480)
    gl_ctx.make_current()
    
    # Create rendering context
    ctx = mujoco.MjrContext(model, mujoco.mjtFontScale.mjFONTSCALE_150)
    
    # Create scene and options for rendering
    scn = mujoco.MjvScene(model, maxgeom=10000)
    opt = mujoco.MjvOption()

    # Prepare camera IDs
    camera_ids = []
    for i in range(drone_count):
        cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, f"cam{i}")
        if cam_id == -1:
            print(f"Warning: Camera 'cam{i}' not found in model")
        else:
            print(f"Camera 'cam{i}' found with ID: {cam_id}")
        camera_ids.append(cam_id)

    # Get actuator indices for each drone
    actuator_indices = []
    for i in range(drone_count):
        drone_actuators = []
        for j in range(1, 5):  # thrust1 to thrust4
            act_name = f"thrust{j}_{i}"
            act_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, act_name)
            if act_id == -1:
                print(f"Warning: Actuator '{act_name}' not found")
            drone_actuators.append(act_id)
        actuator_indices.append(drone_actuators)
    
    print(f"Total actuators in model: {model.nu}")

    width, height = 640, 480
    viewport = mujoco.MjrRect(0, 0, width, height)
    
    start_time = time.time()
    
    print("Starting simulation loop...")
    print("Press 'q' in any OpenCV window to quit")
    
    try:
        while True:
            step_start = time.time()

            # Control each drone independently with oscillating thrust
            for i, drone_acts in enumerate(actuator_indices):
                if all(act_id != -1 for act_id in drone_acts):
                    # Different frequency for each drone for visual variety
                    thrust = 3.25 + 0.5 * np.sin(2 * np.pi * (0.5 + i * 0.1) * data.time)
                    for act_id in drone_acts:
                        data.ctrl[act_id] = thrust

            # Step physics
            mujoco.mj_step(model, data)

            # Render all cameras (offscreen) every 10 steps to reduce load
            if data.time % 0.1 < model.opt.timestep:
                for i, cam_id in enumerate(camera_ids):
                    if cam_id == -1:
                        continue
                    
                    # Create camera for this view
                    cam = mujoco.MjvCamera()
                    cam.type = mujoco.mjtCamera.mjCAMERA_FIXED
                    cam.fixedcamid = cam_id
                    
                    # Update scene for this camera
                    mujoco.mjv_updateScene(model, data, opt, None, cam, mujoco.mjtCatBit.mjCAT_ALL, scn)
                    
                    # Render to offscreen buffer
                    mujoco.mjr_render(viewport, scn, ctx)
                    
                    # Read pixels
                    rgb_buffer = np.zeros((height, width, 3), dtype=np.uint8)
                    mujoco.mjr_readPixels(rgb_buffer, None, viewport, ctx)
                    
                    # Flip and convert for OpenCV
                    img = np.flipud(rgb_buffer)
                    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                    
                    cv2.imshow(f"Drone {i} Camera", img)

                # Check for quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

            # Maintain real-time pacing
            elapsed = time.time() - step_start
            if elapsed < model.opt.timestep:
                time.sleep(model.opt.timestep - elapsed)
                
    except KeyboardInterrupt:
        print("\nSimulation interrupted by user")
    finally:
        cv2.destroyAllWindows()
        gl_ctx.free()
        print("Simulation ended.")


# ----------------------------
# Main
# ----------------------------
if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Multi-Drone MuJoCo Simulation')
    parser.add_argument('--config', '-c', type=str, help='Path to configuration JSON file')
    parser.add_argument('--gui', '-g', action='store_true', help='Launch GUI mode (default if no config)')
    args = parser.parse_args()

    drone_positions = None
    camera_params = None

    # Determine mode: config file or GUI
    if args.config:
        # Load from config file
        print(f"Loading configuration from: {args.config}")
        drone_positions, camera_params = load_config_file(args.config)
        
        if drone_positions is None or len(drone_positions) == 0:
            print("Failed to load valid configuration. Exiting.")
            exit(1)
    
    else:
        # Launch GUI
        print("Launching GUI mode...")
        gui = DroneGUI()
        gui.mainloop()

        drone_positions = gui.drone_positions
        camera_params = gui.camera_params

        if len(drone_positions) == 0:
            print("No drones added. Exiting.")
            exit()

    # Generate scene and run simulation
    print(f"\nStarting simulation with {len(drone_positions)} drone(s)...")
    xml_path = generate_scene_xml(drone_positions, camera_params)
    run_simulation_and_cameras(xml_path, drone_count=len(drone_positions))