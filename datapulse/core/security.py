from cryptography.fernet import Fernet, InvalidToken


def generate_encryption_key() -> str:
    return Fernet.generate_key().decode("ascii")


class CredentialCipher:
    def __init__(self, key: str):
        if not key:
            raise ValueError("ENCRYPTION_KEY must be configured before storing credentials")
        try:
            self._fernet = Fernet(key.encode("ascii"))
        except (ValueError, UnicodeEncodeError) as exc:
            raise ValueError("ENCRYPTION_KEY must be a valid Fernet key") from exc

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("ascii")

    def decrypt(self, value: str) -> str:
        try:
            return self._fernet.decrypt(value.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeEncodeError) as exc:
            raise ValueError("Stored credential cannot be decrypted; check ENCRYPTION_KEY") from exc
