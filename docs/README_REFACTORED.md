# Drone Swarm Simulation - Refactored System

## Overview

This is a comprehensive drone swarm simulation system built with MuJoCo physics engine, featuring support for friendly and hostile drones, RL agent integration, centralized API control, and web-based visualization.

## Architecture

### Core Modules

1. **drone_types.py** - Drone classes and type definitions
   - `DroneType`: Enum for FRIENDLY and HOSTILE drones
   - `Drone`: Main drone class with position, velocity, orientation
   - `DroneManager`: Manages all drones in the simulation
   - Velocity limiting (max 2.0 m/s for friendly, 1.5 m/s for hostile)
   - Kinematic motion (no dynamics)

2. **api_server.py** - Centralized REST API server
   - Flask-based REST API for drone control
   - WebRTC video streaming for drone cameras
   - Thread-safe operations
   - CORS enabled for web access

3. **rl_agent.py** - RL agent interface (stub for future implementation)
   - Abstract base class `RLAgentInterface`
   - Dummy agent for testing
   - Placeholders for PPO and DQN agents
   - API integration for observation and action

4. **test_scenarios.py** - Predefined test scenarios
   - `HostilePatrolScenario`: Hostile drone patrols while friendly drones observe
   - `FormationFlightScenario`: Friendly drones maintain formation
   - `InterceptionScenario`: Friendly drones intercept hostile drone
   - `SurveillanceScenario`: Friendly drones orbit hostile drone

5. **simulate_refactored.py** - Main simulation loop
   - MuJoCo physics integration
   - Offscreen rendering for cameras
   - GUI for drone configuration
   - Scenario execution

## Features

### Drone Types
- **Friendly Drones**: Controlled by RL agent or API, green color in simulation
- **Hostile Drones**: Can be scripted or controlled via API, red color in simulation

### Velocity Limiting
- All drones have hardcoded maximum velocities
- Smooth acceleration/deceleration with velocity constraints
- Kinematic motion only (no force-based dynamics)

### API Endpoints

#### Drone Information
- `GET /api/drones` - Get all drones
- `GET /api/drones/<id>` - Get specific drone

#### Drone Control
- `POST /api/drones/<id>/target` - Set target position and orientation
- `POST /api/drones/<id>/position` - Set target position only
- `POST /api/drones/<id>/orientation` - Set target orientation only

#### Drone Management
- `POST /api/drones/add` - Add new drone
- `DELETE /api/drones/<id>` - Remove drone

#### Video Streaming
- `POST /offer/<id>` - WebRTC offer for video streaming

### Web GUI

Two web interfaces are available:

1. **drone_control.html** - Original simple interface
2. **drone_control_new.html** - Enhanced modern interface with:
   - Beautiful gradient UI
   - Real-time drone statistics
   - Add/remove drones dynamically
   - Formation flight controls
   - Emergency stop button
   - Live video feeds

Access at: `http://localhost:5000`

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. GUI Mode (Interactive Configuration)

```bash
python simulate_refactored.py --gui
```

This opens a GUI where you can:
- Add friendly and hostile drones
- Configure positions and camera parameters
- Load/save configurations
- Load test scenarios

### 2. Config File Mode

```bash
python simulate_refactored.py --config config_new.json
```

### 3. Test Scenario Mode

```bash
# List available scenarios
python simulate_refactored.py --list-scenarios

# Run a specific scenario
python simulate_refactored.py --scenario hostile_patrol
```

Available scenarios:
- `hostile_patrol` - Hostile drone patrols back and forth
- `formation_flight` - Friendly drones maintain formation
- `interception` - Friendly drones intercept hostile drone
- `surveillance` - Friendly drones orbit hostile drone

### 4. Using the API

Once simulation is running, control drones via API:

```python
import requests

# Get all drones
response = requests.get('http://localhost:5000/api/drones')
drones = response.json()['drones']

# Set target position for drone 0
requests.post('http://localhost:5000/api/drones/0/position', 
              json={'position': [1.0, 2.0, 0.5]})

# Add a new hostile drone
requests.post('http://localhost:5000/api/drones/add',
              json={'type': 'hostile', 'position': [3.0, 0.0, 0.5]})
```

### 5. Using the RL Agent

```python
from rl_agent import DummyRLAgent

# Create agent
agent = DummyRLAgent(api_url='http://localhost:5000')

# Run episode
agent.run_episode(max_steps=100, step_delay=0.1)
```

## Configuration Files

### Standard Config Format (config_new.json)

```json
{
  "drones": [
    {
      "id": 0,
      "type": "friendly",
      "position": [1.0, 0.0, 0.5],
      "orientation": [0.7071, 0.7071, 0.0, 0.0],
      "camera_params": [90.0, -90.0, 0.0, 0.0],
      "max_velocity": 2.0
    }
  ]
}
```

### Test Scenario Config Format (test_scenario.json)

```json
{
  "scenario_name": "hostile_patrol",
  "description": "Hostile drone patrols back and forth",
  "drones": [
    {
      "id": 0,
      "type": "hostile",
      "position": [-3.0, 0.0, 0.5],
      "behavior": {
        "type": "patrol",
        "waypoints": [[-3.0, 0.0, 0.5], [3.0, 0.0, 0.5]]
      }
    }
  ]
}
```

## File Structure

```
simulations/
├── drone_types.py              # Drone classes and types
├── api_server.py               # REST API server
├── rl_agent.py                 # RL agent interface
├── test_scenarios.py           # Test scenarios
├── simulate_refactored.py      # Main simulation (NEW)
├── simulate.py                 # Original simulation (LEGACY)
├── config_new.json             # Example config with drone types
├── test_scenario.json          # Example test scenario
├── drone_control.html          # Original web GUI
├── drone_control_new.html      # Enhanced web GUI (RECOMMENDED)
├── requirements.txt            # Python dependencies
├── README_REFACTORED.md        # This file
└── description/
    ├── scene_generated.xml     # Generated MuJoCo scene
    └── assets/                 # 3D models and textures
```

## Key Differences from Original

### Original System (simulate.py)
- Single drone type
- Direct position control
- Basic web interface
- No RL integration
- Manual configuration only

### Refactored System (simulate_refactored.py)
- ✅ Friendly and hostile drone types
- ✅ Velocity-limited kinematic motion
- ✅ Centralized API architecture
- ✅ RL agent interface
- ✅ Test scenarios support
- ✅ Enhanced web GUI
- ✅ Modular code organization
- ✅ Extensive documentation

## Development

### Adding a New Scenario

1. Create a new class in `test_scenarios.py`:

```python
class MyScenario(Scenario):
    def __init__(self):
        super().__init__(name="my_scenario", description="My custom scenario")
    
    def setup(self, drone_manager):
        # Add drones
        pass
    
    def update(self, drone_manager, dt):
        # Update drone behaviors
        pass
```

2. Register in `SCENARIOS` dict:

```python
SCENARIOS = {
    "my_scenario": MyScenario,
    # ...
}
```

### Implementing RL Agent

1. Subclass `RLAgentInterface` in `rl_agent.py`
2. Implement `get_action()` and `train_step()` methods
3. Use `get_observation()` to get current state
4. Use `send_action()` to control drones

Example:

```python
class MyRLAgent(RLAgentInterface):
    def get_action(self, observation):
        # Your RL algorithm here
        actions = {}
        for drone in observation['friendly_drones']:
            actions[drone['id']] = {
                'position': [x, y, z]  # Computed by your policy
            }
        return actions
    
    def train_step(self, obs, action, reward, next_obs, done):
        # Your training logic here
        pass
```

## Performance

- Simulation runs at real-time speed (100 Hz physics, 30 Hz rendering)
- API server handles multiple concurrent requests
- WebRTC streaming at 30 FPS per drone
- Supports 10+ drones simultaneously

## Troubleshooting

### Issue: Drones not moving
- Check that target position is different from current position
- Verify velocity limits are not too low
- Check API responses for errors

### Issue: Video not streaming
- Ensure WebRTC ports are not blocked
- Check browser console for errors
- Verify STUN servers are accessible

### Issue: Simulation crashes
- Check MuJoCo XML is valid
- Verify all drone IDs are unique
- Check for NaN values in positions

## Future Enhancements

- [ ] Implement actual RL algorithms (PPO, DQN, etc.)
- [ ] Add collision detection and avoidance
- [ ] Implement swarm behaviors (flocking, consensus)
- [ ] Add more test scenarios
- [ ] Implement multi-agent RL
- [ ] Add sensor noise and uncertainty
- [ ] Implement communication between drones
- [ ] Add mission planning capabilities

## Credits

**Team**: SIH Track Titans  
**Date**: 2025  
**Framework**: MuJoCo, Flask, WebRTC, OpenCV

## License

This project is part of the Smart India Hackathon 2025 submission.
