import sys
import os
import builtins

# PyInstaller extracts everything to a temporary folder stored in _MEIPASS
meipass = getattr(sys, '_MEIPASS', os.path.abspath(os.path.dirname(__file__)))

# Define the path to the bundled cv2 folder
cv2_dir = os.path.join(meipass, 'cv2')

# Inject LOADER_DIR into the builtins namespace so OpenCV's config.py can find it
builtins.LOADER_DIR = cv2_dir
