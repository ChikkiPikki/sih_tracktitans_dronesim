"""
Extended Drone Parameters
=========================
Rich per-agent parameterization including physics, sensors, energy, and AI.

Features:
- Detailed physics parameters
- Sensor suite configuration
- Energy modeling
- AI/behavior parameters
- Extended telemetry
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class DroneParameters:
    """Physical and performance parameters for a drone"""
    # Physics
    mass: float = 1.0  # kg
    max_thrust: float = 15.0  # N
    drag_coefficient: float = 0.1
    moment_of_inertia: np.ndarray = field(default_factory=lambda: np.array([0.01, 0.01, 0.02]))
    
    # Motion limits
    max_velocity: float = 2.0  # m/s
    max_acceleration: float = 5.0  # m/s^2
    max_angular_velocity: float = 1.0  # rad/s
    max_angular_acceleration: float = 2.0  # rad/s^2
    
    # Communication
    comm_range: float = 50.0  # meters
    comm_power: float = 1.0  # watts
    
    def to_dict(self) -> Dict:
        return {
            'mass': self.mass,
            'max_thrust': self.max_thrust,
            'drag_coefficient': self.drag_coefficient,
            'max_velocity': self.max_velocity,
            'max_acceleration': self.max_acceleration,
            'max_angular_velocity': self.max_angular_velocity,
            'comm_range': self.comm_range,
            'comm_power': self.comm_power
        }


@dataclass
class SensorSuite:
    """Sensor configuration for a drone"""
    # Camera
    camera_fov: float = 60.0  # degrees
    camera_resolution: tuple = (640, 480)
    camera_fps: float = 30.0
    
    # Lidar
    has_lidar: bool = False
    lidar_range: float = 30.0  # meters
    lidar_points: int = 360
    
    # GPS/IMU
    gps_accuracy: float = 0.5  # meters
    imu_noise_std: float = 0.01  # rad/s for gyro, m/s^2 for accel
    
    # Other sensors
    has_altimeter: bool = True
    has_magnetometer: bool = True
    has_obstacle_avoidance: bool = False
    
    def to_dict(self) -> Dict:
        return {
            'camera_fov': self.camera_fov,
            'camera_resolution': self.camera_resolution,
            'camera_fps': self.camera_fps,
            'has_lidar': self.has_lidar,
            'lidar_range': self.lidar_range,
            'gps_accuracy': self.gps_accuracy,
            'has_obstacle_avoidance': self.has_obstacle_avoidance
        }


@dataclass
class EnergyModel:
    """Energy/battery model for a drone"""
    battery_capacity: float = 5000.0  # mAh
    battery_voltage: float = 11.1  # V
    current_charge: float = 5000.0  # mAh
    
    # Power consumption rates
    hover_power: float = 50.0  # watts
    cruise_power: float = 40.0  # watts
    max_power: float = 100.0  # watts
    
    # Discharge tracking
    total_energy_consumed: float = 0.0  # Wh
    
    def get_battery_percent(self) -> float:
        """Get battery percentage (0-100)"""
        return (self.current_charge / self.battery_capacity) * 100.0
    
    def get_remaining_time(self, power_watts: float) -> float:
        """Estimate remaining flight time in seconds"""
        if power_watts <= 0:
            return float('inf')
        
        energy_wh = (self.current_charge / 1000.0) * self.battery_voltage
        return (energy_wh / power_watts) * 3600.0  # seconds
    
    def consume_energy(self, power_watts: float, dt: float):
        """Consume energy over time step"""
        energy_wh = (power_watts * dt) / 3600.0
        charge_consumed = (energy_wh / self.battery_voltage) * 1000.0  # mAh
        
        self.current_charge = max(0.0, self.current_charge - charge_consumed)
        self.total_energy_consumed += energy_wh
    
    def is_depleted(self, threshold_percent: float = 10.0) -> bool:
        """Check if battery is below threshold"""
        return self.get_battery_percent() < threshold_percent
    
    def to_dict(self) -> Dict:
        return {
            'battery_capacity': self.battery_capacity,
            'battery_voltage': self.battery_voltage,
            'current_charge': self.current_charge,
            'battery_percent': self.get_battery_percent(),
            'total_energy_consumed': self.total_energy_consumed,
            'hover_power': self.hover_power,
            'cruise_power': self.cruise_power
        }


class ExtendedDrone:
    """
    Extended drone with rich parameterization and telemetry.
    Wraps the basic Drone class with additional capabilities.
    """
    
    def __init__(self, base_drone, parameters: Optional[DroneParameters] = None,
                 sensors: Optional[SensorSuite] = None,
                 energy: Optional[EnergyModel] = None):
        """
        Initialize extended drone.
        
        Args:
            base_drone: Base Drone instance from drone_types
            parameters: DroneParameters instance
            sensors: SensorSuite instance
            energy: EnergyModel instance
        """
        self.base_drone = base_drone
        self.parameters = parameters or DroneParameters()
        self.sensors = sensors or SensorSuite()
        self.energy = energy or EnergyModel()
        
        # Telemetry
        self.telemetry = {
            'total_distance': 0.0,
            'max_speed_reached': 0.0,
            'flight_time': 0.0,
            'num_maneuvers': 0,
            'comm_packets_sent': 0,
            'comm_packets_received': 0
        }
        
        # AI/Behavior parameters
        self.behavior_params = {
            'aggression': 0.5,  # 0.0 to 1.0
            'caution': 0.5,
            'cooperation': 0.8,
            'autonomy': 0.6
        }
        
        # Subswarm info
        self.subswarm_id = None
        self.is_subswarm_leader = False
        
        logger.debug(f"Initialized ExtendedDrone for drone {base_drone.id}")
    
    def update(self, dt: float, velocity_magnitude: float = 0.0):
        """
        Update extended drone state.
        
        Args:
            dt: Time step in seconds
            velocity_magnitude: Current velocity magnitude for power calculation
        """
        # Update telemetry
        self.telemetry['flight_time'] += dt
        
        distance = velocity_magnitude * dt
        self.telemetry['total_distance'] += distance
        
        if velocity_magnitude > self.telemetry['max_speed_reached']:
            self.telemetry['max_speed_reached'] = velocity_magnitude
        
        # Update energy consumption
        if velocity_magnitude < 0.1:
            power = self.energy.hover_power
        else:
            # Linear interpolation between cruise and max power
            speed_ratio = velocity_magnitude / self.parameters.max_velocity
            power = self.energy.cruise_power + (self.energy.max_power - self.energy.cruise_power) * speed_ratio
        
        power += self.parameters.comm_power  # Add comm power
        self.energy.consume_energy(power, dt)
    
    def get_full_state(self) -> Dict:
        """Get complete drone state including all parameters and telemetry"""
        return {
            'id': self.base_drone.id,
            'type': self.base_drone.drone_type.value,
            'position': self.base_drone.position.tolist(),
            'velocity': self.base_drone.velocity.tolist(),
            'orientation': self.base_drone.orientation.tolist(),
            'target_position': self.base_drone.target_position.tolist(),
            'parameters': self.parameters.to_dict(),
            'sensors': self.sensors.to_dict(),
            'energy': self.energy.to_dict(),
            'telemetry': self.telemetry.copy(),
            'behavior': self.behavior_params.copy(),
            'subswarm_id': self.subswarm_id,
            'is_subswarm_leader': self.is_subswarm_leader
        }
    
    def set_behavior_param(self, param_name: str, value: float):
        """Set a behavior parameter"""
        if param_name in self.behavior_params:
            self.behavior_params[param_name] = np.clip(value, 0.0, 1.0)
    
    def get_behavior_param(self, param_name: str) -> float:
        """Get a behavior parameter"""
        return self.behavior_params.get(param_name, 0.5)
    
    @property
    def id(self):
        return self.base_drone.id
    
    @property
    def drone_type(self):
        return self.base_drone.drone_type
    
    @property
    def position(self):
        return self.base_drone.position
    
    @property
    def velocity(self):
        return self.base_drone.velocity
    
    @property
    def orientation(self):
        return self.base_drone.orientation


class ExtendedDroneManager:
    """
    Manages extended drones alongside base drone manager.
    """
    
    def __init__(self, base_drone_manager):
        self.base_manager = base_drone_manager
        self.extended_drones: Dict[int, ExtendedDrone] = {}
        
        logger.info("Initialized ExtendedDroneManager")
    
    def wrap_drone(self, drone, parameters=None, sensors=None, energy=None):
        """Wrap a base drone with extended capabilities"""
        extended = ExtendedDrone(drone, parameters, sensors, energy)
        self.extended_drones[drone.id] = extended
        return extended
    
    def get_extended_drone(self, drone_id: int) -> Optional[ExtendedDrone]:
        """Get extended drone by ID"""
        return self.extended_drones.get(drone_id)
    
    def update_all(self, dt: float):
        """Update all extended drones"""
        for drone_id, extended in self.extended_drones.items():
            velocity_mag = np.linalg.norm(extended.base_drone.velocity)
            extended.update(dt, velocity_mag)
    
    def get_all_states(self) -> Dict:
        """Get states of all extended drones"""
        return {
            drone_id: extended.get_full_state()
            for drone_id, extended in self.extended_drones.items()
        }
    
    def get_low_battery_drones(self, threshold: float = 20.0) -> list:
        """Get list of drones with low battery"""
        low_battery = []
        for drone_id, extended in self.extended_drones.items():
            if extended.energy.get_battery_percent() < threshold:
                low_battery.append({
                    'id': drone_id,
                    'battery_percent': extended.energy.get_battery_percent()
                })
        return low_battery
