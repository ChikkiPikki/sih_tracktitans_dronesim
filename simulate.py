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
from flask import Flask, request, jsonify
from flask_cors import CORS
import threading
from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
from av import VideoFrame
import fractions
import asyncio
import atexit
import logging
from functools import wraps

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Initialize global variables
current_positions = []
latest_frames = []
frame_lock = threading.Lock()
pcs = set()

# Initialize a single event loop in a dedicated thread
loop = asyncio.new_event_loop()
loop_thread = threading.Thread(target=loop.run_forever, daemon=True)
loop_thread.start()

# Helper function to run async tasks in the shared event loop
def run_async(coro):
    return asyncio.run_coroutine_threadsafe(coro, loop).result()

# Decorator to handle async Flask routes
def async_action(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        return run_async(f(*args, **kwargs))
    return decorated

def close_pcs():
    run_async(asyncio.gather(*[pc.close() for pc in pcs]))
    logger.debug("Closed all WebRTC peer connections")

atexit.register(close_pcs)

app = Flask(__name__, static_folder='.')
CORS(app)

@app.route('/')
def serve_gui():
    return app.send_static_file('drone_control.html')

@app.route('/offer/<int:drone_id>', methods=['POST'])
@async_action
async def offer(drone_id):
    return await offer_async(drone_id)

@app.route('/move_drone/<int:drone_id>', methods=['POST'])
def move_drone(drone_id):
    global current_positions
    try:
        data = request.json
        x, y, z = data['x'], data['y'], data['z']
        if drone_id < len(current_positions):
            with frame_lock:  # Use lock for thread safety
                current_positions[drone_id] = [x, y, z]
            logger.debug(f"Updated position for drone {drone_id}: [{x}, {y}, {z}]")
            return jsonify({"success": True, "new_position": [x, y, z]})
        else:
            return jsonify({"success": False, "error": "Invalid drone ID"}), 400
    except Exception as e:
        logger.error(f"Error updating position for drone {drone_id}: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

async def offer_async(drone_id):
    try:
        params = request.json
        logger.debug(f"Received offer for drone {drone_id}: {params}")
        offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])

        pc = RTCPeerConnection()
        pcs.add(pc)

        video = DroneVideoTrack(drone_id)
        pc.addTrack(video)

        await pc.setRemoteDescription(offer)
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)

        logger.debug(f"Sending answer for drone {drone_id}: {pc.localDescription.sdp}")
        return jsonify({"sdp": pc.localDescription.sdp, "type": pc.localDescription.type})
    except Exception as e:
        logger.error(f"Error in WebRTC offer for drone {drone_id}: {str(e)}")
        return jsonify({"error": str(e)}), 500

class DroneVideoTrack(VideoStreamTrack):
    def __init__(self, drone_id):
        super().__init__()
        self.drone_id = drone_id
        self.pts = 0
        logger.debug(f"Initialized DroneVideoTrack for drone {drone_id}")

    async def recv(self):
        global latest_frames, frame_lock
        try:
            with frame_lock:
                if self.drone_id < len(latest_frames) and latest_frames[self.drone_id] is not None:
                    img = latest_frames[self.drone_id].copy()
                    logger.debug(f"Sending frame for drone {self.drone_id}, shape: {img.shape}")
                else:
                    img = np.zeros((480, 640, 3), dtype=np.uint8)
                    logger.debug(f"No frame available for drone {self.drone_id}, sending blank")
            
            new_frame = VideoFrame.from_ndarray(img, format="bgr24")
            new_frame.pts = self.pts
            self.pts += 1
            new_frame.time_base = fractions.Fraction(1, 30)
            logger.debug(f"Sent frame for drone {self.drone_id}, PTS: {new_frame.pts}")
            return new_frame
        except Exception as e:
            logger.error(f"Error in DroneVideoTrack.recv for drone {self.drone_id}: {str(e)}")
            raise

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
        tk.Label(self, text="Multi-Drone Simulator", font=("Arial", 16, "bold")).pack(pady=10)
        tk.Button(self, text="Add Drone", command=self.add_drone, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Load from Config", command=self.load_config, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Save to Config", command=self.save_config, width=20, height=2).pack(pady=5)
        tk.Button(self, text="Start Simulation", command=self.start_sim, width=20, height=2, bg="green", fg="white").pack(pady=20)
        self.status = tk.Label(self, text="No drones added", font=("Arial", 10))
        self.status.pack(pady=10)
        tk.Label(self, text="Drones:", font=("Arial", 10, "bold")).pack()
        self.drone_listbox = tk.Listbox(self, width=60, height=8)
        self.drone_listbox.pack(pady=5)

    def add_drone(self):
        try:
            default_x = len(self.drone_positions) * 1.0
            x = float(simpledialog.askstring("Input", f"Drone X position (default {default_x}):", parent=self) or str(default_x))
            y = float(simpledialog.askstring("Input", "Drone Y position (default 0):", parent=self) or "0")
            z = float(simpledialog.askstring("Input", "Drone Z position (default 0.3):", parent=self) or "0.3")
            fov = float(simpledialog.askstring("Input", "Camera FOV (deg) (default 60):", parent=self) or "60")
            cam_roll = float(simpledialog.askstring("Input", "Camera roll (deg) (default 0):", parent=self) or "0")
            cam_pitch = float(simpledialog.askstring("Input", "Camera pitch (deg) (default 0):", parent=self) or "0")
            cam_yaw = float(simpledialog.askstring("Input", "Camera yaw (deg) (default 0):", parent=self) or "0")
            self.drone_positions.append([x, y, z])
            self.camera_params.append([fov, cam_roll, cam_pitch, cam_yaw])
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
            info = f"Drone {i}: pos=[{pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f}] cam_fov={cam[0]:.1f}° roll={cam[1]:.1f}° pitch={cam[2]:.1f}° yaw={cam[3]:.1f}°"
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
    xml_content += '  <default>\n'
    for i in range(len(drone_positions)):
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
    xml_content += '''  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.3 0.5 0.7" rgb2="0 0 0" width="512" height="3072"/>
    <texture type="2d" name="groundplane" builtin="checker" mark="edge" rgb1="0.2 0.3 0.4" rgb2="0.1 0.2 0.3"
      markrgb="0.8 0.8 0.8" width="300" height="300"/>
    <material name="groundplane" texture="groundplane" texuniform="true" texrepeat="5 5" reflectance="0.2"/>
    <texture type="2d" file="X2_lowpoly_texture_SpinningProps_1024.png"/>
    <material name="phong3SG" texture="X2_lowpoly_texture_SpinningProps_1024"/>
    <material name="invisible" rgba="0 0 0 0"/>
    <mesh file="X2_lowpoly.obj" scale="0.01 0.01 0.01"/>
  </asset>
  <worldbody>
    <light pos="0 0 1.5" dir="0 0 -1" directional="true"/>
    <geom name="floor" size="0 0 0.05" type="plane" material="groundplane"/>
'''
    for i, pos in enumerate(drone_positions):
        cam_fov, cam_roll, cam_pitch, cam_yaw = camera_params[i]
        logger.debug(f"Generating XML for drone {i} at position {pos} with camera euler {cam_roll} {cam_pitch} {cam_yaw}")
        
        # Convert euler angles to rotation matrix and then to xyaxes
        # Base orientation: looking forward (along +X in drone frame after rotation)
        # Apply roll, pitch, yaw rotations
        import math
        roll_rad = math.radians(cam_roll)
        pitch_rad = math.radians(cam_pitch)
        yaw_rad = math.radians(cam_yaw)
        
        # Base orientation for forward-looking camera (after drone is rotated 90° around X)
        # X-axis (right direction): points in -Y direction of world
        # Z-axis (up direction): points in +Z direction of world
        
        # Apply rotations: yaw (Z), pitch (Y), roll (X)
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        
        # Rotation matrix for ZYX euler angles
        # Applied to base vectors [0, -1, 0] for x-axis and [0, 0, 1] for z-axis
        x_axis_x = cy * cp * 0 + (cy * sp * sr - sy * cr) * (-1) + (cy * sp * cr + sy * sr) * 0
        x_axis_y = sy * cp * 0 + (sy * sp * sr + cy * cr) * (-1) + (sy * sp * cr - cy * sr) * 0
        x_axis_z = -sp * 0 + cp * sr * (-1) + cp * cr * 0
        
        z_axis_x = cy * cp * 0 + (cy * sp * sr - sy * cr) * 0 + (cy * sp * cr + sy * sr) * 1
        z_axis_y = sy * cp * 0 + (sy * sp * sr + cy * cr) * 0 + (sy * sp * cr - cy * sr) * 1
        z_axis_z = -sp * 0 + cp * sr * 0 + cp * cr * 1
        
        xyaxes_str = f"{x_axis_x:.6f} {x_axis_y:.6f} {x_axis_z:.6f} {z_axis_x:.6f} {z_axis_y:.6f} {z_axis_z:.6f}"
        
        # Camera mounted at front of drone for true POV
        xml_content += f'''    <light name="spotlight_{i}" mode="targetbodycom" target="x2_{i}" pos="{pos[0]} {pos[1]-1} {pos[2]+2}"/>
    <body name="x2_{i}" pos="{pos[0]} {pos[1]} {pos[2]}" quat="0.7071 0.7071 0 0" childclass="x2_{i}" mocap="true">
      <camera name="cam{i}" pos="0.2 0 0.04" xyaxes="{xyaxes_str}" mode="fixed" fovy="{cam_fov}"/>
      <site name="imu_{i}" pos="0 0 .02"/>
      <geom material="phong3SG" mesh="X2_lowpoly" class="visual_{i}" quat="1 0 0 0"/>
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
    xml_content += '  <sensor>\n'
    for i in range(len(drone_positions)):
        xml_content += f'''    <gyro name="body_gyro_{i}" site="imu_{i}"/>
    <accelerometer name="body_linacc_{i}" site="imu_{i}"/>
    <framequat name="body_quat_{i}" objtype="site" objname="imu_{i}"/>
'''
    xml_content += '  </sensor>\n\n'
    xml_content += '</mujoco>\n'
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        f.write(xml_content)
    print(f"Generated XML with {len(drone_positions)} drones: {output_path}")
    return output_path

# ----------------------------
# Main simulation & camera loop
# ----------------------------
def run_simulation_and_cameras(xml_path, drone_count):
    global current_positions, latest_frames, frame_lock
    model = mujoco.MjModel.from_xml_path(xml_path)
    data = mujoco.MjData(model)

    print("Initializing offscreen rendering...")
    from mujoco import GLContext
    gl_ctx = GLContext(640, 480)
    gl_ctx.make_current()
    ctx = mujoco.MjrContext(model, mujoco.mjtFontScale.mjFONTSCALE_150)
    scn = mujoco.MjvScene(model, maxgeom=10000)
    opt = mujoco.MjvOption()

    viewer_handle = mujoco.viewer.launch_passive(model, data)

    camera_ids = []
    for i in range(drone_count):
        cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, f"cam{i}")
        logger.debug(f"Camera 'cam{i}' ID: {cam_id}")
        if cam_id == -1:
            print(f"Warning: Camera 'cam{i}' not found in model")
        else:
            print(f"Camera 'cam{i}' found with ID: {cam_id}")
        camera_ids.append(cam_id)

    dof_adrs = []
    mocap_ids = []
    for i in range(drone_count):
        body_name = f"x2_{i}"
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body_name)
        if body_id == -1:
            print(f"Warning: Body '{body_name}' not found")
            continue
        
        # Get mocap body ID for kinematic control
        mocap_id = model.body_mocapid[body_id]
        if mocap_id == -1:
            print(f"Warning: Body '{body_name}' is not a mocap body")
            continue
        
        logger.debug(f"Mocap ID for body 'x2_{i}': {mocap_id}")
        mocap_ids.append(mocap_id)

    width, height = 640, 480
    viewport = mujoco.MjrRect(0, 0, width, height)
    
    print("Starting simulation loop...")
    print("Close the MuJoCo viewer window or press 'q' in any OpenCV window to quit")
    print("Web server running at http://localhost:5000 for drone control and video")
    
    last_render_time = 0
    render_interval = 1.0 / 30.0  # 30 FPS
    
    try:
        while viewer_handle.is_running():
            step_start = time.time()

            # Get current positions from global state
            with frame_lock:
                temp_positions = [pos[:] for pos in current_positions]

            # Update drone positions using mocap (kinematic control)
            for i, mocap_id in enumerate(mocap_ids):
                if i < len(temp_positions):
                    # Set mocap position (x, y, z)
                    data.mocap_pos[mocap_id] = temp_positions[i]
                    # Keep drone rotated 90 degrees around X axis (quaternion w, x, y, z)
                    # This quaternion represents a 90-degree rotation around X axis
                    data.mocap_quat[mocap_id] = [0.7071, 0.7071, 0, 0]
                    logger.debug(f"Set mocap position for drone {i} at {temp_positions[i]}")

            # Step the simulation forward
            mujoco.mj_step(model, data)
            
            # Sync with viewer
            viewer_handle.sync()

            # Render camera feeds at 30 FPS
            current_time = time.time()
            if current_time - last_render_time >= render_interval:
                last_render_time = current_time
                
                with frame_lock:
                    if len(latest_frames) < drone_count:
                        latest_frames.extend([None] * (drone_count - len(latest_frames)))
                
                for i, cam_id in enumerate(camera_ids):
                    if cam_id == -1:
                        continue
                    
                    # Set up camera
                    cam = mujoco.MjvCamera()
                    cam.type = mujoco.mjtCamera.mjCAMERA_FIXED
                    cam.fixedcamid = cam_id
                    
                    # Update scene and render
                    mujoco.mjv_updateScene(model, data, opt, None, cam, mujoco.mjtCatBit.mjCAT_ALL, scn)
                    mujoco.mjr_render(viewport, scn, ctx)
                    
                    # Read pixels
                    rgb_buffer = np.zeros((height, width, 3), dtype=np.uint8)
                    mujoco.mjr_readPixels(rgb_buffer, None, viewport, ctx)
                    img = np.flipud(rgb_buffer)
                    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                    
                    # Store frame
                    with frame_lock:
                        latest_frames[i] = img.copy()
                        logger.debug(f"Stored frame for drone {i}")
                    
                    # Display in OpenCV window
                    cv2.imshow(f"Drone {i} POV Camera", img)

                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

            # Sleep to maintain timestep
            elapsed = time.time() - step_start
            if elapsed < model.opt.timestep:
                time.sleep(model.opt.timestep - elapsed)
                
    except KeyboardInterrupt:
        print("\nSimulation interrupted by user")
    finally:
        cv2.destroyAllWindows()
        viewer_handle.close()
        gl_ctx.free()
        print("Simulation ended.")

# ----------------------------
# Main
# ----------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Multi-Drone MuJoCo Simulation')
    parser.add_argument('--config', '-c', type=str, help='Path to configuration JSON file')
    parser.add_argument('--gui', '-g', action='store_true', help='Launch GUI mode (default if no config)')
    args = parser.parse_args()

    drone_positions = None
    camera_params = None

    if args.config:
        print(f"Loading configuration from: {args.config}")
        drone_positions, camera_params = load_config_file(args.config)
        if drone_positions is None or len(drone_positions) == 0:
            print("Failed to load valid configuration. Exiting.")
            exit(1)
    else:
        print("Launching GUI mode...")
        gui = DroneGUI()
        gui.mainloop()
        drone_positions = gui.drone_positions
        camera_params = gui.camera_params
        if len(drone_positions) == 0:
            print("No drones added. Exiting.")
            exit()

    current_positions = [pos[:] for pos in drone_positions]
    latest_frames = [None] * len(drone_positions)

    def run_server():
        app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    print(f"\nStarting simulation with {len(drone_positions)} drone(s)...")
    xml_path = generate_scene_xml(drone_positions, camera_params)
    run_simulation_and_cameras(xml_path, drone_count=len(drone_positions))