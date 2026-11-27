import secrets
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Denuncia, TrilhaAuditoria, Usuario
from backend.routes.auth import get_current_dpo
from backend.schemas import (
    AuditoriaResponse,
    DenunciaCreate,
    DenunciaCriadaResponse,
    DenunciaDpoResponse,
    DenunciaStatusPublicoResponse,
    DenunciaUpdateDpo,
)
from backend.services.security import criptografar_dado, descriptografar_dado

router = APIRouter(prefix="/api/denuncias", tags=["Denúncias LGPD"])


def _gerar_protocolo() -> str:
    ano = datetime.now(timezone.utc).year
    codigo = secrets.token_hex(3).upper()
    return f"LGPD-{ano}-{codigo}"


def _registrar_auditoria(
    db: Session,
    usuario_email: str,
    acao: str,
    detalhes: str,
    protocolo_alvo: str | None = None,
) -> None:
    db.add(
        TrilhaAuditoria(
            usuario_email=usuario_email,
            acao=acao,
            protocolo_alvo=protocolo_alvo,
            detalhes=detalhes,
        )
    )


@router.post("/", response_model=DenunciaCriadaResponse, status_code=status.HTTP_201_CREATED)
def registrar_denuncia(dados: DenunciaCreate, db: Session = Depends(get_db)):
    protocolo = _gerar_protocolo()
    while db.query(Denuncia).filter(Denuncia.protocolo == protocolo).first():
        protocolo = _gerar_protocolo()

    # Princípio da Minimização (Art. 6º, III LGPD):
    # Se a denúncia for anônima, qualquer identificação enviada é descartada.
    identificacao_limpa = None if dados.anonima else (dados.identificacao or "").strip() or None

    nova_denuncia = Denuncia(
        protocolo=protocolo,
        tipo_relator=dados.tipo_relator,
        categoria=dados.categoria,
        anonima=dados.anonima,
        identificacao_criptografada=criptografar_dado(identificacao_limpa),
        descricao_criptografada=criptografar_dado(dados.descricao.strip()),
        status="RECEBIDA",
    )

    db.add(nova_denuncia)
    _registrar_auditoria(
        db=db,
        usuario_email="PORTAL_PUBLICO",
        acao="CRIACAO_DENUNCIA",
        protocolo_alvo=protocolo,
        detalhes=f"Nova denúncia registrada ({dados.categoria}, anônima={dados.anonima}).",
    )
    db.commit()
    db.refresh(nova_denuncia)

    return DenunciaCriadaResponse(
        protocolo=nova_denuncia.protocolo,
        status=nova_denuncia.status,
        anonima=nova_denuncia.anonima,
        mensagem="Denúncia registrada com criptografia. Guarde o protocolo para acompanhamento.",
        criado_em=nova_denuncia.criado_em,
    )


@router.get("/acompanhar/{protocolo}", response_model=DenunciaStatusPublicoResponse)
def acompanhar_denuncia(protocolo: str, db: Session = Depends(get_db)):
    protocolo_norm = protocolo.strip().upper()
    denuncia = db.query(Denuncia).filter(Denuncia.protocolo == protocolo_norm).first()

    if not denuncia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Protocolo não encontrado. Verifique o código informado.",
        )

    _registrar_auditoria(
        db=db,
        usuario_email="PORTAL_PUBLICO",
        acao="CONSULTA_STATUS_PROTOCOLO",
        protocolo_alvo=denuncia.protocolo,
        detalhes="Consulta pública de status realizada pelo titular/denunciante.",
    )
    db.commit()

    return DenunciaStatusPublicoResponse(
        protocolo=denuncia.protocolo,
        categoria=denuncia.categoria,
        status=denuncia.status,
        parecer_dpo=denuncia.parecer_dpo,
        criado_em=denuncia.criado_em,
        atualizado_em=denuncia.atualizado_em,
    )


@router.get("/", response_model=list[DenunciaDpoResponse])
def listar_denuncias_dpo(
    dpo: Usuario = Depends(get_current_dpo),
    db: Session = Depends(get_db),
):
    denuncias = db.query(Denuncia).order_by(Denuncia.criado_em.desc()).all()

    _registrar_auditoria(
        db=db,
        usuario_email=dpo.email,
        acao="LEITURA_DENUNCIAS_DPO",
        protocolo_alvo="TODAS",
        detalhes=f"DPO visualizou e descriptografou {len(denuncias)} registro(s).",
    )
    db.commit()

    resultado = []
    for d in denuncias:
        resultado.append(
            DenunciaDpoResponse(
                id=d.id,
                protocolo=d.protocolo,
                tipo_relator=d.tipo_relator,
                categoria=d.categoria,
                anonima=d.anonima,
                identificacao=descriptografar_dado(d.identificacao_criptografada),
                descricao=descriptografar_dado(d.descricao_criptografada) or "",
                status=d.status,
                parecer_dpo=d.parecer_dpo,
                criado_em=d.criado_em,
                atualizado_em=d.atualizado_em,
            )
        )
    return resultado


@router.patch("/{protocolo}", response_model=DenunciaDpoResponse)
def atualizar_denuncia_dpo(
    protocolo: str,
    dados: DenunciaUpdateDpo,
    dpo: Usuario = Depends(get_current_dpo),
    db: Session = Depends(get_db),
):
    protocolo_norm = protocolo.strip().upper()
    denuncia = db.query(Denuncia).filter(Denuncia.protocolo == protocolo_norm).first()

    if not denuncia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Denúncia não encontrada.",
        )

    status_anterior = denuncia.status
    denuncia.status = dados.status
    denuncia.parecer_dpo = (dados.parecer_dpo or "").strip() or None

    _registrar_auditoria(
        db=db,
        usuario_email=dpo.email,
        acao="ATUALIZACAO_TRATAMENTO_DPO",
        protocolo_alvo=denuncia.protocolo,
        detalhes=f"Status alterado de {status_anterior} para {dados.status}.",
    )
    db.commit()
    db.refresh(denuncia)

    return DenunciaDpoResponse(
        id=denuncia.id,
        protocolo=denuncia.protocolo,
        tipo_relator=denuncia.tipo_relator,
        categoria=denuncia.categoria,
        anonima=denuncia.anonima,
        identificacao=descriptografar_dado(denuncia.identificacao_criptografada),
        descricao=descriptografar_dado(denuncia.descricao_criptografada) or "",
        status=denuncia.status,
        parecer_dpo=denuncia.parecer_dpo,
        criado_em=denuncia.criado_em,
        atualizado_em=denuncia.atualizado_em,
    )


@router.get("/auditoria/logs", response_model=list[AuditoriaResponse])
def listar_trilha_auditoria(
    dpo: Usuario = Depends(get_current_dpo),
    db: Session = Depends(get_db),
):
    logs = db.query(TrilhaAuditoria).order_by(TrilhaAuditoria.data_hora.desc()).limit(100).all()
    return logs