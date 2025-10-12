"""
Drone Types Module
==================
This module defines the drone types and their properties for the simulation.

Features:
- DroneType enum: Defines FRIENDLY and HOSTILE drone types
- Drone class: Represents a single drone with position, orientation, velocity, and type
- Velocity limiting: Enforces maximum velocity constraints on drone movement
- Kinematic motion: Position updates based on velocity (no dynamics)

Author: SIH Track Titans
Date: 2025
"""

from enum import Enum
from dataclasses import dataclass, field
import numpy as np
from typing import List, Tuple


class DroneType(Enum):
    """Enumeration for drone types in the simulation"""
    FRIENDLY = "friendly"
    HOSTILE = "hostile"


@dataclass
class Drone:
    """
    Represents a single drone in the simulation.
    
    Attributes:
        id: Unique identifier for the drone
        drone_type: Type of drone (FRIENDLY or HOSTILE)
        position: Current position [x, y, z] in meters
        orientation: Current orientation as quaternion [w, x, y, z]
        velocity: Current velocity [vx, vy, vz] in m/s
        target_position: Desired target position [x, y, z]
        target_orientation: Desired target orientation as quaternion
        camera_params: Camera parameters [fov, roll, pitch, yaw]
        max_velocity: Maximum allowed velocity in m/s
        max_angular_velocity: Maximum angular velocity in rad/s
    """
    id: int
    drone_type: DroneType
    position: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 0.3]))
    orientation: np.ndarray = field(default_factory=lambda: np.array([0.7071, 0.7071, 0.0, 0.0]))
    velocity: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 0.0]))
    target_position: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 0.3]))
    target_orientation: np.ndarray = field(default_factory=lambda: np.array([0.7071, 0.7071, 0.0, 0.0]))
    camera_params: List[float] = field(default_factory=lambda: [60.0, 0.0, 0.0, 0.0])
    max_velocity: float = 2.0  # m/s
    max_angular_velocity: float = 1.0  # rad/s
    
    def __post_init__(self):
        """Convert lists to numpy arrays if needed"""
        if not isinstance(self.position, np.ndarray):
            self.position = np.array(self.position, dtype=float)
        if not isinstance(self.orientation, np.ndarray):
            self.orientation = np.array(self.orientation, dtype=float)
        if not isinstance(self.velocity, np.ndarray):
            self.velocity = np.array(self.velocity, dtype=float)
        if not isinstance(self.target_position, np.ndarray):
            self.target_position = np.array(self.target_position, dtype=float)
        if not isinstance(self.target_orientation, np.ndarray):
            self.target_orientation = np.array(self.target_orientation, dtype=float)
    
    def set_target_position(self, position: List[float]):
        """Set the target position for the drone"""
        self.target_position = np.array(position, dtype=float)
    
    def set_target_orientation(self, orientation: List[float]):
        """Set the target orientation for the drone (quaternion [w, x, y, z])"""
        self.target_orientation = np.array(orientation, dtype=float)
        # Normalize quaternion
        norm = np.linalg.norm(self.target_orientation)
        if norm > 0:
            self.target_orientation /= norm
    
    def update_position(self, dt: float):
        """
        Update drone position based on target position with velocity limiting.
        Uses simple kinematic motion with velocity constraints.
        
        Args:
            dt: Time step in seconds
        """
        # Calculate desired velocity to reach target
        position_error = self.target_position - self.position
        distance = np.linalg.norm(position_error)
        
        if distance > 0.001:  # Threshold to avoid jitter
            # Calculate desired velocity (proportional control)
            desired_velocity = position_error * 2.0  # Gain factor
            
            # Limit velocity to max_velocity
            velocity_magnitude = np.linalg.norm(desired_velocity)
            if velocity_magnitude > self.max_velocity:
                desired_velocity = desired_velocity * (self.max_velocity / velocity_magnitude)
            
            # Smooth velocity transition (simple low-pass filter)
            alpha = 0.3  # Smoothing factor
            self.velocity = alpha * desired_velocity + (1 - alpha) * self.velocity
            
            # Update position
            self.position += self.velocity * dt
        else:
            # Close enough to target, stop moving
            self.velocity = np.array([0.0, 0.0, 0.0])
    
    def update_orientation(self, dt: float):
        """
        Update drone orientation based on target orientation.
        Uses SLERP (Spherical Linear Interpolation) for smooth rotation.
        
        Args:
            dt: Time step in seconds
        """
        # Simple linear interpolation for now (can be upgraded to SLERP)
        # Calculate interpolation factor based on max angular velocity
        t = min(self.max_angular_velocity * dt, 1.0)
        
        # Linear interpolation of quaternions
        self.orientation = (1 - t) * self.orientation + t * self.target_orientation
        
        # Normalize quaternion
        norm = np.linalg.norm(self.orientation)
        if norm > 0:
            self.orientation /= norm
    
    def to_dict(self) -> dict:
        """Convert drone to dictionary for serialization"""
        return {
            "id": self.id,
            "type": self.drone_type.value,
            "position": self.position.tolist(),
            "orientation": self.orientation.tolist(),
            "velocity": self.velocity.tolist(),
            "target_position": self.target_position.tolist(),
            "target_orientation": self.target_orientation.tolist(),
            "camera_params": self.camera_params,
            "max_velocity": self.max_velocity
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Drone':
        """Create drone from dictionary"""
        return cls(
            id=data["id"],
            drone_type=DroneType(data["type"]),
            position=np.array(data["position"]),
            orientation=np.array(data.get("orientation", [0.7071, 0.7071, 0.0, 0.0])),
            velocity=np.array(data.get("velocity", [0.0, 0.0, 0.0])),
            target_position=np.array(data.get("target_position", data["position"])),
            target_orientation=np.array(data.get("target_orientation", [0.7071, 0.7071, 0.0, 0.0])),
            camera_params=data.get("camera_params", [60.0, 0.0, 0.0, 0.0]),
            max_velocity=data.get("max_velocity", 2.0)
        )


class DroneManager:
    """
    Manages all drones in the simulation.
    Provides methods to add, remove, and update drones.
    """
    
    def __init__(self):
        self.drones: List[Drone] = []
    
    def add_drone(self, drone: Drone):
        """Add a drone to the simulation"""
        self.drones.append(drone)
    
    def remove_drone(self, drone_id: int):
        """Remove a drone by ID"""
        self.drones = [d for d in self.drones if d.id != drone_id]
    
    def get_drone(self, drone_id: int) -> Drone:
        """Get a drone by ID"""
        for drone in self.drones:
            if drone.id == drone_id:
                return drone
        return None
    
    def get_friendly_drones(self) -> List[Drone]:
        """Get all friendly drones"""
        return [d for d in self.drones if d.drone_type == DroneType.FRIENDLY]
    
    def get_hostile_drones(self) -> List[Drone]:
        """Get all hostile drones"""
        return [d for d in self.drones if d.drone_type == DroneType.HOSTILE]
    
    def update_all(self, dt: float):
        """Update all drones' positions and orientations"""
        for drone in self.drones:
            drone.update_position(dt)
            drone.update_orientation(dt)
    
    def to_dict(self) -> dict:
        """Convert all drones to dictionary"""
        return {
            "drones": [drone.to_dict() for drone in self.drones]
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'DroneManager':
        """Create drone manager from dictionary"""
        manager = cls()
        for drone_data in data.get("drones", []):
            manager.add_drone(Drone.from_dict(drone_data))
        return manager
