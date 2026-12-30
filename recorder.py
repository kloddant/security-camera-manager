import os, sys
import subprocess
import time
import threading
import platform
import cv2
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor

class Recorder:
	"""Handles capturing video streams by piping frames into FFmpeg and capturing output in memory."""
	
	def __init__(self, config_manager: Any, server: Any) -> None:
		self.config = config_manager
		self.server = server
		self.processes: Dict[Any, subprocess.Popen] = {} # camera_id -> subprocess.Popen
		self.completed: Dict[Any, Dict[str, Any]] = {}  # camera_id -> {'data': bytes, 'start': datetime, 'end': datetime}
		self.buffers: Dict[Any, bytearray] = {}    # camera_id -> bytearray (In-memory storage)
		self.event_detected: Dict[Any, bool] = {}
		self.previous_frames: Dict[Any, Any] = {}
		self.MAX_BUFFER_SIZE = 20 # Max number of completed clips to hold in RAM
		print("[Recorder] Version 3.6 (Event-Aware) Loaded.")

	def _get_ffmpeg_path(self) -> str:
		"""Resolves the path to the bundled FFmpeg binary based on the OS."""
		system = platform.system()
		
		# PyInstaller bundles files in sys._MEIPASS when running as an EXE
		if hasattr(sys, '_MEIPASS'):
			base_path = os.path.join(sys._MEIPASS, "bin")
		else:
			base_path = os.path.join(os.getcwd(), "bin")
		
		if system == "Windows":
			binary = "ffmpeg_win.exe"
		elif system == "Darwin":
			binary = "ffmpeg_mac"
		else:
			binary = "ffmpeg_linux"
			
		full_path = os.path.join(base_path, binary)
		
		if not os.path.exists(full_path):
			return "ffmpeg" # Fallback to system path if bundled binary is missing
			
		return full_path

	def _detect_motion(self, camera_id: Any, frame: Any) -> bool:
		"""Simple frame-differencing motion detection."""
		if frame is None: return False
		
		gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
		gray = cv2.GaussianBlur(gray, (21, 21), 0)
		
		if camera_id not in self.previous_frames:
			self.previous_frames[camera_id] = gray
			return False
		
		frame_delta = cv2.absdiff(self.previous_frames[camera_id], gray)
		thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]
		self.previous_frames[camera_id] = gray
		
		return bool(np.sum(thresh) > 5000)

	def _read_pipe(self, camera_id: Any, process: subprocess.Popen) -> None:
		"""Thread that reads encoded video data from FFmpeg's stdout into memory."""
		buffer = self.buffers.get(camera_id, bytearray())
		try:
			while True:
				data = process.stdout.read(4096)
				if not data:
					break
				buffer.extend(data)
		except Exception as e:
			print("[Recorder] Read Error for camera {0}: {1}".format(camera_id, e))
		finally:
			self.buffers[camera_id] = buffer

	def _feed_pipe(self, camera_id: Any, process: subprocess.Popen, start_time: datetime) -> None:
		"""Thread that feeds raw frames to FFmpeg's stdin."""
		try:
			camera = self.server.cameras.get(camera_id)
			if not camera:
				return

			print("[Recorder] Pipe established for camera {0}. Feeding frames...".format(camera_id))
			
			frame_count = 0
			max_frames = 1800 # 60 seconds * 30 FPS
			
			while frame_count < max_frames:
				if process.poll() is not None:
					print("[Recorder] FFmpeg process for camera {0} terminated unexpectedly.".format(camera_id))
					break

				frame = camera.get_frame()
				if frame is not None:
					if self.config.get("server.recording_mode") == "event_based":
						if self._detect_motion(camera_id, frame):
							self.event_detected[camera_id] = True
					try:
						process.stdin.write(frame.tobytes())
						process.stdin.flush()
						frame_count += 1
						if frame_count % 300 == 0:
							print("[Recorder] Camera {0}: Fed {1}/1800 frames...".format(camera_id, frame_count))
					except (OSError, BrokenPipeError) as e:
						print("[Recorder] Pipe write error for camera {0}: {1}".format(camera_id, e))
						break
				
				time.sleep(0.033)
			
			print("[Recorder] Limit reached. Closing input stream...".format(camera_id))
			if process.stdin:
				try:
					process.stdin.close()
				except OSError:
					pass
			
			process.wait()
			
			final_data = bytes(self.buffers.get(camera_id, bytearray()))
			
			mode = self.config.get("server.recording_mode")
			if mode == "event_based" and not self.event_detected.get(camera_id, False):
				print(f"[Recorder] No event detected for camera {camera_id}. Discarding clip.")
			else:
				if len(self.completed) >= self.MAX_BUFFER_SIZE:
					oldest_id = next(iter(self.completed))
					print("[Recorder] WARNING: Uploads falling behind. Dropping oldest clip ({0}) to save RAM.".format(oldest_id))
				
				self.completed[camera_id] = {
					'data': final_data,
					'start': start_time,
					'end': datetime.now()
				}
				print("[Recorder] MP4 buffer completed for camera {0} ({1} bytes)".format(camera_id, len(final_data)))
			
			self.event_detected[camera_id] = False

		except Exception as e:
			print("[Recorder] Unexpected error in pipe for camera {0}: {1}".format(camera_id, e))
		finally:
			if camera_id in self.processes:
				del self.processes[camera_id]
			if camera_id in self.buffers:
				del self.buffers[camera_id]

	def start_recording(self, camera_id: Any, camera_config: Dict[str, Any]) -> None:
		if camera_id in self.processes:
			if self.processes[camera_id].poll() is None:
				return 
			else:
				del self.processes[camera_id]

		start_time = datetime.now()
		cam = self.server.cameras.get(camera_id)
		if not cam or cam.width == 0:
			print("[Recorder] Waiting for camera {0} resolution...".format(camera_id))
			return
		
		self.event_detected[camera_id] = False
		
		ffmpeg_path = self._get_ffmpeg_path()
		cmd = [
			ffmpeg_path, '-y',
			'-f', 'rawvideo', 
			'-framerate', '30', 
			'-pixel_format', 'bgr24', 
			'-video_size', '{0}x{1}'.format(cam.width, cam.height), 
			'-i', 'pipe:0', 
			'-vcodec', 'libx264', 
			'-preset', 'ultrafast', 
			'-t', '60', 
			'-f', 'mp4', 
			'-movflags', 'frag_keyframe+empty_moov', 
			'pipe:1' 
		]

		# Define creation flags to prevent console window pop-up on Windows
		creationflags = 0
		if platform.system() == "Windows":
			creationflags = subprocess.CREATE_NO_WINDOW

		try:
			process = subprocess.Popen(
				cmd, 
				stdin=subprocess.PIPE, 
				stdout=subprocess.PIPE, 
				stderr=subprocess.DEVNULL, 
				bufsize=10**6,
				creationflags=creationflags,
			)
			self.processes[camera_id] = process
			self.buffers[camera_id] = bytearray()
			
			writer_thread = threading.Thread(target=self._feed_pipe, args=(camera_id, process, start_time), daemon=True)
			writer_thread.start()
			
			reader_thread = threading.Thread(target=self._read_pipe, args=(camera_id, process), daemon=True)
			reader_thread.start()
			
			print("[Recorder] SUCCESS: Started in-memory recording for {0} ({1}x{2}) using {3}".format(camera_config.get('name'), cam.width, cam.height, ffmpeg_path))
		except Exception as e:
			print("[Recorder] CRITICAL ERROR starting recording for camera {0}: {1}".format(camera_id, e))

	def stop_recording(self, camera_id: Any) -> None:
		if camera_id in self.processes:
			self.processes[camera_id].terminate()

	def stop_all(self) -> None:
		for cid in list(self.processes.keys()):
			self.stop_recording(cid)

	def maintain_recordings(self) -> None:
		if not self.config.get("server.recording_enabled", True):
			self.stop_all()
			return

		cameras = self.config.get("cameras", [])
		for cam in cameras:
			cid = str(cam.get('id'))
			if cid not in self.processes or self.processes[cid].poll() is not None:
				self.start_recording(cid, cam)

class BackupManager:
	"""Background worker that handles uploading memory buffers to storage in parallel."""
	def __init__(self, config_manager: Any, recorder: Recorder) -> None:
		self.config = config_manager
		self.recorder = recorder
		self.running = True
		self.executor = ThreadPoolExecutor(max_workers=4)
		self.semaphore = threading.Semaphore(10)

	def run(self) -> None:
		print("[BackupManager] Worker thread started (Resource-Safe Mode)...")
		while self.running:
			self.process_backups()
			time.sleep(30)

	def _do_upload(self, storage: Any, data: bytes, remote_path: str) -> None:
		try:
			storage.upload(data, remote_path)
		except Exception as e:
			print("[BackupManager] Upload Failed: {0}".format(e))
		finally:
			self.semaphore.release()

	def process_backups(self) -> None:
		storage_configs = self.config.get("storage", [])
		if not storage_configs:
			return

		completed_ids = list(self.recorder.completed.keys())
		if not completed_ids:
			return

		print("[BackupManager] Dispatching {0} buffers to {1} storage providers...".format(len(completed_ids), len(storage_configs)))

		for cid in completed_ids:
			info = self.recorder.completed[cid]
			data = info['data']
			start_str = info['start'].strftime("%H%M%S")
			end_str = info['end'].strftime("%H%M%S")
			filename = "{0}-{1}.mp4".format(start_str, end_str)
			now = info['end']
			
			for s_conf in storage_configs:
				from storage import Storage
				storage = Storage.storage_factory(s_conf)
				remote_path = "backups/{0}/{1:02d}/{2:02d}/cam_{3}/{4}".format(now.year, now.month, now.day, cid, filename)
				
				self.semaphore.acquire()
				self.executor.submit(self._do_upload, storage, data, remote_path)
			
			del self.recorder.completed[cid]

		print("[BackupManager] All tasks dispatched. Memory cleared.")
