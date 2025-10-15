"""
Subswarm Manager
================
Manages subswarm detection, behavior, and merge operations.

Features:
- Automatic subswarm detection from network components
- Per-subswarm metadata (leader, cohesion, trust)
- Merge policies (immediate, gradual, trust-based)
- Subswarm coordination logic
"""

import numpy as np
import logging
from typing import Dict, List, Set, Optional
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class MergePolicy(Enum):
    """Subswarm merge policies"""
    IMMEDIATE = "immediate"  # Merge as soon as reconnected
    GRADUAL = "gradual"  # Gradual merge over time
    TRUST_BASED = "trust_based"  # Merge based on trust metric


@dataclass
class Subswarm:
    """Represents a subswarm (connected component)"""
    id: int
    members: Set[int] = field(default_factory=set)
    leader_id: Optional[int] = None
    cohesion_strength: float = 1.0  # 0.0 to 1.0
    average_trust: float = 1.0  # 0.0 to 1.0
    formation_time: float = 0.0
    last_update_time: float = 0.0
    
    # Coordination parameters
    target_center: Optional[np.ndarray] = None
    formation_radius: float = 5.0
    
    def __hash__(self):
        return self.id
    
    def __eq__(self, other):
        if not isinstance(other, Subswarm):
            return False
        return self.id == other.id


class SubswarmManager:
    """
    Manages subswarms and their behavior.
    """
    
    def __init__(self, merge_policy: MergePolicy = MergePolicy.IMMEDIATE):
        self.subswarms: Dict[int, Subswarm] = {}
        self.merge_policy = merge_policy
        self.next_subswarm_id = 0
        
        # Merge parameters
        self.merge_trust_threshold = 0.7
        self.merge_gradual_rate = 0.1  # Per second
        
        # History
        self.merge_events = []
        self.split_events = []
        
        logger.info(f"Initialized SubswarmManager with policy={merge_policy.value}")
    
    def update(self, network_graph_manager, drone_manager, simulation_time: float):
        """
        Update subswarms based on network topology.
        
        Args:
            network_graph_manager: NetworkGraphManager instance
            drone_manager: DroneManager instance
            simulation_time: Current simulation time
        """
        # Get current connected components
        components = network_graph_manager.get_connected_components()
        
        # Detect changes
        changes = network_graph_manager.detect_component_changes()
        
        # Update subswarms based on components
        self._update_subswarms_from_components(components, simulation_time)
        
        # Handle merge events
        if changes['merges']:
            self._handle_merges(changes['merges'], simulation_time)
        
        # Handle split events
        if changes['splits']:
            self._handle_splits(changes['splits'], simulation_time)
        
        # Update subswarm coordination
        self._update_subswarm_coordination(drone_manager, simulation_time)
    
    def _update_subswarms_from_components(self, components: List[Set[int]], 
                                         simulation_time: float):
        """Update subswarms to match current components"""
        # Create mapping of members to existing subswarms
        member_to_subswarm = {}
        for subswarm_id, subswarm in self.subswarms.items():
            for member in subswarm.members:
                member_to_subswarm[member] = subswarm_id
        
        # Update or create subswarms for each component
        new_subswarms = {}
        for component in components:
            # Check if this component matches an existing subswarm
            existing_subswarm_id = None
            for member in component:
                if member in member_to_subswarm:
                    existing_subswarm_id = member_to_subswarm[member]
                    break
            
            if existing_subswarm_id and existing_subswarm_id in self.subswarms:
                # Update existing subswarm
                subswarm = self.subswarms[existing_subswarm_id]
                subswarm.members = component
                subswarm.last_update_time = simulation_time
                new_subswarms[existing_subswarm_id] = subswarm
            else:
                # Create new subswarm
                subswarm_id = self.next_subswarm_id
                self.next_subswarm_id += 1
                
                # Select leader (drone with lowest ID for consistency)
                leader_id = min(component) if component else None
                
                subswarm = Subswarm(
                    id=subswarm_id,
                    members=component,
                    leader_id=leader_id,
                    formation_time=simulation_time,
                    last_update_time=simulation_time
                )
                new_subswarms[subswarm_id] = subswarm
                
                logger.info(f"Created subswarm {subswarm_id} with {len(component)} members, "
                          f"leader={leader_id}")
        
        self.subswarms = new_subswarms
    
    def _handle_merges(self, merge_events: List[Dict], simulation_time: float):
        """Handle subswarm merge events"""
        for event in merge_events:
            merged_from = event['merged_from']
            new_component = set(event['new_component'])
            
            logger.info(f"Merge detected: {len(merged_from)} subswarms merging into one")
            
            # Record merge event
            self.merge_events.append({
                'time': simulation_time,
                'merged_from': merged_from,
                'new_component': list(new_component),
                'policy': self.merge_policy.value
            })
            
            # Apply merge policy
            if self.merge_policy == MergePolicy.IMMEDIATE:
                # Immediate merge - already handled by component update
                pass
            
            elif self.merge_policy == MergePolicy.GRADUAL:
                # Gradual merge - slowly increase cohesion
                # (Implementation would involve gradual coordination changes)
                pass
            
            elif self.merge_policy == MergePolicy.TRUST_BASED:
                # Check trust before merging
                # (Would need trust metrics from drones)
                pass
    
    def _handle_splits(self, split_events: List[Dict], simulation_time: float):
        """Handle subswarm split events"""
        for event in split_events:
            original = event['original']
            new_components = event['new_components']
            
            logger.info(f"Split detected: subswarm splitting into {len(new_components)} parts")
            
            # Record split event
            self.split_events.append({
                'time': simulation_time,
                'original': original,
                'new_components': new_components
            })
    
    def _update_subswarm_coordination(self, drone_manager, simulation_time: float):
        """Update coordination logic for each subswarm"""
        for subswarm in self.subswarms.values():
            if len(subswarm.members) == 0:
                continue
            
            # Calculate subswarm center
            positions = []
            for drone_id in subswarm.members:
                drone = drone_manager.get_drone(drone_id)
                if drone:
                    positions.append(drone.position)
            
            if positions:
                center = np.mean(positions, axis=0)
                subswarm.target_center = center
                
                # Calculate cohesion strength (how tight the formation is)
                distances = [np.linalg.norm(pos - center) for pos in positions]
                avg_distance = np.mean(distances)
                subswarm.cohesion_strength = max(0.0, 1.0 - avg_distance / 10.0)
    
    def get_subswarm_for_drone(self, drone_id: int) -> Optional[Subswarm]:
        """Get the subswarm containing a specific drone"""
        for subswarm in self.subswarms.values():
            if drone_id in subswarm.members:
                return subswarm
        return None
    
    def get_subswarm_leader(self, drone_id: int) -> Optional[int]:
        """Get the leader of the subswarm containing this drone"""
        subswarm = self.get_subswarm_for_drone(drone_id)
        return subswarm.leader_id if subswarm else None
    
    def is_leader(self, drone_id: int) -> bool:
        """Check if a drone is a subswarm leader"""
        subswarm = self.get_subswarm_for_drone(drone_id)
        return subswarm is not None and subswarm.leader_id == drone_id
    
    def get_statistics(self) -> Dict:
        """Get subswarm statistics"""
        if not self.subswarms:
            return {
                'num_subswarms': 0,
                'total_members': 0,
                'avg_subswarm_size': 0.0,
                'largest_subswarm_size': 0,
                'smallest_subswarm_size': 0,
                'avg_cohesion': 0.0,
                'total_merges': len(self.merge_events),
                'total_splits': len(self.split_events)
            }
        
        sizes = [len(s.members) for s in self.subswarms.values()]
        cohesions = [s.cohesion_strength for s in self.subswarms.values()]
        
        return {
            'num_subswarms': len(self.subswarms),
            'total_members': sum(sizes),
            'avg_subswarm_size': np.mean(sizes),
            'largest_subswarm_size': max(sizes),
            'smallest_subswarm_size': min(sizes),
            'subswarm_sizes': sizes,
            'avg_cohesion': np.mean(cohesions),
            'total_merges': len(self.merge_events),
            'total_splits': len(self.split_events)
        }
    
    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            'subswarms': [
                {
                    'id': s.id,
                    'members': list(s.members),
                    'leader_id': s.leader_id,
                    'cohesion_strength': s.cohesion_strength,
                    'average_trust': s.average_trust,
                    'size': len(s.members)
                }
                for s in self.subswarms.values()
            ],
            'statistics': self.get_statistics()
        }
