import mujoco
import mujoco.viewer
import time
import os
import numpy as np

# Load the XML model
model = mujoco.MjModel.from_xml_path("description/scene_generated.xml")

data = mujoco.MjData(model)

# Open interactive viewer (uses GPU rendering automatically if available)
with mujoco.viewer.launch_passive(model, data) as viewer:
    print("✅ MuJoCo viewer opened. Close window to exit.")

    start = time.time()
    while viewer.is_running():
        step_start = time.time()

        # simple movement: oscillate actuator control
        data.ctrl[0:4] = 10 * np.sin(2 * (time.time() - start))
        mujoco.mj_step(model, data)

        viewer.sync()
        time.sleep(max(0, 0.01 - (time.time() - step_start)))

print("✅ Simulation ended.")
