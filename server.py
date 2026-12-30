import cv2, sys, os
import threading
import asyncio
import base64
from fastapi import FastAPI, Request, HTTPException, status, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
import config as config_manager
from camera import camera_factory, scan_local_hardware
from auth import AuthManager
from typing import List, Dict, Any, Optional
import time

def get_resource_path(relative_path):
	""" Get absolute path to resource, works for both dev and for PyInstaller """
	try:
		# PyInstaller creates a temporary folder and stores path in _MEIPASS
		base_path = sys._MEIPASS
	except Exception:
		# If _MEIPASS is not defined, we are running as a script
		base_path = os.path.abspath(".")

	return os.path.join(base_path, relative_path)

class Server:
	def __init__(self, config: config_manager.Config) -> None:
		self.config = config
		self.app = FastAPI()
		self.cameras: Dict[str, Any] = {} # camera_id (always str) -> Camera instance
		
		# Initialize Auth Manager
		self.auth = AuthManager(
			secret_key=self.config.get("server.secret_key", "default_secret"),
			rp_id=self.config.get("server.host", "127.0.0.1"),
			origin="http://{0}:{1}".format(self.config.get("server.host"), self.config.get("server.port"))
		)
		
		# Static files for React assets and CSS
		self.app.mount("/assets", StaticFiles(directory=get_resource_path("assets")), name="assets")
		
		# Public Routes
		self.app.add_api_route("/", self.home, methods=["GET"])
		self.app.add_api_route("/api/system/local", self.get_local_status, methods=["GET"])
		
		# Auth Routes
		self.app.add_api_route("/api/auth/status", self.get_auth_status, methods=["GET"])
		self.app.add_api_route("/api/auth/login", self.login, methods=["POST"])
		self.app.add_api_route("/api/auth/configure", self.configure_auth, methods=["POST"])
		self.app.add_api_route("/api/auth/fido/register", self.fido_register, methods=["POST"])
		
		# System Routes
		self.app.add_api_route("/api/system/recording-mode", self.get_recording_mode, methods=["GET"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/system/recording-mode", self.set_recording_mode, methods=["PUT"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/system/recording-enabled", self.get_recording_enabled, methods=["GET"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/system/recording-enabled", self.set_recording_enabled, methods=["PUT"], dependencies=[Depends(self.get_current_user)])
		
		# Protected Camera Routes
		self.app.add_api_route("/api/cameras/configured", self.get_configured_cameras, methods=["GET"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/cameras/available", self.get_available_cameras, methods=["GET"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/cameras", self.add_camera, methods=["POST"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/cameras/{camera_id}", self.remove_camera, methods=["DELETE"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/cameras/{camera_id}", self.update_camera, methods=["PUT"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/video/{camera_id}", self.video_feed, methods=["GET"], dependencies=[Depends(self.get_current_user)])
		
		# Protected Storage Routes
		self.app.add_api_route("/api/storage/configured", self.get_configured_storage, methods=["GET"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/storage", self.add_storage, methods=["POST"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/storage/{storage_id}", self.remove_storage, methods=["DELETE"], dependencies=[Depends(self.get_current_user)])
		self.app.add_api_route("/api/storage/{storage_id}", self.update_storage, methods=["PUT"], dependencies=[Depends(self.get_current_user)])

	async def is_local(self, request: Request) -> bool:
		"""Checks if the request is coming from the local loopback address."""
		client_host = request.client.host
		return client_host == "127.0.0.1" or client_host == "::1"

	async def get_current_user(self, request: Request) -> str:
		"""
		FastAPI dependency to enforce authentication.
		Local access is granted automatically; remote access requires a valid JWT.
		"""
		if await self.is_local(request):
			return "admin"
		
		user_config = self.config.get("user", {})
		if not user_config.get("username"):
			raise HTTPException(
				status_code=status.HTTP_403_FORBIDDEN, 
				detail="Remote access is disabled until credentials are configured locally."
			)
		
		auth_header = request.headers.get("Authorization")
		if not auth_header or not auth_header.startswith("Bearer "):
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
		
		token = auth_header.split(" ")[1]
		username = self.auth.verify_token(token)
		if not username:
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session.")
		
		return username

	async def home(self, request: Request) -> FileResponse:
		return FileResponse(get_resource_path("index.html"))

	async def get_local_status(self, request: Request) -> Dict[str, bool]:
		return {"is_local": await self.is_local(request)}

	async def get_auth_status(self, request: Request) -> Dict[str, bool]:
		user_config = self.config.get("user", {})
		return {"configured": bool(user_config.get("username"))}

	async def login(self, request: Request) -> Dict[str, str]:
		data = await request.json()
		username = data.get("username")
		password = data.get("password")
		totp_code = data.get("totp_code")

		user_config = self.config.get("user", {})
		if not username or not password or not self.auth.verify_password(password, user_config.get("password_hash", "")):
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password.")

		if user_config.get("2fa_enabled"):
			if not totp_code or not self.auth.verify_totp(user_config.get("totp_secret"), totp_code):
				raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid TOTP code.")

		token = self.auth.create_token(username)
		return {"access_token": token, "token_type": "bearer"}

	async def configure_auth(self, request: Request) -> Dict[str, str]:
		data = await request.json()
		user_data = self.config.get("user", {})
		
		if "username" in data:
			user_data["username"] = data["username"]
		if "password" in data:
			user_data["password_hash"] = self.auth.hash_password(data["password"])
		if "totp_secret" in data:
			secret = data["totp_secret"]
			if secret:
				user_data["2fa_enabled"] = True
				user_data["totp_secret"] = base64.b32encode(secret.encode()).decode('utf-8')
			else:
				user_data["2fa_enabled"] = False
				user_data["totp_secret"] = ""
		
		self.config.set("user", user_data)
		return {"status": "updated"}

	async def fido_register(self, request: Request) -> Dict[str, Any]:
		data = await request.json()
		user_config = self.config.get("user", {})
		username = user_config.get("username", "admin")
		options = self.auth.get_fido_registration_options("1", username)
		return options

	async def get_recording_mode(self) -> Dict[str, str]:
		return {"mode": self.config.get("server.recording_mode", "continuous")}

	async def set_recording_mode(self, data: Dict[str, Any]) -> Dict[str, Any]:
		mode = data.get("mode")
		if mode not in ["continuous", "event_based"]:
			raise HTTPException(status_code=400, detail="Invalid recording mode.")
		
		self.config.set("server.recording_mode", mode)
		return {"status": "updated", "mode": mode}

	async def get_recording_enabled(self) -> Dict[str, bool]:
		return {"enabled": self.config.get("server.recording_enabled", True)}

	async def set_recording_enabled(self, data: Dict[str, Any]) -> Dict[str, Any]:
		enabled = data.get("enabled")
		if not isinstance(enabled, bool):
			raise HTTPException(status_code=400, detail="Invalid value. Must be boolean.")
		
		self.config.set("server.recording_enabled", enabled)
		return {"status": "updated", "enabled": enabled}

	async def get_configured_cameras(self) -> List[Dict[str, Any]]:
		return self.config.get("cameras", [])

	async def get_available_cameras(self) -> List[Dict[str, Any]]:
		return scan_local_hardware()

	async def add_camera(self, camera_data: Dict[str, Any]) -> Dict[str, Any]:
		cameras = self.config.get("cameras", [])
		cameras.append(camera_data)
		self.config.set("cameras", cameras)
		return {"status": "added", "camera": camera_data}

	async def remove_camera(self, camera_id: str) -> Dict[str, str]:
		# Use string ID directly
		cameras = self.config.get("cameras", [])
		cameras = [c for c in cameras if str(c.get('id')) != camera_id]
		self.config.set("cameras", cameras)
		
		if camera_id in self.cameras:
			self.cameras[camera_id].stop()
			del self.cameras[camera_id]
			
		return {"status": "removed"}

	async def update_camera(self, camera_id: str, update_data: Dict[str, Any]) -> Dict[str, str]:
		# Use string ID directly
		cameras = self.config.get("cameras", [])
		found = False
		for c in cameras:
			if str(c.get('id')) == camera_id:
				c.update(update_data)
				found = True
				break
		if not found:
			raise HTTPException(status_code=404, detail="Camera not found.")
		
		self.config.set("cameras", cameras)
		return {"status": "updated"}

	async def video_feed(self, camera_id: str) -> StreamingResponse:
		# Use string ID directly - no more _resolve_camera_id
		camera = self.cameras.get(camera_id)
		if not camera:
			raise HTTPException(status_code=404, detail="Camera not found.")

		def stream_generator():
			while True:
				frame = camera.get_frame()
				if frame is not None:
					_, buffer = cv2.imencode('.jpg', frame)
					yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
				else:
					yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n'
				time.sleep(0.033)

		return StreamingResponse(stream_generator(), media_type="multipart/x-mixed-replace; boundary=frame")

	async def get_configured_storage(self) -> List[Dict[str, Any]]:
		return self.config.get("storage", [])

	async def add_storage(self, storage_data: Dict[str, Any]) -> Dict[str, Any]:
		storage = self.config.get("storage", [])
		storage.append(storage_data)
		self.config.set("storage", storage)
		return {"status": "added", "storage": storage_data}

	async def remove_storage(self, storage_id: str) -> Dict[str, str]:
		storage = self.config.get("storage", [])
		storage = [s for s in storage if s.get('id') != storage_id]
		self.config.set("storage", storage)
		return {"status": "removed"}

	async def update_storage(self, storage_id: str, update_data: Dict[str, Any]) -> Dict[str, str]:
		storage = self.config.get("storage", [])
		for s in storage:
			if s.get('id') == storage_id:
				s.update(update_data)
				break
		self.config.set("storage", storage)
		return {"status": "updated"}

	def start_cameras(self) -> None:
		cameras = self.config.get("cameras", [])
		for cam_conf in cameras:
			cid = str(cam_conf.get('id'))
			if cid not in self.cameras:
				cam = camera_factory(cam_conf)
				self.cameras[cid] = cam
				cam.start()

	def stop_cameras(self) -> None:
		for cam in self.cameras.values():
			cam.stop()
