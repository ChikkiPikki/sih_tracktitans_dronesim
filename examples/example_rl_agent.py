"""
Example RL Agent Usage
=======================
This script demonstrates how to use the RL agent interface to control drones.

Make sure the simulation is running before executing this script:
    python simulate.py --scenario hostile_patrol

Then run this script:
    python examples/example_rl_agent.py

Author: SIH Track Titans
Date: 2025
"""

import sys
import os
# Add parent directory to path to allow imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
import time
from src.rl_agent import RLAgentInterface


class SimpleTrackingAgent(RLAgentInterface):
    """
    Simple RL agent that makes friendly drones track and surround hostile drones.
    This is a rule-based agent for demonstration purposes.
    """
    
    def __init__(self, api_url="http://localhost:5000"):
        super().__init__(api_url)
        self.orbit_radius = 2.5
        self.orbit_speed = 0.3
        self.time_step = 0
    
    def get_action(self, observation):
        """
        Get action: Make friendly drones orbit around hostile drones.
        """
        friendly_drones = observation.get('friendly_drones', [])
        hostile_drones = observation.get('hostile_drones', [])
        
        if not friendly_drones or not hostile_drones:
            return {}
        
        # Target the first hostile drone
        hostile_pos = np.array(hostile_drones[0]['position'])
        
        actions = {}
        
        for i, drone in enumerate(friendly_drones):
            drone_id = drone['id']
            
            # Calculate orbit position
            angle = i * (2 * np.pi / len(friendly_drones)) + self.time_step * self.orbit_speed
            offset = np.array([
                self.orbit_radius * np.cos(angle),
                self.orbit_radius * np.sin(angle),
                0.0
            ])
            
            target_position = hostile_pos + offset
            
            actions[drone_id] = {
                'position': target_position.tolist()
            }
        
        self.time_step += 1
        return actions
    
    def train_step(self, observation, action, reward, next_observation, done):
        """
        Training step - not implemented for this simple agent.
        """
        pass
    
    def calculate_reward(self, observation, action, next_observation):
        """
        Calculate reward based on how well drones are tracking the hostile drone.
        """
        friendly_drones = next_observation.get('friendly_drones', [])
        hostile_drones = next_observation.get('hostile_drones', [])
        
        if not friendly_drones or not hostile_drones:
            return 0.0
        
        hostile_pos = np.array(hostile_drones[0]['position'])
        
        # Reward based on distance to target orbit
        total_reward = 0.0
        
        for drone in friendly_drones:
            drone_pos = np.array(drone['position'])
            distance_to_hostile = np.linalg.norm(drone_pos - hostile_pos)
            
            # Reward for being at the right distance
            distance_error = abs(distance_to_hostile - self.orbit_radius)
            reward = -distance_error
            
            total_reward += reward
        
        return total_reward / len(friendly_drones)


class InterceptionAgent(RLAgentInterface):
    """
    Agent that makes friendly drones intercept hostile drones.
    """
    
    def __init__(self, api_url="http://localhost:5000"):
        super().__init__(api_url)
        self.interception_distance = 0.5
    
    def get_action(self, observation):
        """
        Get action: Make friendly drones intercept hostile drones.
        """
        friendly_drones = observation.get('friendly_drones', [])
        hostile_drones = observation.get('hostile_drones', [])
        
        if not friendly_drones or not hostile_drones:
            return {}
        
        actions = {}
        
        # Assign each friendly drone to intercept a hostile drone
        for i, drone in enumerate(friendly_drones):
            drone_id = drone['id']
            
            # Select hostile drone to intercept (round-robin)
            hostile_idx = i % len(hostile_drones)
            hostile = hostile_drones[hostile_idx]
            
            hostile_pos = np.array(hostile['position'])
            hostile_vel = np.array(hostile['velocity'])
            
            # Predict future position
            prediction_time = 2.0  # seconds
            predicted_pos = hostile_pos + hostile_vel * prediction_time
            
            actions[drone_id] = {
                'position': predicted_pos.tolist()
            }
        
        return actions
    
    def train_step(self, observation, action, reward, next_observation, done):
        """Training step - not implemented"""
        pass
    
    def calculate_reward(self, observation, action, next_observation):
        """
        Calculate reward based on interception success.
        """
        friendly_drones = next_observation.get('friendly_drones', [])
        hostile_drones = next_observation.get('hostile_drones', [])
        
        if not friendly_drones or not hostile_drones:
            return 0.0
        
        total_reward = 0.0
        
        for friendly in friendly_drones:
            friendly_pos = np.array(friendly['position'])
            
            # Find closest hostile
            min_distance = float('inf')
            for hostile in hostile_drones:
                hostile_pos = np.array(hostile['position'])
                distance = np.linalg.norm(friendly_pos - hostile_pos)
                min_distance = min(min_distance, distance)
            
            # Reward for being close to hostile
            if min_distance < self.interception_distance:
                reward = 10.0  # Successfully intercepted
            else:
                reward = -min_distance  # Closer is better
            
            total_reward += reward
        
        return total_reward / len(friendly_drones)


class FormationAgent(RLAgentInterface):
    """
    Agent that makes friendly drones maintain a formation.
    """
    
    def __init__(self, api_url="http://localhost:5000", formation_type='circle'):
        super().__init__(api_url)
        self.formation_type = formation_type
        self.formation_center = np.array([0.0, 0.0, 0.8])
        self.formation_radius = 2.0
        self.time_step = 0
    
    def get_action(self, observation):
        """
        Get action: Maintain formation.
        """
        friendly_drones = observation.get('friendly_drones', [])
        
        if not friendly_drones:
            return {}
        
        actions = {}
        
        # Move formation center in a circle
        orbit_angle = self.time_step * 0.1
        orbit_radius = 3.0
        self.formation_center = np.array([
            orbit_radius * np.cos(orbit_angle),
            orbit_radius * np.sin(orbit_angle),
            0.8
        ])
        
        for i, drone in enumerate(friendly_drones):
            drone_id = drone['id']
            
            if self.formation_type == 'circle':
                angle = i * (2 * np.pi / len(friendly_drones))
                offset = np.array([
                    self.formation_radius * np.cos(angle),
                    self.formation_radius * np.sin(angle),
                    0.0
                ])
            elif self.formation_type == 'line':
                offset = np.array([i * 1.0 - len(friendly_drones) * 0.5, 0.0, 0.0])
            elif self.formation_type == 'v_shape':
                offset = np.array([
                    abs(i - len(friendly_drones) / 2) * 0.5,
                    (i - len(friendly_drones) / 2) * 0.5,
                    0.0
                ])
            else:
                offset = np.array([0.0, 0.0, 0.0])
            
            target_position = self.formation_center + offset
            
            actions[drone_id] = {
                'position': target_position.tolist()
            }
        
        self.time_step += 1
        return actions
    
    def train_step(self, observation, action, reward, next_observation, done):
        """Training step - not implemented"""
        pass


def example_1_tracking_agent():
    """Example 1: Use tracking agent"""
    print("\n=== Example 1: Tracking Agent ===")
    print("Friendly drones will orbit around hostile drone for 15 seconds...")
    
    agent = SimpleTrackingAgent()
    
    start_time = time.time()
    duration = 15.0
    
    while time.time() - start_time < duration:
        # Get observation
        observation = agent.get_observation()
        if observation is None:
            print("Failed to get observation")
            break
        
        # Get action from agent
        action = agent.get_action(observation)
        
        # Send action
        agent.send_action(action)
        
        # Calculate and print reward
        reward = agent.calculate_reward(observation, action, observation)
        print(f"Time: {time.time() - start_time:.1f}s, Reward: {reward:.2f}", end='\r')
        
        time.sleep(0.1)
    
    print("\n✓ Tracking agent example complete")


def example_2_interception_agent():
    """Example 2: Use interception agent"""
    print("\n=== Example 2: Interception Agent ===")
    print("Friendly drones will intercept hostile drones for 15 seconds...")
    
    agent = InterceptionAgent()
    
    start_time = time.time()
    duration = 15.0
    
    while time.time() - start_time < duration:
        observation = agent.get_observation()
        if observation is None:
            break
        
        action = agent.get_action(observation)
        agent.send_action(action)
        
        reward = agent.calculate_reward(observation, action, observation)
        print(f"Time: {time.time() - start_time:.1f}s, Reward: {reward:.2f}", end='\r')
        
        time.sleep(0.1)
    
    print("\n✓ Interception agent example complete")


def example_3_formation_agent():
    """Example 3: Use formation agent"""
    print("\n=== Example 3: Formation Agent ===")
    
    formations = ['circle', 'line', 'v_shape']
    
    for formation in formations:
        print(f"\nMaintaining {formation} formation for 10 seconds...")
        
        agent = FormationAgent(formation_type=formation)
        
        start_time = time.time()
        duration = 10.0
        
        while time.time() - start_time < duration:
            observation = agent.get_observation()
            if observation is None:
                break
            
            action = agent.get_action(observation)
            agent.send_action(action)
            
            print(f"Time: {time.time() - start_time:.1f}s", end='\r')
            
            time.sleep(0.1)
        
        print(f"\n✓ {formation} formation complete")


def main():
    """Run all examples"""
    print("=" * 60)
    print("RL Agent Examples")
    print("=" * 60)
    print("\nMake sure the simulation is running at http://localhost:5000")
    print("Recommended: python simulate.py --scenario hostile_patrol")
    print("Press Ctrl+C to stop at any time\n")
    
    try:
        # Test connection
        from src.rl_agent import DummyRLAgent
        test_agent = DummyRLAgent()
        observation = test_agent.get_observation()
        
        if observation is None:
            print("Error: Cannot connect to simulation API")
            print("Start the simulation with: python simulate.py --scenario hostile_patrol")
            return
        
        print(f"Connected! Found {len(observation['friendly_drones'])} friendly and "
              f"{len(observation['hostile_drones'])} hostile drones\n")
        
        # Run examples
        example_1_tracking_agent()
        time.sleep(2)
        
        example_2_interception_agent()
        time.sleep(2)
        
        example_3_formation_agent()
        
        print("\n" + "=" * 60)
        print("All RL agent examples completed successfully!")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
