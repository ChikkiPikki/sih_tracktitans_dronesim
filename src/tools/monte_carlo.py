"""
Monte-Carlo Simulation Runner
==============================
Runs multiple simulation instances with parameter sweeps.

Features:
- Parameter space exploration
- Parallel execution support
- Results aggregation
- Statistical analysis
"""

import numpy as np
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import itertools
from concurrent.futures import ProcessPoolExecutor, as_completed
import time

logger = logging.getLogger(__name__)


@dataclass
class ParameterSweep:
    """Defines a parameter sweep configuration"""
    parameter_name: str
    values: List[Any]
    
    def __repr__(self):
        return f"ParameterSweep({self.parameter_name}: {len(self.values)} values)"


class MonteCarloRunner:
    """
    Runs Monte-Carlo simulations with parameter sweeps.
    """
    
    def __init__(self, base_config: Dict, output_dir: str = "results"):
        """
        Initialize Monte-Carlo runner.
        
        Args:
            base_config: Base configuration dictionary
            output_dir: Directory to save results
        """
        self.base_config = base_config
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.results = []
        
        logger.info(f"Initialized MonteCarloRunner with output_dir={output_dir}")
    
    def run_sweep(self, 
                  parameter_sweeps: List[ParameterSweep],
                  num_runs_per_config: int = 10,
                  max_steps: int = 1000,
                  parallel: bool = False,
                  max_workers: Optional[int] = None) -> List[Dict]:
        """
        Run parameter sweep.
        
        Args:
            parameter_sweeps: List of parameter sweeps to perform
            num_runs_per_config: Number of runs for each configuration
            max_steps: Maximum simulation steps per run
            parallel: Whether to run in parallel
            max_workers: Maximum number of parallel workers
        
        Returns:
            List of result dictionaries
        """
        # Generate all parameter combinations
        param_combinations = self._generate_combinations(parameter_sweeps)
        
        total_runs = len(param_combinations) * num_runs_per_config
        logger.info(f"Starting Monte-Carlo sweep: {len(param_combinations)} configs × "
                   f"{num_runs_per_config} runs = {total_runs} total runs")
        
        start_time = time.time()
        
        if parallel:
            results = self._run_parallel(param_combinations, num_runs_per_config, 
                                        max_steps, max_workers)
        else:
            results = self._run_sequential(param_combinations, num_runs_per_config, 
                                          max_steps)
        
        elapsed = time.time() - start_time
        logger.info(f"Completed {total_runs} runs in {elapsed:.2f}s "
                   f"({elapsed/total_runs:.3f}s per run)")
        
        self.results = results
        return results
    
    def _generate_combinations(self, parameter_sweeps: List[ParameterSweep]) -> List[Dict]:
        """Generate all parameter combinations"""
        if not parameter_sweeps:
            return [{}]
        
        # Get all parameter names and their value lists
        param_names = [sweep.parameter_name for sweep in parameter_sweeps]
        param_values = [sweep.values for sweep in parameter_sweeps]
        
        # Generate cartesian product
        combinations = []
        for values in itertools.product(*param_values):
            combo = dict(zip(param_names, values))
            combinations.append(combo)
        
        logger.info(f"Generated {len(combinations)} parameter combinations")
        return combinations
    
    def _run_sequential(self, param_combinations: List[Dict], 
                       num_runs: int, max_steps: int) -> List[Dict]:
        """Run simulations sequentially"""
        results = []
        total = len(param_combinations) * num_runs
        completed = 0
        
        for config_idx, params in enumerate(param_combinations):
            for run_idx in range(num_runs):
                result = self._run_single_simulation(
                    params, config_idx, run_idx, max_steps)
                results.append(result)
                
                completed += 1
                if completed % 10 == 0:
                    logger.info(f"Progress: {completed}/{total} runs completed")
        
        return results
    
    def _run_parallel(self, param_combinations: List[Dict], 
                     num_runs: int, max_steps: int,
                     max_workers: Optional[int]) -> List[Dict]:
        """Run simulations in parallel"""
        results = []
        total = len(param_combinations) * num_runs
        
        # Create tasks
        tasks = []
        for config_idx, params in enumerate(param_combinations):
            for run_idx in range(num_runs):
                tasks.append((params, config_idx, run_idx, max_steps))
        
        # Execute in parallel
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(self._run_single_simulation, *task) 
                      for task in tasks]
            
            completed = 0
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
                
                completed += 1
                if completed % 10 == 0:
                    logger.info(f"Progress: {completed}/{total} runs completed")
        
        return results
    
    def _run_single_simulation(self, params: Dict, config_idx: int, 
                              run_idx: int, max_steps: int) -> Dict:
        """
        Run a single simulation instance.
        
        Args:
            params: Parameter overrides
            config_idx: Configuration index
            run_idx: Run index
            max_steps: Maximum steps
        
        Returns:
            Result dictionary with metrics
        """
        # Merge parameters with base config
        config = self.base_config.copy()
        config.update(params)
        
        # Set random seed for reproducibility
        seed = config_idx * 1000 + run_idx
        np.random.seed(seed)
        
        # Run simulation (simplified - actual implementation would call simulate.py)
        # For now, return mock results
        result = {
            'config_idx': config_idx,
            'run_idx': run_idx,
            'seed': seed,
            'parameters': params,
            'metrics': self._simulate_with_config(config, max_steps)
        }
        
        return result
    
    def _simulate_with_config(self, config: Dict, max_steps: int) -> Dict:
        """
        Run simulation with given configuration.
        This is a placeholder - actual implementation would integrate with simulate.py
        
        Args:
            config: Configuration dictionary
            max_steps: Maximum simulation steps
        
        Returns:
            Metrics dictionary
        """
        # Placeholder metrics
        # In real implementation, this would:
        # 1. Create drone manager from config
        # 2. Initialize comm model, network graph, etc.
        # 3. Run simulation loop for max_steps
        # 4. Collect and return metrics
        
        metrics = {
            'avg_comm_uptime': np.random.uniform(70, 99),
            'avg_subswarm_size': np.random.uniform(1.0, 4.0),
            'hostile_interceptions': np.random.randint(0, 5),
            'asset_intrusions': np.random.randint(0, 3),
            'unattended_asset_percent': np.random.uniform(0, 30),
            'total_distance': np.random.uniform(100, 500),
            'energy_consumed': np.random.uniform(50, 200),
            'simulation_steps': max_steps,
            'wall_time_seconds': np.random.uniform(1, 10)
        }
        
        return metrics
    
    def save_results(self, filename: Optional[str] = None):
        """
        Save results to JSON file.
        
        Args:
            filename: Output filename (default: auto-generated)
        """
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"monte_carlo_results_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump({
                'base_config': self.base_config,
                'total_runs': len(self.results),
                'results': self.results
            }, f, indent=2)
        
        logger.info(f"Saved results to {filepath}")
        return filepath
    
    def get_summary_statistics(self) -> Dict:
        """Compute summary statistics across all runs"""
        if not self.results:
            return {}
        
        # Extract metrics from all runs
        metrics_keys = self.results[0]['metrics'].keys()
        
        summary = {}
        for key in metrics_keys:
            values = [r['metrics'][key] for r in self.results]
            
            if isinstance(values[0], (int, float)):
                summary[key] = {
                    'mean': float(np.mean(values)),
                    'std': float(np.std(values)),
                    'min': float(np.min(values)),
                    'max': float(np.max(values)),
                    'median': float(np.median(values))
                }
        
        return summary
    
    def export_to_csv(self, filename: Optional[str] = None):
        """
        Export results to CSV.
        
        Args:
            filename: Output filename (default: auto-generated)
        """
        import csv
        
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"monte_carlo_results_{timestamp}.csv"
        
        filepath = self.output_dir / filename
        
        if not self.results:
            logger.warning("No results to export")
            return
        
        # Flatten results
        flattened = []
        for result in self.results:
            row = {
                'config_idx': result['config_idx'],
                'run_idx': result['run_idx'],
                'seed': result['seed']
            }
            
            # Add parameters
            for key, value in result['parameters'].items():
                row[f'param_{key}'] = value
            
            # Add metrics
            for key, value in result['metrics'].items():
                row[f'metric_{key}'] = value
            
            flattened.append(row)
        
        # Write CSV
        fieldnames = flattened[0].keys()
        with open(filepath, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(flattened)
        
        logger.info(f"Exported results to {filepath}")
        return filepath
