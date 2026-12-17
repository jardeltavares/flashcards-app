# Flashcards Inteligentes

Sistema web completo de flashcards com repetição espaçada FSRS, painel do usuário, painel administrativo, autenticação JWT, PostgreSQL e interface responsiva em português brasileiro.

## Tecnologias

- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic
- Frontend: React 18, TypeScript, Vite, Tailwind CSS, componentes estilo shadcn/ui, Recharts, Lucide
- Banco: PostgreSQL 16
- Autenticação: JWT (access + refresh com rotação/revogação) e Argon2id
- Segurança: CORS, rate limiting, validação Pydantic, SQLAlchemy ORM, logs de auditoria, isolamento por usuário
- Infra: Docker Compose, nginx, volumes persistentes, scripts PowerShell/Bash

## Estrutura

```
backend/
  app/
    api/routes/       auth, users, decks, cards, study, admin
    core/             config, security, datetime_utils
    db/               session
    models/           modelos SQLAlchemy
    schemas/          DTOs Pydantic
    services/         algoritmo FSRS
    tests/            testes automatizados
  alembic/            migrações
  Dockerfile
frontend/
  src/components/     layout e componentes UI
  src/pages/          dashboard, baralhos, cartões, estudo, admin, configurações
  src/context/        autenticação e tema
  src/lib/            cliente API
  Dockerfile, nginx.conf
scripts/              instalação, backup, restauração
docker-compose.yml
.env.example
```

## Execução com Docker Compose

1. Copie `.env.example` para `.env` e configure **todas** as senhas e chaves.
2. `docker compose up -d --build`
3. Acesse `http://localhost` (ou `http://localhost:${HTTP_PORT}`).
4. Documentação da API: `http://localhost/docs`.
5. Health check: `http://localhost/health`.

O primeiro administrador é criado automaticamente na inicialização com `ADMIN_EMAIL` e `ADMIN_PASSWORD` do `.env`. Nunca use senhas padrão em produção.

### Comandos úteis

```powershell
docker compose logs -f backend
docker compose restart
docker compose down
docker compose up -d --build   # atualização após git pull
```

## Execução direta no Windows Server 2022 (sem Docker)

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL="sqlite+pysqlite:///./local.db"  # apenas para desenvolvimento local
$env:ADMIN_EMAIL="admin@empresa.com"
$env:ADMIN_PASSWORD="SenhaForte123!"
$env:SECRET_KEY="chave-com-pelo-menos-32-caracteres"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Acesse `http://localhost:5173`. O Vite faz proxy de `/api` para `http://localhost:8000`.

> Para produção no Windows Server, use o Docker Compose (recomendado) ou configure um PostgreSQL local e sirva o `frontend/dist` com IIS/nginx.

## Cadastro de usuários

- Self-service: tela `Criar conta` na interface.
- Administrador: painel `Administração` → `Novo usuário`, ou `POST /api/admin/users` com token de administrador.

## Backup e restauração

PowerShell:

```powershell
.\scripts\backup.ps1
.\scripts\restore.ps1 -File .\backups\flashcards_YYYYMMDD_HHMMSS.sql
```

Bash:

```bash
./scripts/backup.sh
./scripts/restore.sh backups/flashcards_YYYYMMDD_HHMMSS.sql
```

## Atualização

```powershell
git pull
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

## Testes

```powershell
cd backend
python -m pytest app/tests -q
cd ../frontend
npm run build
```

Resultado atual: **17 testes aprovados** e build de produção do frontend concluído.

## Funcionalidades implementadas

- Cadastro, login, logout, recuperação e alteração de senha
- JWT com refresh rotation/revogação e Argon2id
- Baralhos com categoria, cor, ícone, pesquisa, ordenação, arquivamento, duplicação, importação/exportação JSON e CSV
- Cartões com 5 formatos, tags, observações, imagem, edição e exclusão
- Repetição espaçada FSRS com 4 avaliações, estabilidade, dificuldade, lapses, intervalos dinâmicos e histórico
- Sessões de estudo, fila de novos/vencidos, limites diários configuráveis
- Dashboard com métricas reais, gráfico, sequência de dias e histórico
- Painel administrativo com estatísticas, gráficos, gerenciamento de usuários, auditoria e configurações
- Isolamento total de dados por usuário validado no backend
- Tema claro/escuro e layout responsivo

## Recuperação de senha em produção

Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` e `FRONTEND_URL` no `.env` para envio do link de redefinição por e-mail. Em desenvolvimento sem SMTP, o token é retornado na resposta da API para facilitar testes.
