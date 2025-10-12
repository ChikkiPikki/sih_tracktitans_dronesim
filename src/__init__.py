"""
Drone Swarm Simulation - Core Modules
======================================

This package contains the core modules for the drone swarm simulation system.

Modules:
- drone_types: Drone classes and types (friendly/hostile)
- api_server: REST API server for drone control
- rl_agent: RL agent interface and implementations
- video_client: Video stream access for RL agents
- test_scenarios: Predefined test scenarios

Author: SIH Track Titans
Date: 2025
"""

from src.drone_types import Drone, DroneType, DroneManager
from src.api_server import APIServer
from src.rl_agent import RLAgentInterface, DummyRLAgent
from src.video_client import VideoClient, VideoStream
from src.test_scenarios import get_scenario, list_scenarios

__all__ = [
    'Drone',
    'DroneType',
    'DroneManager',
    'APIServer',
    'RLAgentInterface',
    'DummyRLAgent',
    'VideoClient',
    'VideoStream',
    'get_scenario',
    'list_scenarios',
]
