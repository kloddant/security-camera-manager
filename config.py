import json
import os
from pathlib import Path
from typing import Any, Dict, Optional
from enum import Enum

class RecordingMode(Enum):
	CONTINUOUS = "continuous"
	EVENT_BASED = "event_based"

class Config:
	"""Handles the loading and saving of application configuration in the user's home directory."""
	
	CONFIG_DIR: Path = Path.home() / ".security_camera_manager"
	CONFIG_FILE: Path = CONFIG_DIR / "config.json"
	
	DEFAULT_CONFIG: Dict[str, Any] = {
		"server": {
			"host": "127.0.0.1",
			"port": 8080,
			"secret_key": "",
			"recording_mode": RecordingMode.CONTINUOUS.value,
			"recording_enabled": True,
		},
		"aws_config": {
			"access_key": "",
			"secret_key": "",
			"bucket_name": ""
		},
		"user": {
			"username": "",
			"password_hash": "",
			"2fa_enabled": False,
			"totp_secret": ""
		},
		"cameras": []
	}

	def __init__(self) -> None:
		self.data: Dict[str, Any] = {}
		self.load()

	def load(self) -> None:
		"""Loads configuration from the JSON file, creating it with defaults if it doesn't exist."""
		if not self.CONFIG_DIR.exists():
			self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
		
		if not self.CONFIG_FILE.exists():
			self.save(self.DEFAULT_CONFIG)
		
		try:
			with open(self.CONFIG_FILE, 'r') as f:
				self.data = json.load(f)
		except (json.JSONDecodeError, IOError):
			self.data = self.DEFAULT_CONFIG.copy()

	def save(self, data: Optional[Dict[str, Any]] = None) -> None:
		"""Saves the current configuration to the JSON file."""
		if data is not None:
			self.data = data
		
		with open(self.CONFIG_FILE, 'w') as f:
			json.dump(self.data, f, indent=4)

	def get(self, key_path: str, default: Any = None) -> Any:
		"""Retrieves a value from the config using a dot-notation path (e.g., 'server.host')."""
		keys = key_path.split('.')
		value = self.data
		try:
			for key in keys:
				value = value[key]
			return value
		except (KeyError, TypeError):
			return default

	def set(self, key_path: str, value: Any) -> None:
		"""Sets a value in the config using a dot-notation path and saves to disk."""
		keys = key_path.split('.')
		target = self.data
		for key in keys[:-1]:
			target = target.setdefault(key, {})
		
		target[keys[-1]] = value
		self.save()
