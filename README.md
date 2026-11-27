# Sistema de Denúncias LGPD — Canal Seguro de Incidentes

![Python](https://img.shields.io/badge/Python-3.15%2B-3776AB?style=flat&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.162%2B-009688?style=flat&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0%2B-D71F00?style=flat)
![LGPD](https://img.shields.io/badge/LGPD-Lei%2013.709%2F2018-0284C7?style=flat)

API REST e aplicação web desenvolvidas para o **Projeto Integrador VI-B (2026.2)**, integrando as disciplinas de **Direito e Ética na Computação** e **Programação Backend**. O sistema oferece um canal seguro e confidencial para que colaboradores, parceiros e terceiros relatem vazamentos de dados pessoais, práticas inadequadas de segurança e atividades suspeitas.

---

## Conformidade LGPD Aplicada no Código (Da Norma à Arquitetura)

O próprio sistema foi projetado como referência de conformidade com a **Lei Geral de Proteção de Dados (Lei nº 13.709/2018)**, traduzindo exigências jurídicas e éticas diretamente em controles técnicos no servidor:

| Princípio / Exigência Legal | Implementação Técnica no Backend |
| :--- | :--- |
| **Minimização e Sigilo (Art. 6º, III)** | Quando a denúncia é marcada como anônima (`anonima: true`), qualquer dado de identificação enviado é descartado antes da persistência e o endereço IP do denunciante não é coletado. |
| **Segurança e Criptografia (Art. 6º, VII)** | Relatos e identificações opcionais são cifrados em repouso com **AES/Fernet** (`cryptography`) antes de serem gravados no SQLite. |
| **Controle de Acesso e Papel do DPO (Art. 41)** | Apenas o **Encarregado de Dados (DPO)** autenticado via token **JWT** (`Bearer`) e senha protegida com hash **Argon2** consegue descriptografar e tratar as denúncias. |
| **Transparência e Livre Acesso (Art. 6º, IV e VI)** | Geração de protocolo único (`LGPD-2026-XXXXXX`) que permite ao denunciante consultar o andamento e o parecer do DPO sem expor o conteúdo sensível da ocorrência. |
| **Responsabilização e Prestação de Contas (Art. 6º, X)** | Trilha de auditoria imutável (`trilha_auditoria`) registrando ator, ação executada, protocolo-alvo, detalhes e data/hora em UTC. |

---

## Tecnologias Utilizadas

- **Linguagem:** Python 3.15.2
- **Framework Web & API:** FastAPI + Uvicorn
- **Banco de Dados & ORM:** SQLite + SQLAlchemy
- **Validação de Dados:** Pydantic v2
- **Segurança & Criptografia:** `cryptography` (Fernet/AES), `pwdlib[argon2]` (Hash de senhas) e `PyJWT` (Autenticação)
- **Frontend:** HTML5, CSS3 e JavaScript (Fetch API)
- **Testes Automatizados:** Pytest + HTTPX

---

## Estrutura do Projeto

```text
sistema-denuncias-lgpd/
├── backend/
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py          # Autenticação JWT do Encarregado (DPO)
│   │   └── denuncias.py     # Rotas públicas, painel DPO e trilha de auditoria
│   ├── services/
│   │   ├── __init__.py
│   │   └── security.py      # Criptografia Fernet, hash Argon2 e geração/validação JWT
│   ├── __init__.py
│   ├── database.py          # Configuração do engine SQLAlchemy e sessão SQLite
│   ├── main.py              # Inicialização da API, seed do DPO padrão e servidor estático
│   ├── models.py            # Modelos ORM (Usuario, Denuncia, TrilhaAuditoria)
│   └── schemas.py           # Contratos de entrada/saída e validações Pydantic
├── frontend/
│   ├── css/
│   │   └── style.css        # Estilização responsiva da interface
│   ├── js/
│   │   └── app.js           # Consumo da API REST e controle das abas
│   └── index.html           # Portal público de denúncia, consulta e área restrita DPO
├── tests/
│   ├── __init__.py
│   └── test_api.py          # Teste ponta a ponta de criptografia, sigilo e controle de acesso
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Endpoints da API

| Método | Rota | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/denuncias/` | Público | Registra uma nova denúncia, aplica minimização/criptografia e retorna o protocolo. |
| `GET` | `/api/denuncias/acompanhar/{protocolo}` | Público | Consulta o status atual (`RECEBIDA`, `EM_ANALISE`, `MITIGADA`, `ENCERRADA`) e o parecer do DPO. |
| `POST` | `/api/auth/login` | Público | Autentica o Encarregado (DPO) e retorna o `access_token` JWT. |
| `GET` | `/api/denuncias/` | Restrito (DPO) | Lista todas as denúncias descriptografadas em memória para análise. |
| `PATCH` | `/api/denuncias/{protocolo}` | Restrito (DPO) | Atualiza o status da ocorrência e registra o parecer público ao denunciante. |
| `GET` | `/api/denuncias/auditoria/logs` | Restrito (DPO) | Exibe os registros da trilha de auditoria (criações, consultas, logins e alterações). |

### Exemplo de Payload — Registrar Denúncia (`POST /api/denuncias/`)

```json
{
  "tipo_relator": "COLABORADOR",
  "categoria": "VAZAMENTO_DADOS",
  "anonima": true,
  "identificacao": null,
  "descricao": "Planilha contendo CPFs e e-mails de clientes exposta em diretório compartilhado sem restrição de acesso."
}
```

---

## Como Executar Localmente

### 1. Clonar o repositório
```bash
git clone https://github.com/SEU-USUARIO/sistema-denuncias-lgpd.git
cd sistema-denuncias-lgpd
```

### 2. Criar e ativar o ambiente virtual
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar as dependências
```bash
python -m pip install -r requirements.txt
```

### 4. Executar os testes automatizados
Valida o descarte de identidade anônima, a cifra em repouso no banco de dados, o bloqueio de acesso não autorizado (`401`) e o fluxo de resposta do DPO:
```bash
pytest -v
```

### 5. Iniciar o servidor
```bash
uvicorn backend.main:app --reload
```

---

## Interfaces de Visualização e Credenciais de Demonstração

Com o servidor em execução, acesse no navegador:

- **Aplicação Web (Frontend Completo):** `[http://127.0.0.1:8000](http://127.0.0.1:8000)`
- **Documentação Interativa (Swagger UI):** `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)`
- **Documentação Técnica (ReDoc):** `[http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)`

**Credenciais padrão do Encarregado (DPO) criadas automaticamente na inicialização:**
- **E-mail:** `dpo@empresa.com.br`
- **Senha:** `Lgpd@2026!`

---

## Autor

**Lucas Santos de Melo**  
Curso Superior de Tecnologia em Análise e Desenvolvimento de Sistemas (ADS) — Projeto Integrador VI-B
