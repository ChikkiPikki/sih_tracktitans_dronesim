"""
Logging and Metrics Module
===========================
Enhanced logging with per-timestep metrics and event tracking.

Features:
- JSON-lines logging for timestep data
- Event logging (failures, merges, splits)
- Metrics aggregation
- CSV export
"""

import json
import csv
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import numpy as np

logger = logging.getLogger(__name__)


class SimulationLogger:
    """
    Logs simulation data to files.
    """
    
    def __init__(self, output_dir: str = "logs", run_id: Optional[str] = None):
        """
        Initialize simulation logger.
        
        Args:
            output_dir: Directory to save logs
            run_id: Unique identifier for this run
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        if run_id is None:
            run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_id = run_id
        
        # Log files
        self.timestep_log_path = self.output_dir / f"timesteps_{run_id}.jsonl"
        self.events_log_path = self.output_dir / f"events_{run_id}.jsonl"
        self.summary_path = self.output_dir / f"summary_{run_id}.json"
        
        # Open file handles
        self.timestep_file = open(self.timestep_log_path, 'w')
        self.events_file = open(self.events_log_path, 'w')
        
        # Metrics accumulation
        self.metrics_history = []
        self.events = []
        
        logger.info(f"Initialized SimulationLogger with run_id={run_id}")
        logger.info(f"Logs will be saved to {self.output_dir}")
    
    def log_timestep(self, timestamp: float, data: Dict):
        """
        Log data for a single timestep.
        
        Args:
            timestamp: Simulation time
            data: Dictionary of metrics and state
        """
        log_entry = {
            'timestamp': timestamp,
            **data
        }
        
        # Write to JSONL file
        self.timestep_file.write(json.dumps(log_entry) + '\n')
        self.timestep_file.flush()
        
        # Store for aggregation
        self.metrics_history.append(log_entry)
    
    def log_event(self, timestamp: float, event_type: str, event_data: Dict):
        """
        Log a discrete event.
        
        Args:
            timestamp: Simulation time
            event_type: Type of event (e.g., 'link_failure', 'merge', 'split')
            event_data: Event-specific data
        """
        event_entry = {
            'timestamp': timestamp,
            'event_type': event_type,
            **event_data
        }
        
        # Write to events file
        self.events_file.write(json.dumps(event_entry) + '\n')
        self.events_file.flush()
        
        # Store for summary
        self.events.append(event_entry)
    
    def finalize(self, final_stats: Optional[Dict] = None):
        """
        Finalize logging and write summary.
        
        Args:
            final_stats: Final statistics to include in summary
        """
        # Close file handles
        self.timestep_file.close()
        self.events_file.close()
        
        # Compute summary statistics
        summary = self._compute_summary()
        
        if final_stats:
            summary['final_stats'] = final_stats
        
        # Write summary
        with open(self.summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Finalized logging. Summary saved to {self.summary_path}")
    
    def _compute_summary(self) -> Dict:
        """Compute summary statistics from logged data"""
        if not self.metrics_history:
            return {'run_id': self.run_id, 'total_timesteps': 0}
        
        # Extract time series
        timestamps = [m['timestamp'] for m in self.metrics_history]
        
        summary = {
            'run_id': self.run_id,
            'total_timesteps': len(self.metrics_history),
            'simulation_duration': timestamps[-1] if timestamps else 0.0,
            'total_events': len(self.events),
            'event_counts': {}
        }
        
        # Count events by type
        for event in self.events:
            event_type = event['event_type']
            summary['event_counts'][event_type] = summary['event_counts'].get(event_type, 0) + 1
        
        # Aggregate metrics if available
        if self.metrics_history and 'comm_stats' in self.metrics_history[0]:
            comm_uptimes = [m['comm_stats'].get('uptime_percent', 100.0) 
                           for m in self.metrics_history]
            summary['avg_comm_uptime'] = float(np.mean(comm_uptimes))
            summary['min_comm_uptime'] = float(np.min(comm_uptimes))
        
        if self.metrics_history and 'subswarm_stats' in self.metrics_history[0]:
            num_subswarms = [m['subswarm_stats'].get('num_subswarms', 1) 
                            for m in self.metrics_history]
            summary['avg_num_subswarms'] = float(np.mean(num_subswarms))
            summary['max_num_subswarms'] = int(np.max(num_subswarms))
        
        return summary
    
    def export_to_csv(self, csv_path: Optional[str] = None):
        """
        Export metrics to CSV format.
        
        Args:
            csv_path: Path to CSV file (default: auto-generated)
        """
        if csv_path is None:
            csv_path = self.output_dir / f"metrics_{self.run_id}.csv"
        
        if not self.metrics_history:
            logger.warning("No metrics to export")
            return
        
        # Flatten nested dictionaries
        flattened = []
        for entry in self.metrics_history:
            flat = {'timestamp': entry['timestamp']}
            
            for key, value in entry.items():
                if key == 'timestamp':
                    continue
                
                if isinstance(value, dict):
                    for subkey, subvalue in value.items():
                        if isinstance(subvalue, (int, float, str, bool)):
                            flat[f"{key}_{subkey}"] = subvalue
                elif isinstance(value, (int, float, str, bool)):
                    flat[key] = value
            
            flattened.append(flat)
        
        # Write CSV
        if flattened:
            fieldnames = flattened[0].keys()
            with open(csv_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(flattened)
            
            logger.info(f"Exported metrics to {csv_path}")


class MetricsCollector:
    """
    Collects and aggregates metrics during simulation.
    """
    
    def __init__(self):
        self.metrics = {
            'comm_uptime_samples': [],
            'subswarm_size_samples': [],
            'hostile_interceptions': 0,
            'asset_intrusions': 0,
            'total_distance_traveled': 0.0,
            'energy_consumed': 0.0
        }
        
        self.start_time = None
        self.end_time = None
    
    def start(self):
        """Start metrics collection"""
        import time
        self.start_time = time.time()
    
    def stop(self):
        """Stop metrics collection"""
        import time
        self.end_time = time.time()
    
    def record_comm_uptime(self, uptime_percent: float):
        """Record communication uptime sample"""
        self.metrics['comm_uptime_samples'].append(uptime_percent)
    
    def record_subswarm_size(self, avg_size: float):
        """Record average subswarm size sample"""
        self.metrics['subswarm_size_samples'].append(avg_size)
    
    def record_hostile_interception(self):
        """Record a hostile drone interception"""
        self.metrics['hostile_interceptions'] += 1
    
    def record_asset_intrusion(self):
        """Record an asset intrusion"""
        self.metrics['asset_intrusions'] += 1
    
    def add_distance(self, distance: float):
        """Add to total distance traveled"""
        self.metrics['total_distance_traveled'] += distance
    
    def add_energy(self, energy: float):
        """Add to total energy consumed"""
        self.metrics['energy_consumed'] += energy
    
    def get_summary(self) -> Dict:
        """Get summary of collected metrics"""
        summary = {
            'hostile_interceptions': self.metrics['hostile_interceptions'],
            'asset_intrusions': self.metrics['asset_intrusions'],
            'total_distance_traveled': self.metrics['total_distance_traveled'],
            'energy_consumed': self.metrics['energy_consumed']
        }
        
        if self.metrics['comm_uptime_samples']:
            summary['avg_comm_uptime'] = float(np.mean(self.metrics['comm_uptime_samples']))
            summary['min_comm_uptime'] = float(np.min(self.metrics['comm_uptime_samples']))
            summary['max_comm_uptime'] = float(np.max(self.metrics['comm_uptime_samples']))
        
        if self.metrics['subswarm_size_samples']:
            summary['avg_subswarm_size'] = float(np.mean(self.metrics['subswarm_size_samples']))
            summary['max_subswarm_size'] = float(np.max(self.metrics['subswarm_size_samples']))
        
        if self.start_time and self.end_time:
            summary['wall_time_seconds'] = self.end_time - self.start_time
        
        return summary
    
    def reset(self):
        """Reset all metrics"""
        self.metrics = {
            'comm_uptime_samples': [],
            'subswarm_size_samples': [],
            'hostile_interceptions': 0,
            'asset_intrusions': 0,
            'total_distance_traveled': 0.0,
            'energy_consumed': 0.0
        }
        self.start_time = None
        self.end_time = None
