from abc import ABC, abstractmethod
import cv2
import subprocess
import re
import threading
import time
from typing import List, Dict, Any, Optional, Union

class Camera(ABC):
	"""Abstract base class for all camera types."""
	def __init__(self, config: Dict[str, Any]) -> None:
		self.config = config 
		self.id = config.get('id')
		self.name = config.get('name', 'Unknown Camera')
		self.type = config.get('type')
		self.current_frame = None
		self.is_running = False
		self.width = 0
		self.height = 0

	@abstractmethod
	def start(self) -> None:
		"""Starts the camera capture process."""
		pass

	@abstractmethod
	def stop(self) -> None:
		"""Stops the camera capture process."""
		pass

	def get_frame(self) -> Optional[Any]:
		"""Returns the most recent frame captured by the background thread."""
		return self.current_frame

class LocalCamera(Camera):
	"""Handles USB and integrated webcams with a single-access background thread."""
	def __init__(self, config: Dict[str, Any]) -> None:
		super().__init__(config)
		self.index = int(config.get('index', self.id))
		self.cap = None
		self._thread = None

	def _capture_loop(self) -> None:
		"""Background thread that keeps the camera open and updates the current_frame."""
		backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
		self.cap = None
		
		for backend in backends:
			self.cap = cv2.VideoCapture(self.index, backend)
			if self.cap.isOpened():
				pref_width = self.config.get('width')
				pref_height = self.config.get('height')
				
				if pref_width and pref_height:
					self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, int(pref_width))
					self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, int(pref_height))
				
				self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
				self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
				print("[Camera] {0} initialized via backend {1} at {2}x{3}".format(self.name, backend, self.width, self.height))
				break
		
		if not self.cap or not self.cap.isOpened():
			print("[Camera] CRITICAL: Could not open camera {0} with any backend.".format(self.name))
			self.is_running = False
			return

		while self.is_running:
			success, frame = self.cap.read()
			if success:
				self.current_frame = frame
			else:
				time.sleep(0.1)
		
		if self.cap:
			self.cap.release()

	def start(self) -> None:
		if not self.is_running:
			self.is_running = True
			self._thread = threading.Thread(target=self._capture_loop, daemon=True)
			self._thread.start()

	def stop(self) -> None:
		self.is_running = False
		if self._thread:
			self._thread.join(timeout=1.0)

class NetworkCamera(Camera):
	"""Handles IP cameras via RTSP/HTTP URLs."""
	def __init__(self, config: Dict[str, Any]) -> None:
		super().__init__(config)
		self.url = config.get('url')
		self.cap = None
		self._thread = None

	def _capture_loop(self) -> None:
		"""Background thread that keeps the network stream open and updates the current_frame."""
		self.cap = cv2.VideoCapture(self.url)
		if not self.cap or not self.cap.isOpened():
			print("[Camera] CRITICAL: Could not open network stream {0}.".format(self.url))
			self.is_running = False
			return

		self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
		self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
		print("[Camera] {0} initialized via network stream at {1}x{2}".format(self.name, self.width, self.height))

		while self.is_running:
			success, frame = self.cap.read()
			if success:
				self.current_frame = frame
			else:
				time.sleep(0.1)
		
		if self.cap:
			self.cap.release()

	def start(self) -> None:
		if not self.is_running:
			self.is_running = True
			self._thread = threading.Thread(target=self._capture_loop, daemon=True)
			self._thread.start()

	def stop(self) -> None:
		self.is_running = False
		if self._thread:
			self._thread.join(timeout=1.0)

def camera_factory(config: Dict[str, Any]) -> Camera:
	"""Factory to create the appropriate Camera instance based on type."""
	ctype = config.get('type')
	if ctype == 'local':
		return LocalCamera(config)
	elif ctype == 'network':
		return NetworkCamera(config)
	else:
		raise ValueError(f"Unsupported camera type: {ctype}")

def scan_local_hardware() -> List[Dict[str, Any]]:
	"""Scans for available USB/Integrated cameras and returns a list of their metadata."""
	available = []
	# Scan first 10 indices for available cameras
	for i in range(10):
		cap = cv2.VideoCapture(i, cv2.CAP_ANY)
		if cap.isOpened():
			width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
			height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
			available.append({
				"id": i,
				"name": f"Local Camera {i}",
				"width": width,
				"height": height
			})
			cap.release()
	return available
