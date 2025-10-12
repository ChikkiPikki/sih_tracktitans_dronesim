"""
Reinforcement Learning Agent Module
====================================
This module provides the interface for RL agent integration with the drone simulation.

Features:
- Abstract base class for RL agents
- Interface to control friendly drones
- Observation space: drone positions, velocities, and hostile drone information
- Action space: target positions and orientations for friendly drones
- Integration with the centralized API for drone control

The actual RL algorithm implementation will be added later.
This file provides the structure and interface for RL agent integration.

Author: SIH Track Titans
Date: 2025
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
import requests
import logging
from abc import ABC, abstractmethod

from src.drone_types import Drone, DroneType, DroneManager
from src.video_client import VideoClient, VideoStream

logger = logging.getLogger(__name__)


class RLAgentInterface(ABC):
    """
    Abstract base class for RL agents.
    Defines the interface that all RL agents must implement.
    """
    
    def __init__(self, api_url: str = "http://localhost:5000", use_video: bool = True):
        """
        Initialize the RL agent.
        
        Args:
            api_url: URL of the API server for drone control
            use_video: Whether to enable video stream access
        """
        self.api_url = api_url
        self.observation_history = []
        self.use_video = use_video
        
        # Initialize video client
        if use_video:
            self.video_client = VideoClient(api_url=api_url, cache_frames=True)
        else:
            self.video_client = None
    
    @abstractmethod
    def get_action(self, observation: Dict) -> Dict[int, Dict]:
        """
        Get action from the RL agent based on current observation.
        
        Args:
            observation: Dictionary containing current state of all drones
                {
                    'friendly_drones': [drone_dict, ...],
                    'hostile_drones': [drone_dict, ...],
                    'timestamp': float
                }
        
        Returns:
            Dictionary mapping drone_id to action
                {
                    drone_id: {
                        'target_position': [x, y, z],
                        'target_orientation': [w, x, y, z]  # quaternion
                    },
                    ...
                }
        """
        pass
    
    @abstractmethod
    def train_step(self, observation: Dict, action: Dict, reward: float, next_observation: Dict, done: bool):
        """
        Perform a training step (to be implemented when training is added).
        
        Args:
            observation: Current observation
            action: Action taken
            reward: Reward received
            next_observation: Next observation
            done: Whether episode is done
        """
        pass
    
    def get_observation(self) -> Dict:
        """
        Get current observation from the API server.
        
        Returns:
            Dictionary containing current state of all drones
        """
        try:
            response = requests.get(f"{self.api_url}/api/drones")
            if response.status_code == 200:
                data = response.json()
                drones = data.get('drones', [])
                
                # Separate friendly and hostile drones
                friendly = [d for d in drones if d['type'] == 'friendly']
                hostile = [d for d in drones if d['type'] == 'hostile']
                
                observation = {
                    'friendly_drones': friendly,
                    'hostile_drones': hostile,
                    'timestamp': np.datetime64('now').astype(float)
                }
                
                return observation
            else:
                logger.error(f"Failed to get observation: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error getting observation: {str(e)}")
            return None
    
    def send_action(self, action: Dict[int, Dict]) -> bool:
        """
        Send action to the API server to control drones.
        
        Args:
            action: Dictionary mapping drone_id to target position/orientation
        
        Returns:
            True if successful, False otherwise
        """
        try:
            success = True
            for drone_id, target in action.items():
                response = requests.post(
                    f"{self.api_url}/api/drones/{drone_id}/target",
                    json=target
                )
                if response.status_code != 200:
                    logger.error(f"Failed to send action for drone {drone_id}: {response.status_code}")
                    success = False
            
            return success
        except Exception as e:
            logger.error(f"Error sending action: {str(e)}")
            return False
    
    def get_video_frame(self, drone_id: int, **kwargs) -> Optional[np.ndarray]:
        """
        Get the latest video frame for a drone.
        
        Args:
            drone_id: ID of the drone
            **kwargs: Additional arguments passed to VideoClient.get_frame()
                     (format, preprocess, size, etc.)
        
        Returns:
            Numpy array containing the frame, or None if unavailable
        
        Example:
            # Get raw BGR frame
            frame = agent.get_video_frame(0)
            
            # Get preprocessed RGB frame
            frame = agent.get_video_frame(0, format='rgb', preprocess='both', size=(224, 224))
        """
        if not self.use_video or self.video_client is None:
            logger.warning("Video access is disabled for this agent")
            return None
        
        return self.video_client.get_frame(drone_id, **kwargs)
    
    def get_all_video_frames(self, **kwargs) -> Dict[int, np.ndarray]:
        """
        Get video frames for all drones.
        
        Args:
            **kwargs: Additional arguments passed to VideoClient.get_all_frames()
        
        Returns:
            Dictionary mapping drone_id to frame
        
        Example:
            frames = agent.get_all_video_frames(format='rgb', size=(224, 224))
        """
        if not self.use_video or self.video_client is None:
            logger.warning("Video access is disabled for this agent")
            return {}
        
        return self.video_client.get_all_frames(**kwargs)
    
    def get_observation_with_video(self, include_video: bool = True, **video_kwargs) -> Optional[Dict]:
        """
        Get observation including video frames.
        
        Args:
            include_video: Whether to include video frames
            **video_kwargs: Arguments for video preprocessing
        
        Returns:
            Dictionary containing drone states and video frames
            {
                'friendly_drones': [...],
                'hostile_drones': [...],
                'timestamp': float,
                'video_frames': {drone_id: frame, ...}  # if include_video=True
            }
        """
        observation = self.get_observation()
        if observation is None:
            return None
        
        if include_video and self.use_video:
            observation['video_frames'] = self.get_all_video_frames(**video_kwargs)
        
        return observation
    
    def run_episode(self, max_steps: int = 1000, step_delay: float = 0.1):
        """
        Run a single episode of the RL agent.
        
        Args:
            max_steps: Maximum number of steps in the episode
            step_delay: Delay between steps in seconds
        """
        import time
        
        observation = self.get_observation()
        if observation is None:
            logger.error("Failed to get initial observation")
            return
        
        for step in range(max_steps):
            # Get action from agent
            action = self.get_action(observation)
            
            # Send action to drones
            self.send_action(action)
            
            # Wait for step delay
            time.sleep(step_delay)
            
            # Get next observation
            next_observation = self.get_observation()
            if next_observation is None:
                logger.error("Failed to get next observation")
                break
            
            # Calculate reward (to be implemented based on task)
            reward = self.calculate_reward(observation, action, next_observation)
            
            # Check if episode is done
            done = self.is_done(next_observation, step)
            
            # Training step (to be implemented)
            self.train_step(observation, action, reward, next_observation, done)
            
            # Update observation
            observation = next_observation
            
            if done:
                logger.info(f"Episode finished at step {step}")
                break
    
    def calculate_reward(self, observation: Dict, action: Dict, next_observation: Dict) -> float:
        """
        Calculate reward for the current step.
        This is a placeholder - implement based on your specific task.
        
        Args:
            observation: Current observation
            action: Action taken
            next_observation: Next observation
        
        Returns:
            Reward value
        """
        # Placeholder reward calculation
        # TODO: Implement based on specific task requirements
        return 0.0
    
    def is_done(self, observation: Dict, step: int) -> bool:
        """
        Check if episode is done.
        This is a placeholder - implement based on your specific task.
        
        Args:
            observation: Current observation
            step: Current step number
        
        Returns:
            True if episode is done, False otherwise
        """
        # Placeholder done condition
        # TODO: Implement based on specific task requirements
        return False


class DummyRLAgent(RLAgentInterface):
    """
    Dummy RL agent for testing purposes.
    This agent simply moves drones in a circular pattern.
    """
    
    def __init__(self, api_url: str = "http://localhost:5000"):
        super().__init__(api_url)
        self.step_count = 0
    
    def get_action(self, observation: Dict) -> Dict[int, Dict]:
        """
        Get action - moves friendly drones in a circular pattern.
        """
        actions = {}
        
        friendly_drones = observation.get('friendly_drones', [])
        
        for drone in friendly_drones:
            drone_id = drone['id']
            current_pos = drone['position']
            
            # Simple circular motion
            angle = self.step_count * 0.1
            radius = 2.0
            target_x = radius * np.cos(angle)
            target_y = radius * np.sin(angle)
            target_z = 0.5
            
            actions[drone_id] = {
                'position': [target_x, target_y, target_z]
            }
        
        self.step_count += 1
        return actions
    
    def train_step(self, observation: Dict, action: Dict, reward: float, next_observation: Dict, done: bool):
        """
        Training step - not implemented for dummy agent.
        """
        pass


# Placeholder for future RL implementations
class PPOAgent(RLAgentInterface):
    """
    PPO (Proximal Policy Optimization) agent.
    To be implemented later with actual PPO algorithm.
    """
    
    def __init__(self, api_url: str = "http://localhost:5000"):
        super().__init__(api_url)
        # TODO: Initialize PPO model
        logger.warning("PPOAgent not yet implemented - using placeholder")
    
    def get_action(self, observation: Dict) -> Dict[int, Dict]:
        """Get action from PPO policy"""
        # TODO: Implement PPO action selection
        return {}
    
    def train_step(self, observation: Dict, action: Dict, reward: float, next_observation: Dict, done: bool):
        """Perform PPO training step"""
        # TODO: Implement PPO training
        pass


class DQNAgent(RLAgentInterface):
    """
    DQN (Deep Q-Network) agent.
    To be implemented later with actual DQN algorithm.
    """
    
    def __init__(self, api_url: str = "http://localhost:5000"):
        super().__init__(api_url)
        # TODO: Initialize DQN model
        logger.warning("DQNAgent not yet implemented - using placeholder")
    
    def get_action(self, observation: Dict) -> Dict[int, Dict]:
        """Get action from DQN policy"""
        # TODO: Implement DQN action selection
        return {}
    
    def train_step(self, observation: Dict, action: Dict, reward: float, next_observation: Dict, done: bool):
        """Perform DQN training step"""
        # TODO: Implement DQN training
        pass


# Example usage
if __name__ == "__main__":
    # Example: Create and run a dummy agent
    agent = DummyRLAgent()
    
    print("Starting RL agent...")
    print("Make sure the simulation is running on http://localhost:5000")
    
    try:
        agent.run_episode(max_steps=100, step_delay=0.1)
    except KeyboardInterrupt:
        print("\nAgent stopped by user")
