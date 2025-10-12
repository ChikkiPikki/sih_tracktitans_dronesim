"""
Test Scenarios Module
=====================
This module provides predefined test scenarios for the drone simulation.

Features:
- Scenario base class for creating custom scenarios
- Predefined test scenarios (hostile drone patrol, formation flight, etc.)
- Scenario execution and control
- Integration with drone manager and API

Scenarios:
1. HostilePatrol: Hostile drone moves back and forth while friendly drones observe
2. FormationFlight: Friendly drones maintain formation
3. Interception: Friendly drones intercept hostile drone
4. Surveillance: Drones perform surveillance pattern

Author: SIH Track Titans
Date: 2025
"""

import numpy as np
from typing import List, Dict, Optional
import time
import logging
from abc import ABC, abstractmethod

from src.drone_types import Drone, DroneType, DroneManager

logger = logging.getLogger(__name__)


class Scenario(ABC):
    """
    Abstract base class for test scenarios.
    """
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.start_time = None
        self.elapsed_time = 0.0
    
    @abstractmethod
    def setup(self, drone_manager: DroneManager):
        """
        Setup the scenario - add drones and set initial positions.
        
        Args:
            drone_manager: DroneManager instance to add drones to
        """
        pass
    
    @abstractmethod
    def update(self, drone_manager: DroneManager, dt: float):
        """
        Update the scenario - control drone movements.
        
        Args:
            drone_manager: DroneManager instance
            dt: Time step in seconds
        """
        pass
    
    def start(self):
        """Start the scenario timer"""
        self.start_time = time.time()
        self.elapsed_time = 0.0
    
    def get_elapsed_time(self) -> float:
        """Get elapsed time since scenario start"""
        if self.start_time is None:
            return 0.0
        return time.time() - self.start_time
    
    def is_complete(self) -> bool:
        """Check if scenario is complete"""
        return False  # Override in subclasses if needed


class HostilePatrolScenario(Scenario):
    """
    Scenario: Hostile drone patrols back and forth while friendly drones observe.
    
    Setup:
    - 1 hostile drone that moves back and forth along X-axis
    - 3 friendly drones positioned around the patrol path to observe
    
    Behavior:
    - Hostile drone moves between two waypoints
    - Friendly drones remain stationary, observing the hostile drone
    """
    
    def __init__(self):
        super().__init__(
            name="Hostile Patrol",
            description="Hostile drone patrols back and forth while friendly drones observe"
        )
        self.patrol_waypoints = [
            np.array([-3.0, 0.0, 0.5]),
            np.array([3.0, 0.0, 0.5])
        ]
        self.current_waypoint_idx = 0
        self.hostile_drone_id = None
    
    def setup(self, drone_manager: DroneManager):
        """Setup the hostile patrol scenario"""
        # Clear existing drones
        drone_manager.drones.clear()
        
        # Add hostile drone
        hostile_drone = Drone(
            id=0,
            drone_type=DroneType.HOSTILE,
            position=self.patrol_waypoints[0].copy(),
            camera_params=[60.0, 0.0, 0.0, 0.0],
            max_velocity=1.0
        )
        hostile_drone.set_target_position(self.patrol_waypoints[1])
        drone_manager.add_drone(hostile_drone)
        self.hostile_drone_id = 0
        
        # Add friendly observer drones
        observer_positions = [
            np.array([0.0, 2.0, 0.5]),   # North observer
            np.array([0.0, -2.0, 0.5]),  # South observer
            np.array([0.0, 0.0, 1.5])    # Top observer
        ]
        
        for i, pos in enumerate(observer_positions):
            friendly_drone = Drone(
                id=i + 1,
                drone_type=DroneType.FRIENDLY,
                position=pos.copy(),
                camera_params=[90.0, -90.0, 0.0, 0.0],  # Looking down
                max_velocity=2.0
            )
            friendly_drone.set_target_position(pos)  # Stay in place
            drone_manager.add_drone(friendly_drone)
        
        logger.info(f"Setup {self.name} scenario with 1 hostile and 3 friendly drones")
    
    def update(self, drone_manager: DroneManager, dt: float):
        """Update hostile drone patrol behavior"""
        self.elapsed_time += dt
        
        # Get hostile drone
        hostile_drone = drone_manager.get_drone(self.hostile_drone_id)
        if hostile_drone is None:
            return
        
        # Check if reached current waypoint
        distance_to_target = np.linalg.norm(
            hostile_drone.position - hostile_drone.target_position
        )
        
        if distance_to_target < 0.2:  # Reached waypoint
            # Switch to next waypoint
            self.current_waypoint_idx = (self.current_waypoint_idx + 1) % len(self.patrol_waypoints)
            hostile_drone.set_target_position(self.patrol_waypoints[self.current_waypoint_idx])
            logger.debug(f"Hostile drone switching to waypoint {self.current_waypoint_idx}")


class FormationFlightScenario(Scenario):
    """
    Scenario: Friendly drones maintain a formation while moving.
    
    Setup:
    - 4 friendly drones in a square formation
    
    Behavior:
    - Drones maintain formation while moving in a circular pattern
    """
    
    def __init__(self):
        super().__init__(
            name="Formation Flight",
            description="Friendly drones maintain formation while moving"
        )
        self.formation_center = np.array([0.0, 0.0, 0.8])
        self.formation_radius = 1.0
        self.rotation_speed = 0.2  # rad/s
    
    def setup(self, drone_manager: DroneManager):
        """Setup the formation flight scenario"""
        drone_manager.drones.clear()
        
        # Create 4 drones in square formation
        num_drones = 4
        for i in range(num_drones):
            angle = i * (2 * np.pi / num_drones)
            offset = np.array([
                self.formation_radius * np.cos(angle),
                self.formation_radius * np.sin(angle),
                0.0
            ])
            
            position = self.formation_center + offset
            
            drone = Drone(
                id=i,
                drone_type=DroneType.FRIENDLY,
                position=position.copy(),
                camera_params=[60.0, 0.0, 0.0, 0.0],
                max_velocity=2.0
            )
            drone.set_target_position(position)
            drone_manager.add_drone(drone)
        
        logger.info(f"Setup {self.name} scenario with {num_drones} friendly drones")
    
    def update(self, drone_manager: DroneManager, dt: float):
        """Update formation movement"""
        self.elapsed_time += dt
        
        # Rotate formation center in circular pattern
        orbit_radius = 2.0
        orbit_angle = self.elapsed_time * 0.3
        self.formation_center = np.array([
            orbit_radius * np.cos(orbit_angle),
            orbit_radius * np.sin(orbit_angle),
            0.8
        ])
        
        # Update each drone's target to maintain formation
        num_drones = len(drone_manager.drones)
        for i, drone in enumerate(drone_manager.drones):
            angle = i * (2 * np.pi / num_drones) + self.elapsed_time * self.rotation_speed
            offset = np.array([
                self.formation_radius * np.cos(angle),
                self.formation_radius * np.sin(angle),
                0.0
            ])
            
            target_position = self.formation_center + offset
            drone.set_target_position(target_position)


class InterceptionScenario(Scenario):
    """
    Scenario: Friendly drones intercept a moving hostile drone.
    
    Setup:
    - 1 hostile drone moving in a straight line
    - 2 friendly drones attempting to intercept
    
    Behavior:
    - Hostile drone moves along a path
    - Friendly drones calculate interception course
    """
    
    def __init__(self):
        super().__init__(
            name="Interception",
            description="Friendly drones intercept hostile drone"
        )
        self.hostile_path_start = np.array([-4.0, -2.0, 0.6])
        self.hostile_path_end = np.array([4.0, 2.0, 0.6])
        self.hostile_drone_id = 0
    
    def setup(self, drone_manager: DroneManager):
        """Setup the interception scenario"""
        drone_manager.drones.clear()
        
        # Add hostile drone
        hostile_drone = Drone(
            id=0,
            drone_type=DroneType.HOSTILE,
            position=self.hostile_path_start.copy(),
            camera_params=[60.0, 0.0, 0.0, 0.0],
            max_velocity=1.5
        )
        hostile_drone.set_target_position(self.hostile_path_end)
        drone_manager.add_drone(hostile_drone)
        
        # Add friendly interceptor drones
        interceptor_positions = [
            np.array([0.0, -4.0, 0.5]),
            np.array([0.0, 4.0, 0.5])
        ]
        
        for i, pos in enumerate(interceptor_positions):
            friendly_drone = Drone(
                id=i + 1,
                drone_type=DroneType.FRIENDLY,
                position=pos.copy(),
                camera_params=[60.0, 0.0, 0.0, 0.0],
                max_velocity=2.5
            )
            drone_manager.add_drone(friendly_drone)
        
        logger.info(f"Setup {self.name} scenario with 1 hostile and 2 friendly drones")
    
    def update(self, drone_manager: DroneManager, dt: float):
        """Update interception behavior"""
        self.elapsed_time += dt
        
        # Get hostile drone
        hostile_drone = drone_manager.get_drone(self.hostile_drone_id)
        if hostile_drone is None:
            return
        
        # Update friendly drones to intercept hostile drone
        friendly_drones = drone_manager.get_friendly_drones()
        for drone in friendly_drones:
            # Calculate interception point (predict hostile drone position)
            time_to_intercept = 2.0  # seconds ahead
            predicted_position = hostile_drone.position + hostile_drone.velocity * time_to_intercept
            
            # Set target to predicted position
            drone.set_target_position(predicted_position)


class SurveillanceScenario(Scenario):
    """
    Scenario: Drones perform surveillance pattern over an area.
    
    Setup:
    - 4 friendly drones
    - 1 hostile drone in the center
    
    Behavior:
    - Friendly drones orbit around the hostile drone
    - Hostile drone remains stationary
    """
    
    def __init__(self):
        super().__init__(
            name="Surveillance",
            description="Friendly drones perform surveillance of hostile drone"
        )
        self.center = np.array([0.0, 0.0, 0.5])
        self.orbit_radius = 2.5
        self.orbit_speed = 0.3  # rad/s
    
    def setup(self, drone_manager: DroneManager):
        """Setup the surveillance scenario"""
        drone_manager.drones.clear()
        
        # Add hostile drone in center
        hostile_drone = Drone(
            id=0,
            drone_type=DroneType.HOSTILE,
            position=self.center.copy(),
            camera_params=[60.0, 0.0, 0.0, 0.0],
            max_velocity=0.5
        )
        hostile_drone.set_target_position(self.center)
        drone_manager.add_drone(hostile_drone)
        
        # Add friendly surveillance drones
        num_drones = 4
        for i in range(num_drones):
            angle = i * (2 * np.pi / num_drones)
            position = self.center + np.array([
                self.orbit_radius * np.cos(angle),
                self.orbit_radius * np.sin(angle),
                0.0
            ])
            
            drone = Drone(
                id=i + 1,
                drone_type=DroneType.FRIENDLY,
                position=position.copy(),
                camera_params=[90.0, -90.0, 0.0, 0.0],  # Looking down at center
                max_velocity=2.0
            )
            drone_manager.add_drone(drone)
        
        logger.info(f"Setup {self.name} scenario with 1 hostile and {num_drones} friendly drones")
    
    def update(self, drone_manager: DroneManager, dt: float):
        """Update surveillance orbit"""
        self.elapsed_time += dt
        
        # Update friendly drones to orbit
        friendly_drones = drone_manager.get_friendly_drones()
        num_drones = len(friendly_drones)
        
        for i, drone in enumerate(friendly_drones):
            angle = i * (2 * np.pi / num_drones) + self.elapsed_time * self.orbit_speed
            target_position = self.center + np.array([
                self.orbit_radius * np.cos(angle),
                self.orbit_radius * np.sin(angle),
                0.5
            ])
            
            drone.set_target_position(target_position)


# Scenario registry
SCENARIOS = {
    "hostile_patrol": HostilePatrolScenario,
    "formation_flight": FormationFlightScenario,
    "interception": InterceptionScenario,
    "surveillance": SurveillanceScenario
}


def get_scenario(scenario_name: str) -> Optional[Scenario]:
    """
    Get a scenario by name.
    
    Args:
        scenario_name: Name of the scenario
    
    Returns:
        Scenario instance or None if not found
    """
    scenario_class = SCENARIOS.get(scenario_name.lower())
    if scenario_class:
        return scenario_class()
    return None


def list_scenarios() -> List[str]:
    """Get list of available scenario names"""
    return list(SCENARIOS.keys())
