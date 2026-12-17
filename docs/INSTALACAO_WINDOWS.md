# Instalação no Windows Server 2022

## Pré-requisitos

1. Windows Server 2022 com acesso administrativo.
2. Docker Desktop/Engine for Windows ou Docker CE instalado e serviço iniciado.
3. Opcional: Git para clonar/atualizar o projeto.

## Instalação

```powershell
cd C:\Projetos\Flashcards
Copy-Item .env.example .env
notepad .env
```

Configure no mínimo:

- `POSTGRES_PASSWORD`
- `SECRET_KEY` (mínimo 32 caracteres aleatórios)
- `ADMIN_EMAIL`
- `ADMIN_PASSWORD`
- `FRONTEND_URL` (URL pública, se aplicável)
- SMTP, se quiser recuperação de senha por e-mail

Inicie:

```powershell
docker compose up -d --build
docker compose ps
docker compose logs -f backend
```

Acesse:

- Sistema: `http://localhost`
- API/Swagger: `http://localhost/docs`
- Saúde: `http://localhost/health`

## Primeiro administrador

Criado automaticamente no startup do backend usando `ADMIN_EMAIL` e `ADMIN_PASSWORD`. Altere essas variáveis e reinicie o container para trocar as credenciais iniciais.

## Atualização

```powershell
git pull
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

## Backup agendado (Task Scheduler)

Crie uma tarefa agendada diária executando:

```powershell
powershell.exe -File C:\Projetos\Flashcards\scripts\backup.ps1
```

Os arquivos ficam em `C:\Projetos\Flashcards\backups`.

## Restauração

```powershell
powershell.exe -File C:\Projetos\Flashcards\scripts\restore.ps1 -File C:\Projetos\Flashcards\backups\flashcards_YYYYMMDD_HHMMSS.sql
```

## Solução de problemas

- `container flashcards-db unhealthy`: verifique `POSTGRES_PASSWORD` no `.env`.
- Erro de CORS: ajuste `BACKEND_CORS_ORIGINS` com a URL exata de acesso.
- Porta 80 ocupada: altere `HTTP_PORT` no `.env`.
- Esqueceu a senha do admin: altere `ADMIN_PASSWORD` no `.env`, `docker compose up -d --force-recreate backend`.
