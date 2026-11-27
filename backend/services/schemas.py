from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(..., examples=["dpo@empresa.com.br"])
    senha: str = Field(..., examples=["Lgpd@2026!"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario_nome: str
    usuario_email: str


class DenunciaCreate(BaseModel):
    tipo_relator: Literal["COLABORADOR", "PARCEIRO", "TERCEIRO"]
    categoria: Literal[
        "VAZAMENTO_DADOS",
        "PRATICA_INADEQUADA",
        "ATIVIDADE_SUSPEITA",
    ]
    anonima: bool = True
    identificacao: str | None = Field(
        default=None,
        max_length=200,
        description="Nome ou e-mail (descartado automaticamente se anonima=True).",
    )
    descricao: str = Field(..., min_length=15, max_length=4000)


class DenunciaCriadaResponse(BaseModel):
    protocolo: str
    status: str
    anonima: bool
    mensagem: str
    criado_em: datetime


class DenunciaStatusPublicoResponse(BaseModel):
    protocolo: str
    categoria: str
    status: str
    parecer_dpo: str | None
    criado_em: datetime
    atualizado_em: datetime


class DenunciaDpoResponse(BaseModel):
    id: int
    protocolo: str
    tipo_relator: str
    categoria: str
    anonima: bool
    identificacao: str | None
    descricao: str
    status: str
    parecer_dpo: str | None
    criado_em: datetime
    atualizado_em: datetime


class DenunciaUpdateDpo(BaseModel):
    status: Literal["RECEBIDA", "EM_ANALISE", "MITIGADA", "ENCERRADA"]
    parecer_dpo: str | None = Field(default=None, max_length=2000)


class AuditoriaResponse(BaseModel):
    id: int
    usuario_email: str
    acao: str
    protocolo_alvo: str | None
    detalhes: str
    data_hora: datetime