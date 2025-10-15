# Drone Swarm Simulation System

A comprehensive drone swarm simulation system with support for friendly/hostile drones, RL agent integration, video streaming, REST API control, **communication network modeling, subswarm detection, and real-time visualization**.

## 🆕 Enhanced Features (New!)

- **Communication Model**: Realistic link failures, latency, bandwidth constraints
- **Network Graph**: NetworkX-based topology with live D3.js visualization
- **Subswarm Detection**: Automatic detection and merge/split handling
- **Ground Assets**: Protected zones with intrusion detection
- **Extended Parameters**: Rich per-agent physics, sensors, energy, AI
- **Real-time Dashboard**: SocketIO-powered web interface
- **Monte-Carlo Harness**: Parameter sweeps and statistical analysis
- **Enhanced Logging**: JSONL timestep logs, event tracking, CSV export

👉 **See [Enhanced Features Guide](docs/ENHANCED_FEATURES.md) for details**

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Optional: Install as editable package (recommended)
pip install -e .

# Run original simulation
python simulate.py --gui
python simulate.py --scenario hostile_patrol

# Run ENHANCED simulation with network features
python simulate_enhanced.py --scenario config/scenarios/static_base_defense.json

# Run Monte-Carlo parameter sweep (50 runs)
python simulate_enhanced.py --scenario config/scenarios/comm_partition_test.json --runs 50 --outdir results/
```

Open web interface at: **http://localhost:5000**
- Original dashboard: `drone_control_new.html`
- **Enhanced dashboard**: `drone_control_enhanced.html` (with network graph!)

## Features

- ✅ **Friendly and Hostile Drones** - Visual distinction and separate control
- ✅ **Velocity Limiting** - Realistic kinematic motion with max velocity constraints
- ✅ **REST API** - Complete programmatic control via HTTP endpoints
- ✅ **RL Agent Integration** - Abstract interface for reinforcement learning
- ✅ **Video Streaming** - Direct access to drone camera feeds
- ✅ **Test Scenarios** - Predefined scenarios for testing
- ✅ **Web GUI** - Modern, responsive web interface
- ✅ **MuJoCo Physics** - High-fidelity physics simulation
- 🆕 **Communication Network** - Realistic failures, latency, bandwidth
- 🆕 **Subswarm Detection** - Automatic partition and merge handling
- 🆕 **Network Visualization** - Live D3.js force-directed graph
- 🆕 **Ground Assets** - Protected zones with intrusion detection
- 🆕 **Monte-Carlo Harness** - Parameter sweeps and analysis

## Project Structure

```
simulations/
├── simulate.py                  # Original simulation script
├── simulate_enhanced.py         # 🆕 Enhanced simulation with network features
├── requirements.txt             # Python dependencies
│
├── src/                         # Core modules
│   ├── drone_types.py           # Drone classes and types
│   ├── api_server.py            # REST API server
│   ├── api_server_enhanced.py   # 🆕 Enhanced API with SocketIO
│   ├── rl_agent.py              # RL agent interface
│   ├── ground_assets.py         # 🆕 Ground assets manager
│   ├── logging_metrics.py       # 🆕 Enhanced logging
│   │
│   ├── comm/                    # 🆕 Communication module
│   │   ├── comm_model.py        # Communication failures
│   │   ├── network_graph.py     # NetworkX graph manager
│   │   └── subswarm_manager.py  # Subswarm detection
│   │
│   ├── agents/                  # 🆕 Extended agent parameters
│   │   └── extended_drone.py    # Rich parameterization
│   │
│   └── tools/                   # 🆕 Analysis tools
│       ├── monte_carlo.py       # Monte-Carlo runner
│       └── aggregate_metrics.py # Metrics aggregation
│
├── examples/                    # Example scripts
│   ├── example_api_control.py
│   ├── example_rl_agent.py
│   └── example_video_rl.py
│
├── config/                      # Configuration files
│   ├── config_new.json          # Main config
│   ├── agents.json              # 🆕 Agent profiles
│   ├── comm_events.json         # 🆕 Comm failure events
│   └── scenarios/               # 🆕 Scenario configs
│       ├── static_base_defense.json
│       ├── comm_partition_test.json
│       └── swarm_patrol.json
│
├── web/                         # Web interface
│   ├── drone_control_new.html
│   └── drone_control_enhanced.html  # 🆕 Enhanced dashboard
│
├── docs/                        # Documentation
│   ├── QUICKSTART.md
│   ├── ENHANCED_FEATURES.md     # 🆕 Enhanced features guide
│   ├── TROUBLESHOOTING_ENHANCED.md  # 🆕 Troubleshooting
│   └── [other docs...]
│
└── description/                 # MuJoCo scene files
    ├── scene.xml
    └── assets/
```

## Usage Examples

### 1. Run Simulation

```bash
# GUI mode
python simulate.py --gui

# Scenario mode
python simulate.py --scenario hostile_patrol

# Config mode
python simulate.py --config config/config_new.json

# List available scenarios
python simulate.py --list-scenarios
```

### 2. Control via API

```python
import requests

# Get all drones
response = requests.get('http://localhost:5000/api/drones')
drones = response.json()['drones']

# Move drone 0
requests.post('http://localhost:5000/api/drones/0/position',
              json={'position': [1.0, 2.0, 0.5]})

# Add hostile drone
requests.post('http://localhost:5000/api/drones/add',
              json={'type': 'hostile', 'position': [3.0, 0.0, 0.5]})
```

### 3. RL Agent

```python
from src.rl_agent import RLAgentInterface

class MyAgent(RLAgentInterface):
    def get_action(self, observation):
        # Your RL algorithm here
        actions = {}
        for drone in observation['friendly_drones']:
            actions[drone['id']] = {'position': [0, 0, 0.5]}
        return actions

agent = MyAgent()
agent.run_episode(max_steps=1000)
```

### 4. Video Access

```python
from src.rl_agent import RLAgentInterface

class VisionAgent(RLAgentInterface):
    def get_action(self, observation):
        # Get video frame
        frame = self.get_video_frame(drone_id=0, format='rgb', size=(224, 224))
        
        # Process with your vision model
        features = your_model(frame)
        action = your_policy(features)
        
        return action
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/drones` | GET | Get all drones |
| `/api/drones/<id>` | GET | Get specific drone |
| `/api/drones/<id>/position` | POST | Set target position |
| `/api/drones/<id>/orientation` | POST | Set target orientation |
| `/api/drones/<id>/target` | POST | Set position + orientation |
| `/api/drones/add` | POST | Add new drone |
| `/api/drones/<id>` | DELETE | Remove drone |
| `/api/drones/<id>/frame` | GET | Get video frame (JPEG) |
| `/api/drones/<id>/frame/raw` | GET | Get raw frame (numpy) |
| `/api/frames` | GET | Get all frames |

## Test Scenarios

Available scenarios:
- **hostile_patrol** - Hostile drone patrols while friendly drones observe
- **formation_flight** - Friendly drones maintain formation
- **interception** - Friendly drones intercept hostile drone
- **surveillance** - Drones perform surveillance pattern

## Examples

Run example scripts:

```bash
# Method 1: Direct execution (works after adding path in script)
python examples/example_api_control.py
python examples/example_rl_agent.py
python examples/example_video_rl.py

# Method 2: Using module syntax (alternative)
python -m examples.example_api_control
python -m examples.example_rl_agent
python -m examples.example_video_rl

# Method 3: After installing package (pip install -e .)
python examples/example_api_control.py
```

## Documentation

### Core Documentation
- **[Quick Start Guide](docs/QUICKSTART.md)** - Get started quickly
- **[Full Documentation](docs/README_REFACTORED.md)** - Complete system docs
- **[Video Access Guide](docs/VIDEO_ACCESS_GUIDE.md)** - Video streaming for RL
- **[Changes Summary](docs/CHANGES_SUMMARY.md)** - What's new
- **[Migration Guide](docs/MIGRATION_GUIDE.md)** - Upgrade from old version

### Enhanced Features Documentation 🆕
- **[Enhanced Features Guide](docs/ENHANCED_FEATURES.md)** - Complete guide to new features
- **[Troubleshooting Enhanced](docs/TROUBLESHOOTING_ENHANCED.md)** - Debug enhanced features
- **[Quick Reference](docs/QUICK_REFERENCE.md)** - Command reference

## Configuration

Example configuration file (`config/config_new.json`):

```json
{
  "drones": [
    {
      "id": 0,
      "type": "friendly",
      "position": [1.0, 0.0, 0.5],
      "camera_params": [90.0, -90.0, 0.0, 0.0],
      "max_velocity": 2.0
    },
    {
      "id": 1,
      "type": "hostile",
      "position": [0.0, 2.0, 0.5],
      "camera_params": [60.0, -90.0, 0.0, 0.0],
      "max_velocity": 1.5
    }
  ]
}
```

## Requirements

- Python 3.8+
- MuJoCo 3.0+
- OpenCV
- Flask
- NumPy
- See `requirements.txt` for full list

## Installation

```bash
# Clone repository
cd simulations

# Create virtual environment
python -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Development

### Adding Custom Scenarios

Edit `src/test_scenarios.py`:

```python
class MyScenario(Scenario):
    def initialize_drones(self):
        # Create drones
        pass
    
    def update(self, drone_manager, dt):
        # Update drone behavior
        pass
```

### Implementing RL Algorithms

Edit `src/rl_agent.py`:

```python
class PPOAgent(RLAgentInterface):
    def get_action(self, observation):
        # PPO algorithm
        pass
    
    def train_step(self, observation, action, reward, next_observation, done):
        # Training logic
        pass
```

## Troubleshooting

**Cannot connect to API:**
- Ensure simulation is running
- Check port 5000 is not blocked

**No video frames:**
- Wait a few seconds for cameras to initialize
- Check drone ID exists

**Import errors:**
- Ensure you're in the simulations directory
- Check virtual environment is activated

## License

SIH Track Titans - 2025

## Authors

SIH Track Titans Team

## Support

For issues and questions, see the documentation in the `docs/` folder.
