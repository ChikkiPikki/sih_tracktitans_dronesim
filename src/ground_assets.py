"""
Ground Assets Module
====================
Manages ground-based assets (bases, protected zones) in the simulation.

Features:
- Config-based asset spawning
- Protected radius visualization
- Asset types (HQ, Base, Zone)
- Integration with MuJoCo via runtime overlay
"""

import numpy as np
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class AssetType(Enum):
    """Types of ground assets"""
    HQ = "HQ"
    BASE = "base"
    ZONE = "zone"
    WAYPOINT = "waypoint"


@dataclass
class GroundAsset:
    """Represents a ground asset"""
    asset_id: str
    asset_type: AssetType
    position: np.ndarray  # [x, y, z]
    box_size: List[float] = field(default_factory=lambda: [3.0, 3.0, 1.5])
    protected_radius: float = 40.0
    color: List[float] = field(default_factory=lambda: [0.2, 0.6, 0.9, 0.5])
    
    # Status
    is_protected: bool = True
    health: float = 100.0
    last_visited_time: Optional[float] = None
    
    def __post_init__(self):
        if not isinstance(self.position, np.ndarray):
            self.position = np.array(self.position, dtype=float)
    
    def is_drone_in_radius(self, drone_position: np.ndarray) -> bool:
        """Check if a drone is within protected radius"""
        distance = np.linalg.norm(drone_position[:2] - self.position[:2])  # 2D distance
        return distance <= self.protected_radius
    
    def to_dict(self) -> Dict:
        return {
            'asset_id': self.asset_id,
            'type': self.asset_type.value,
            'position': self.position.tolist(),
            'box_size': self.box_size,
            'protected_radius': self.protected_radius,
            'color': self.color,
            'is_protected': self.is_protected,
            'health': self.health,
            'last_visited_time': self.last_visited_time
        }


class GroundAssetManager:
    """
    Manages all ground assets in the simulation.
    """
    
    def __init__(self):
        self.assets: Dict[str, GroundAsset] = {}
        self.intrusion_events = []
        
        logger.info("Initialized GroundAssetManager")
    
    def add_asset(self, asset: GroundAsset):
        """Add a ground asset"""
        self.assets[asset.asset_id] = asset
        logger.info(f"Added {asset.asset_type.value} asset '{asset.asset_id}' at {asset.position}")
    
    def add_asset_from_config(self, config: Dict):
        """Add asset from configuration dictionary"""
        asset = GroundAsset(
            asset_id=config['asset_id'],
            asset_type=AssetType(config.get('type', 'zone')),
            position=np.array(config['position']),
            box_size=config.get('box_size', [3.0, 3.0, 1.5]),
            protected_radius=config.get('protected_radius', 40.0),
            color=config.get('color', [0.2, 0.6, 0.9, 0.5])
        )
        self.add_asset(asset)
    
    def remove_asset(self, asset_id: str):
        """Remove an asset"""
        if asset_id in self.assets:
            del self.assets[asset_id]
            logger.info(f"Removed asset '{asset_id}'")
    
    def get_asset(self, asset_id: str) -> Optional[GroundAsset]:
        """Get asset by ID"""
        return self.assets.get(asset_id)
    
    def update(self, drone_manager, simulation_time: float):
        """
        Update asset states based on drone positions.
        
        Args:
            drone_manager: DroneManager instance
            simulation_time: Current simulation time
        """
        for asset in self.assets.values():
            # Check for drone intrusions
            for drone in drone_manager.drones:
                if asset.is_drone_in_radius(drone.position):
                    # Friendly drone - update last visited
                    from src.drone_types import DroneType
                    if drone.drone_type == DroneType.FRIENDLY:
                        asset.last_visited_time = simulation_time
                    
                    # Hostile drone - record intrusion
                    elif drone.drone_type == DroneType.HOSTILE:
                        self.intrusion_events.append({
                            'time': simulation_time,
                            'asset_id': asset.asset_id,
                            'drone_id': drone.id,
                            'position': drone.position.tolist()
                        })
                        logger.warning(f"Hostile drone {drone.id} intruded asset '{asset.asset_id}'")
    
    def get_unattended_assets(self, simulation_time: float, 
                             max_unattended_time: float = 60.0) -> List[str]:
        """Get list of assets that haven't been visited recently"""
        unattended = []
        for asset_id, asset in self.assets.items():
            if asset.last_visited_time is None:
                unattended.append(asset_id)
            elif simulation_time - asset.last_visited_time > max_unattended_time:
                unattended.append(asset_id)
        return unattended
    
    def get_intrusions_count(self) -> int:
        """Get total number of intrusion events"""
        return len(self.intrusion_events)
    
    def get_statistics(self, simulation_time: float) -> Dict:
        """Get asset statistics"""
        unattended = self.get_unattended_assets(simulation_time)
        
        return {
            'total_assets': len(self.assets),
            'protected_assets': sum(1 for a in self.assets.values() if a.is_protected),
            'unattended_assets': len(unattended),
            'unattended_percent': (len(unattended) / len(self.assets) * 100 
                                  if self.assets else 0.0),
            'total_intrusions': len(self.intrusion_events),
            'asset_types': {
                asset_type.value: sum(1 for a in self.assets.values() 
                                     if a.asset_type == asset_type)
                for asset_type in AssetType
            }
        }
    
    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            'assets': [asset.to_dict() for asset in self.assets.values()],
            'intrusion_events': self.intrusion_events
        }
    
    def get_overlay_data(self) -> List[Dict]:
        """
        Get data for MuJoCo overlay rendering.
        
        Returns:
            List of overlay objects for rendering
        """
        overlays = []
        for asset in self.assets.values():
            overlays.append({
                'type': 'box',
                'position': asset.position.tolist(),
                'size': asset.box_size,
                'color': asset.color,
                'label': f"{asset.asset_type.value}: {asset.asset_id}"
            })
            
            # Add protected radius circle
            overlays.append({
                'type': 'circle',
                'position': asset.position.tolist(),
                'radius': asset.protected_radius,
                'color': [asset.color[0], asset.color[1], asset.color[2], 0.2],
                'label': f"Protected: {asset.protected_radius}m"
            })
        
        return overlays
