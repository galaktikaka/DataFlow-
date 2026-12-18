"""Authenticated encryption for source credentials."""

from cryptography.fernet import Fernet, InvalidToken

from dataflow.domain.errors import Unavailable
from dataflow.infrastructure.settings import Settings


class FernetCredentials:
    def __init__(self, settings: Settings) -> None:
        self.key = settings.credential_encryption_key

    def _cipher(self) -> Fernet:
        if self.key is None or not self.key.get_secret_value():
            raise Unavailable("Credential encryption is not configured")
        try:
            return Fernet(self.key.get_secret_value().encode())
        except (ValueError, TypeError) as exc:
            raise Unavailable("Credential encryption is not configured") from exc

    def encrypt(self, plaintext: str) -> str:
        return self._cipher().encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        try:
            return self._cipher().decrypt(ciphertext.encode()).decode()
        except InvalidToken as exc:
            raise Unavailable("Source credentials could not be decrypted") from exc
