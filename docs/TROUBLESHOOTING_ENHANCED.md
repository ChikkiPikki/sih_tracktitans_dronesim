# Troubleshooting Guide - Enhanced Features

## Installation Issues

### NetworkX Not Found

**Error**: `ModuleNotFoundError: No module named 'networkx'`

**Solution**:
```bash
pip install networkx==3.5
# Or reinstall all dependencies
pip install -r requirements.txt
```

### Flask-SocketIO Import Error

**Error**: `ModuleNotFoundError: No module named 'flask_socketio'`

**Solution**:
```bash
pip install Flask-SocketIO==5.3.6 python-socketio==5.11.0
```

### DearPyGui/PyQt6 Installation Fails

**Error**: Build errors when installing GUI libraries

**Solution**:
```bash
# DearPyGui and PyQt6 are optional for web-based dashboard
# You can skip them if only using web interface:
pip install -r requirements.txt --no-deps
pip install Flask Flask-CORS Flask-SocketIO networkx matplotlib numpy opencv-python mujoco
```

## Runtime Errors

### Scenario Config Not Found

**Error**: `FileNotFoundError: [Errno 2] No such file or directory: 'config/scenarios/...'`

**Solution**:
1. Ensure you're running from the `simulations/` directory
2. Check the scenario file exists:
   ```bash
   ls config/scenarios/
   ```
3. Use absolute path if needed:
   ```bash
   python simulate_enhanced.py --scenario "C:/full/path/to/scenario.json"
   ```

### Communication Model Update Fails

**Error**: `AttributeError: 'DroneManager' object has no attribute 'drones'`

**Solution**:
- Ensure you're using the correct DroneManager from `src.drone_types`
- Check that drone_manager is properly initialized before passing to comm_model

### Network Graph Empty

**Symptom**: Network graph shows no edges, only isolated nodes

**Causes & Solutions**:

1. **Drones out of range**:
   ```python
   # Check max_comm_range in config
   "communication": {
       "max_comm_range": 50.0  # Increase if drones are far apart
   }
   ```

2. **All links failed**:
   ```python
   # Check failure probability
   "communication": {
       "failure_prob_per_second": 0.01  # Reduce for more stable links
   }
   ```

3. **Graph not updating**:
   ```python
   # Ensure update is called each step
   network_graph.update_from_comm_model(comm_model, drone_manager)
   ```

### Subswarm Detection Not Working

**Symptom**: All drones in single subswarm despite network partition

**Debug Steps**:

1. Check network graph has multiple components:
   ```python
   components = network_graph.get_connected_components()
   print(f"Components: {len(components)}")
   ```

2. Verify subswarm manager is updating:
   ```python
   subswarm_manager.update(network_graph, drone_manager, sim_time)
   stats = subswarm_manager.get_statistics()
   print(f"Subswarms: {stats['num_subswarms']}")
   ```

3. Check for rapid reconnections masking splits

## Web Dashboard Issues

### Dashboard Not Loading

**Error**: `ERR_CONNECTION_REFUSED` in browser

**Solutions**:

1. **Check server is running**:
   ```bash
   # Look for this log message:
   # "Enhanced API server started on http://0.0.0.0:5000"
   ```

2. **Port already in use**:
   ```bash
   # Windows
   netstat -ano | findstr :5000
   # Kill process or change port in api_server_enhanced.py
   ```

3. **Firewall blocking**:
   - Allow Python through Windows Firewall
   - Or use `http://127.0.0.1:5000` instead of `localhost`

### SocketIO Not Connecting

**Symptom**: "Disconnected" status in dashboard, no real-time updates

**Debug Steps**:

1. **Check browser console** (F12):
   ```
   Look for: "WebSocket connection failed" or CORS errors
   ```

2. **Verify Flask-SocketIO installed**:
   ```bash
   pip show Flask-SocketIO
   ```

3. **Check SocketIO version compatibility**:
   ```bash
   pip install Flask-SocketIO==5.3.6 python-socketio==5.11.0
   ```

4. **Test connection manually**:
   ```javascript
   // In browser console
   const socket = io('http://localhost:5000');
   socket.on('connect', () => console.log('Connected!'));
   ```

### Network Graph Not Rendering

**Symptom**: Empty graph area, no nodes/edges visible

**Solutions**:

1. **Check D3.js loaded**:
   ```javascript
   // In browser console
   console.log(typeof d3);  // Should be 'object', not 'undefined'
   ```

2. **Check data format**:
   ```javascript
   // In browser console, after connecting
   socket.on('network_graph_update', (data) => {
       console.log('Nodes:', data.nodes.length);
       console.log('Edges:', data.edges.length);
   });
   ```

3. **SVG size issue**:
   - Check browser zoom level (100%)
   - Resize browser window to trigger redraw

### Charts Not Updating

**Symptom**: Chart.js charts show but don't update with new data

**Solutions**:

1. **Check Chart.js loaded**:
   ```javascript
   console.log(typeof Chart);  // Should be 'function'
   ```

2. **Verify telemetry data**:
   ```javascript
   socket.on('telemetry_update', (data) => {
       console.log('Comm stats:', data.comm_stats);
       console.log('Subswarm stats:', data.subswarm_stats);
   });
   ```

3. **Clear browser cache**: Ctrl+Shift+Delete

## Simulation Issues

### Video Streaming Lag During Comm Failures

**Expected**: Video should NOT lag during comm failures (independent systems)

**If experiencing lag**:

1. **Check CPU usage**:
   - Communication model updates may be CPU-intensive
   - Reduce update frequency or number of drones

2. **Reduce render FPS**:
   ```python
   # In simulate_enhanced.py
   render_interval = 1.0 / 15.0  # 15 FPS instead of 30
   ```

3. **Disable unnecessary features**:
   ```python
   # Skip graph updates during high load
   if step_count % 10 == 0:  # Update every 10 steps
       network_graph.update_from_comm_model(comm_model, drone_manager)
   ```

### High Memory Usage

**Symptom**: Memory grows continuously during simulation

**Causes & Solutions**:

1. **Logging accumulation**:
   ```python
   # Limit metrics history
   if len(self.metrics_history) > 1000:
       self.metrics_history = self.metrics_history[-1000:]
   ```

2. **Chart data accumulation**:
   ```javascript
   // In web dashboard
   if (chart.data.labels.length > 50) {  // Reduce from 100
       chart.data.labels.shift();
       chart.data.datasets[0].data.shift();
   }
   ```

3. **Frame provider cache**:
   ```python
   # Clear old frames periodically
   if step_count % 100 == 0:
       frame_provider.frames.clear()
   ```

### Monte-Carlo Runs Failing

**Error**: Runs crash or hang during parameter sweep

**Solutions**:

1. **Reduce parallelism**:
   ```python
   results = runner.run_sweep(
       parameter_sweeps=sweeps,
       parallel=False  # Run sequentially
   )
   ```

2. **Limit max_steps**:
   ```bash
   python simulate_enhanced.py --scenario config.json --runs 50 --max-steps 500
   ```

3. **Disable logging for sweeps**:
   ```bash
   python simulate_enhanced.py --scenario config.json --runs 50 --no-logging
   ```

4. **Check disk space**: Logs can be large for many runs

### Ground Assets Not Visible

**Symptom**: Assets defined in config but not appearing in simulation

**Debug**:

1. **Check asset manager initialized**:
   ```python
   print(f"Assets loaded: {len(ground_assets.assets)}")
   ```

2. **Verify positions**:
   ```python
   for asset in ground_assets.assets.values():
       print(f"{asset.asset_id}: {asset.position}")
   ```

3. **MuJoCo overlay not implemented**: 
   - Ground assets are tracked in simulation but not rendered in MuJoCo viewer
   - They are visible in web dashboard and affect intrusion detection

## Logging & Metrics Issues

### JSONL Files Corrupted

**Error**: `json.JSONDecodeError` when loading logs

**Solutions**:

1. **Check file not truncated**:
   ```bash
   # Each line should be valid JSON
   tail -n 5 logs/timesteps_*.jsonl
   ```

2. **Ensure proper finalization**:
   ```python
   # Always call finalize()
   sim_logger.finalize()
   ```

3. **Recover partial data**:
   ```python
   # Read line by line, skip invalid
   with open('logs/timesteps_*.jsonl', 'r') as f:
       for line in f:
           try:
               data = json.loads(line)
               # Process data
           except json.JSONDecodeError:
               continue  # Skip corrupted line
   ```

### CSV Export Empty

**Symptom**: `metrics_*.csv` file is empty or has only headers

**Causes**:

1. **No metrics logged**:
   ```python
   # Ensure log_timestep called
   if len(sim_logger.metrics_history) == 0:
       print("No metrics logged!")
   ```

2. **Metrics not flattened**:
   - Check nested dictionaries are properly flattened
   - Only int/float/str/bool values exported to CSV

### Aggregation Tool Fails

**Error**: `MetricsAggregator` fails to load runs

**Solutions**:

1. **Check log directory**:
   ```bash
   ls logs/
   # Should see: timesteps_*.jsonl, events_*.jsonl, summary_*.json
   ```

2. **Verify run IDs match**:
   ```python
   # All three files must have same run_id
   # timesteps_run_001.jsonl
   # events_run_001.jsonl
   # summary_run_001.json
   ```

3. **Use correct log directory**:
   ```bash
   python -m src.tools.aggregate_metrics --log-dir logs/
   ```

## Performance Optimization

### Slow Simulation

**Symptom**: Simulation runs slower than real-time

**Optimizations**:

1. **Reduce update frequency**:
   ```python
   # Update comm model every N steps
   if step_count % 5 == 0:
       comm_model.update(drone_manager, model.opt.timestep * 5)
   ```

2. **Simplify network graph**:
   ```python
   # Skip expensive graph metrics
   metrics = {
       'num_nodes': len(network_graph.graph.nodes),
       'num_edges': len(network_graph.graph.edges)
       # Skip density, clustering, etc.
   }
   ```

3. **Disable rendering**:
   ```python
   # Comment out cv2.imshow() calls for headless mode
   # Or reduce render_interval
   ```

4. **Reduce drone count**: Start with 4-6 drones for testing

### High CPU Usage

**Symptom**: 100% CPU usage, system unresponsive

**Solutions**:

1. **Add sleep in main loop**:
   ```python
   # Already implemented, but can increase:
   if elapsed < model.opt.timestep:
       time.sleep(model.opt.timestep - elapsed + 0.001)  # Extra 1ms
   ```

2. **Reduce broadcast frequency**:
   ```python
   # In api_server_enhanced.py
   self.broadcast_interval = 1.0  # Increase from 0.5s
   ```

3. **Limit SocketIO clients**: Disconnect unused dashboard tabs

## Configuration Errors

### Invalid JSON Syntax

**Error**: `json.JSONDecodeError: Expecting ',' delimiter`

**Solutions**:

1. **Validate JSON**:
   ```bash
   python -m json.tool config/scenarios/your_scenario.json
   ```

2. **Common mistakes**:
   - Missing commas between array/object elements
   - Trailing commas (not allowed in JSON)
   - Single quotes instead of double quotes
   - Comments (not allowed in standard JSON)

### Missing Required Fields

**Error**: `KeyError: 'drones'` or similar

**Solution**:

Check scenario has all required fields:
```json
{
  "scenario_name": "...",
  "drones": [...],           // Required
  "ground_assets": [...],    // Optional, can be []
  "communication": {...},    // Optional, uses defaults
  "comm_events": [...]       // Optional, can be []
}
```

### Invalid Drone Profile

**Error**: `KeyError: 'interceptor'` when loading agent profile

**Solutions**:

1. **Check profile exists** in `config/agents.json`
2. **Use valid profile name** or omit `"profile"` field to use defaults
3. **Verify agents.json syntax**

## Compatibility Issues

### MuJoCo Version Mismatch

**Error**: `AttributeError: module 'mujoco' has no attribute '...'`

**Solution**:
```bash
pip install mujoco==3.3.6
```

### NumPy Version Conflict

**Error**: `AttributeError: module 'numpy' has no attribute 'float'`

**Solution**:
```bash
pip install numpy==2.2.6
# Or update code to use np.float64 instead of np.float
```

### Python Version Too Old

**Error**: Various syntax errors or missing features

**Solution**:
```bash
python --version  # Should be 3.8+
# Upgrade Python if needed
```

## Getting Help

### Enable Debug Logging

```python
# At top of simulate_enhanced.py
logging.basicConfig(level=logging.DEBUG)
```

### Check System Info

```bash
python --version
pip list | grep -E "mujoco|flask|networkx|numpy"
```

### Minimal Reproduction

Create minimal scenario to isolate issue:

```json
{
  "scenario_name": "minimal_test",
  "drones": [
    {"id": 0, "type": "friendly", "position": [0, 0, 1]},
    {"id": 1, "type": "friendly", "position": [5, 0, 1]}
  ],
  "ground_assets": [],
  "communication": {"max_comm_range": 10.0}
}
```

### Common Error Patterns

| Error Message | Likely Cause | Quick Fix |
|---------------|--------------|-----------|
| `ModuleNotFoundError` | Missing dependency | `pip install <module>` |
| `FileNotFoundError` | Wrong directory | Run from `simulations/` |
| `KeyError` in config | Missing field | Add required field to JSON |
| `AttributeError` | Version mismatch | Check requirements.txt versions |
| `MemoryError` | Too many runs/logs | Reduce runs or disable logging |
| `ConnectionRefusedError` | Server not running | Start simulate_enhanced.py first |

### Still Having Issues?

1. Check existing documentation:
   - `docs/ENHANCED_FEATURES.md`
   - `docs/QUICK_REFERENCE.md`
   - `README.md`

2. Review example scenarios:
   - `config/scenarios/static_base_defense.json`
   - `config/scenarios/comm_partition_test.json`

3. Test with original simulation:
   ```bash
   python simulate.py --scenario hostile_patrol
   ```
   If this works, issue is specific to enhanced features.

4. Check logs for detailed error messages:
   - Console output
   - `logs/*.jsonl` files
   - Browser console (F12) for web issues
