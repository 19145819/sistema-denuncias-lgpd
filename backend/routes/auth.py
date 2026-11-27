from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import TrilhaAuditoria, Usuario
from backend.schemas import LoginRequest, TokenResponse
from backend.services.security import (
    criar_token_acesso,
    decodificar_token,
    verificar_senha,
)

router = APIRouter(prefix="/api/auth", tags=["Autenticação DPO"])
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_dpo(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acesso restrito ao Encarregado (DPO). Token não informado.",
        )

    email = decodificar_token(credentials.credentials)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
        )

    usuario = db.query(Usuario).filter(Usuario.email == email).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário autorizado não encontrado.",
        )
    return usuario


@router.post("/login", response_model=TokenResponse)
def login_dpo(dados: LoginRequest, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.email == dados.email.strip().lower()).first()

    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        db.add(
            TrilhaAuditoria(
                usuario_email=dados.email,
                acao="TENTATIVA_LOGIN_FALHA",
                protocolo_alvo=None,
                detalhes="Tentativa de autenticação com credenciais inválidas.",
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
        )

    token = criar_token_acesso(usuario.email)

    db.add(
        TrilhaAuditoria(
            usuario_email=usuario.email,
            acao="LOGIN_DPO",
            protocolo_alvo=None,
            detalhes="Autenticação realizada com sucesso no painel do Encarregado.",
        )
    )
    db.commit()

    return TokenResponse(
        access_token=token,
        usuario_nome=usuario.nome,
        usuario_email=usuario.email,
    )