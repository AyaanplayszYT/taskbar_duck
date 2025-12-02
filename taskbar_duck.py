import sys
import os
import ctypes
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QImage, QPixmap, QMovie
from PySide6.QtCore import Qt, QTimer, QSize, QBuffer, QByteArray

USER32 = ctypes.windll.user32

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

def get_cursor_pos():
    pt = POINT()
    USER32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

class DuckTrayIcon(QSystemTrayIcon):
    """A cute animated duck that lives in your system tray and reacts to mouse movement."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Initialize state first
        self.is_animating = False
        self.idle_count = 0
        self.prev_x, self.prev_y = get_cursor_pos()
        
        # Get the path to duck.gif (works for both script and exe)
        gif_path = resource_path("duck.gif")
        
        if not os.path.exists(gif_path):
            print(f"Error: duck.gif not found at {gif_path}")
            sys.exit(1)
        
        self.movie = QMovie(gif_path)
        if not self.movie.isValid():
            print(f"Error: Could not load duck.gif")
            sys.exit(1)
        
        # Size for system tray icon - Windows 10/11 supports larger icons
        self.icon_size = 64
        self.movie.setScaledSize(QSize(self.icon_size, self.icon_size))
        
        # Set initial icon (first frame)
        self.movie.jumpToFrame(0)
        self.static_icon = self.create_icon_from_frame()
        self.setIcon(self.static_icon)
        
        # Connect frame change to update icon AFTER setting initial icon
        self.movie.frameChanged.connect(self.update_icon)
        
        # Create context menu
        menu = QMenu()
        quit_action = menu.addAction("Exit")
        quit_action.triggered.connect(QApplication.quit)
        self.setContextMenu(menu)
        
        # Set tooltip
        self.setToolTip("Taskbar Duck 🦆 - Move your mouse to make me waddle!")
        
        # Timer for mouse tracking
        self.mouse_timer = QTimer()
        self.mouse_timer.timeout.connect(self.check_mouse)
        self.mouse_timer.start(30)
    
    def create_icon_from_frame(self):
        """Create a QIcon from the current movie frame"""
        image = self.movie.currentImage()
        if image.isNull():
            # Create a fallback icon
            image = QImage(self.icon_size, self.icon_size, QImage.Format_ARGB32)
            image.fill(Qt.transparent)
        pixmap = QPixmap.fromImage(image)
        return QIcon(pixmap)
    
    def update_icon(self):
        """Update the tray icon with current animation frame"""
        if self.is_animating:
            icon = self.create_icon_from_frame()
            self.setIcon(icon)
    
    def start_animation(self):
        if not self.is_animating:
            self.movie.start()
            self.is_animating = True
    
    def stop_animation(self):
        if self.is_animating:
            self.movie.stop()
            self.movie.jumpToFrame(0)
            self.setIcon(self.static_icon)
            self.is_animating = False
    
    def check_mouse(self):
        x, y = get_cursor_pos()
        delta = abs(x - self.prev_x) + abs(y - self.prev_y)
        
        if delta > 3:
            self.idle_count = 0
            # Adjust animation speed based on mouse speed
            speed = max(80, min(delta * 12, 300))
            self.movie.setSpeed(speed)
            self.start_animation()
        else:
            self.idle_count += 1
            if self.idle_count > 10:
                self.stop_animation()
        
        self.prev_x, self.prev_y = x, y


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # Keep running even without windows
    
    # Check if system tray is available
    if not QSystemTrayIcon.isSystemTrayAvailable():
        print("System tray is not available on this system!")
        sys.exit(1)
    
    duck = DuckTrayIcon()
    duck.show()
    
    print("🦆 Quack! Duck is now in the system tray!")
    print("💡 Tip: Right-click the duck icon to exit.")
    print("📌 Pin it: Click the ^ arrow in taskbar → drag duck to taskbar to pin it!")
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
