class PerformanceMonitor:
    def __init__(self, root, audio_engine):
        self.root = root
        self.audio_engine = audio_engine
        self.window = None
    
    def show(self):
        print("Performance monitor disabled for troubleshooting")
    
    def hide(self):
        pass
    
    def cleanup(self):
        pass