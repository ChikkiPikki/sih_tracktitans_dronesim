# Quick Reference Card

## 🚀 Common Commands

```bash
# Install (first time only)
pip install -r requirements.txt
pip install -e .  # Optional but recommended

# Start simulation
python simulate.py --gui                          # GUI mode
python simulate.py --scenario hostile_patrol      # Scenario mode
python simulate.py --config config/config_new.json # Config mode
python simulate.py --list-scenarios               # List scenarios

# Run examples (choose one method)
python examples/example_api_control.py            # Direct execution
python -m examples.example_api_control            # Module syntax
```

## 📦 Common Imports

```python
# Core modules
from src.drone_types import Drone, DroneType, DroneManager
from src.api_server import APIServer
from src.rl_agent import RLAgentInterface, DummyRLAgent
from src.video_client import VideoClient, VideoStream
from src.test_scenarios import get_scenario, list_scenarios

# Or use package import
from src import (
    Drone, DroneType, DroneManager,
    APIServer, RLAgentInterface, VideoClient
)
```

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/drones` | GET | Get all drones |
| `/api/drones/<id>` | GET | Get specific drone |
| `/api/drones/<id>/position` | POST | Set position |
| `/api/drones/<id>/orientation` | POST | Set orientation |
| `/api/drones/<id>/target` | POST | Set both |
| `/api/drones/add` | POST | Add drone |
| `/api/drones/<id>` | DELETE | Remove drone |
| `/api/drones/<id>/frame` | GET | Get video (JPEG) |
| `/api/drones/<id>/frame/raw` | GET | Get video (raw) |
| `/api/frames` | GET | Get all videos |

## 💻 Code Snippets

### Control Drone via API
```python
import requests

# Move drone 0 to position [1, 2, 0.5]
requests.post('http://localhost:5000/api/drones/0/position',
              json={'position': [1.0, 2.0, 0.5]})

# Add hostile drone
requests.post('http://localhost:5000/api/drones/add',
              json={'type': 'hostile', 'position': [3.0, 0.0, 0.5]})
```

### Create RL Agent
```python
from src.rl_agent import RLAgentInterface

class MyAgent(RLAgentInterface):
    def get_action(self, observation):
        actions = {}
        for drone in observation['friendly_drones']:
            actions[drone['id']] = {'position': [0, 0, 0.5]}
        return actions

agent = MyAgent()
agent.run_episode(max_steps=1000)
```

### Access Video Frames
```python
from src.rl_agent import RLAgentInterface

class VisionAgent(RLAgentInterface):
    def get_action(self, observation):
        # Get preprocessed frame
        frame = self.get_video_frame(
            drone_id=0,
            format='rgb',
            preprocess='both',
            size=(224, 224)
        )
        
        # Use frame for decision making
        features = process_frame(frame)
        action = compute_action(features)
        return action
```

### Direct Video Access
```python
from src.video_client import VideoClient

client = VideoClient()

# Get single frame
frame = client.get_frame(drone_id=0)

# Get all frames
frames = client.get_all_frames(format='rgb', size=(224, 224))
```

### Create Custom Scenario
```python
from src.test_scenarios import Scenario
from src.drone_types import Drone, DroneType
import numpy as np

class MyScenario(Scenario):
    def __init__(self):
        super().__init__("my_scenario", "My custom scenario")
    
    def initialize_drones(self):
        return [
            Drone(0, DroneType.FRIENDLY, np.array([1, 0, 0.5])),
            Drone(1, DroneType.HOSTILE, np.array([0, 2, 0.5]))
        ]
    
    def update(self, drone_manager, dt):
        # Update drone behavior
        pass
```

## 📁 File Locations

```
Core Modules:       src/
Examples:           examples/
Configurations:     config/
Web Interface:      web/
Documentation:      docs/
MuJoCo Scenes:      description/
```

## 🎯 Test Scenarios

```bash
python simulate.py --scenario hostile_patrol      # Patrol scenario
python simulate.py --scenario formation_flight    # Formation scenario
python simulate.py --scenario interception        # Interception scenario
python simulate.py --scenario surveillance        # Surveillance scenario
```

## 🌐 Web Interface

- **URL**: http://localhost:5000
- **File**: `web/drone_control_new.html`
- **Features**: Live video, drone control, statistics, formations

## 📊 Configuration Format

```json
{
  "drones": [
    {
      "id": 0,
      "type": "friendly",
      "position": [1.0, 0.0, 0.5],
      "orientation": [0.7071, 0.7071, 0.0, 0.0],
      "velocity": [0.0, 0.0, 0.0],
      "target_position": [1.0, 0.0, 0.5],
      "target_orientation": [0.7071, 0.7071, 0.0, 0.0],
      "camera_params": [90.0, -90.0, 0.0, 0.0],
      "max_velocity": 2.0
    }
  ]
}
```

## 🔧 Troubleshooting

| Problem | Solution |
|---------|----------|
| Import errors | Run from project root, check virtual env |
| API connection failed | Ensure simulation is running |
| No video frames | Wait a few seconds for initialization |
| Port 5000 in use | Stop other Flask apps or change port |

## 📚 Documentation

- **Main**: `README.md`
- **Quick Start**: `docs/QUICKSTART.md`
- **Full Docs**: `docs/README_REFACTORED.md`
- **Video Guide**: `docs/VIDEO_ACCESS_GUIDE.md`
- **Migration**: `docs/MIGRATION_GUIDE.md`

## 🎓 Learning Path

1. **Start**: Read `README.md`
2. **Quick Start**: Follow `docs/QUICKSTART.md`
3. **Run Examples**: Try all 3 example scripts
4. **Create Agent**: Implement custom RL agent
5. **Add Scenario**: Create custom test scenario
6. **Deep Dive**: Read `docs/README_REFACTORED.md`

## 💡 Tips

- Always run from project root directory
- Use virtual environment for dependencies
- Check logs for debugging information
- Start with simple scenarios first
- Use examples as templates for your code
- Read inline comments in source files

## 🚨 Common Mistakes

❌ Running from wrong directory
✅ Always run from `simulations/` directory

❌ Old import paths: `from drone_types import ...`
✅ New import paths: `from src.drone_types import ...`

❌ Old file paths: `config_new.json`
✅ New file paths: `config/config_new.json`

❌ Not activating virtual environment
✅ Activate: `source env/bin/activate` (Linux/Mac) or `env\Scripts\activate` (Windows)

## 📞 Quick Help

```bash
# Get help
python simulate.py --help

# List scenarios
python simulate.py --list-scenarios

# Check Python version
python --version  # Should be 3.8+

# Check dependencies
pip list | grep mujoco
pip list | grep flask
```

## 🎯 Quick Test

```bash
# 1. Install
pip install -r requirements.txt

# 2. Run
python simulate.py --scenario hostile_patrol

# 3. Open browser
# Go to http://localhost:5000

# 4. Run example
python examples/example_api_control.py
```

If all steps work, you're ready to go! 🎉
