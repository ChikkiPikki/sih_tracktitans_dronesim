# Enhanced Features Guide

## Overview

The enhanced simulation system includes:
- **Communication Model**: Realistic link failures, latency, bandwidth
- **Network Graph**: NetworkX-based topology with real-time visualization
- **Subswarms**: Automatic detection and merge/split handling
- **Ground Assets**: Protected zones with intrusion detection
- **Extended Parameters**: Rich per-agent physics, sensors, energy, AI
- **Real-time Dashboard**: SocketIO-powered web interface with D3.js graphs
- **Monte-Carlo Harness**: Parameter sweeps and statistical analysis
- **Enhanced Logging**: JSONL timestep logs, event tracking, CSV export

## Quick Start

### Run Enhanced Simulation

```bash
# Install additional dependencies
pip install -r requirements.txt

# Run with scenario
python simulate_enhanced.py --scenario config/scenarios/static_base_defense.json

# Run Monte-Carlo sweep (50 runs)
python simulate_enhanced.py --scenario config/scenarios/comm_partition_test.json --runs 50 --outdir results/

# Open enhanced web dashboard
# Navigate to: http://localhost:5000
```

### Access Enhanced Web Interface

The enhanced dashboard provides:
- **Live Network Graph**: D3.js force-directed graph showing comm links
- **Real-time Metrics**: Communication uptime, subswarm count charts
- **Telemetry**: Per-drone battery, position, subswarm membership
- **Statistics**: Network stats, subswarm info, asset status

## Command-Line Flags

```bash
python simulate_enhanced.py [OPTIONS]

Options:
  --scenario PATH       Path to scenario JSON config (required)
  --runs N             Number of Monte-Carlo runs (default: 1)
  --outdir DIR         Output directory for results (default: results/)
  --seed N             Random seed for reproducibility
  --max-steps N        Maximum simulation steps
  --no-logging         Disable logging
```

## Configuration Files

### Scenario Configuration

Location: `config/scenarios/*.json`

```json
{
  "scenario_name": "static_base_defense",
  "description": "Defend bases from hostile intrusion",
  "duration": 120.0,
  "drones": [
    {
      "id": 0,
      "type": "friendly",
      "profile": "interceptor",
      "position": [10.0, 10.0, 1.0],
      "camera_params": [60.0, -45.0, 0.0, 0.0],
      "max_velocity": 3.5
    }
  ],
  "ground_assets": [
    {
      "asset_id": "base_alpha",
      "type": "HQ",
      "position": [12.5, -7.2, 0.0],
      "box_size": [3.0, 3.0, 1.5],
      "protected_radius": 40.0
    }
  ],
  "communication": {
    "max_comm_range": 50.0,
    "failure_prob_per_second": 0.02,
    "failure_duration_mean": 5.0,
    "comm_latency_mean": 15.0
  },
  "comm_events": [
    {
      "start_time": 30.0,
      "duration": 10.0,
      "failure_type": "spatial",
      "affected_drones": [0],
      "spread_radius": 25.0,
      "failure_percent": 0.7
    }
  ]
}
```

### Agent Profiles

Location: `config/agents.json`

Defines drone profiles with parameters, sensors, energy, and behavior:

```json
{
  "agent_profiles": {
    "scout": {
      "parameters": {
        "mass": 0.8,
        "max_velocity": 3.0,
        "comm_range": 60.0
      },
      "sensors": {
        "camera_fov": 90.0,
        "has_lidar": false,
        "gps_accuracy": 0.3
      },
      "energy": {
        "battery_capacity": 4000.0,
        "hover_power": 40.0
      },
      "behavior": {
        "aggression": 0.2,
        "caution": 0.8,
        "cooperation": 0.9
      }
    }
  }
}
```

### Communication Events

Location: `config/comm_events.json`

Schedule communication failures:

```json
{
  "events": [
    {
      "start_time": 10.0,
      "duration": 5.0,
      "failure_type": "scheduled",
      "affected_drones": [0, 1]
    },
    {
      "start_time": 30.0,
      "duration": 10.0,
      "failure_type": "spatial",
      "affected_drones": [2],
      "spread_radius": 20.0,
      "failure_percent": 0.8
    }
  ]
}
```

## API Endpoints (Enhanced)

### Network & Communication

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/network/graph` | GET | Get current network graph |
| `/api/network/stats` | GET | Get network statistics |
| `/api/subswarms` | GET | Get all subswarms |
| `/api/assets` | GET | Get ground assets |

### SocketIO Events

**Client → Server:**
- `connect`: Establish connection
- `request_telemetry`: Request telemetry snapshot
- `request_network_graph`: Request graph snapshot
- `start_broadcast`: Start real-time broadcasting
- `stop_broadcast`: Stop broadcasting

**Server → Client:**
- `telemetry_update`: Real-time telemetry data
- `network_graph_update`: Network graph updates
- `connection_response`: Connection confirmation

## Python API

### Communication Model

```python
from src.comm.comm_model import CommunicationModel, CommFailureEvent, CommFailureType

# Create communication model
comm_model = CommunicationModel(
    max_comm_range=50.0,
    failure_prob_per_second=0.01,
    failure_duration_mean=5.0
)

# Update each timestep
comm_model.update(drone_manager, dt)

# Get statistics
stats = comm_model.get_statistics()
print(f"Uptime: {stats['uptime_percent']:.1f}%")
print(f"Active links: {stats['active_links']}")

# Schedule failure event
event = CommFailureEvent(
    start_time=10.0,
    duration=5.0,
    affected_drones=[0, 1],
    failure_type=CommFailureType.SCHEDULED
)
comm_model.schedule_failure_event(event)
```

### Network Graph

```python
from src.comm.network_graph import NetworkGraphManager

# Create graph manager
network_graph = NetworkGraphManager()

# Update from comm model
network_graph.update_from_comm_model(comm_model, drone_manager)

# Get metrics
metrics = network_graph.get_graph_metrics()
print(f"Components: {metrics['num_components']}")
print(f"Density: {metrics['density']:.3f}")

# Export for visualization
graph_data = network_graph.export_for_visualization()
# Returns: {'nodes': [...], 'edges': [...], 'metrics': {...}}
```

### Subswarm Manager

```python
from src.comm.subswarm_manager import SubswarmManager, MergePolicy

# Create subswarm manager
subswarm_manager = SubswarmManager(merge_policy=MergePolicy.IMMEDIATE)

# Update each timestep
subswarm_manager.update(network_graph, drone_manager, simulation_time)

# Get subswarm for drone
subswarm = subswarm_manager.get_subswarm_for_drone(drone_id=0)
print(f"Members: {subswarm.members}")
print(f"Leader: {subswarm.leader_id}")

# Get statistics
stats = subswarm_manager.get_statistics()
print(f"Num subswarms: {stats['num_subswarms']}")
print(f"Avg size: {stats['avg_subswarm_size']:.1f}")
```

### Ground Assets

```python
from src.ground_assets import GroundAssetManager, GroundAsset, AssetType

# Create asset manager
ground_assets = GroundAssetManager()

# Add asset
asset = GroundAsset(
    asset_id="base_alpha",
    asset_type=AssetType.HQ,
    position=np.array([10.0, 5.0, 0.0]),
    protected_radius=40.0
)
ground_assets.add_asset(asset)

# Update each timestep
ground_assets.update(drone_manager, simulation_time)

# Get statistics
stats = ground_assets.get_statistics(simulation_time)
print(f"Unattended: {stats['unattended_assets']}")
print(f"Intrusions: {stats['total_intrusions']}")
```

### Extended Drone Parameters

```python
from src.agents.extended_drone import ExtendedDroneManager, DroneParameters, EnergyModel

# Create extended drone manager
extended_manager = ExtendedDroneManager(base_drone_manager)

# Wrap drone with extended capabilities
params = DroneParameters(mass=1.2, max_velocity=3.5, comm_range=60.0)
energy = EnergyModel(battery_capacity=5000.0, hover_power=50.0)
extended = extended_manager.wrap_drone(drone, params, None, energy)

# Update each timestep
extended_manager.update_all(dt)

# Get full state
state = extended.get_full_state()
print(f"Battery: {state['energy']['battery_percent']:.1f}%")
print(f"Distance traveled: {state['telemetry']['total_distance']:.1f}m")
```

### Logging & Metrics

```python
from src.logging_metrics import SimulationLogger, MetricsCollector

# Create logger
logger = SimulationLogger(output_dir="logs", run_id="test_run_001")

# Log timestep data
logger.log_timestep(timestamp=1.5, data={
    'comm_stats': comm_model.get_statistics(),
    'graph_stats': network_graph.get_graph_metrics()
})

# Log event
logger.log_event(timestamp=10.0, event_type='link_failure', event_data={
    'drone_a': 0,
    'drone_b': 1
})

# Finalize and export
logger.finalize()
logger.export_to_csv()

# Metrics collector
collector = MetricsCollector()
collector.start()
collector.record_comm_uptime(95.5)
collector.record_subswarm_size(2.3)
collector.stop()
summary = collector.get_summary()
```

### Monte-Carlo Simulation

```python
from src.tools.monte_carlo import MonteCarloRunner, ParameterSweep

# Create runner
runner = MonteCarloRunner(base_config=config, output_dir="results")

# Define parameter sweeps
sweeps = [
    ParameterSweep('failure_prob_per_second', [0.01, 0.02, 0.05]),
    ParameterSweep('max_comm_range', [40.0, 50.0, 60.0])
]

# Run sweep
results = runner.run_sweep(
    parameter_sweeps=sweeps,
    num_runs_per_config=10,
    max_steps=1000,
    parallel=True
)

# Save results
runner.save_results()
runner.export_to_csv()

# Get summary
summary = runner.get_summary_statistics()
```

## Sample Scenarios

### 1. Static Base Defense
**File**: `config/scenarios/static_base_defense.json`

Friendly interceptors and surveillance drones defend ground bases from hostile intrusion. Tests asset protection and interception.

### 2. Communication Partition Test
**File**: `config/scenarios/comm_partition_test.json`

Tests subswarm formation when network partitions, and merge behavior when reconnected. Ideal for testing communication resilience.

### 3. Swarm Patrol
**File**: `config/scenarios/swarm_patrol.json`

Large swarm with dynamic communication failures. Tests scalability and coordination under degraded communication.

## Metrics & Analysis

### Logged Metrics

**Per Timestep** (JSONL format):
- Communication stats (uptime, active/failed links, latency)
- Graph metrics (components, density, avg degree)
- Subswarm stats (count, sizes, cohesion)
- Asset stats (unattended, intrusions)

**Events** (JSONL format):
- Link failures and reconnections
- Subswarm merges and splits
- Asset intrusions
- Node failures

### Aggregation

```bash
# Aggregate metrics from multiple runs
python -m src.tools.aggregate_metrics --log-dir logs/ --output aggregated.csv

# Generate report
python -m src.tools.aggregate_metrics --log-dir logs/ --report report.json
```

## Visualization

### Web Dashboard

The enhanced web dashboard (`drone_control_enhanced.html`) provides:

1. **Network Graph**: Live D3.js force-directed graph
   - Green nodes = friendly drones
   - Red nodes = hostile drones
   - Line thickness = signal strength
   - Dashed lines = failed links

2. **Time-Series Charts**: Chart.js line charts
   - Communication uptime over time
   - Subswarm count over time

3. **Statistics Panels**:
   - Network stats (links, uptime, latency)
   - Subswarm stats (count, sizes, merges/splits)
   - Asset stats (unattended, intrusions)
   - Per-drone telemetry (position, battery, subswarm)

### SocketIO Connection

```javascript
// Connect to server
const socket = io('http://localhost:5000');

// Start receiving updates
socket.emit('start_broadcast');

// Handle telemetry updates
socket.on('telemetry_update', (data) => {
    console.log('Comm uptime:', data.comm_stats.uptime_percent);
    console.log('Subswarms:', data.subswarm_stats.num_subswarms);
});

// Handle network graph updates
socket.on('network_graph_update', (data) => {
    updateGraph(data.nodes, data.edges);
});
```

## Troubleshooting

### No Network Graph Shown

**Cause**: NetworkX not updating or no active links

**Solution**:
1. Check drones are within `max_comm_range`
2. Verify communication model is being updated
3. Check for complete network failure events

### Video Lag Under Comm Outage

**Expected Behavior**: Video streaming is independent of drone communication network. Camera feeds should continue even during comm failures.

**If experiencing lag**:
1. Reduce render FPS in simulate_enhanced.py
2. Check system resources (CPU/GPU)
3. Reduce number of drones

### SocketIO Connection Failed

**Cause**: Flask-SocketIO not installed or port blocked

**Solution**:
```bash
pip install Flask-SocketIO python-socketio
# Check firewall allows port 5000
```

### High Memory Usage in Monte-Carlo

**Cause**: Logging all timesteps for many runs

**Solution**:
- Use `--no-logging` flag for parameter sweeps
- Reduce `max_steps`
- Process runs sequentially instead of parallel

## Performance Tips

1. **Reduce Logging Frequency**: Log every N seconds instead of every timestep
2. **Limit Graph Updates**: Update network graph every few steps, not every step
3. **Disable Rendering**: For Monte-Carlo runs, disable MuJoCo viewer
4. **Parallel Execution**: Use `parallel=True` in MonteCarloRunner for multi-core
5. **Prune History**: Limit chart history to last N points in web dashboard

## Advanced Usage

### Custom Failure Models

Extend `CommunicationModel` to implement custom failure patterns:

```python
class CustomCommModel(CommunicationModel):
    def _apply_stochastic_failures(self, dt):
        # Custom failure logic
        for link in self.links.values():
            if custom_condition(link):
                link.failed = True
```

### Custom Merge Policies

Implement custom subswarm merge behavior:

```python
class TrustBasedMerge(SubswarmManager):
    def _handle_merges(self, merge_events, simulation_time):
        for event in merge_events:
            if self.compute_trust(event) > threshold:
                super()._handle_merges([event], simulation_time)
```

### Custom Metrics

Add custom metrics to logging:

```python
log_data = {
    'comm_stats': comm_model.get_statistics(),
    'custom_metric': compute_custom_metric(drone_manager)
}
sim_logger.log_timestep(timestamp, log_data)
```

## Next Steps

1. **Explore Scenarios**: Run all three sample scenarios
2. **Create Custom Scenario**: Define your own mission profile
3. **Run Parameter Sweep**: Test different communication parameters
4. **Analyze Results**: Use aggregation tools to compare runs
5. **Extend System**: Add custom failure models or merge policies
6. **Integrate RL**: Connect reinforcement learning agents

## References

- **NetworkX Documentation**: https://networkx.org/
- **D3.js Force Layout**: https://d3js.org/
- **Flask-SocketIO**: https://flask-socketio.readthedocs.io/
- **Chart.js**: https://www.chartjs.org/
