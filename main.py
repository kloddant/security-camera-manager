import sys
import os
import platform
import subprocess
import threading
import uvicorn
import webbrowser
import time
import re
from typeguard import install_import_hook
import pystray
from PIL import Image, ImageDraw

# Initialize runtime type checking for all project modules before they are imported
for module in ['config', 'auth', 'server', 'camera', 'recorder', 'storage']:
	install_import_hook(module)

# Project imports (must come AFTER install_import_hook)
from server import Server
from config import Config
from recorder import Recorder, BackupManager
from typing import List

class SecurityCameraManager:
	def __init__(self) -> None:
		self.config = Config()
		# 1. Initialize Server first
		self.server = Server(self.config)
		# 2. Initialize Recorder with the server instance for shared camera access
		self.recorder = Recorder(self.config, self.server)
		# 3. Initialize BackupManager
		self.backup_manager = BackupManager(self.config, self.recorder)

	def _create_tray_icon(self) -> None:
		"""Creates a system tray icon with a Quit option."""
		# Create a simple 64x64 image for the icon
		width, height = 64, 64
		image = Image.new('RGB', (width, height), (0, 0, 0))
		dc = ImageDraw.Draw(image)
		dc.rectangle([16, 16, 48, 48], fill=(255, 255, 255))

		def on_quit(icon, item):
			print("[Main] Quit signal received from tray. Shutting down...")
			# Force exit the entire process including all threads
			os._exit(0)

		# CORRECTED: Use pystray.MenuItem as a positional argument to pystray.Menu
		menu = pystray.Menu(
			pystray.MenuItem('Quit', on_quit)
		)
		
		icon = pystray.Icon("SecurityCameraManager", image, "Camera Manager", menu)
		icon.run()

	def run(self) -> None:
		"""Starts the recording engine, backup worker, and web server."""
		# Start the shared camera streams before starting the recorder/server
		self.server.start_cameras()
		
		host = self.config.get("server.host", "127.0.0.1")
		port = self.config.get("server.port", 8080)
		url = f"http://{host}:{port}"
		
		def open_browser() -> None:
			time.sleep(1)
			webbrowser.open(url)
		threading.Thread(target=open_browser, daemon=True).start()
		
		backup_thread = threading.Thread(target=self.backup_manager.run, daemon=True)
		backup_thread.start()
		
		def maintain_recordings() -> None:
			while True:
				self.recorder.maintain_recordings()
				time.sleep(10)
		
		recorder_thread = threading.Thread(target=maintain_recordings, daemon=True)
		recorder_thread.start()

		# Start the tray icon in a background thread
		tray_thread = threading.Thread(target=self._create_tray_icon, daemon=True)
		tray_thread.start()
		
		try:
			uvicorn.run(self.server.app, host=host, port=port, log_config=None)
		except KeyboardInterrupt:
			print("\n[Main] Shutdown signal received (Ctrl+C).")
		finally:
			self.recorder.stop_all()
			self.server.stop_cameras()
			print("[Main] All recording processes and camera streams terminated. Exiting.")

if __name__ == "__main__":
	manager = SecurityCameraManager()
	manager.run()
