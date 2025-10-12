"""
Centralized API Server Module
==============================
This module provides a centralized REST API for controlling drones in the simulation.

Features:
- RESTful API endpoints for drone control
- Set target position and orientation for individual drones
- Get drone state information
- Support for both friendly and hostile drones
- Thread-safe operations with locks
- CORS enabled for web access
- WebRTC video streaming support

API Endpoints:
- GET /api/drones - Get all drones information
- GET /api/drones/<id> - Get specific drone information
- POST /api/drones/<id>/target - Set target position and orientation
- POST /api/drones/<id>/position - Set target position only
- POST /api/drones/<id>/orientation - Set target orientation only
- POST /api/drones/add - Add a new drone
- DELETE /api/drones/<id> - Remove a drone
- GET /api/drones/<id>/frame - Get video frame as JPEG
- GET /api/drones/<id>/frame/raw - Get video frame as raw numpy array (base64)
- GET /api/frames - Get all video frames
- GET / - Serve web GUI
- POST /offer/<id> - WebRTC offer endpoint for video streaming

Author: SIH Track Titans
Date: 2025
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import threading
import logging
from typing import Dict, List, Optional
import asyncio
from functools import wraps
import atexit

from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
from av import VideoFrame
import fractions
import numpy as np

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class APIServer:
    """
    Centralized API server for drone control.
    Provides REST API endpoints and WebRTC video streaming.
    """
    
    def __init__(self, drone_manager, frame_provider, host='0.0.0.0', port=5000):
        """
        Initialize the API server.
        
        Args:
            drone_manager: DroneManager instance managing all drones
            frame_provider: Object providing video frames for drones
            host: Host address to bind to
            port: Port number to bind to
        """
        self.drone_manager = drone_manager
        self.frame_provider = frame_provider
        self.host = host
        self.port = port
        self.lock = threading.Lock()
        
        # Flask app setup
        self.app = Flask(__name__, static_folder='../web')
        CORS(self.app)
        
        # WebRTC setup
        self.pcs = set()
        self.loop = asyncio.new_event_loop()
        self.loop_thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.loop_thread.start()
        
        # Register cleanup
        atexit.register(self.cleanup)
        
        # Register routes
        self._register_routes()
    
    def _register_routes(self):
        """Register all API routes"""
        
        # Web GUI
        @self.app.route('/')
        def serve_gui():
            return self.app.send_static_file('drone_control_new.html')
        
        # Drone information endpoints
        @self.app.route('/api/drones', methods=['GET'])
        def get_all_drones():
            """Get information about all drones"""
            with self.lock:
                drones_data = [drone.to_dict() for drone in self.drone_manager.drones]
            return jsonify({"success": True, "drones": drones_data})
        
        @self.app.route('/api/drones/<int:drone_id>', methods=['GET'])
        def get_drone(drone_id):
            """Get information about a specific drone"""
            with self.lock:
                drone = self.drone_manager.get_drone(drone_id)
                if drone is None:
                    return jsonify({"success": False, "error": "Drone not found"}), 404
                return jsonify({"success": True, "drone": drone.to_dict()})
        
        # Drone control endpoints
        @self.app.route('/api/drones/<int:drone_id>/target', methods=['POST'])
        def set_target(drone_id):
            """Set target position and orientation for a drone"""
            try:
                data = request.json
                with self.lock:
                    drone = self.drone_manager.get_drone(drone_id)
                    if drone is None:
                        return jsonify({"success": False, "error": "Drone not found"}), 404
                    
                    if 'position' in data:
                        drone.set_target_position(data['position'])
                    
                    if 'orientation' in data:
                        drone.set_target_orientation(data['orientation'])
                    
                    return jsonify({
                        "success": True,
                        "drone_id": drone_id,
                        "target_position": drone.target_position.tolist(),
                        "target_orientation": drone.target_orientation.tolist()
                    })
            except Exception as e:
                logger.error(f"Error setting target for drone {drone_id}: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/drones/<int:drone_id>/position', methods=['POST'])
        def set_position(drone_id):
            """Set target position for a drone"""
            try:
                data = request.json
                position = data.get('position') or [data.get('x'), data.get('y'), data.get('z')]
                
                with self.lock:
                    drone = self.drone_manager.get_drone(drone_id)
                    if drone is None:
                        return jsonify({"success": False, "error": "Drone not found"}), 404
                    
                    drone.set_target_position(position)
                    
                    return jsonify({
                        "success": True,
                        "drone_id": drone_id,
                        "target_position": drone.target_position.tolist()
                    })
            except Exception as e:
                logger.error(f"Error setting position for drone {drone_id}: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/drones/<int:drone_id>/orientation', methods=['POST'])
        def set_orientation(drone_id):
            """Set target orientation for a drone"""
            try:
                data = request.json
                orientation = data.get('orientation')
                
                if orientation is None:
                    return jsonify({"success": False, "error": "Orientation not provided"}), 400
                
                with self.lock:
                    drone = self.drone_manager.get_drone(drone_id)
                    if drone is None:
                        return jsonify({"success": False, "error": "Drone not found"}), 404
                    
                    drone.set_target_orientation(orientation)
                    
                    return jsonify({
                        "success": True,
                        "drone_id": drone_id,
                        "target_orientation": drone.target_orientation.tolist()
                    })
            except Exception as e:
                logger.error(f"Error setting orientation for drone {drone_id}: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        # Drone management endpoints
        @self.app.route('/api/drones/add', methods=['POST'])
        def add_drone():
            """Add a new drone to the simulation"""
            try:
                data = request.json
                from src.drone_types import Drone, DroneType
                
                drone_id = len(self.drone_manager.drones)
                drone_type = DroneType(data.get('type', 'friendly'))
                position = data.get('position', [0.0, 0.0, 0.3])
                camera_params = data.get('camera_params', [60.0, 0.0, 0.0, 0.0])
                
                drone = Drone(
                    id=drone_id,
                    drone_type=drone_type,
                    position=np.array(position),
                    camera_params=camera_params
                )
                
                with self.lock:
                    self.drone_manager.add_drone(drone)
                
                logger.info(f"Added {drone_type.value} drone with ID {drone_id}")
                return jsonify({
                    "success": True,
                    "drone_id": drone_id,
                    "message": f"Added {drone_type.value} drone"
                })
            except Exception as e:
                logger.error(f"Error adding drone: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/drones/<int:drone_id>', methods=['DELETE'])
        def remove_drone(drone_id):
            """Remove a drone from the simulation"""
            try:
                with self.lock:
                    drone = self.drone_manager.get_drone(drone_id)
                    if drone is None:
                        return jsonify({"success": False, "error": "Drone not found"}), 404
                    
                    self.drone_manager.remove_drone(drone_id)
                
                logger.info(f"Removed drone with ID {drone_id}")
                return jsonify({"success": True, "message": f"Removed drone {drone_id}"})
            except Exception as e:
                logger.error(f"Error removing drone {drone_id}: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        # Video frame endpoints
        @self.app.route('/api/drones/<int:drone_id>/frame', methods=['GET'])
        def get_frame(drone_id):
            """Get the latest video frame for a drone as JPEG"""
            try:
                frame = self.frame_provider.get_frame(drone_id)
                if frame is None:
                    return jsonify({"success": False, "error": "No frame available"}), 404
                
                # Encode frame as JPEG
                import cv2
                _, buffer = cv2.imencode('.jpg', frame)
                
                from flask import Response
                return Response(buffer.tobytes(), mimetype='image/jpeg')
            except Exception as e:
                logger.error(f"Error getting frame for drone {drone_id}: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/drones/<int:drone_id>/frame/raw', methods=['GET'])
        def get_frame_raw(drone_id):
            """Get the latest video frame for a drone as raw numpy array (base64 encoded)"""
            try:
                frame = self.frame_provider.get_frame(drone_id)
                if frame is None:
                    return jsonify({"success": False, "error": "No frame available"}), 404
                
                # Convert to base64
                import base64
                frame_bytes = frame.tobytes()
                frame_b64 = base64.b64encode(frame_bytes).decode('utf-8')
                
                return jsonify({
                    "success": True,
                    "frame": frame_b64,
                    "shape": frame.shape,
                    "dtype": str(frame.dtype)
                })
            except Exception as e:
                logger.error(f"Error getting raw frame for drone {drone_id}: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/frames', methods=['GET'])
        def get_all_frames():
            """Get all available video frames as JPEG images"""
            try:
                frames_data = {}
                for drone in self.drone_manager.drones:
                    frame = self.frame_provider.get_frame(drone.id)
                    if frame is not None:
                        import cv2
                        import base64
                        _, buffer = cv2.imencode('.jpg', frame)
                        frame_b64 = base64.b64encode(buffer).decode('utf-8')
                        frames_data[drone.id] = {
                            "frame": frame_b64,
                            "shape": frame.shape
                        }
                
                return jsonify({
                    "success": True,
                    "frames": frames_data
                })
            except Exception as e:
                logger.error(f"Error getting all frames: {str(e)}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        # WebRTC video streaming
        @self.app.route('/offer/<int:drone_id>', methods=['POST'])
        def offer(drone_id):
            """Handle WebRTC offer for video streaming"""
            return self._run_async(self._offer_async(drone_id))
        
        # Legacy endpoint for backward compatibility
        @self.app.route('/move_drone/<int:drone_id>', methods=['POST'])
        def move_drone(drone_id):
            """Legacy endpoint - redirects to /api/drones/<id>/position"""
            return set_position(drone_id)
    
    def _run_async(self, coro):
        """Run async coroutine in the event loop"""
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result()
    
    async def _offer_async(self, drone_id):
        """Handle WebRTC offer asynchronously"""
        try:
            params = request.json
            logger.debug(f"Received WebRTC offer for drone {drone_id}")
            offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])
            
            pc = RTCPeerConnection()
            self.pcs.add(pc)
            
            video = DroneVideoTrack(drone_id, self.frame_provider)
            pc.addTrack(video)
            
            await pc.setRemoteDescription(offer)
            answer = await pc.createAnswer()
            await pc.setLocalDescription(answer)
            
            logger.debug(f"Sending WebRTC answer for drone {drone_id}")
            return jsonify({"sdp": pc.localDescription.sdp, "type": pc.localDescription.type})
        except Exception as e:
            logger.error(f"Error in WebRTC offer for drone {drone_id}: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    def cleanup(self):
        """Cleanup resources on shutdown"""
        async def close_all():
            await asyncio.gather(*[pc.close() for pc in self.pcs])
        
        self._run_async(close_all())
        logger.info("Closed all WebRTC peer connections")
    
    def start(self):
        """Start the API server in a separate thread"""
        def run_server():
            self.app.run(host=self.host, port=self.port, debug=False, use_reloader=False)
        
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        logger.info(f"API server started on http://{self.host}:{self.port}")
        return server_thread


class DroneVideoTrack(VideoStreamTrack):
    """
    WebRTC video track for streaming drone camera feeds.
    """
    
    def __init__(self, drone_id, frame_provider):
        super().__init__()
        self.drone_id = drone_id
        self.frame_provider = frame_provider
        self.pts = 0
        logger.debug(f"Initialized DroneVideoTrack for drone {drone_id}")
    
    async def recv(self):
        """Receive and send video frame"""
        try:
            frame = self.frame_provider.get_frame(self.drone_id)
            
            if frame is None:
                # Send blank frame if no frame available
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
            
            video_frame = VideoFrame.from_ndarray(frame, format="bgr24")
            video_frame.pts = self.pts
            self.pts += 1
            video_frame.time_base = fractions.Fraction(1, 30)
            
            return video_frame
        except Exception as e:
            logger.error(f"Error in DroneVideoTrack.recv for drone {self.drone_id}: {str(e)}")
            raise
