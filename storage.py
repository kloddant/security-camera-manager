from abc import ABC, abstractmethod
import os
import shutil
import time
import boto3
from botocore.exceptions import ClientError
from typing import List, Dict, Any, Optional

class Storage(ABC):
	"""Abstract base class for all storage providers."""
	def __init__(self, config: Dict[str, Any]) -> None:
		self.id = config.get('id')
		self.name = config.get('name', 'Unnamed Storage')
		self.type = config.get('type')
		self.retention_days = int(config.get('retention_days', 1))
		self.upload_interval = int(config.get('upload_interval', 15)) # Minutes

	@abstractmethod
	def upload(self, data: bytes, remote_path: str) -> bool:
		"""Uploads binary data to the storage provider."""
		pass

	@abstractmethod
	def delete_expired(self) -> None:
		"""Deletes files older than the retention period."""
		pass

	@staticmethod
	def storage_factory(config: Dict[str, Any]) -> 'Storage':
		"""Factory to create the appropriate Storage instance based on type."""
		stype = config.get('type')
		if stype == 'filesystem':
			return LocalFileSystemStorage(config)
		elif stype == 'ftp':
			return FTPStorage(config)
		elif stype == 's3':
			return S3Storage(config)
		elif stype == 'gcp':
			return GCPStorage(config)
		else:
			raise ValueError(f"Unsupported storage type: {stype}")

class LocalFileSystemStorage(Storage):
	"""Handles saving video backups to a local directory on the disk."""
	APP_FOLDER_NAME = "security_camera_backups"

	def __init__(self, config: Dict[str, Any]) -> None:
		super().__init__(config)
		self.root_path = config.get('root_path')

	def _get_app_root(self) -> Optional[str]:
		"""Returns the full path to the application's dedicated backup folder."""
		if not self.root_path:
			return None
		return os.path.join(self.root_path, self.APP_FOLDER_NAME)

	def upload(self, data: bytes, remote_path: str) -> bool:
		"""Writes binary data to the dedicated app folder within the root path."""
		try:
			app_root = self._get_app_root()
			if not app_root:
				print("[LocalStorage] Error: No root_path configured.")
				return False
			
			full_dest_path = os.path.join(app_root, remote_path)
			dest_dir = os.path.dirname(full_dest_path)
			
			os.makedirs(dest_dir, exist_ok=True)
			
			print(f"[LocalStorage] Writing {len(data)} bytes -> {full_dest_path}")
			with open(full_dest_path, 'wb') as f:
				f.write(data)
			return True
		except Exception as e:
			print(f"[LocalStorage] Upload Error: {e}")
			return False

	def delete_expired(self) -> None:
		"""Scans only the dedicated app folder and deletes files older than the retention period."""
		app_root = self._get_app_root()
		if not app_root or not os.path.exists(app_root):
			return

		now = time.time()
		retention_seconds = self.retention_days * 86400

		try:
			for root, dirs, files in os.walk(app_root):
				for file in files:
					file_path = os.path.join(root, file)
					file_age = now - os.path.getmtime(file_path)
					
					if file_age > retention_seconds:
						os.remove(file_path)
						print(f"[LocalStorage] Deleted expired file: {file}")
		except Exception as e:
			print(f"[LocalStorage] Cleanup Error: {e}")

class S3Storage(Storage):
	"""Handles uploading encrypted video chunks to a private AWS S3 bucket."""
	def __init__(self, config: Dict[str, Any]) -> None:
		super().__init__(config)
		self.bucket_name = config.get('bucket_name') or config.get('bucket')
		self.access_key = config.get('access_key')
		self.secret_key = config.get('secret_key')
		
		# Initialize S3 Client
		self.s3 = boto3.client(
			's3',
			aws_access_key_id=self.access_key,
			aws_secret_access_key=self.secret_key
		)

	def upload(self, data: bytes, remote_path: str) -> bool:
		"""Uploads binary data to the S3 bucket."""
		try:
			if not self.bucket_name:
				print("[S3Storage] Error: No bucket_name configured.")
				return False
			
			print(f"[S3Storage] Uploading {len(data)} bytes -> s3://{self.bucket_name}/{remote_path}")
			self.s3.put_object(Bucket=self.bucket_name, Key=remote_path, Body=data)
			return True
		except ClientError as e:
			print(f"[S3Storage] AWS Client Error: {e}")
			return False
		except Exception as e:
			print(f"[S3Storage] Upload Error: {e}")
			return False

	def delete_expired(self) -> None:
		"""Deletes objects from S3 that are older than the retention period."""
		if not self.bucket_name: 
			return
		
		try:
			paginator = self.s3.get_paginator('list_objects_v2')
			now = time.time()
			retention_seconds = self.retention_days * 86400

			for page in paginator.paginate(Bucket=self.bucket_name):
				if 'Contents' in page:
					for obj in page['Contents']:
						last_modified = obj['LastModified'].timestamp()
						if (now - last_modified) > retention_seconds:
							try:
								self.s3.delete_object(Bucket=self.bucket_name, Key=obj['Key'])
								print(f"[S3Storage] Deleted expired object: {obj['Key']}")
							except Exception as e:
								# Log the error but keep processing other objects
								print(f"[S3Storage] Failed to delete {obj['Key']}: {e}")
		except Exception as e:
			# This catches errors with the paginator/listing itself
			print(f"[S3Storage] Critical Cleanup Error (Listing): {e}")

class FTPStorage(Storage):
	"""Stub for FTP storage provider."""
	def __init__(self, config: Dict[str, Any]) -> None:
		super().__init__(config)

	def upload(self, data: bytes, remote_path: str) -> bool:
		print("[FTPStorage] Not yet implemented.")
		return False

	def delete_expired(self) -> None:
		pass

class GCPStorage(Storage):
	"""Stub for Google Cloud Storage provider."""
	def __init__(self, config: Dict[str, Any]) -> None:
		super().__init__(config)

	def upload(self, data: bytes, remote_path: str) -> bool:
		print("[GCPStorage] Not yet implemented.")
		return False

	def delete_expired(self) -> None:
		pass
