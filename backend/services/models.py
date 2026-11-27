from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    perfil: Mapped[str] = mapped_column(String(30), default="DPO", nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc)


class Denuncia(Base):
    __tablename__ = "denuncias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    protocolo: Mapped[str] = mapped_column(String(25), unique=True, index=True, nullable=False)
    tipo_relator: Mapped[str] = mapped_column(String(30), nullable=False)
    categoria: Mapped[str] = mapped_column(String(50), nullable=False)
    anonima: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    identificacao_criptografada: Mapped[str | None] = mapped_column(Text, nullable=True)
    descricao_criptografada: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="RECEBIDA", nullable=False)
    parecer_dpo: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=agora_utc, onupdate=agora_utc
    )


class TrilhaAuditoria(Base):
    __tablename__ = "trilha_auditoria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    usuario_email: Mapped[str] = mapped_column(String(150), nullable=False)
    acao: Mapped[str] = mapped_column(String(80), nullable=False)
    protocolo_alvo: Mapped[str | None] = mapped_column(String(25), nullable=True)
    detalhes: Mapped[str] = mapped_column(String(255), nullable=False)
    data_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc)