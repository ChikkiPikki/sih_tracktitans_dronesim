# Quick Start Guide

## Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

## Running the Simulation

### Option 1: Test Scenario (Recommended for First Run)

Run the hostile patrol scenario where a hostile drone patrols back and forth while friendly drones observe:

```bash
python simulate.py --scenario hostile_patrol
```

### Option 2: GUI Configuration

Launch the GUI to configure drones manually:

```bash
python simulate.py --gui
```

In the GUI:
- Click "Add Friendly Drone" or "Add Hostile Drone"
- Enter position and camera parameters
- Click "Start Simulation"

### Option 3: Load from Config

Use a pre-configured setup:

```bash
python simulate.py --config config/config_new.json
```

## Accessing the Web Interface

Once the simulation is running, open your browser and go to:

```
http://localhost:5000
```

**Note:** The enhanced modern UI is automatically served from `web/drone_control_new.html`.

### Web Interface Features:
- View all drones with live camera feeds
- Control drone positions in real-time
- Add/remove drones dynamically
- View statistics (total, friendly, hostile counts)
- Emergency stop all drones
- Formation flight controls

## Using the API

### Python API Control

Run the example API control script:

```bash
python examples/example_api_control.py
```

This demonstrates:
- Getting drone information
- Moving drones to positions
- Adding new drones
- Circular motion patterns
- Formation patterns
- Tracking hostile drones

### Manual API Calls

```python
import requests

# Get all drones
response = requests.get('http://localhost:5000/api/drones')
drones = response.json()['drones']

# Move drone 0 to position [1, 2, 0.5]
requests.post('http://localhost:5000/api/drones/0/position',
              json={'position': [1.0, 2.0, 0.5]})

# Add a new hostile drone
requests.post('http://localhost:5000/api/drones/add',
              json={'type': 'hostile', 'position': [3.0, 0.0, 0.5]})
```

## Using the RL Agent

Run the example RL agent script:

```bash
python examples/example_rl_agent.py
```

This demonstrates:
- Tracking agent (orbit around hostile drone)
- Interception agent (intercept hostile drones)
- Formation agent (maintain formations)

## Available Test Scenarios

List all available scenarios:

```bash
python simulate.py --list-scenarios
```

Run a specific scenario:

```bash
# Hostile drone patrols while friendly drones observe
python simulate.py --scenario hostile_patrol

# Friendly drones maintain formation
python simulate.py --scenario formation_flight

# Friendly drones intercept hostile drone
python simulate.py --scenario interception

# Friendly drones perform surveillance
python simulate.py --scenario surveillance
```

## Configuration Files

### Standard Config (config_new.json)

```json
{
  "drones": [
    {
      "id": 0,
      "type": "friendly",
      "position": [1.0, 0.0, 0.5],
      "camera_params": [90.0, -90.0, 0.0, 0.0],
      "max_velocity": 2.0
    }
  ]
}
```

### Test Scenario Config (test_scenario.json)

```json
{
  "scenario_name": "hostile_patrol",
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

## Controls

### Simulation Window
- Close the MuJoCo viewer window to stop simulation
- Press 'q' in any OpenCV camera window to quit

### Web Interface
- **Update Position**: Change X, Y, Z values and click "Update Position"
- **Join Formation**: Make friendly drones form a circular pattern
- **Emergency Stop**: Stop all drones immediately
- **Add Drone**: Add new friendly or hostile drones
- **Refresh Drones**: Update drone information

## Troubleshooting

### "Cannot connect to API"
- Make sure the simulation is running first
- Check that port 5000 is not blocked

### "Camera not found"
- This is normal for the first run
- The cameras are generated dynamically

### Drones not moving
- Check that target position is different from current position
- Verify the drone type supports movement
- Check the web console for errors

### Video not streaming
- WebRTC requires STUN servers (Google's are used by default)
- Check browser console for WebRTC errors
- Try refreshing the page

## Next Steps

1. **Implement RL Algorithm**: Edit `src/rl_agent.py` to add your RL algorithm
2. **Create Custom Scenarios**: Add new scenarios in `src/test_scenarios.py`
3. **Modify Drone Behavior**: Edit `src/drone_types.py` to change physics
4. **Enhance Web UI**: Modify `web/drone_control_new.html` for custom controls

## File Structure

```
simulations/
├── simulate.py                 # Main simulation (USE THIS)
├── requirements.txt            # Dependencies
├── src/                        # Core modules
│   ├── drone_types.py          # Drone classes
│   ├── api_server.py           # REST API
│   ├── rl_agent.py             # RL agent interface
│   ├── video_client.py         # Video access
│   └── test_scenarios.py       # Test scenarios
├── examples/                   # Example scripts
│   ├── example_api_control.py
│   ├── example_rl_agent.py
│   └── example_video_rl.py
├── config/                     # Configuration files
│   ├── config_new.json
│   └── test_scenario.json
├── web/                        # Web interface
│   └── drone_control_new.html
├── docs/                       # Documentation
│   └── ...
└── description/                # MuJoCo scene files
```

## Support

For detailed documentation, see `docs/README_REFACTORED.md`

For issues or questions, refer to the inline comments in the code files.
