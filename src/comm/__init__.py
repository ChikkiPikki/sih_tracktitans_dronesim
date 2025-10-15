"""
Communication Module
====================
Handles drone communication network, failures, and graph management.
"""

from .comm_model import CommunicationModel, CommLink, CommFailureType
from .network_graph import NetworkGraphManager
from .subswarm_manager import SubswarmManager

__all__ = [
    'CommunicationModel',
    'CommLink',
    'CommFailureType',
    'NetworkGraphManager',
    'SubswarmManager'
]
