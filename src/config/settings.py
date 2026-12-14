from pathlib import Path
import os
from urllib.parse import parse_qs, unquote, urlparse

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")


# Nome exibido no título das páginas, no cabeçalho e no rodapé.
APP_NOME = os.getenv("APP_NOME", "CM Forms")

SECRET_KEY = os.getenv('SECRET_KEY')

DEBUG = os.getenv('DEBUG') == 'True'

ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "https://127.0.0.1").split(",")

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_celery_beat',
    'tailwind',
    'apps.theme.apps.ThemeConfig',
    'apps.core.apps.CoreConfig',
    'apps.anamnese.apps.AnamneseConfig',
]

TAILWIND_APP_NAME = 'theme'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.core.processadores_contexto.contexto_app',
                'apps.core.processadores_contexto.contexto_permissoes',
                'apps.core.processadores_contexto.contexto_navegacao',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


def _configuracao_banco():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        url = urlparse(database_url)
        parametros = parse_qs(url.query)
        opcoes = {
            chave: parametros[chave][0]
            for chave in ("sslmode", "channel_binding")
            if parametros.get(chave)
        }
        banco = {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": unquote(url.path.lstrip("/")),
            "USER": unquote(url.username or ""),
            "PASSWORD": unquote(url.password or ""),
            "HOST": url.hostname or "",
            "PORT": str(url.port or 5432),
        }
        if opcoes:
            banco["OPTIONS"] = opcoes
        return banco

    opcoes = {
        chave: os.getenv(variavel).strip()
        for chave, variavel in (
            ("sslmode", "POSTGRES_SSLMODE"),
            ("channel_binding", "POSTGRES_CHANNEL_BINDING"),
        )
        if os.getenv(variavel, "").strip()
    }
    banco = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB"),
        "USER": os.getenv("POSTGRES_USER"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD"),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
    if opcoes:
        banco["OPTIONS"] = opcoes
    return banco


DATABASES = {
    "default": {
        **_configuracao_banco(),
        "CONN_MAX_AGE": int(os.getenv("POSTGRES_CONN_MAX_AGE", "300")),
        "CONN_HEALTH_CHECKS": True,
        "DISABLE_SERVER_SIDE_CURSORS": (
            os.getenv("POSTGRES_DISABLE_SERVER_SIDE_CURSORS", "True") == "True"
        ),
    },
}


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

AUTH_USER_MODEL = "core.Usuario"

# Para autenticação institucional (LDAP, SSO...), acrescente o backend antes do ModelBackend.
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "anamnese:painel"

LANGUAGE_CODE = 'pt-br'

TIME_ZONE = 'America/Sao_Paulo'

USE_I18N = True

USE_TZ = True

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

MEDIA_URL = '/media/'
MEDIA_ROOT = PROJECT_ROOT / 'media'

STATIC_ROOT = PROJECT_ROOT / 'staticfiles'

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Email
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = os.getenv("EMAIL_FROM", EMAIL_HOST_USER)

CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')
CELERY_RESULT_EXTENDED = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
# Tarefas periódicas das quais o sistema depende. O DatabaseScheduler grava estas entradas
# no banco (django_celery_beat) quando o beat sobe; elas aparecem no Django Admin. Exemplo:
#
#     from datetime import timedelta
#     CELERY_BEAT_SCHEDULE = {
#         "Nome legível da tarefa": {
#             "task": "apps.<app>.tasks.<tarefa>",
#             "schedule": timedelta(minutes=5),
#         },
#     }
CELERY_BEAT_SCHEDULE = {}
