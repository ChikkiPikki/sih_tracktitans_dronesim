"""
Setup script for drone swarm simulation package
"""

from setuptools import setup, find_packages

setup(
    name="drone-swarm-simulation",
    version="2.0.0",
    description="Drone Swarm Simulation with RL Agent Integration",
    author="SIH Track Titans",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "mujoco>=3.0.0",
        "numpy>=1.24.0",
        "opencv-python>=4.8.0",
        "Flask>=3.0.3",
        "Flask-CORS>=4.0.1",
        "aiortc>=1.9.0",
        "aiohttp>=3.10.5",
        "av>=13.1.0",
        "requests>=2.32.3",
        "Werkzeug>=3.0.3",
    ],
)
