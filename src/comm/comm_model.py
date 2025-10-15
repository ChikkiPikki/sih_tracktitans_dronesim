"""
Communication Model
===================
Implements realistic communication failures, latency, and bandwidth constraints.

Features:
- Stochastic link failures based on probability
- Spatial failures (distance-based)
- Scheduled failures (time-based events)
- Latency and bandwidth modeling
- Reconnection with backoff
"""

import numpy as np
import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Set
import time

logger = logging.getLogger(__name__)


class CommFailureType(Enum):
    """Types of communication failures"""
    STOCHASTIC = "stochastic"  # Random failures based on probability
    SPATIAL = "spatial"  # Distance-based failures
    SCHEDULED = "scheduled"  # Time-based scheduled failures
    NODE_FAILURE = "node_failure"  # Complete node failure


@dataclass
class CommLink:
    """Represents a communication link between two drones"""
    drone_a: int
    drone_b: int
    signal_strength: float = 1.0  # 0.0 to 1.0
    latency_ms: float = 10.0  # milliseconds
    bandwidth_mbps: float = 100.0  # Mbps
    last_packet_time: float = 0.0
    failed: bool = False
    failure_time: Optional[float] = None
    reconnect_time: Optional[float] = None
    
    def __hash__(self):
        # Ensure symmetric hashing (a-b same as b-a)
        return hash(tuple(sorted([self.drone_a, self.drone_b])))
    
    def __eq__(self, other):
        if not isinstance(other, CommLink):
            return False
        return (sorted([self.drone_a, self.drone_b]) == 
                sorted([other.drone_a, other.drone_b]))
    
    def get_key(self) -> Tuple[int, int]:
        """Get normalized key for this link"""
        return tuple(sorted([self.drone_a, self.drone_b]))


@dataclass
class CommFailureEvent:
    """Scheduled communication failure event"""
    start_time: float
    duration: float
    affected_drones: List[int] = field(default_factory=list)
    failure_type: CommFailureType = CommFailureType.SCHEDULED
    spread_radius: float = 0.0  # For spatial failures
    failure_percent: float = 1.0  # Percentage of links to fail


class CommunicationModel:
    """
    Manages communication network between drones with realistic failures.
    
    Parameters:
    - max_comm_range: Maximum communication range in meters
    - failure_prob_per_second: Probability of link failure per second
    - failure_duration_mean: Mean duration of failures in seconds
    - failure_duration_std: Std deviation of failure duration
    - comm_latency_mean: Mean latency in milliseconds
    - comm_latency_std: Std deviation of latency
    - comm_bandwidth_limit: Bandwidth limit in Mbps
    - reconnect_backoff: Time before attempting reconnection
    """
    
    def __init__(self,
                 max_comm_range: float = 50.0,
                 failure_prob_per_second: float = 0.01,
                 failure_duration_mean: float = 5.0,
                 failure_duration_std: float = 2.0,
                 comm_latency_mean: float = 10.0,
                 comm_latency_std: float = 5.0,
                 comm_bandwidth_limit: float = 100.0,
                 reconnect_backoff: float = 2.0):
        
        self.max_comm_range = max_comm_range
        self.failure_prob_per_second = failure_prob_per_second
        self.failure_duration_mean = failure_duration_mean
        self.failure_duration_std = failure_duration_std
        self.comm_latency_mean = comm_latency_mean
        self.comm_latency_std = comm_latency_std
        self.comm_bandwidth_limit = comm_bandwidth_limit
        self.reconnect_backoff = reconnect_backoff
        
        # Active links
        self.links: Dict[Tuple[int, int], CommLink] = {}
        
        # Scheduled failure events
        self.scheduled_events: List[CommFailureEvent] = []
        
        # Failed nodes (complete node failure)
        self.failed_nodes: Set[int] = set()
        
        # Statistics
        self.total_failures = 0
        self.total_reconnections = 0
        
        self.simulation_time = 0.0
        
        logger.info(f"Initialized CommunicationModel with max_range={max_comm_range}m")
    
    def update(self, drone_manager, dt: float):
        """
        Update communication network state.
        
        Args:
            drone_manager: DroneManager instance
            dt: Time step in seconds
        """
        self.simulation_time += dt
        
        # Update existing links based on distance
        self._update_link_distances(drone_manager)
        
        # Apply stochastic failures
        self._apply_stochastic_failures(dt)
        
        # Check scheduled events
        self._check_scheduled_events(drone_manager)
        
        # Attempt reconnections
        self._attempt_reconnections()
        
        # Update link quality metrics
        self._update_link_quality()
    
    def _update_link_distances(self, drone_manager):
        """Update links based on drone positions and max range"""
        drones = drone_manager.drones
        
        # Create/update links for drones within range
        for i, drone_a in enumerate(drones):
            if drone_a.id in self.failed_nodes:
                continue
                
            for drone_b in drones[i+1:]:
                if drone_b.id in self.failed_nodes:
                    continue
                
                distance = np.linalg.norm(drone_a.position - drone_b.position)
                link_key = tuple(sorted([drone_a.id, drone_b.id]))
                
                if distance <= self.max_comm_range:
                    # Within range - create or update link
                    if link_key not in self.links:
                        # Create new link
                        latency = max(1.0, np.random.normal(
                            self.comm_latency_mean, self.comm_latency_std))
                        
                        self.links[link_key] = CommLink(
                            drone_a=drone_a.id,
                            drone_b=drone_b.id,
                            signal_strength=self._calculate_signal_strength(distance),
                            latency_ms=latency,
                            bandwidth_mbps=self.comm_bandwidth_limit,
                            last_packet_time=self.simulation_time
                        )
                    else:
                        # Update existing link
                        link = self.links[link_key]
                        if not link.failed:
                            link.signal_strength = self._calculate_signal_strength(distance)
                else:
                    # Out of range - remove link if exists
                    if link_key in self.links:
                        del self.links[link_key]
    
    def _calculate_signal_strength(self, distance: float) -> float:
        """Calculate signal strength based on distance (0.0 to 1.0)"""
        if distance >= self.max_comm_range:
            return 0.0
        # Simple linear model (can be replaced with log-distance path loss)
        return 1.0 - (distance / self.max_comm_range)
    
    def _apply_stochastic_failures(self, dt: float):
        """Apply random failures based on probability"""
        for link_key, link in list(self.links.items()):
            if link.failed:
                continue
            
            # Check if link fails this timestep
            if np.random.random() < self.failure_prob_per_second * dt:
                # Fail the link
                duration = max(0.5, np.random.normal(
                    self.failure_duration_mean, self.failure_duration_std))
                
                link.failed = True
                link.failure_time = self.simulation_time
                link.reconnect_time = self.simulation_time + duration
                
                self.total_failures += 1
                logger.debug(f"Link {link_key} failed (stochastic), duration={duration:.2f}s")
    
    def _check_scheduled_events(self, drone_manager):
        """Check and apply scheduled failure events"""
        for event in self.scheduled_events:
            if (event.start_time <= self.simulation_time < 
                event.start_time + event.duration):
                
                if event.failure_type == CommFailureType.SCHEDULED:
                    # Fail links involving affected drones
                    for link_key, link in self.links.items():
                        if (link.drone_a in event.affected_drones or 
                            link.drone_b in event.affected_drones):
                            if not link.failed:
                                link.failed = True
                                link.failure_time = self.simulation_time
                                link.reconnect_time = event.start_time + event.duration
                
                elif event.failure_type == CommFailureType.SPATIAL:
                    # Spatial failure - affect drones within radius
                    self._apply_spatial_failure(drone_manager, event)
                
                elif event.failure_type == CommFailureType.NODE_FAILURE:
                    # Complete node failure
                    for drone_id in event.affected_drones:
                        self.failed_nodes.add(drone_id)
    
    def _apply_spatial_failure(self, drone_manager, event: CommFailureEvent):
        """Apply spatial failure affecting drones within a radius"""
        if not event.affected_drones:
            return
        
        # Use first drone as center
        center_drone = drone_manager.get_drone(event.affected_drones[0])
        if not center_drone:
            return
        
        center_pos = center_drone.position
        
        # Find all drones within radius
        affected = []
        for drone in drone_manager.drones:
            distance = np.linalg.norm(drone.position - center_pos)
            if distance <= event.spread_radius:
                affected.append(drone.id)
        
        # Fail links based on failure_percent
        for link_key, link in self.links.items():
            if (link.drone_a in affected or link.drone_b in affected):
                if np.random.random() < event.failure_percent:
                    if not link.failed:
                        link.failed = True
                        link.failure_time = self.simulation_time
                        link.reconnect_time = event.start_time + event.duration
    
    def _attempt_reconnections(self):
        """Attempt to reconnect failed links"""
        for link_key, link in list(self.links.items()):
            if link.failed and link.reconnect_time:
                if self.simulation_time >= link.reconnect_time:
                    # Check if nodes are still failed
                    if (link.drone_a not in self.failed_nodes and 
                        link.drone_b not in self.failed_nodes):
                        # Reconnect
                        link.failed = False
                        link.failure_time = None
                        link.reconnect_time = None
                        self.total_reconnections += 1
                        logger.debug(f"Link {link_key} reconnected")
    
    def _update_link_quality(self):
        """Update link quality metrics (latency, bandwidth)"""
        for link in self.links.values():
            if not link.failed:
                # Add some jitter to latency
                jitter = np.random.normal(0, self.comm_latency_std * 0.1)
                link.latency_ms = max(1.0, link.latency_ms + jitter)
                
                # Bandwidth varies with signal strength
                link.bandwidth_mbps = self.comm_bandwidth_limit * link.signal_strength
    
    def schedule_failure_event(self, event: CommFailureEvent):
        """Schedule a communication failure event"""
        self.scheduled_events.append(event)
        logger.info(f"Scheduled {event.failure_type.value} failure at t={event.start_time}s "
                   f"for {len(event.affected_drones)} drones, duration={event.duration}s")
    
    def get_active_links(self) -> List[CommLink]:
        """Get all active (non-failed) links"""
        return [link for link in self.links.values() if not link.failed]
    
    def get_failed_links(self) -> List[CommLink]:
        """Get all failed links"""
        return [link for link in self.links.values() if link.failed]
    
    def is_connected(self, drone_a: int, drone_b: int) -> bool:
        """Check if two drones have an active communication link"""
        link_key = tuple(sorted([drone_a, drone_b]))
        link = self.links.get(link_key)
        return link is not None and not link.failed
    
    def get_link_quality(self, drone_a: int, drone_b: int) -> Optional[Dict]:
        """Get link quality metrics between two drones"""
        link_key = tuple(sorted([drone_a, drone_b]))
        link = self.links.get(link_key)
        
        if link and not link.failed:
            return {
                'signal_strength': link.signal_strength,
                'latency_ms': link.latency_ms,
                'bandwidth_mbps': link.bandwidth_mbps
            }
        return None
    
    def get_statistics(self) -> Dict:
        """Get communication network statistics"""
        active_links = self.get_active_links()
        failed_links = self.get_failed_links()
        
        return {
            'total_links': len(self.links),
            'active_links': len(active_links),
            'failed_links': len(failed_links),
            'failed_nodes': len(self.failed_nodes),
            'total_failures': self.total_failures,
            'total_reconnections': self.total_reconnections,
            'uptime_percent': (len(active_links) / len(self.links) * 100 
                              if self.links else 100.0),
            'avg_signal_strength': (np.mean([l.signal_strength for l in active_links]) 
                                   if active_links else 0.0),
            'avg_latency_ms': (np.mean([l.latency_ms for l in active_links]) 
                              if active_links else 0.0)
        }
    
    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            'links': [
                {
                    'drone_a': link.drone_a,
                    'drone_b': link.drone_b,
                    'signal_strength': link.signal_strength,
                    'latency_ms': link.latency_ms,
                    'bandwidth_mbps': link.bandwidth_mbps,
                    'failed': link.failed
                }
                for link in self.links.values()
            ],
            'statistics': self.get_statistics(),
            'simulation_time': self.simulation_time
        }
