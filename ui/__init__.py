"""
ui/

GUI module for VoiceMIX 66 (visual feedback only).
- Built with Dear PyGUI.
- Displays track state, transport, command history, and level meters.
- All state is driven by AppState from core.state.
"""

from .main_window import VoiceMixGUI

__all__ = ['VoiceMixGUI']


