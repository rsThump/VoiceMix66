"""
core/

Application state and controller module for VoiceMIX 66.
- AppState: Central state object
- AppController: Orchestrates modules and state updates
- Configuration and logging utilities
"""

from .state import AppState
from .controller import AppController

__all__ = ['AppState', 'AppController']
