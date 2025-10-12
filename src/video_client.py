"""
Video Client Module
===================
This module provides a simple interface for RL agents to access drone video streams.
All complexity is abstracted away - just call get_frame() to get the latest video frame.

Features:
- Simple API for getting video frames
- Automatic frame caching
- Support for multiple drones
- Thread-safe operations
- Automatic retry on failure
- Frame preprocessing utilities

Usage:
    from video_client import VideoClient
    
    client = VideoClient(api_url='http://localhost:5000')
    
    # Get frame for drone 0
    frame = client.get_frame(0)
    
    # Get frames for all drones
    frames = client.get_all_frames()
    
    # Get preprocessed frame (resized, grayscale, etc.)
    frame = client.get_frame(0, preprocess='resize', size=(224, 224))

Author: SIH Track Titans
Date: 2025
"""

import requests
import numpy as np
import cv2
import base64
import logging
from typing import Dict, Optional, Tuple, List
import threading
import time

logger = logging.getLogger(__name__)


class VideoClient:
    """
    Simple video client for accessing drone camera feeds.
    Abstracts away all HTTP/API complexity.
    """
    
    def __init__(self, api_url: str = "http://localhost:5000", cache_frames: bool = True):
        """
        Initialize the video client.
        
        Args:
            api_url: URL of the API server
            cache_frames: Whether to cache frames locally
        """
        self.api_url = api_url
        self.cache_frames = cache_frames
        self._frame_cache = {}
        self._cache_lock = threading.Lock()
        self._last_fetch_time = {}
    
    def get_frame(self, drone_id: int, format: str = 'bgr', preprocess: Optional[str] = None, 
                  size: Optional[Tuple[int, int]] = None, timeout: float = 2.0) -> Optional[np.ndarray]:
        """
        Get the latest video frame for a drone.
        
        Args:
            drone_id: ID of the drone
            format: Color format ('bgr', 'rgb', 'gray')
            preprocess: Preprocessing method ('resize', 'normalize', 'both')
            size: Target size for resizing (width, height)
            timeout: Request timeout in seconds
        
        Returns:
            Numpy array containing the frame, or None if unavailable
        """
        try:
            # Try to get frame from API
            response = requests.get(
                f"{self.api_url}/api/drones/{drone_id}/frame",
                timeout=timeout
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to get frame for drone {drone_id}: {response.status_code}")
                return self._get_cached_frame(drone_id)
            
            # Decode JPEG
            frame_bytes = np.frombuffer(response.content, dtype=np.uint8)
            frame = cv2.imdecode(frame_bytes, cv2.IMREAD_COLOR)
            
            if frame is None:
                logger.warning(f"Failed to decode frame for drone {drone_id}")
                return self._get_cached_frame(drone_id)
            
            # Cache frame
            if self.cache_frames:
                with self._cache_lock:
                    self._frame_cache[drone_id] = frame.copy()
                    self._last_fetch_time[drone_id] = time.time()
            
            # Apply preprocessing
            frame = self._preprocess_frame(frame, format, preprocess, size)
            
            return frame
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting frame for drone {drone_id}: {e}")
            return self._get_cached_frame(drone_id)
        except Exception as e:
            logger.error(f"Unexpected error getting frame for drone {drone_id}: {e}")
            return self._get_cached_frame(drone_id)
    
    def get_frame_raw(self, drone_id: int, timeout: float = 2.0) -> Optional[np.ndarray]:
        """
        Get raw frame data as numpy array (faster than JPEG decoding).
        
        Args:
            drone_id: ID of the drone
            timeout: Request timeout in seconds
        
        Returns:
            Numpy array containing the frame, or None if unavailable
        """
        try:
            response = requests.get(
                f"{self.api_url}/api/drones/{drone_id}/frame/raw",
                timeout=timeout
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to get raw frame for drone {drone_id}")
                return self._get_cached_frame(drone_id)
            
            data = response.json()
            if not data.get('success'):
                return self._get_cached_frame(drone_id)
            
            # Decode base64
            frame_b64 = data['frame']
            frame_bytes = base64.b64decode(frame_b64)
            
            # Reconstruct numpy array
            shape = tuple(data['shape'])
            dtype = np.dtype(data['dtype'])
            frame = np.frombuffer(frame_bytes, dtype=dtype).reshape(shape)
            
            # Cache frame
            if self.cache_frames:
                with self._cache_lock:
                    self._frame_cache[drone_id] = frame.copy()
                    self._last_fetch_time[drone_id] = time.time()
            
            return frame
            
        except Exception as e:
            logger.error(f"Error getting raw frame for drone {drone_id}: {e}")
            return self._get_cached_frame(drone_id)
    
    def get_all_frames(self, format: str = 'bgr', preprocess: Optional[str] = None,
                       size: Optional[Tuple[int, int]] = None, timeout: float = 5.0) -> Dict[int, np.ndarray]:
        """
        Get frames for all drones at once.
        
        Args:
            format: Color format ('bgr', 'rgb', 'gray')
            preprocess: Preprocessing method ('resize', 'normalize', 'both')
            size: Target size for resizing (width, height)
            timeout: Request timeout in seconds
        
        Returns:
            Dictionary mapping drone_id to frame
        """
        try:
            response = requests.get(
                f"{self.api_url}/api/frames",
                timeout=timeout
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to get all frames: {response.status_code}")
                return self._get_all_cached_frames()
            
            data = response.json()
            if not data.get('success'):
                return self._get_all_cached_frames()
            
            frames = {}
            for drone_id_str, frame_data in data['frames'].items():
                drone_id = int(drone_id_str)
                
                # Decode JPEG
                frame_b64 = frame_data['frame']
                frame_bytes = base64.b64decode(frame_b64)
                frame_array = np.frombuffer(frame_bytes, dtype=np.uint8)
                frame = cv2.imdecode(frame_array, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    # Cache frame
                    if self.cache_frames:
                        with self._cache_lock:
                            self._frame_cache[drone_id] = frame.copy()
                            self._last_fetch_time[drone_id] = time.time()
                    
                    # Apply preprocessing
                    frame = self._preprocess_frame(frame, format, preprocess, size)
                    frames[drone_id] = frame
            
            return frames
            
        except Exception as e:
            logger.error(f"Error getting all frames: {e}")
            return self._get_all_cached_frames()
    
    def _preprocess_frame(self, frame: np.ndarray, format: str, preprocess: Optional[str],
                         size: Optional[Tuple[int, int]]) -> np.ndarray:
        """Apply preprocessing to frame"""
        if frame is None:
            return None
        
        # Color format conversion
        if format == 'rgb':
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        elif format == 'gray':
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Preprocessing
        if preprocess in ['resize', 'both'] and size is not None:
            frame = cv2.resize(frame, size)
        
        if preprocess in ['normalize', 'both']:
            frame = frame.astype(np.float32) / 255.0
        
        return frame
    
    def _get_cached_frame(self, drone_id: int) -> Optional[np.ndarray]:
        """Get cached frame if available"""
        if not self.cache_frames:
            return None
        
        with self._cache_lock:
            frame = self._frame_cache.get(drone_id)
            if frame is not None:
                return frame.copy()
        return None
    
    def _get_all_cached_frames(self) -> Dict[int, np.ndarray]:
        """Get all cached frames"""
        if not self.cache_frames:
            return {}
        
        with self._cache_lock:
            return {drone_id: frame.copy() for drone_id, frame in self._frame_cache.items()}
    
    def clear_cache(self):
        """Clear the frame cache"""
        with self._cache_lock:
            self._frame_cache.clear()
            self._last_fetch_time.clear()
    
    def get_cache_age(self, drone_id: int) -> Optional[float]:
        """
        Get age of cached frame in seconds.
        
        Args:
            drone_id: ID of the drone
        
        Returns:
            Age in seconds, or None if no cached frame
        """
        with self._cache_lock:
            if drone_id in self._last_fetch_time:
                return time.time() - self._last_fetch_time[drone_id]
        return None


class VideoStream:
    """
    Continuous video stream for a single drone.
    Automatically fetches frames in background thread.
    """
    
    def __init__(self, drone_id: int, api_url: str = "http://localhost:5000", fps: float = 30.0):
        """
        Initialize video stream.
        
        Args:
            drone_id: ID of the drone
            api_url: URL of the API server
            fps: Target frames per second
        """
        self.drone_id = drone_id
        self.client = VideoClient(api_url, cache_frames=True)
        self.fps = fps
        self.running = False
        self.thread = None
    
    def start(self):
        """Start the video stream"""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._stream_loop, daemon=True)
        self.thread.start()
        logger.info(f"Started video stream for drone {self.drone_id}")
    
    def stop(self):
        """Stop the video stream"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        logger.info(f"Stopped video stream for drone {self.drone_id}")
    
    def get_frame(self, **kwargs) -> Optional[np.ndarray]:
        """Get the latest frame"""
        return self.client.get_frame(self.drone_id, **kwargs)
    
    def _stream_loop(self):
        """Background thread that continuously fetches frames"""
        interval = 1.0 / self.fps
        
        while self.running:
            start_time = time.time()
            
            # Fetch frame
            self.client.get_frame(self.drone_id)
            
            # Maintain frame rate
            elapsed = time.time() - start_time
            if elapsed < interval:
                time.sleep(interval - elapsed)


# Utility functions for common preprocessing tasks

def resize_frame(frame: np.ndarray, size: Tuple[int, int]) -> np.ndarray:
    """Resize frame to target size"""
    return cv2.resize(frame, size)


def normalize_frame(frame: np.ndarray) -> np.ndarray:
    """Normalize frame to [0, 1] range"""
    return frame.astype(np.float32) / 255.0


def to_grayscale(frame: np.ndarray) -> np.ndarray:
    """Convert frame to grayscale"""
    if len(frame.shape) == 3:
        return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return frame


def stack_frames(frames: List[np.ndarray], axis: int = -1) -> np.ndarray:
    """Stack multiple frames along axis (useful for temporal features)"""
    return np.stack(frames, axis=axis)


def crop_center(frame: np.ndarray, size: Tuple[int, int]) -> np.ndarray:
    """Crop center region of frame"""
    h, w = frame.shape[:2]
    target_h, target_w = size
    
    start_h = (h - target_h) // 2
    start_w = (w - target_w) // 2
    
    return frame[start_h:start_h+target_h, start_w:start_w+target_w]


# Example usage
if __name__ == "__main__":
    # Example 1: Simple frame access
    client = VideoClient()
    frame = client.get_frame(0)
    if frame is not None:
        print(f"Got frame with shape: {frame.shape}")
    
    # Example 2: Preprocessed frame
    frame = client.get_frame(0, format='rgb', preprocess='both', size=(224, 224))
    if frame is not None:
        print(f"Got preprocessed frame with shape: {frame.shape}")
    
    # Example 3: Get all frames
    frames = client.get_all_frames()
    print(f"Got {len(frames)} frames")
    
    # Example 4: Continuous video stream
    stream = VideoStream(drone_id=0, fps=30.0)
    stream.start()
    
    for i in range(10):
        frame = stream.get_frame()
        if frame is not None:
            print(f"Frame {i}: {frame.shape}")
        time.sleep(0.1)
    
    stream.stop()
