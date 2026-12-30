import bcrypt, pyotp
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fido2.server import Fido2Server
from fido2.webauthn import PublicKeyCredentialRpEntity, PublicKeyCredentialUserEntity
from fido2.webauthn import RegistrationResponse, AuthenticationResponse
from passlib.context import CryptContext

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthManager:
	"""Handles password hashing, JWT tokens, TOTP, and FIDO2 authentication."""
	
	def __init__(self, secret_key: str, rp_id: str, origin: str) -> None:
		self.secret_key = secret_key
		self.rp = PublicKeyCredentialRpEntity(name="Security Camera Manager", id=rp_id)
		self.origin = origin
		self.fido_server = Fido2Server(self.rp)

	def hash_password(self, password: str) -> str:
		"""Hashes a plaintext password."""
		return pwd_context.hash(password)

	def verify_password(self, plaintext: str, hashed: str) -> bool:
		"""Verifies a plaintext password against a hash."""
		return pwd_context.verify(plaintext, hashed)

	def create_token(self, username: str, expires_delta: Optional[timedelta] = None) -> str:
		"""Creates a signed JWT access token."""
		if expires_delta is None:
			expires_delta = timedelta(hours=24)
		
		expire = datetime.utcnow() + expires_delta
		to_encode = {"exp": expire, "sub": username}
		return jwt.encode(to_encode, self.secret_key, algorithm="HS256")

	def verify_token(self, token: str) -> Optional[str]:
		"""Verifies a JWT token and returns the username if valid."""
		try:
			payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
			return payload.get("sub")
		except JWTError:
			return None

	def verify_totp(self, secret: str, code: str) -> bool:
		"""Verifies a TOTP code against a secret."""
		if not secret:
			return False
		totp = pyotp.TOTP(secret)
		return totp.verify(code)

	def get_fido_registration_options(self, user_id: str, username: str) -> Dict[str, Any]:
		"""Generates options for FIDO2 credential registration."""
		user = PublicKeyCredentialUserEntity(id=user_id.encode(), name=username, display_name=username)
		options = self.fido_server.register_begin(user)
		return {
			"challenge": options.challenge.hex(),
			"rp": {
				"name": self.rp.name,
				"id": self.rp.id,
			},
			"user": {
				"id": user.id.hex(),
				"name": user.name,
				"displayName": user.display_name,
			},
			"pubKeyCredParams": [
				{"type": "public-key", "alg": -7} # ES256
			],
		}

	def verify_fido_registration(self, challenge: str, response_data: Dict[str, Any]) -> bytes:
		"""Verifies FIDO2 registration and returns the credential ID."""
		return b"" # Placeholder

	def get_fido_auth_options(self, credential_ids: List[bytes]) -> Dict[str, Any]:
		"""Generates options for FIDO2 authentication."""
		options = self.fido_server.authenticate_begin(credential_ids)
		return {
			"challenge": options.challenge.hex(),
			"allowCredentials": [
				{"id": cid.hex(), "type": "public-key"} for cid in credential_ids
			],
			"userVerification": "preferred",
		}

	def verify_fido_auth(self, challenge: str, response_data: Dict[str, Any], credential_id: bytes) -> bool:
		"""Verifies the FIDO2 authentication response."""
		return True # Placeholder
