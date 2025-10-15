"""
Metrics Aggregation Tool
=========================
Aggregates metrics from multiple simulation runs.

Features:
- Load and parse JSONL logs
- Statistical aggregation
- Visualization helpers
- Export to various formats
"""

import json
import csv
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class MetricsAggregator:
    """
    Aggregates metrics from simulation logs.
    """
    
    def __init__(self, log_dir: str = "logs"):
        """
        Initialize metrics aggregator.
        
        Args:
            log_dir: Directory containing log files
        """
        self.log_dir = Path(log_dir)
        self.runs_data = []
        
        logger.info(f"Initialized MetricsAggregator for {log_dir}")
    
    def load_run(self, run_id: str):
        """Load data from a single run"""
        timestep_path = self.log_dir / f"timesteps_{run_id}.jsonl"
        events_path = self.log_dir / f"events_{run_id}.jsonl"
        summary_path = self.log_dir / f"summary_{run_id}.json"
        
        run_data = {
            'run_id': run_id,
            'timesteps': [],
            'events': [],
            'summary': {}
        }
        
        # Load timesteps
        if timestep_path.exists():
            with open(timestep_path, 'r') as f:
                for line in f:
                    run_data['timesteps'].append(json.loads(line))
        
        # Load events
        if events_path.exists():
            with open(events_path, 'r') as f:
                for line in f:
                    run_data['events'].append(json.loads(line))
        
        # Load summary
        if summary_path.exists():
            with open(summary_path, 'r') as f:
                run_data['summary'] = json.load(f)
        
        self.runs_data.append(run_data)
        logger.info(f"Loaded run {run_id}: {len(run_data['timesteps'])} timesteps, "
                   f"{len(run_data['events'])} events")
    
    def load_all_runs(self):
        """Load all runs from log directory"""
        timestep_files = list(self.log_dir.glob("timesteps_*.jsonl"))
        
        for timestep_file in timestep_files:
            # Extract run_id from filename
            run_id = timestep_file.stem.replace("timesteps_", "")
            self.load_run(run_id)
        
        logger.info(f"Loaded {len(self.runs_data)} runs")
    
    def aggregate_metrics(self) -> Dict:
        """Aggregate metrics across all runs"""
        if not self.runs_data:
            return {}
        
        aggregated = {
            'num_runs': len(self.runs_data),
            'metrics': {}
        }
        
        # Collect all metric values
        metric_values = {}
        
        for run in self.runs_data:
            summary = run.get('summary', {})
            
            for key, value in summary.items():
                if isinstance(value, (int, float)):
                    if key not in metric_values:
                        metric_values[key] = []
                    metric_values[key].append(value)
        
        # Compute statistics
        for key, values in metric_values.items():
            aggregated['metrics'][key] = {
                'mean': float(np.mean(values)),
                'std': float(np.std(values)),
                'min': float(np.min(values)),
                'max': float(np.max(values)),
                'median': float(np.median(values)),
                'q25': float(np.percentile(values, 25)),
                'q75': float(np.percentile(values, 75))
            }
        
        return aggregated
    
    def get_time_series(self, metric_name: str) -> Dict:
        """
        Get time series data for a specific metric across all runs.
        
        Args:
            metric_name: Name of the metric (e.g., 'comm_stats_uptime_percent')
        
        Returns:
            Dictionary with timestamps and values for each run
        """
        time_series = {}
        
        for run in self.runs_data:
            run_id = run['run_id']
            timestamps = []
            values = []
            
            for timestep in run['timesteps']:
                timestamps.append(timestep['timestamp'])
                
                # Navigate nested structure
                value = timestep
                for key in metric_name.split('_'):
                    if isinstance(value, dict) and key in value:
                        value = value[key]
                    else:
                        value = None
                        break
                
                if value is not None and isinstance(value, (int, float)):
                    values.append(value)
                else:
                    values.append(np.nan)
            
            time_series[run_id] = {
                'timestamps': timestamps,
                'values': values
            }
        
        return time_series
    
    def export_aggregated_csv(self, output_path: str):
        """Export aggregated metrics to CSV"""
        aggregated = self.aggregate_metrics()
        
        rows = []
        for metric_name, stats in aggregated['metrics'].items():
            row = {'metric': metric_name}
            row.update(stats)
            rows.append(row)
        
        with open(output_path, 'w', newline='') as f:
            fieldnames = ['metric', 'mean', 'std', 'min', 'max', 'median', 'q25', 'q75']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        logger.info(f"Exported aggregated metrics to {output_path}")
    
    def export_time_series_csv(self, metric_name: str, output_path: str):
        """Export time series for a metric to CSV"""
        time_series = self.get_time_series(metric_name)
        
        if not time_series:
            logger.warning(f"No time series data for metric '{metric_name}'")
            return
        
        # Create DataFrame
        data = {}
        for run_id, series in time_series.items():
            if len(series['timestamps']) > 0:
                data[f'{run_id}_time'] = series['timestamps']
                data[f'{run_id}_value'] = series['values']
        
        df = pd.DataFrame(data)
        df.to_csv(output_path, index=False)
        
        logger.info(f"Exported time series for '{metric_name}' to {output_path}")
    
    def get_event_statistics(self) -> Dict:
        """Get statistics about events across all runs"""
        event_counts = {}
        
        for run in self.runs_data:
            for event in run['events']:
                event_type = event['event_type']
                event_counts[event_type] = event_counts.get(event_type, 0) + 1
        
        return {
            'total_events': sum(event_counts.values()),
            'event_counts': event_counts,
            'events_per_run': sum(event_counts.values()) / len(self.runs_data) if self.runs_data else 0
        }
    
    def generate_report(self, output_path: str):
        """Generate a comprehensive report"""
        report = {
            'num_runs': len(self.runs_data),
            'aggregated_metrics': self.aggregate_metrics(),
            'event_statistics': self.get_event_statistics()
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Generated report at {output_path}")
        return report


def main():
    """Command-line interface for metrics aggregation"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Aggregate simulation metrics')
    parser.add_argument('--log-dir', default='logs', help='Directory containing logs')
    parser.add_argument('--output', default='aggregated_metrics.csv', 
                       help='Output CSV file')
    parser.add_argument('--report', default='report.json', 
                       help='Output report JSON file')
    
    args = parser.parse_args()
    
    aggregator = MetricsAggregator(args.log_dir)
    aggregator.load_all_runs()
    aggregator.export_aggregated_csv(args.output)
    aggregator.generate_report(args.report)
    
    print(f"Aggregated {len(aggregator.runs_data)} runs")
    print(f"Results saved to {args.output} and {args.report}")


if __name__ == '__main__':
    main()
