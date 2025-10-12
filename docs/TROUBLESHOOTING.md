# Troubleshooting Guide

## Common Issues and Solutions

### ❌ ModuleNotFoundError: No module named 'src'

**Problem:**
```
ModuleNotFoundError: No module named 'src'
```

**Solutions:**

#### Solution 1: Install as Package (Recommended)
```bash
pip install -e .
```
This installs the project in editable mode, making all modules accessible.

#### Solution 2: Run from Project Root
Always run scripts from the `simulations/` directory:
```bash
# Correct (from simulations/ directory)
python examples/example_rl_agent.py

# Wrong (from examples/ directory)
cd examples
python example_rl_agent.py  # This will fail!
```

#### Solution 3: Use Module Syntax
```bash
python -m examples.example_rl_agent
python -m examples.example_video_rl
python -m examples.example_api_control
```

#### Solution 4: Path Already Added
The example scripts now automatically add the parent directory to the Python path, so direct execution should work:
```bash
python examples/example_rl_agent.py
```

---

### ❌ Cannot connect to API

**Problem:**
```
Error: Cannot connect to simulation API
```

**Solutions:**

1. **Start the simulation first:**
   ```bash
   python simulate.py --scenario hostile_patrol
   ```

2. **Check if port 5000 is available:**
   ```bash
   # Windows
   netstat -ano | findstr :5000
   
   # Linux/Mac
   lsof -i :5000
   ```

3. **Verify the simulation is running:**
   - Open http://localhost:5000 in browser
   - You should see the web interface

---

### ❌ No video frames available

**Problem:**
```
Failed to get frame for drone 0: 404
```

**Solutions:**

1. **Wait a few seconds** - Cameras need time to initialize
2. **Check drone exists:**
   ```python
   import requests
   response = requests.get('http://localhost:5000/api/drones')
   print(response.json())
   ```
3. **Verify simulation is running** with drones

---

### ❌ Import errors in custom code

**Problem:**
```python
from src.rl_agent import RLAgentInterface  # Fails
```

**Solutions:**

#### For Scripts in Project Root:
```python
from src.rl_agent import RLAgentInterface  # Works
```

#### For Scripts in Subdirectories:
```python
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.rl_agent import RLAgentInterface  # Now works
```

#### After Installing Package:
```python
from src.rl_agent import RLAgentInterface  # Always works
```

---

### ❌ MuJoCo errors

**Problem:**
```
Error: MuJoCo not found
```

**Solutions:**

1. **Install MuJoCo:**
   ```bash
   pip install mujoco
   ```

2. **Check version:**
   ```bash
   python -c "import mujoco; print(mujoco.__version__)"
   ```
   Should be 3.0.0 or higher

---

### ❌ OpenCV errors

**Problem:**
```
ImportError: No module named 'cv2'
```

**Solutions:**

```bash
pip install opencv-python
```

---

### ❌ Flask errors

**Problem:**
```
ModuleNotFoundError: No module named 'flask'
```

**Solutions:**

```bash
pip install Flask Flask-CORS
```

---

### ❌ Virtual environment not activated

**Problem:**
Packages installed but still getting import errors

**Solutions:**

**Windows:**
```bash
env\Scripts\activate
```

**Linux/Mac:**
```bash
source env/bin/activate
```

**Verify:**
```bash
which python  # Should show path to env/bin/python
pip list      # Should show installed packages
```

---

### ❌ Permission errors on Windows

**Problem:**
```
PermissionError: [WinError 5] Access is denied
```

**Solutions:**

1. **Run as administrator** (if necessary)
2. **Check antivirus** - May be blocking Python
3. **Use different port:**
   Edit `src/api_server.py` and change port from 5000 to 5001

---

### ❌ WebRTC video not working

**Problem:**
Video streams not showing in web interface

**Solutions:**

1. **Check browser console** for errors
2. **Try different browser** (Chrome recommended)
3. **Check firewall** settings
4. **Refresh the page**

---

### ❌ Drones not moving

**Problem:**
Drones stay in place despite commands

**Solutions:**

1. **Check target position is different** from current position
2. **Verify drone type** supports movement
3. **Check velocity limits** - Movement may be slow
4. **Look at console logs** for errors

---

## Quick Diagnostic Commands

### Check Installation
```bash
# Check Python version (should be 3.8+)
python --version

# Check if in virtual environment
which python  # Linux/Mac
where python  # Windows

# List installed packages
pip list

# Check specific packages
pip show mujoco
pip show flask
```

### Check Project Structure
```bash
# From simulations/ directory
ls -la          # Linux/Mac
dir             # Windows

# Should see: src/, examples/, config/, web/, docs/
```

### Test Imports
```python
# Test from Python REPL
python
>>> import sys
>>> print(sys.path)  # Should include current directory
>>> from src.drone_types import Drone
>>> print("Success!")
```

### Test API
```bash
# Start simulation
python simulate.py --scenario hostile_patrol

# In another terminal, test API
curl http://localhost:5000/api/drones

# Or in Python
python -c "import requests; print(requests.get('http://localhost:5000/api/drones').json())"
```

---

## Installation Checklist

- [ ] Python 3.8+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Package installed: `pip install -e .` (optional but recommended)
- [ ] Can import: `python -c "from src.drone_types import Drone"`
- [ ] Can run simulation: `python simulate.py --gui`
- [ ] Can access web UI: http://localhost:5000
- [ ] Can run examples: `python examples/example_api_control.py`

---

## Still Having Issues?

1. **Check all files are in correct locations** (see `REORGANIZATION.md`)
2. **Verify you're in the right directory** (should be `simulations/`)
3. **Check Python path** includes project root
4. **Review error messages carefully** - They usually indicate the problem
5. **Check inline comments** in code files
6. **Read documentation** in `docs/` folder

---

## Getting Help

If you're still stuck:

1. **Check the error message** - What file and line?
2. **Verify the file exists** at that location
3. **Check imports** in that file
4. **Ensure you're running from** `simulations/` directory
5. **Try the module syntax**: `python -m examples.example_rl_agent`
6. **Install as package**: `pip install -e .`

---

## Common Workflow

```bash
# 1. Activate virtual environment
source env/bin/activate  # or env\Scripts\activate on Windows

# 2. Install/update dependencies
pip install -r requirements.txt
pip install -e .

# 3. Start simulation
python simulate.py --scenario hostile_patrol

# 4. In another terminal, run examples
python examples/example_api_control.py

# 5. Open web interface
# Navigate to http://localhost:5000
```

This should work without any import errors! 🎉
