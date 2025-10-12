"""
Example API Control Script
===========================
This script demonstrates how to control drones using the REST API.

Make sure the simulation is running before executing this script:
    python simulate_refactored.py --scenario hostile_patrol

Then run this script:
    python example_api_control.py

Author: SIH Track Titans
Date: 2025
"""

import requests
import time
import numpy as np

API_URL = "http://localhost:5000"


def get_all_drones():
    """Get information about all drones"""
    response = requests.get(f"{API_URL}/api/drones")
    if response.status_code == 200:
        data = response.json()
        return data.get('drones', [])
    return []


def set_drone_position(drone_id, position):
    """Set target position for a drone"""
    response = requests.post(
        f"{API_URL}/api/drones/{drone_id}/position",
        json={'position': position}
    )
    return response.json()


def add_drone(drone_type, position):
    """Add a new drone to the simulation"""
    response = requests.post(
        f"{API_URL}/api/drones/add",
        json={
            'type': drone_type,
            'position': position,
            'camera_params': [60.0, 0.0, 0.0, 0.0]
        }
    )
    return response.json()


def example_1_get_drone_info():
    """Example 1: Get information about all drones"""
    print("\n=== Example 1: Get Drone Information ===")
    drones = get_all_drones()
    
    print(f"Total drones: {len(drones)}")
    for drone in drones:
        print(f"\nDrone {drone['id']} [{drone['type'].upper()}]:")
        print(f"  Position: {drone['position']}")
        print(f"  Target: {drone['target_position']}")
        print(f"  Velocity: {drone['velocity']}")
        print(f"  Max Velocity: {drone['max_velocity']} m/s")


def example_2_move_friendly_drones():
    """Example 2: Move all friendly drones to new positions"""
    print("\n=== Example 2: Move Friendly Drones ===")
    drones = get_all_drones()
    
    friendly_drones = [d for d in drones if d['type'] == 'friendly']
    print(f"Found {len(friendly_drones)} friendly drones")
    
    for i, drone in enumerate(friendly_drones):
        # Move to a circular formation
        angle = i * (2 * np.pi / len(friendly_drones))
        radius = 2.0
        new_position = [
            radius * np.cos(angle),
            radius * np.sin(angle),
            0.8
        ]
        
        print(f"Moving drone {drone['id']} to {new_position}")
        result = set_drone_position(drone['id'], new_position)
        if result.get('success'):
            print(f"  ✓ Success")
        else:
            print(f"  ✗ Error: {result.get('error')}")


def example_3_add_new_drone():
    """Example 3: Add a new hostile drone"""
    print("\n=== Example 3: Add New Drone ===")
    
    new_position = [0.0, 0.0, 1.0]
    print(f"Adding hostile drone at {new_position}")
    
    result = add_drone('hostile', new_position)
    if result.get('success'):
        print(f"  ✓ Added drone with ID {result.get('drone_id')}")
    else:
        print(f"  ✗ Error: {result.get('error')}")


def example_4_circular_motion():
    """Example 4: Make friendly drones move in a circle"""
    print("\n=== Example 4: Circular Motion ===")
    print("Moving friendly drones in a circle for 10 seconds...")
    
    start_time = time.time()
    duration = 10.0
    
    while time.time() - start_time < duration:
        drones = get_all_drones()
        friendly_drones = [d for d in drones if d['type'] == 'friendly']
        
        # Calculate time-based angle
        t = time.time() - start_time
        
        for i, drone in enumerate(friendly_drones):
            angle = i * (2 * np.pi / len(friendly_drones)) + t * 0.5
            radius = 2.0
            new_position = [
                radius * np.cos(angle),
                radius * np.sin(angle),
                0.5 + 0.3 * np.sin(t)  # Also oscillate in Z
            ]
            
            set_drone_position(drone['id'], new_position)
        
        time.sleep(0.1)  # Update at 10 Hz
    
    print("  ✓ Circular motion complete")


def example_5_formation_patterns():
    """Example 5: Create different formation patterns"""
    print("\n=== Example 5: Formation Patterns ===")
    
    drones = get_all_drones()
    friendly_drones = [d for d in drones if d['type'] == 'friendly']
    
    if len(friendly_drones) < 3:
        print("Need at least 3 friendly drones for formations")
        return
    
    formations = {
        'line': lambda i, n: [i * 1.0, 0.0, 0.5],
        'circle': lambda i, n: [
            2.0 * np.cos(i * 2 * np.pi / n),
            2.0 * np.sin(i * 2 * np.pi / n),
            0.5
        ],
        'v_shape': lambda i, n: [
            i * 0.5 if i < n/2 else (n - i) * 0.5,
            abs(i - n/2) * 0.5,
            0.5
        ]
    }
    
    for formation_name, formation_func in formations.items():
        print(f"\nForming {formation_name} formation...")
        
        for i, drone in enumerate(friendly_drones):
            position = formation_func(i, len(friendly_drones))
            set_drone_position(drone['id'], position)
        
        time.sleep(3)  # Hold formation for 3 seconds
        print(f"  ✓ {formation_name} formation complete")


def example_6_track_hostile_drone():
    """Example 6: Make friendly drones track hostile drone"""
    print("\n=== Example 6: Track Hostile Drone ===")
    print("Friendly drones will orbit around hostile drone for 10 seconds...")
    
    start_time = time.time()
    duration = 10.0
    
    while time.time() - start_time < duration:
        drones = get_all_drones()
        friendly_drones = [d for d in drones if d['type'] == 'friendly']
        hostile_drones = [d for d in drones if d['type'] == 'hostile']
        
        if not hostile_drones:
            print("No hostile drones to track")
            break
        
        # Track first hostile drone
        hostile_pos = np.array(hostile_drones[0]['position'])
        
        t = time.time() - start_time
        
        for i, drone in enumerate(friendly_drones):
            # Orbit around hostile drone
            angle = i * (2 * np.pi / len(friendly_drones)) + t * 0.5
            radius = 2.5
            offset = np.array([
                radius * np.cos(angle),
                radius * np.sin(angle),
                0.0
            ])
            
            target_pos = hostile_pos + offset
            set_drone_position(drone['id'], target_pos.tolist())
        
        time.sleep(0.1)
    
    print("  ✓ Tracking complete")


def main():
    """Run all examples"""
    print("=" * 60)
    print("Drone Swarm API Control Examples")
    print("=" * 60)
    print("\nMake sure the simulation is running at http://localhost:5000")
    print("Press Ctrl+C to stop at any time\n")
    
    try:
        # Check if API is available
        response = requests.get(f"{API_URL}/api/drones", timeout=2)
        if response.status_code != 200:
            print("Error: Cannot connect to API. Is the simulation running?")
            return
    except requests.exceptions.RequestException:
        print("Error: Cannot connect to API. Is the simulation running?")
        print("Start the simulation with: python simulate_refactored.py --scenario hostile_patrol")
        return
    
    try:
        # Run examples
        example_1_get_drone_info()
        time.sleep(2)
        
        example_2_move_friendly_drones()
        time.sleep(3)
        
        example_3_add_new_drone()
        time.sleep(2)
        
        example_4_circular_motion()
        time.sleep(2)
        
        example_5_formation_patterns()
        time.sleep(2)
        
        example_6_track_hostile_drone()
        
        print("\n" + "=" * 60)
        print("All examples completed successfully!")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")


if __name__ == "__main__":
    main()
