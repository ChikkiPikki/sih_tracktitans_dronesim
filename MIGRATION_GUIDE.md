# Migration Guide: Old System → Refactored System

## Overview

This guide helps you transition from the old `simulate.py` to the new refactored system.

## Quick Migration

### If you were using:
```bash
python simulate.py --config config.json
```

### Now use:
```bash
python simulate_refactored.py --config config.json  # Still works!
# OR use new config format:
python simulate_refactored.py --config config_new.json
```

## Key Differences

### 1. Main Script Name
- **Old**: `simulate.py`
- **New**: `simulate_refactored.py`

### 2. Configuration Format

#### Old Format (still supported)
```json
{
  "drone_positions": [[1.0, 0.0, 0.0]],
  "camera_params": [[90.0, -90.0, 0.0, 0.0]]
}
```

#### New Format (recommended)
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

### 3. API Endpoints

#### Old Endpoint
```python
# Move drone
requests.post('http://localhost:5000/move_drone/0',
              json={'x': 1.0, 'y': 2.0, 'z': 0.5})
```

#### New Endpoint (recommended)
```python
# Move drone
requests.post('http://localhost:5000/api/drones/0/position',
              json={'position': [1.0, 2.0, 0.5]})
```

**Note**: Old endpoint still works for backward compatibility!

### 4. Web Interface

- **Old**: `drone_control.html` (basic UI)
- **New**: `drone_control_new.html` (enhanced UI)
- Both accessible at `http://localhost:5000`
- New UI is served by default

## Step-by-Step Migration

### Step 1: Update Your Config File

If you have an old config file, you can:

**Option A**: Keep using it (backward compatible)
```bash
python simulate_refactored.py --config old_config.json
```

**Option B**: Convert to new format

Old `config.json`:
```json
{
  "drone_positions": [
    [1.0, 0.0, 0.0],
    [2.0, 0.0, 0.0]
  ],
  "camera_params": [
    [90.0, -90.0, 0.0, 0.0],
    [90.0, -90.0, 0.0, 0.0]
  ]
}
```

New `config_new.json`:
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
      "type": "friendly",
      "position": [2.0, 0.0, 0.5],
      "camera_params": [90.0, -90.0, 0.0, 0.0],
      "max_velocity": 2.0
    }
  ]
}
```

### Step 2: Update Your Control Scripts

If you have scripts that control drones via API:

**Old Code**:
```python
import requests

# Move drone
response = requests.post('http://localhost:5000/move_drone/0',
                        json={'x': 1.0, 'y': 2.0, 'z': 0.5})
```

**New Code** (recommended):
```python
import requests

# Move drone
response = requests.post('http://localhost:5000/api/drones/0/position',
                        json={'position': [1.0, 2.0, 0.5]})

# Get drone info
response = requests.get('http://localhost:5000/api/drones/0')
drone_info = response.json()['drone']

# Add new drone
response = requests.post('http://localhost:5000/api/drones/add',
                        json={'type': 'friendly', 'position': [3.0, 0.0, 0.5]})
```

**Note**: Old endpoint `/move_drone/<id>` still works!

### Step 3: Update Web Interface Usage

If you were using the web interface:

1. Open `http://localhost:5000` (same as before)
2. You'll see the new enhanced UI automatically
3. All old functionality still works, plus new features:
   - Add/remove drones dynamically
   - View drone types (friendly/hostile)
   - Formation controls
   - Emergency stop

### Step 4: Add Drone Types (Optional)

If you want to use friendly/hostile drone types:

```json
{
  "drones": [
    {
      "id": 0,
      "type": "friendly",  // Add this
      "position": [1.0, 0.0, 0.5],
      "camera_params": [90.0, -90.0, 0.0, 0.0],
      "max_velocity": 2.0
    },
    {
      "id": 1,
      "type": "hostile",   // Add this
      "position": [0.0, 2.0, 0.5],
      "camera_params": [60.0, 0.0, 0.0, 0.0],
      "max_velocity": 1.5
    }
  ]
}
```

## New Features You Can Use

### 1. Test Scenarios

Instead of manually configuring drones:

```bash
python simulate_refactored.py --scenario hostile_patrol
```

### 2. RL Agent Integration

Control drones with RL agents:

```python
from rl_agent import DummyRLAgent

agent = DummyRLAgent()
agent.run_episode(max_steps=100)
```

### 3. Enhanced API

Use new API endpoints:

```python
# Get all drones
drones = requests.get('http://localhost:5000/api/drones').json()['drones']

# Set target position and orientation
requests.post('http://localhost:5000/api/drones/0/target',
              json={
                  'position': [1.0, 2.0, 0.5],
                  'orientation': [0.7071, 0.7071, 0.0, 0.0]
              })
```

### 4. Velocity Limiting

Drones now have velocity limits:

```json
{
  "max_velocity": 2.0  // meters per second
}
```

## Common Migration Issues

### Issue 1: "Module not found"

**Problem**: Import errors when running new system

**Solution**: Install updated dependencies
```bash
pip install -r requirements.txt
```

### Issue 2: Old config not loading

**Problem**: Old config file doesn't work

**Solution**: The new system supports old format. If it doesn't work, check JSON syntax:
```bash
python -m json.tool config.json
```

### Issue 3: API endpoint not found

**Problem**: Getting 404 errors on API calls

**Solution**: Update to new endpoints or use legacy endpoints:
- Old: `/move_drone/<id>` (still works)
- New: `/api/drones/<id>/position` (recommended)

### Issue 4: Web interface looks different

**Problem**: Web interface changed

**Solution**: This is expected! The new UI is enhanced. If you prefer the old UI:
1. Rename `drone_control.html` to `drone_control_old.html`
2. Rename `drone_control_new.html` to `drone_control.html`

## Compatibility Matrix

| Feature | Old System | New System | Compatible? |
|---------|-----------|-----------|-------------|
| Config format (old) | ✅ | ✅ | Yes |
| Config format (new) | ❌ | ✅ | N/A |
| `/move_drone/<id>` | ✅ | ✅ | Yes |
| `/api/drones/*` | ❌ | ✅ | N/A |
| Basic web UI | ✅ | ✅ | Yes |
| Enhanced web UI | ❌ | ✅ | N/A |
| Drone types | ❌ | ✅ | N/A |
| Test scenarios | ❌ | ✅ | N/A |
| RL agent | ❌ | ✅ | N/A |
| Velocity limiting | ❌ | ✅ | N/A |

## Recommended Migration Path

### Phase 1: Drop-in Replacement
1. Replace `simulate.py` with `simulate_refactored.py`
2. Keep using old config files
3. Keep using old API endpoints
4. Test that everything works

### Phase 2: Update Config
1. Convert config files to new format
2. Add drone types (friendly/hostile)
3. Add velocity limits
4. Test with new config

### Phase 3: Update API Calls
1. Update scripts to use new API endpoints
2. Use new features (get drone info, add/remove drones)
3. Test API integration

### Phase 4: Adopt New Features
1. Try test scenarios
2. Experiment with RL agents
3. Use enhanced web UI
4. Create custom scenarios

## Rollback Plan

If you need to rollback to the old system:

1. Use the old script:
```bash
python simulate.py --config config.json
```

2. The old system is preserved and unchanged

3. Your old config files still work with the old system

## Getting Help

- **Quick Start**: See `QUICKSTART.md`
- **Full Documentation**: See `README_REFACTORED.md`
- **Examples**: Run `example_api_control.py` and `example_rl_agent.py`
- **Changes**: See `CHANGES_SUMMARY.md`

## Summary

The new system is **backward compatible** with:
- ✅ Old config files
- ✅ Old API endpoints
- ✅ Old web interface

You can migrate gradually:
1. Start by just changing the script name
2. Gradually adopt new features
3. Update config files when ready
4. Update API calls when ready

No breaking changes - everything still works!
