"""
Enhanced API Server with SocketIO
==================================
Extended API server with real-time WebSocket support for telemetry and network graph.

Features:
- All original REST endpoints
- SocketIO for real-time updates
- Network graph streaming
- Telemetry broadcasting
- Communication stats
- Subswarm updates
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import threading
import logging
from typing import Dict, Optional
import time
import numpy as np

logger = logging.getLogger(__name__)


class EnhancedAPIServer:
    """
    Enhanced API server with SocketIO support for real-time updates.
    """
    
    def __init__(self, drone_manager, frame_provider, 
                 comm_model=None, network_graph=None, subswarm_manager=None,
                 ground_assets=None, extended_drone_manager=None,
                 host='0.0.0.0', port=5000):
        """
        Initialize enhanced API server.
        
        Args:
            drone_manager: DroneManager instance
            frame_provider: FrameProvider instance
            comm_model: CommunicationModel instance (optional)
            network_graph: NetworkGraphManager instance (optional)
            subswarm_manager: SubswarmManager instance (optional)
            ground_assets: GroundAssetManager instance (optional)
            extended_drone_manager: ExtendedDroneManager instance (optional)
            host: Host address
            port: Port number
        """
        self.drone_manager = drone_manager
        self.frame_provider = frame_provider
        self.comm_model = comm_model
        self.network_graph = network_graph
        self.subswarm_manager = subswarm_manager
        self.ground_assets = ground_assets
        self.extended_drone_manager = extended_drone_manager
        
        self.host = host
        self.port = port
        self.lock = threading.Lock()
        
        # Flask app setup
        self.app = Flask(__name__, static_folder='../web')
        CORS(self.app)
        
        # SocketIO setup
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='threading')
        
        # Broadcasting state
        self.broadcast_enabled = False
        self.broadcast_interval = 0.5  # seconds
        self.last_broadcast_time = 0
        
        # Register routes and events
        self._register_routes()
        self._register_socketio_events()
        
        logger.info("Initialized EnhancedAPIServer with SocketIO support")
    
    def _register_routes(self):
        """Register REST API routes"""
        
        @self.app.route('/')
        def serve_gui():
            return self.app.send_static_file('drone_control_enhanced.html')
        
        @self.app.route('/api/drones', methods=['GET'])
        def get_all_drones():
            """Get all drones information"""
            with self.lock:
                drones_data = [drone.to_dict() for drone in self.drone_manager.drones]
            return jsonify({"success": True, "drones": drones_data})
        
        @self.app.route('/api/drones/<int:drone_id>', methods=['GET'])
        def get_drone(drone_id):
            """Get specific drone"""
            with self.lock:
                drone = self.drone_manager.get_drone(drone_id)
                if drone is None:
                    return jsonify({"success": False, "error": "Drone not found"}), 404
                
                # Get extended info if available
                if self.extended_drone_manager:
                    extended = self.extended_drone_manager.get_extended_drone(drone_id)
                    if extended:
                        return jsonify({"success": True, "drone": extended.get_full_state()})
                
                return jsonify({"success": True, "drone": drone.to_dict()})
        
        @self.app.route('/api/drones/<int:drone_id>/position', methods=['POST'])
        def set_position(drone_id):
            """Set drone target position"""
            try:
                data = request.json
                position = data.get('position') or [data.get('x'), data.get('y'), data.get('z')]
                
                with self.lock:
                    drone = self.drone_manager.get_drone(drone_id)
                    if drone is None:
                        return jsonify({"success": False, "error": "Drone not found"}), 404
                    
                    drone.set_target_position(position)
                    return jsonify({"success": True, "drone_id": drone_id, 
                                  "target_position": drone.target_position.tolist()})
            except Exception as e:
                logger.error(f"Error setting position: {e}")
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/network/graph', methods=['GET'])
        def get_network_graph():
            """Get current network graph"""
            if not self.network_graph:
                return jsonify({"success": False, "error": "Network graph not available"}), 404
            
            graph_data = self.network_graph.export_for_visualization()
            return jsonify({"success": True, "graph": graph_data})
        
        @self.app.route('/api/network/stats', methods=['GET'])
        def get_network_stats():
            """Get network statistics"""
            stats = {}
            
            if self.comm_model:
                stats['communication'] = self.comm_model.get_statistics()
            
            if self.network_graph:
                stats['graph'] = self.network_graph.get_graph_metrics()
            
            if self.subswarm_manager:
                stats['subswarms'] = self.subswarm_manager.get_statistics()
            
            return jsonify({"success": True, "stats": stats})
        
        @self.app.route('/api/subswarms', methods=['GET'])
        def get_subswarms():
            """Get all subswarms"""
            if not self.subswarm_manager:
                return jsonify({"success": False, "error": "Subswarm manager not available"}), 404
            
            return jsonify({"success": True, "subswarms": self.subswarm_manager.to_dict()})
        
        @self.app.route('/api/assets', methods=['GET'])
        def get_assets():
            """Get all ground assets"""
            if not self.ground_assets:
                return jsonify({"success": False, "error": "Ground assets not available"}), 404
            
            return jsonify({"success": True, "assets": self.ground_assets.to_dict()})
        
        @self.app.route('/api/drones/<int:drone_id>/frame', methods=['GET'])
        def get_frame(drone_id):
            """Get video frame as JPEG"""
            try:
                frame = self.frame_provider.get_frame(drone_id)
                if frame is None:
                    return jsonify({"success": False, "error": "No frame available"}), 404
                
                import cv2
                from flask import Response
                _, buffer = cv2.imencode('.jpg', frame)
                return Response(buffer.tobytes(), mimetype='image/jpeg')
            except Exception as e:
                logger.error(f"Error getting frame: {e}")
                return jsonify({"success": False, "error": str(e)}), 500
    
    def _register_socketio_events(self):
        """Register SocketIO event handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            logger.info(f"Client connected: {request.sid}")
            emit('connection_response', {'status': 'connected'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            logger.info(f"Client disconnected: {request.sid}")
        
        @self.socketio.on('request_telemetry')
        def handle_telemetry_request():
            """Client requests telemetry data"""
            telemetry = self._get_telemetry_data()
            emit('telemetry_update', telemetry)
        
        @self.socketio.on('request_network_graph')
        def handle_graph_request():
            """Client requests network graph"""
            if self.network_graph:
                graph_data = self.network_graph.export_for_visualization()
                emit('network_graph_update', graph_data)
        
        @self.socketio.on('start_broadcast')
        def handle_start_broadcast():
            """Start broadcasting updates"""
            self.broadcast_enabled = True
            logger.info("Started broadcasting telemetry")
            emit('broadcast_status', {'enabled': True})
        
        @self.socketio.on('stop_broadcast')
        def handle_stop_broadcast():
            """Stop broadcasting updates"""
            self.broadcast_enabled = False
            logger.info("Stopped broadcasting telemetry")
            emit('broadcast_status', {'enabled': False})
    
    def _get_telemetry_data(self) -> Dict:
        """Collect telemetry data from all systems"""
        telemetry = {
            'timestamp': time.time(),
            'drones': []
        }
        
        # Drone states
        with self.lock:
            for drone in self.drone_manager.drones:
                drone_data = {
                    'id': drone.id,
                    'type': drone.drone_type.value,
                    'position': drone.position.tolist(),
                    'velocity': drone.velocity.tolist()
                }
                
                # Add extended data if available
                if self.extended_drone_manager:
                    extended = self.extended_drone_manager.get_extended_drone(drone.id)
                    if extended:
                        drone_data['battery_percent'] = extended.energy.get_battery_percent()
                        drone_data['subswarm_id'] = extended.subswarm_id
                
                telemetry['drones'].append(drone_data)
        
        # Communication stats
        if self.comm_model:
            telemetry['comm_stats'] = self.comm_model.get_statistics()
        
        # Subswarm stats
        if self.subswarm_manager:
            telemetry['subswarm_stats'] = self.subswarm_manager.get_statistics()
        
        # Asset stats
        if self.ground_assets:
            telemetry['asset_stats'] = self.ground_assets.get_statistics(time.time())
        
        return telemetry
    
    def broadcast_update(self):
        """Broadcast telemetry update to all connected clients"""
        if not self.broadcast_enabled:
            return
        
        current_time = time.time()
        if current_time - self.last_broadcast_time < self.broadcast_interval:
            return
        
        self.last_broadcast_time = current_time
        
        # Get telemetry
        telemetry = self._get_telemetry_data()
        
        # Broadcast to all clients
        self.socketio.emit('telemetry_update', telemetry)
        
        # Broadcast network graph if available
        if self.network_graph:
            graph_data = self.network_graph.export_for_visualization()
            self.socketio.emit('network_graph_update', graph_data)
    
    def start(self):
        """Start the API server"""
        def run_server():
            self.socketio.run(self.app, host=self.host, port=self.port, 
                            debug=False, use_reloader=False, allow_unsafe_werkzeug=True)
        
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        logger.info(f"Enhanced API server started on http://{self.host}:{self.port}")
        logger.info("SocketIO enabled for real-time updates")
        return server_thread
