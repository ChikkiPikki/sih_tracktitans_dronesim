"""
Enhanced Drone Swarm Simulation
================================
Main simulation script with communication model, network graph, subswarms, and ground assets.

New Features:
- Communication failures and network graph
- Subswarm detection and management
- Ground assets with protected zones
- Extended drone parameters
- Real-time telemetry via SocketIO
- Enhanced logging and metrics

Usage:
    python simulate_enhanced.py --scenario config/scenarios/static_base_defense.json
    python simulate_enhanced.py --scenario config/scenarios/comm_partition_test.json --runs 50 --outdir results/
    python simulate_enhanced.py --gui
"""

import mujoco
import mujoco.viewer
import numpy as np
import cv2
import time
import argparse
import json
import logging
from pathlib import Path

from src.drone_types import Drone, DroneType, DroneManager
from src.comm.comm_model import CommunicationModel, CommFailureEvent, CommFailureType
from src.comm.network_graph import NetworkGraphManager
from src.comm.subswarm_manager import SubswarmManager, MergePolicy
from src.ground_assets import GroundAssetManager, GroundAsset, AssetType
from src.agents.extended_drone import ExtendedDroneManager, DroneParameters, SensorSuite, EnergyModel
from src.api_server_enhanced import EnhancedAPIServer
from src.logging_metrics import SimulationLogger, MetricsCollector
from src.tools.monte_carlo import MonteCarloRunner, ParameterSweep

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FrameProvider:
    """Thread-safe frame storage"""
    def __init__(self):
        self.frames = {}
        import threading
        self.lock = threading.Lock()
    
    def set_frame(self, drone_id: int, frame: np.ndarray):
        with self.lock:
            self.frames[drone_id] = frame.copy() if frame is not None else None
    
    def get_frame(self, drone_id: int) -> np.ndarray:
        with self.lock:
            return self.frames.get(drone_id, None)


def load_scenario_config(config_path: str) -> dict:
    """Load scenario configuration from JSON file"""
    with open(config_path, 'r') as f:
        config = json.load(f)
    logger.info(f"Loaded scenario: {config.get('scenario_name', 'unknown')}")
    return config


def setup_from_config(config: dict):
    """
    Setup simulation from configuration.
    
    Returns:
        Tuple of (drone_manager, comm_model, network_graph, subswarm_manager, 
                  ground_assets, extended_drone_manager)
    """
    # Create drone manager
    drone_manager = DroneManager()
    
    # Load agent profiles if available
    agent_profiles = {}
    try:
        with open('config/agents.json', 'r') as f:
            agent_config = json.load(f)
            agent_profiles = agent_config.get('agent_profiles', {})
    except FileNotFoundError:
        logger.warning("Agent profiles not found, using defaults")
    
    # Create drones
    for drone_data in config.get('drones', []):
        drone = Drone(
            id=drone_data['id'],
            drone_type=DroneType(drone_data['type']),
            position=np.array(drone_data['position']),
            camera_params=drone_data.get('camera_params', [60.0, 0.0, 0.0, 0.0]),
            max_velocity=drone_data.get('max_velocity', 2.0)
        )
        drone.set_target_position(drone_data['position'])
        drone_manager.add_drone(drone)
    
    # Setup communication model
    comm_config = config.get('communication', {})
    comm_model = CommunicationModel(
        max_comm_range=comm_config.get('max_comm_range', 50.0),
        failure_prob_per_second=comm_config.get('failure_prob_per_second', 0.01),
        failure_duration_mean=comm_config.get('failure_duration_mean', 5.0),
        failure_duration_std=comm_config.get('failure_duration_std', 2.0),
        comm_latency_mean=comm_config.get('comm_latency_mean', 10.0),
        comm_latency_std=comm_config.get('comm_latency_std', 5.0)
    )
    
    # Schedule communication events
    for event_data in config.get('comm_events', []):
        event = CommFailureEvent(
            start_time=event_data['start_time'],
            duration=event_data['duration'],
            affected_drones=event_data.get('affected_drones', []),
            failure_type=CommFailureType(event_data.get('failure_type', 'scheduled')),
            spread_radius=event_data.get('spread_radius', 0.0),
            failure_percent=event_data.get('failure_percent', 1.0)
        )
        comm_model.schedule_failure_event(event)
    
    # Setup network graph manager
    network_graph = NetworkGraphManager()
    
    # Setup subswarm manager
    subswarm_manager = SubswarmManager(merge_policy=MergePolicy.IMMEDIATE)
    
    # Setup ground assets
    ground_assets = GroundAssetManager()
    for asset_data in config.get('ground_assets', []):
        ground_assets.add_asset_from_config(asset_data)
    
    # Setup extended drone manager
    extended_drone_manager = ExtendedDroneManager(drone_manager)
    for drone in drone_manager.drones:
        profile_name = None
        for drone_data in config.get('drones', []):
            if drone_data['id'] == drone.id:
                profile_name = drone_data.get('profile')
                break
        
        # Get profile or use defaults
        if profile_name and profile_name in agent_profiles:
            profile = agent_profiles[profile_name]
            params = DroneParameters(**profile.get('parameters', {}))
            sensors = SensorSuite(**profile.get('sensors', {}))
            energy = EnergyModel(**profile.get('energy', {}))
        else:
            params = DroneParameters()
            sensors = SensorSuite()
            energy = EnergyModel()
        
        extended_drone_manager.wrap_drone(drone, params, sensors, energy)
    
    return (drone_manager, comm_model, network_graph, subswarm_manager, 
            ground_assets, extended_drone_manager)


def generate_scene_xml(drone_manager: DroneManager, output_path="description/scene_generated.xml"):
    """Generate MuJoCo XML scene from drone manager"""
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
    
    # Generate default classes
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
        
        import math
        roll_rad = math.radians(cam_roll)
        pitch_rad = math.radians(cam_pitch)
        yaw_rad = math.radians(cam_yaw)
        
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        
        x_axis_x = cy * cp * 0 + (cy * sp * sr - sy * cr) * (-1) + (cy * sp * cr + sy * sr) * 0
        x_axis_y = sy * cp * 0 + (sy * sp * sr + cy * cr) * (-1) + (sy * sp * cr - cy * sr) * 0
        x_axis_z = -sp * 0 + cp * sr * (-1) + cp * cr * 0
        
        z_axis_x = cy * cp * 0 + (cy * sp * sr - sy * cr) * 0 + (cy * sp * cr + sy * sr) * 1
        z_axis_y = sy * cp * 0 + (sy * sp * sr + cy * cr) * 0 + (sy * sp * cr - cy * sr) * 1
        z_axis_z = -sp * 0 + cp * sr * 0 + cp * cr * 1
        
        xyaxes_str = f"{x_axis_x:.6f} {x_axis_y:.6f} {x_axis_z:.6f} {z_axis_x:.6f} {z_axis_y:.6f} {z_axis_z:.6f}"
        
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
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(xml_content)
    
    logger.info(f"Generated XML with {len(drone_manager.drones)} drones: {output_path}")
    return output_path


def run_simulation(drone_manager, comm_model, network_graph, subswarm_manager,
                   ground_assets, extended_drone_manager, xml_path: str,
                   max_steps: int = None, enable_logging: bool = True,
                   run_id: str = None):
    """Run enhanced simulation with all features"""
    
    # Initialize logging
    sim_logger = None
    metrics_collector = None
    if enable_logging:
        sim_logger = SimulationLogger(run_id=run_id)
        metrics_collector = MetricsCollector()
        metrics_collector.start()
    
    # Load MuJoCo model
    model = mujoco.MjModel.from_xml_path(xml_path)
    data = mujoco.MjData(model)
    
    # Setup rendering
    from mujoco import GLContext
    gl_ctx = GLContext(640, 480)
    gl_ctx.make_current()
    ctx = mujoco.MjrContext(model, mujoco.mjtFontScale.mjFONTSCALE_150)
    scn = mujoco.MjvScene(model, maxgeom=10000)
    opt = mujoco.MjvOption()
    
    # Launch viewer
    viewer_handle = mujoco.viewer.launch_passive(model, data)
    
    # Setup cameras and mocap
    camera_ids = []
    for drone in drone_manager.drones:
        cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, f"cam{drone.id}")
        camera_ids.append((drone.id, cam_id))
    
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
    api_server = EnhancedAPIServer(
        drone_manager, frame_provider,
        comm_model, network_graph, subswarm_manager,
        ground_assets, extended_drone_manager
    )
    api_server.start()
    
    # Rendering setup
    width, height = 640, 480
    viewport = mujoco.MjrRect(0, 0, width, height)
    
    logger.info("Starting enhanced simulation...")
    logger.info("Enhanced web GUI: http://localhost:5000")
    
    last_render_time = 0
    render_interval = 1.0 / 30.0
    
    step_count = 0
    last_log_time = 0
    log_interval = 1.0  # Log every second
    
    try:
        while viewer_handle.is_running():
            if max_steps and step_count >= max_steps:
                break
            
            step_start = time.time()
            
            # Update communication model
            comm_model.update(drone_manager, model.opt.timestep)
            
            # Update network graph
            network_graph.update_from_comm_model(comm_model, drone_manager)
            
            # Update subswarms
            subswarm_manager.update(network_graph, drone_manager, 
                                   comm_model.simulation_time)
            
            # Update ground assets
            ground_assets.update(drone_manager, comm_model.simulation_time)
            
            # Update extended drones
            extended_drone_manager.update_all(model.opt.timestep)
            
            # Update drone physics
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
                    
                    cam = mujoco.MjvCamera()
                    cam.type = mujoco.mjtCamera.mjCAMERA_FIXED
                    cam.fixedcamid = cam_id
                    
                    mujoco.mjv_updateScene(model, data, opt, None, cam, 
                                          mujoco.mjtCatBit.mjCAT_ALL, scn)
                    mujoco.mjr_render(viewport, scn, ctx)
                    
                    rgb_buffer = np.zeros((height, width, 3), dtype=np.uint8)
                    mujoco.mjr_readPixels(rgb_buffer, None, viewport, ctx)
                    img = np.flipud(rgb_buffer)
                    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                    
                    frame_provider.set_frame(drone_id, img)
                    
                    drone = drone_manager.get_drone(drone_id)
                    window_name = f"Drone {drone_id} [{drone.drone_type.value.upper()}]"
                    cv2.imshow(window_name, img)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            # Broadcast telemetry via SocketIO
            api_server.broadcast_update()
            
            # Logging
            if sim_logger and current_time - last_log_time >= log_interval:
                last_log_time = current_time
                
                log_data = {
                    'step': step_count,
                    'comm_stats': comm_model.get_statistics(),
                    'graph_stats': network_graph.get_graph_metrics(),
                    'subswarm_stats': subswarm_manager.get_statistics(),
                    'asset_stats': ground_assets.get_statistics(comm_model.simulation_time)
                }
                sim_logger.log_timestep(comm_model.simulation_time, log_data)
                
                if metrics_collector:
                    metrics_collector.record_comm_uptime(
                        comm_model.get_statistics()['uptime_percent'])
                    metrics_collector.record_subswarm_size(
                        subswarm_manager.get_statistics().get('avg_subswarm_size', 1.0))
            
            step_count += 1
            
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
        
        # Finalize logging
        if sim_logger:
            if metrics_collector:
                metrics_collector.stop()
                final_stats = metrics_collector.get_summary()
            else:
                final_stats = {}
            
            sim_logger.finalize(final_stats)
            sim_logger.export_to_csv()
            logger.info(f"Logs saved to {sim_logger.output_dir}")
        
        logger.info("Simulation ended.")
        return metrics_collector.get_summary() if metrics_collector else {}


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Enhanced Drone Swarm Simulation')
    parser.add_argument('--scenario', '-s', type=str, 
                       help='Path to scenario configuration JSON')
    parser.add_argument('--runs', type=int, default=1,
                       help='Number of Monte-Carlo runs')
    parser.add_argument('--outdir', type=str, default='results',
                       help='Output directory for results')
    parser.add_argument('--seed', type=int, default=None,
                       help='Random seed for reproducibility')
    parser.add_argument('--max-steps', type=int, default=None,
                       help='Maximum simulation steps')
    parser.add_argument('--no-logging', action='store_true',
                       help='Disable logging')
    
    args = parser.parse_args()
    
    if args.seed is not None:
        np.random.seed(args.seed)
    
    if not args.scenario:
        logger.error("Please specify a scenario with --scenario")
        return
    
    # Load configuration
    config = load_scenario_config(args.scenario)
    
    if args.runs > 1:
        # Monte-Carlo mode
        logger.info(f"Running Monte-Carlo simulation with {args.runs} runs")
        
        # For now, just run multiple times with same config
        # In full implementation, would use MonteCarloRunner with parameter sweeps
        results = []
        for run_idx in range(args.runs):
            logger.info(f"\n=== Run {run_idx + 1}/{args.runs} ===")
            
            # Setup
            (drone_manager, comm_model, network_graph, subswarm_manager,
             ground_assets, extended_drone_manager) = setup_from_config(config)
            
            # Generate XML
            xml_path = generate_scene_xml(drone_manager)
            
            # Run
            result = run_simulation(
                drone_manager, comm_model, network_graph, subswarm_manager,
                ground_assets, extended_drone_manager, xml_path,
                max_steps=args.max_steps,
                enable_logging=not args.no_logging,
                run_id=f"run_{run_idx:03d}"
            )
            results.append(result)
        
        # Save aggregated results
        output_path = Path(args.outdir) / "monte_carlo_summary.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump({'runs': results}, f, indent=2)
        
        logger.info(f"\nMonte-Carlo results saved to {output_path}")
    
    else:
        # Single run mode
        (drone_manager, comm_model, network_graph, subswarm_manager,
         ground_assets, extended_drone_manager) = setup_from_config(config)
        
        xml_path = generate_scene_xml(drone_manager)
        
        run_simulation(
            drone_manager, comm_model, network_graph, subswarm_manager,
            ground_assets, extended_drone_manager, xml_path,
            max_steps=args.max_steps,
            enable_logging=not args.no_logging
        )


if __name__ == "__main__":
    main()
