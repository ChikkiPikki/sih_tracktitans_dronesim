"""
Network Graph Manager
=====================
Manages NetworkX graph representation of drone communication network.

Features:
- Real-time graph updates based on communication links
- Connected component detection (subswarms)
- Graph metrics and analysis
- Export for visualization
"""

import networkx as nx
import numpy as np
import logging
from typing import Dict, List, Set, Tuple, Optional
import json

logger = logging.getLogger(__name__)


class NetworkGraphManager:
    """
    Manages NetworkX graph of drone communication network.
    """
    
    def __init__(self):
        self.graph = nx.Graph()
        self.previous_components = []
        self.component_history = []
        
        logger.info("Initialized NetworkGraphManager")
    
    def update_from_comm_model(self, comm_model, drone_manager):
        """
        Update graph from communication model.
        
        Args:
            comm_model: CommunicationModel instance
            drone_manager: DroneManager instance
        """
        # Clear and rebuild graph
        self.graph.clear()
        
        # Add all drones as nodes
        for drone in drone_manager.drones:
            self.graph.add_node(
                drone.id,
                type=drone.drone_type.value,
                position=drone.position.tolist(),
                velocity=drone.velocity.tolist()
            )
        
        # Add active communication links as edges
        active_links = comm_model.get_active_links()
        for link in active_links:
            self.graph.add_edge(
                link.drone_a,
                link.drone_b,
                signal_strength=link.signal_strength,
                latency_ms=link.latency_ms,
                bandwidth_mbps=link.bandwidth_mbps,
                weight=1.0 / max(0.01, link.signal_strength)  # For shortest path
            )
    
    def get_connected_components(self) -> List[Set[int]]:
        """
        Get connected components (subswarms) in the network.
        
        Returns:
            List of sets, each containing drone IDs in a component
        """
        components = list(nx.connected_components(self.graph))
        return components
    
    def get_component_for_drone(self, drone_id: int) -> Optional[Set[int]]:
        """Get the component (subswarm) containing a specific drone"""
        components = self.get_connected_components()
        for component in components:
            if drone_id in component:
                return component
        return None
    
    def get_num_components(self) -> int:
        """Get number of connected components (subswarms)"""
        return nx.number_connected_components(self.graph)
    
    def is_connected_path(self, drone_a: int, drone_b: int) -> bool:
        """Check if there's a path between two drones (multi-hop)"""
        return nx.has_path(self.graph, drone_a, drone_b)
    
    def get_shortest_path(self, drone_a: int, drone_b: int) -> Optional[List[int]]:
        """Get shortest communication path between two drones"""
        try:
            return nx.shortest_path(self.graph, drone_a, drone_b, weight='weight')
        except nx.NetworkXNoPath:
            return None
    
    def get_graph_metrics(self) -> Dict:
        """Get graph-level metrics"""
        if len(self.graph.nodes) == 0:
            return {
                'num_nodes': 0,
                'num_edges': 0,
                'num_components': 0,
                'largest_component_size': 0,
                'avg_degree': 0.0,
                'density': 0.0,
                'is_connected': False
            }
        
        components = self.get_connected_components()
        largest_component_size = max(len(c) for c in components) if components else 0
        
        degrees = [self.graph.degree(n) for n in self.graph.nodes()]
        avg_degree = np.mean(degrees) if degrees else 0.0
        
        return {
            'num_nodes': self.graph.number_of_nodes(),
            'num_edges': self.graph.number_of_edges(),
            'num_components': len(components),
            'largest_component_size': largest_component_size,
            'component_sizes': [len(c) for c in components],
            'avg_degree': float(avg_degree),
            'density': nx.density(self.graph),
            'is_connected': nx.is_connected(self.graph)
        }
    
    def get_node_metrics(self, drone_id: int) -> Optional[Dict]:
        """Get metrics for a specific node"""
        if drone_id not in self.graph:
            return None
        
        component = self.get_component_for_drone(drone_id)
        
        return {
            'degree': self.graph.degree(drone_id),
            'neighbors': list(self.graph.neighbors(drone_id)),
            'component_size': len(component) if component else 0,
            'clustering_coefficient': nx.clustering(self.graph, drone_id)
        }
    
    def detect_component_changes(self) -> Dict:
        """
        Detect changes in connected components since last update.
        
        Returns:
            Dictionary with split and merge events
        """
        current_components = self.get_connected_components()
        
        changes = {
            'splits': [],
            'merges': [],
            'new_components': [],
            'removed_components': []
        }
        
        if not self.previous_components:
            self.previous_components = current_components
            return changes
        
        # Detect splits and merges
        for prev_comp in self.previous_components:
            # Check if this component split
            overlapping_current = [c for c in current_components 
                                  if len(c & prev_comp) > 0]
            
            if len(overlapping_current) > 1:
                # Split detected
                changes['splits'].append({
                    'original': list(prev_comp),
                    'new_components': [list(c) for c in overlapping_current]
                })
        
        for curr_comp in current_components:
            # Check if this component is a merge
            overlapping_prev = [c for c in self.previous_components 
                               if len(c & curr_comp) > 0]
            
            if len(overlapping_prev) > 1:
                # Merge detected
                changes['merges'].append({
                    'merged_from': [list(c) for c in overlapping_prev],
                    'new_component': list(curr_comp)
                })
        
        self.previous_components = current_components
        return changes
    
    def export_for_visualization(self) -> Dict:
        """
        Export graph in format suitable for visualization.
        
        Returns:
            Dictionary with nodes and edges for D3.js or vis.js
        """
        nodes = []
        for node_id in self.graph.nodes():
            node_data = self.graph.nodes[node_id]
            component = self.get_component_for_drone(node_id)
            component_id = hash(frozenset(component)) if component else 0
            
            nodes.append({
                'id': node_id,
                'type': node_data.get('type', 'unknown'),
                'position': node_data.get('position', [0, 0, 0]),
                'velocity': node_data.get('velocity', [0, 0, 0]),
                'component_id': component_id,
                'degree': self.graph.degree(node_id)
            })
        
        edges = []
        for edge in self.graph.edges(data=True):
            edges.append({
                'source': edge[0],
                'target': edge[1],
                'signal_strength': edge[2].get('signal_strength', 1.0),
                'latency_ms': edge[2].get('latency_ms', 10.0),
                'bandwidth_mbps': edge[2].get('bandwidth_mbps', 100.0)
            })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'metrics': self.get_graph_metrics()
        }
    
    def export_snapshot(self, timestamp: float) -> Dict:
        """Export graph snapshot with timestamp for logging"""
        return {
            'timestamp': timestamp,
            'graph': self.export_for_visualization(),
            'metrics': self.get_graph_metrics()
        }
    
    def save_to_file(self, filepath: str):
        """Save graph to file in GraphML format"""
        nx.write_graphml(self.graph, filepath)
        logger.info(f"Saved graph to {filepath}")
    
    def load_from_file(self, filepath: str):
        """Load graph from GraphML file"""
        self.graph = nx.read_graphml(filepath)
        logger.info(f"Loaded graph from {filepath}")
