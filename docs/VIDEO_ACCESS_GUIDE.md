# Video Access Guide for RL Agents

## Overview

The RL agent now has **direct access to drone video streams** through a simple, abstracted API. All complexity (HTTP requests, image decoding, WebRTC, etc.) is hidden - just call `get_video_frame()` to get frames.

## Quick Start

```python
from rl_agent import RLAgentInterface

class MyAgent(RLAgentInterface):
    def get_action(self, observation):
        # Get video frame for drone 0
        frame = self.get_video_frame(0)
        
        # Use frame for decision making
        if frame is not None:
            # Process frame with your vision model
            features = your_vision_model(frame)
            action = your_policy(features)
        
        return action
```

## Video Client Features

### 1. Simple Frame Access

```python
# Get raw BGR frame
frame = agent.get_video_frame(drone_id=0)

# Get RGB frame
frame = agent.get_video_frame(0, format='rgb')

# Get grayscale frame
frame = agent.get_video_frame(0, format='gray')
```

### 2. Automatic Preprocessing

```python
# Resize frame
frame = agent.get_video_frame(0, preprocess='resize', size=(224, 224))

# Normalize to [0, 1]
frame = agent.get_video_frame(0, preprocess='normalize')

# Both resize and normalize
frame = agent.get_video_frame(0, preprocess='both', size=(224, 224))
```

### 3. Get All Frames at Once

```python
# Get frames for all drones
frames = agent.get_all_video_frames()

# With preprocessing
frames = agent.get_all_video_frames(format='rgb', size=(224, 224))

# frames is a dict: {drone_id: frame_array}
for drone_id, frame in frames.items():
    print(f"Drone {drone_id}: {frame.shape}")
```

### 4. Combined Observation

```python
# Get drone states + video frames in one call
observation = agent.get_observation_with_video(
    include_video=True,
    format='rgb',
    size=(224, 224)
)

# observation contains:
# {
#     'friendly_drones': [...],
#     'hostile_drones': [...],
#     'timestamp': float,
#     'video_frames': {drone_id: frame, ...}
# }
```

## API Endpoints

The following REST API endpoints are available for video access:

### Get Frame as JPEG
```
GET /api/drones/<id>/frame
```
Returns JPEG image directly (fast, small size)

### Get Frame as Raw Array
```
GET /api/drones/<id>/frame/raw
```
Returns base64-encoded numpy array (lossless)

### Get All Frames
```
GET /api/frames
```
Returns all frames as JPEG images

## Direct API Usage (Without RL Agent)

If you want to access video without using the RL agent interface:

```python
from video_client import VideoClient

# Create client
client = VideoClient(api_url='http://localhost:5000')

# Get frame
frame = client.get_frame(drone_id=0)

# Get preprocessed frame
frame = client.get_frame(
    drone_id=0,
    format='rgb',
    preprocess='both',
    size=(224, 224)
)

# Get all frames
frames = client.get_all_frames()
```

## Continuous Video Stream

For continuous video streaming in background:

```python
from video_client import VideoStream

# Create stream
stream = VideoStream(drone_id=0, fps=30.0)
stream.start()

# Get frames continuously
for i in range(100):
    frame = stream.get_frame()
    if frame is not None:
        # Process frame
        pass
    time.sleep(0.033)  # ~30 FPS

stream.stop()
```

## Frame Preprocessing Utilities

```python
from video_client import (
    resize_frame,
    normalize_frame,
    to_grayscale,
    stack_frames,
    crop_center
)

# Resize
frame = resize_frame(frame, size=(224, 224))

# Normalize
frame = normalize_frame(frame)  # [0, 255] -> [0, 1]

# Grayscale
frame = to_grayscale(frame)

# Stack multiple frames (for temporal features)
stacked = stack_frames([frame1, frame2, frame3], axis=-1)

# Crop center
frame = crop_center(frame, size=(200, 200))
```

## Example: Vision-Based RL Agent

```python
from rl_agent import RLAgentInterface
import numpy as np

class VisionAgent(RLAgentInterface):
    def __init__(self):
        super().__init__(use_video=True)
        # Load your vision model here
        # self.vision_model = load_model()
    
    def get_action(self, observation):
        actions = {}
        
        # Get video frames for all friendly drones
        frames = self.get_all_video_frames(
            format='rgb',
            preprocess='both',
            size=(224, 224)
        )
        
        for drone in observation['friendly_drones']:
            drone_id = drone['id']
            frame = frames.get(drone_id)
            
            if frame is not None:
                # Extract visual features
                features = self.extract_features(frame)
                
                # Compute action from features
                target_pos = self.compute_action(features, drone)
                
                actions[drone_id] = {'position': target_pos}
        
        return actions
    
    def extract_features(self, frame):
        # Use your vision model
        # features = self.vision_model.predict(frame)
        
        # Simple example: color histogram
        hist = np.histogram(frame, bins=32)[0]
        return hist / hist.sum()
    
    def compute_action(self, features, drone):
        # Your policy here
        return drone['position']  # Placeholder
```

## Performance Tips

### 1. Use Frame Caching
```python
# Caching is enabled by default
client = VideoClient(cache_frames=True)

# Frames are cached automatically
# Subsequent calls return cached frame if API fails
```

### 2. Batch Frame Requests
```python
# Instead of multiple individual requests:
# frame1 = agent.get_video_frame(0)
# frame2 = agent.get_video_frame(1)
# frame3 = agent.get_video_frame(2)

# Use batch request (faster):
frames = agent.get_all_video_frames()
```

### 3. Preprocess on Server Side
```python
# Preprocessing is done client-side by default
# For better performance, resize/normalize in your code
frame = agent.get_video_frame(0)
frame = cv2.resize(frame, (224, 224))
frame = frame.astype(np.float32) / 255.0
```

### 4. Adjust Frame Rate
```python
# Don't fetch frames every step if not needed
if step % 3 == 0:  # Every 3 steps
    frame = agent.get_video_frame(0)
```

## Integration with Deep Learning

### PyTorch Example

```python
import torch
import torchvision.transforms as transforms

class TorchVisionAgent(RLAgentInterface):
    def __init__(self):
        super().__init__(use_video=True)
        
        # Define transforms
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
        
        # Load model
        # self.model = torch.load('model.pth')
    
    def get_action(self, observation):
        frames = self.get_all_video_frames(format='rgb')
        
        for drone_id, frame in frames.items():
            # Convert to tensor
            tensor = self.transform(frame)
            tensor = tensor.unsqueeze(0)  # Add batch dimension
            
            # Forward pass
            # with torch.no_grad():
            #     output = self.model(tensor)
            
            # Compute action from output
            pass
        
        return {}
```

### TensorFlow Example

```python
import tensorflow as tf

class TFVisionAgent(RLAgentInterface):
    def __init__(self):
        super().__init__(use_video=True)
        
        # Load model
        # self.model = tf.keras.models.load_model('model.h5')
    
    def get_action(self, observation):
        frames = self.get_all_video_frames(
            format='rgb',
            preprocess='both',
            size=(224, 224)
        )
        
        for drone_id, frame in frames.items():
            # Preprocess for model
            frame = np.expand_dims(frame, axis=0)  # Add batch dimension
            
            # Predict
            # output = self.model.predict(frame)
            
            # Compute action
            pass
        
        return {}
```

## Troubleshooting

### No frames available
```python
frame = agent.get_video_frame(0)
if frame is None:
    print("No frame available")
    # Possible causes:
    # 1. Simulation not running
    # 2. Drone ID doesn't exist
    # 3. Camera not initialized yet
    # 4. Network error
```

### Frames are delayed
```python
# Check cache age
age = agent.video_client.get_cache_age(drone_id=0)
if age and age > 1.0:  # More than 1 second old
    print(f"Frame is {age:.2f} seconds old")
```

### Memory issues
```python
# Clear cache periodically
agent.video_client.clear_cache()

# Or disable caching
agent.video_client.cache_frames = False
```

## Complete Example

See `example_video_rl.py` for complete working examples:

```bash
python example_video_rl.py
```

Examples include:
1. Basic video access
2. Preprocessed frames
3. Observation with video
4. Vision-based agent
5. Saving frames to disk
6. Frame analysis

## Summary

**Key Features:**
- ✅ Simple API: `get_video_frame(drone_id)`
- ✅ Automatic preprocessing (resize, normalize, color conversion)
- ✅ Frame caching for reliability
- ✅ Batch requests for efficiency
- ✅ Integration with RL agent interface
- ✅ Support for PyTorch, TensorFlow, etc.
- ✅ Thread-safe operations
- ✅ Automatic retry on failure

**No need to worry about:**
- ❌ HTTP requests
- ❌ Image encoding/decoding
- ❌ WebRTC complexity
- ❌ Thread synchronization
- ❌ Error handling

Just call `get_video_frame()` and get your frame!
