"""
Example: RL Agent with Video Access
====================================
This script demonstrates how RL agents can access drone video streams.

The video access is completely abstracted - just call get_video_frame() or
get_observation_with_video() to get frames along with drone states.

Make sure the simulation is running:
    python simulate.py --scenario hostile_patrol

Then run this script:
    python examples/example_video_rl.py

Author: SIH Track Titans
Date: 2025
"""

import sys
import os
# Add parent directory to path to allow imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
import cv2
import time
from src.rl_agent import RLAgentInterface

class VisionBasedAgent(RLAgentInterface):
    """
    RL agent that uses video frames for decision making.
    This example detects hostile drones in the video and moves towards them.
    """
    
    def __init__(self, api_url="http://localhost:5000"):
        super().__init__(api_url, use_video=True)
        self.frame_history = []
        self.max_history = 5
    
    def get_action(self, observation):
        """
        Get action based on both drone states and video frames.
        """
        friendly_drones = observation.get('friendly_drones', [])
        hostile_drones = observation.get('hostile_drones', [])
        
        if not friendly_drones:
            return {}
        
        actions = {}
        
        # Get video frames for all friendly drones
        video_frames = self.get_all_video_frames(format='rgb', size=(224, 224))
        
        for drone in friendly_drones:
            drone_id = drone['id']
            
            # Get video frame for this drone
            frame = video_frames.get(drone_id)
            
            if frame is not None:
                # Analyze frame (simple example: detect red pixels for hostile drones)
                red_intensity = self._detect_red_objects(frame)
                
                # Store frame in history
                self._update_frame_history(drone_id, frame)
                
                # Make decision based on video
                if red_intensity > 0.1:
                    # Red object detected (hostile drone), move towards it
                    # In a real implementation, you'd use object detection/tracking
                    target = self._calculate_target_from_video(drone, hostile_drones)
                else:
                    # No hostile detected, patrol
                    target = self._patrol_behavior(drone)
            else:
                # No video available, use default behavior
                target = self._patrol_behavior(drone)
            
            actions[drone_id] = {'position': target}
        
        return actions
    
    def _detect_red_objects(self, frame):
        """Simple red object detection (for hostile drones)"""
        # Convert to HSV for better color detection
        hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
        
        # Define red color range
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])
        
        # Create masks
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask = mask1 + mask2
        
        # Calculate red intensity
        red_intensity = np.sum(mask) / (mask.shape[0] * mask.shape[1] * 255)
        
        return red_intensity
    
    def _update_frame_history(self, drone_id, frame):
        """Update frame history for temporal features"""
        if not hasattr(self, 'frame_histories'):
            self.frame_histories = {}
        
        if drone_id not in self.frame_histories:
            self.frame_histories[drone_id] = []
        
        self.frame_histories[drone_id].append(frame)
        
        # Keep only recent frames
        if len(self.frame_histories[drone_id]) > self.max_history:
            self.frame_histories[drone_id].pop(0)
    
    def _calculate_target_from_video(self, drone, hostile_drones):
        """Calculate target position based on video analysis"""
        # In a real implementation, you'd use object detection to locate
        # the hostile drone in the image and calculate its 3D position
        
        # For now, just move towards the first hostile drone
        if hostile_drones:
            hostile_pos = np.array(hostile_drones[0]['position'])
            drone_pos = np.array(drone['position'])
            
            # Move towards hostile
            direction = hostile_pos - drone_pos
            distance = np.linalg.norm(direction)
            
            if distance > 0.5:
                direction = direction / distance
                target = drone_pos + direction * 0.5
            else:
                target = drone_pos
            
            return target.tolist()
        
        return drone['position']
    
    def _patrol_behavior(self, drone):
        """Default patrol behavior when no hostile detected"""
        drone_pos = np.array(drone['position'])
        
        # Simple circular patrol
        angle = time.time() * 0.3
        radius = 2.0
        target = np.array([
            radius * np.cos(angle),
            radius * np.sin(angle),
            0.5
        ])
        
        return target.tolist()
    
    def train_step(self, observation, action, reward, next_observation, done):
        """Training step - would implement RL algorithm here"""
        pass


def example_1_basic_video_access():
    """Example 1: Basic video frame access"""
    print("\n=== Example 1: Basic Video Access ===")
    print("Getting video frames from drones...\n")
    
    from src.rl_agent import DummyRLAgent
    agent = DummyRLAgent()
    
    # Get observation
    observation = agent.get_observation()
    if observation is None:
        print("Failed to connect to simulation")
        return
    
    print(f"Found {len(observation['friendly_drones'])} friendly drones")
    print(f"Found {len(observation['hostile_drones'])} hostile drones\n")
    
    # Get video frames
    for drone in observation['friendly_drones']:
        drone_id = drone['id']
        
        # Get raw frame
        frame = agent.get_video_frame(drone_id)
        if frame is not None:
            print(f"Drone {drone_id}: Got frame with shape {frame.shape}")
        else:
            print(f"Drone {drone_id}: No frame available")
    
    print("\n✓ Basic video access complete")


def example_2_preprocessed_frames():
    """Example 2: Get preprocessed frames"""
    print("\n=== Example 2: Preprocessed Frames ===")
    print("Getting preprocessed frames (resized, normalized)...\n")
    
    from src.rl_agent import DummyRLAgent
    agent = DummyRLAgent()
    
    observation = agent.get_observation()
    if observation is None:
        return
    
    for drone in observation['friendly_drones'][:1]:  # Just first drone
        drone_id = drone['id']
        
        # Get preprocessed frame
        frame = agent.get_video_frame(
            drone_id,
            format='rgb',
            preprocess='both',
            size=(224, 224)
        )
        
        if frame is not None:
            print(f"Drone {drone_id}:")
            print(f"  Shape: {frame.shape}")
            print(f"  Type: {frame.dtype}")
            print(f"  Range: [{frame.min():.3f}, {frame.max():.3f}]")
    
    print("\n✓ Preprocessed frames complete")


def example_3_observation_with_video():
    """Example 3: Get observation with video frames"""
    print("\n=== Example 3: Observation with Video ===")
    print("Getting combined observation (states + video)...\n")
    
    from src.rl_agent import DummyRLAgent
    agent = DummyRLAgent()
    
    # Get observation with video
    observation = agent.get_observation_with_video(
        include_video=True,
        format='rgb',
        size=(224, 224)
    )
    
    if observation is None:
        return
    
    print(f"Observation keys: {list(observation.keys())}")
    print(f"Number of video frames: {len(observation.get('video_frames', {}))}")
    
    for drone_id, frame in observation.get('video_frames', {}).items():
        print(f"  Drone {drone_id}: {frame.shape}")
    
    print("\n✓ Observation with video complete")


def example_4_vision_based_agent():
    """Example 4: Vision-based agent"""
    print("\n=== Example 4: Vision-Based Agent ===")
    print("Running vision-based agent for 15 seconds...\n")
    
    agent = VisionBasedAgent()
    
    start_time = time.time()
    duration = 15.0
    step = 0
    
    while time.time() - start_time < duration:
        # Get observation
        observation = agent.get_observation()
        if observation is None:
            break
        
        # Get action (uses video internally)
        action = agent.get_action(observation)
        
        # Send action
        agent.send_action(action)
        
        # Print status
        if step % 10 == 0:
            print(f"Step {step}: Processing video and controlling {len(action)} drones")
        
        step += 1
        time.sleep(0.1)
    
    print(f"\n✓ Vision-based agent ran for {step} steps")


def example_5_save_video_frames():
    """Example 5: Save video frames to disk"""
    print("\n=== Example 5: Save Video Frames ===")
    print("Saving video frames to disk...\n")
    
    from src.rl_agent import DummyRLAgent
    import os
    
    agent = DummyRLAgent()
    observation = agent.get_observation()
    
    if observation is None:
        return
    
    # Create output directory
    output_dir = "video_frames"
    os.makedirs(output_dir, exist_ok=True)
    
    # Save frames for each drone
    for drone in observation['friendly_drones'] + observation['hostile_drones']:
        drone_id = drone['id']
        drone_type = drone['type']
        
        frame = agent.get_video_frame(drone_id)
        if frame is not None:
            filename = f"{output_dir}/drone_{drone_id}_{drone_type}.jpg"
            cv2.imwrite(filename, frame)
            print(f"Saved: {filename}")
    
    print(f"\n✓ Frames saved to {output_dir}/")


def example_6_frame_analysis():
    """Example 6: Analyze video frames"""
    print("\n=== Example 6: Frame Analysis ===")
    print("Analyzing video frames for objects...\n")
    
    from src.rl_agent import DummyRLAgent
    agent = DummyRLAgent()
    
    observation = agent.get_observation()
    if observation is None:
        return
    
    for drone in observation['friendly_drones'][:1]:
        drone_id = drone['id']
        
        # Get frame
        frame = agent.get_video_frame(drone_id, format='rgb')
        if frame is None:
            continue
        
        # Analyze frame
        print(f"Drone {drone_id} frame analysis:")
        
        # Color analysis
        mean_color = frame.mean(axis=(0, 1))
        print(f"  Mean RGB: [{mean_color[0]:.1f}, {mean_color[1]:.1f}, {mean_color[2]:.1f}]")
        
        # Brightness
        brightness = frame.mean()
        print(f"  Brightness: {brightness:.1f}")
        
        # Detect edges (simple)
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = edges.sum() / (edges.shape[0] * edges.shape[1])
        print(f"  Edge density: {edge_density:.4f}")
    
    print("\n✓ Frame analysis complete")


def main():
    """Run all examples"""
    print("=" * 60)
    print("RL Agent Video Access Examples")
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
            print("Start the simulation first!")
            return
        
        print(f"Connected! Found {len(observation['friendly_drones'])} friendly and "
              f"{len(observation['hostile_drones'])} hostile drones\n")
        
        # Run examples
        example_1_basic_video_access()
        time.sleep(1)
        
        example_2_preprocessed_frames()
        time.sleep(1)
        
        example_3_observation_with_video()
        time.sleep(1)
        
        example_4_vision_based_agent()
        time.sleep(1)
        
        example_5_save_video_frames()
        time.sleep(1)
        
        example_6_frame_analysis()
        
        print("\n" + "=" * 60)
        print("All video examples completed successfully!")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
