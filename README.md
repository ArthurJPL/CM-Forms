# CM Forms

O CM Forms é o sistema interno de anamnese clínica: a equipe cadastra pacientes, mantém modelos de formulário
versionados, gera links públicos de uso único e consulta/exporta as respostas. O paciente responde sem
login, uma vez, enquanto o link estiver válido.

O que já vem pronto:

- projeto Django em `src/config/` (settings via `.env`, urls, wsgi/asgi, app Celery);
- app `core`: usuário customizado (`core.Usuario`), `Setor`, `Cargo`, login/logout, home que redireciona
  para o painel, página 403 e a política de acesso por dados (`Setor.gestor_sistema` +
  `@gestor_requerido`);
- app `anamnese`: pacientes, construtor de formulários versionados, links públicos de uso único,
  respostas com anexos/assinatura, auditoria e exportação CSV
  ([documentação](docs/modulos/anamnese.md));
- app `theme`: Tailwind CSS 4 + DaisyUI 5 com o tema Soft UI e paleta azul névoa/ciano Doppler,
  `base.html` autenticado e `base_publica.html` para o link do paciente;
- Celery, Celery Beat (agendamentos no banco) e Flower;
- Docker Compose de desenvolvimento (autoreload + Tailwind watch), completo (Gunicorn + Nginx) e de testes (runner isolado), com um `Makefile` de atalhos; o PostgreSQL é externo e nenhum compose sobe banco;
- suíte de testes por camada (`unit`/`integration`/`e2e`, `make test`, Bandit) e a estrutura de `docs/` (arquitetura, segurança, desenvolvimento, operação, design system e catálogo de componentes).

## Telas

| Painel | Formulário público | Login |
| --- | --- | --- |
| ![Painel](docs/screenshots/painel.png) | ![Formulário público](docs/screenshots/formulario-publico.png) | ![Login](docs/screenshots/login.png) |

Telas com dados fictícios de demonstração.

## Tecnologias

- Django 5.2;
- PostgreSQL 17;
- Redis, Celery, Celery Beat e Flower;
- autenticação local do Django (`ModelBackend`), extensível para LDAP/SSO;
- Gunicorn e Nginx;
- Poetry para gerenciamento das dependências Python;
- Tailwind CSS 4 e DaisyUI 5 (app `theme`, via `django-tailwind`);
- Docker e Docker Compose.

## Escopo do sistema

- **Atendimento (usuário autenticado):** painel, cadastro/edição de pacientes, geração e revogação de
  links, consulta de respostas, exportação CSV e download de anexos (restrito a gestores).
- **Gestão (gestor do sistema):** criação/edição de formulários, construtor de campos com condições de
  exibição, publicação e duplicação de versões.
- **Paciente (sem login):** responde ao formulário por `/f/<token>/`, uma única vez, com upload de
  PDF/imagem, assinatura em canvas e consentimento LGPD. O link expira (padrão 7 dias) e exibe somente
  primeiro + último nome e CPF mascarado.
- **Anexos e assinaturas:** gravados em `media/privado/` (nunca servidos por URL pública); no compose
  de produção, o diretório é o volume nomeado `media_files`. O download passa por
  `anamnese:anexo_baixar` e é restrito a gestores.

Para popular o cenário completo de desenvolvimento (setores, usuários, os três modelos de exemplo,
pacientes, links em todos os estados e uma resposta com anexo e assinatura), use:

```bash
docker compose -f docker-compose.dev.yml exec django-web python /app/scripts/utils/popular_banco.py
```

O comando `seed_anamnese` continua disponível para criar apenas os três modelos de formulário
(Anamnese Geral Adulto, Pediátrica/Responsável e Histórico Clínico).

O pacote Django continua se chamando `config` — não é preciso renomeá-lo.

## Preparação com Docker

### Requisitos

- Git;
- Docker Engine ou Docker Desktop;
- Docker Compose v2 (`docker compose`);
- um servidor PostgreSQL 17 acessível pelos containers, com um banco e um usuário para o projeto (o usuário precisa de `CREATEDB` para rodar a suíte).

Python, Node.js e Redis não precisam ser instalados no host; o PostgreSQL é externo e nenhum compose o sobe. O Poetry só é necessário para alterar `pyproject.toml` / `poetry.lock`.

### 1. Configurar o ambiente

```bash
cp .env.example .env
```

Edite o `.env` e ajuste principalmente:

- `SECRET_KEY`;
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`;
- `POSTGRES_HOST` e `POSTGRES_PORT`: um PostgreSQL externo (hostname ou IP do servidor; `host.docker.internal` para um PostgreSQL instalado no próprio host) — nunca `localhost`, que dentro do container é o próprio container;
- `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS`;
- SMTP (`EMAIL_*`), quando os e-mails forem enviados;
- `FLOWER_USER` e `FLOWER_PASSWORD`.

### 2. Subir o ambiente de desenvolvimento

```bash
docker compose -f docker-compose.dev.yml up --build
```

### 3. Criar o superusuário

```bash
docker compose -f docker-compose.dev.yml exec django-web python manage.py createsuperuser
```

Opcionalmente, popule o cenário completo de desenvolvimento:

```bash
docker compose -f docker-compose.dev.yml exec django-web python /app/scripts/utils/popular_banco.py
```

### 4. Acessar

| Serviço | Endereço (dev, portas padrão) |
| --- | --- |
| Aplicação | `http://localhost:8001` |
| Django Admin | `http://localhost:8001/admin/` |
| Flower (com `--profile celery`) | `http://localhost:5555` |
| Redis | `localhost:6379` |

## Ambiente completo (produção)

```bash
docker compose up --build -d
```

Sobe a stack com Gunicorn atrás do Nginx (`frontend-proxy` na porta `APP_PORT`, padrão 8001), além de `migrate`, `collectstatic`, o worker Celery da fila `celery` e o Celery Beat. O worker da fila `rpa` e o Flower sobem com `docker compose --profile celery up --build -d`. O Redis não é publicado no host nesse ambiente.

```bash
# Logs
docker compose logs -f django-web frontend-proxy
docker compose logs -f celery-worker celery-beat

# Django check
docker compose exec django-web python manage.py check

# Encerrar mantendo os dados
docker compose down
```

`docker compose down -v` apaga os volumes (`redis_data`, `static_files` e `media_files`); o banco externo não é afetado. Anexos e assinaturas em `media_files` serão perdidos. Não use com dados que precisa manter.

## Comandos frequentes

```bash
# Verificar o Django
docker compose -f docker-compose.dev.yml exec django-web python manage.py check

# Criar migrations
docker compose -f docker-compose.dev.yml exec django-web python manage.py makemigrations

# Aplicar migrations
docker compose -f docker-compose.dev.yml exec django-web python manage.py migrate

# Rodar os testes (no host; ambiente isolado, não exige o compose de dev ativo)
make test

# Encerrar mantendo os volumes
docker compose -f docker-compose.dev.yml down
```

As dependências Python são declaradas em `pyproject.toml` e fixadas em `poetry.lock`; alterá-las exige rebuild da imagem (`--build`). As dependências de front-end ficam em `src/apps/theme/static_src/package.json` / `package-lock.json`.

## Estrutura

| Caminho | Responsabilidade |
| --- | --- |
| `src/manage.py` | comandos Django (executados em `/app/src` dentro dos containers) |
| `src/config/` | configuração do projeto Django (settings, urls, wsgi, asgi, `celery.py`) |
| `src/apps/core/` | usuário (`core.Usuario`), setores, cargos, login/logout, home e política de acesso |
| `src/apps/anamnese/` | pacientes, formulários versionados, links públicos, respostas/anexos, auditoria e CSV |
| `src/apps/theme/` | front-end com Tailwind CSS / DaisyUI (tema Soft UI `base`, azul névoa/ciano Doppler) |
| `src/templates/` | templates compartilhados (`base.html`, `403.html`, `partials/`) e uma pasta por app |
| `src/static/` | ativos estáticos compartilhados (logo e favicon em `img/`) |
| `src/tests/` | testes automatizados por app e camada (`unit/`, `integration/`, `e2e/`) e helpers em `_apoio.py` |
| `scripts/utils/` | utilitários de desenvolvimento (ex. `popular_banco.py`) |
| `docs/` | documentação técnica ([índice](docs/README.md)) |
| `Dockerfile` | imagem da aplicação (build do front-end + venv Poetry) |
| `docker-compose.yml` | stack completa (Gunicorn + Nginx + Celery) |
| `docker-compose.dev.yml` | stack de desenvolvimento (autoreload + Tailwind watch) |
| `docker-compose.test.yml` | runner da suíte (cria `test_<POSTGRES_DB>` no banco externo) |
| `Makefile` | atalhos de desenvolvimento, testes e validação (`make` lista todos) |
| `nginx.conf` | proxy reverso e arquivos estáticos |
| `AGENTS.md` | convenções para quem desenvolve (pessoas e agentes de IA) |
