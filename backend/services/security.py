import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import jwt
from cryptography.fernet import Fernet
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

# Configuração de Hash de Senha (Argon2)
password_hash = PasswordHash((Argon2Hasher(),))

# Configuração de Chave de Criptografia em Repouso (Fernet / AES-128)
KEY_FILE = Path(".secret.key")


def _load_or_create_encryption_key() -> bytes:
    env_key = os.getenv("LGPD_SECRET_KEY")
    if env_key:
        return env_key.encode("utf-8")
    if KEY_FILE.exists():
        return KEY_FILE.read_bytes().strip()
    key = Fernet.generate_key()
    KEY_FILE.write_bytes(key)
    return key


FERNET_KEY = _load_or_create_encryption_key()
cipher_suite = Fernet(FERNET_KEY)

# Configuração JWT para autenticação do Encarregado (DPO)
JWT_SECRET = os.getenv("LGPD_JWT_SECRET", FERNET_KEY.decode("utf-8"))
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 120


def hash_senha(senha: str) -> str:
    return password_hash.hash(senha)


def verificar_senha(senha_plana: str, senha_hash: str) -> bool:
    return password_hash.verify(senha_plana, senha_hash)


def criptografar_dado(texto: str | None) -> str | None:
    if not texto:
        return None
    return cipher_suite.encrypt(texto.encode("utf-8")).decode("utf-8")


def descriptografar_dado(texto_cifrado: str | None) -> str | None:
    if not texto_cifrado:
        return None
    return cipher_suite.decrypt(texto_cifrado.encode("utf-8")).decode("utf-8")


def criar_token_acesso(email: str) -> str:
    expira = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": email, "exp": expira}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decodificar_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None