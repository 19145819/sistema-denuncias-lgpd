from fastapi.testclient import TestClient
from backend.database import SessionLocal
from backend.main import app
from backend.models import Denuncia


def test_fluxo_completo_lgpd():
    with TestClient(app) as client:
        # 1. Criação de denúncia anônima (deve descartar identificação por minimização)
        resp_criacao = client.post(
            "/api/denuncias/",
            json={
                "tipo_relator": "COLABORADOR",
                "categoria": "VAZAMENTO_DADOS",
                "anonima": True,
                "identificacao": "Nome que deve ser descartado",
                "descricao": "Planilha com CPFs de clientes exposta em pasta pública da rede interna.",
            },
        )
        assert resp_criacao.status_code == 201
        dados_criacao = resp_criacao.json()
        protocolo = dados_criacao["protocolo"]
        assert protocolo.startswith("LGPD-")

        # 2. Verifica no banco se o texto está realmente criptografado e a identidade foi descartada
        db = SessionLocal()
        registro_db = db.query(Denuncia).filter(Denuncia.protocolo == protocolo).first()
        assert registro_db is not None
        assert registro_db.identificacao_criptografada is None
        assert "Planilha com CPFs" not in registro_db.descricao_criptografada
        db.close()

        # 3. Bloqueio de acesso não autorizado à listagem do DPO
        resp_sem_token = client.get("/api/denuncias/")
        assert resp_sem_token.status_code == 401

        # 4. Login do Encarregado (DPO)
        resp_login = client.post(
            "/api/auth/login",
            json={"email": "dpo@empresa.com.br", "senha": "Lgpd@2026!"},
        )
        assert resp_login.status_code == 200
        token = resp_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 5. DPO lê a denúncia descriptografada e atualiza status
        resp_lista = client.get("/api/denuncias/", headers=headers)
        assert resp_lista.status_code == 200
        encontrada = next(d for d in resp_lista.json() if d["protocolo"] == protocolo)
        assert "Planilha com CPFs" in encontrada["descricao"]

        resp_patch = client.patch(
            f"/api/denuncias/{protocolo}",
            headers=headers,
            json={
                "status": "MITIGADA",
                "parecer_dpo": "Acesso à pasta revogado e incidente contido.",
            },
        )
        assert resp_patch.status_code == 200

        # 6. Consulta pública pelo protocolo reflete o parecer sem expor o relato
        resp_publica = client.get(f"/api/denuncias/acompanhar/{protocolo}")
        assert resp_publica.status_code == 200
        assert resp_publica.json()["status"] == "MITIGADA"
        assert "descricao" not in resp_publica.json()