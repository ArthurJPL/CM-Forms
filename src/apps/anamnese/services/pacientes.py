from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils.dateparse import parse_date

from apps.anamnese.models import EventoAuditoria, Paciente
from apps.anamnese.services.auditoria import registrar_evento
from apps.anamnese.utils.cpf import normalizar_cpf
from apps.anamnese.utils.datas import erro_data_nascimento


def _validar_dados(dados, *, paciente=None):
    nome = (dados.get("nome_completo") or "").strip()
    if not nome:
        raise ValidationError({"nome_completo": "Informe o nome completo."})
    if len(nome) > 160:
        raise ValidationError({"nome_completo": "O nome deve ter no máximo 160 caracteres."})

    cpf = normalizar_cpf(dados.get("cpf"))
    conflito = Paciente.objects.filter(cpf=cpf)
    if paciente is not None:
        conflito = conflito.exclude(pk=paciente.pk)
    if conflito.exists():
        raise ValidationError({"cpf": "Já existe um paciente com este CPF."})

    data_nascimento = None
    data_texto = (dados.get("data_nascimento") or "").strip()
    if data_texto:
        data_nascimento = parse_date(data_texto)
        if data_nascimento is None:
            raise ValidationError({"data_nascimento": "Informe uma data válida."})
        erro = erro_data_nascimento(data_nascimento)
        if erro:
            raise ValidationError({"data_nascimento": erro})

    email = (dados.get("email") or "").strip()
    if email:
        try:
            validate_email(email)
        except ValidationError:
            raise ValidationError({"email": "Informe um e-mail válido."})

    return {
        "nome_completo": nome,
        "cpf": cpf,
        "data_nascimento": data_nascimento,
        "telefone": (dados.get("telefone") or "").strip()[:20],
        "email": email,
        "observacoes": (dados.get("observacoes") or "").strip(),
    }


@transaction.atomic
def criar_paciente(*, dados, usuario, request=None):
    limpos = _validar_dados(dados)
    paciente = Paciente.objects.create(criado_por=usuario, **limpos)
    registrar_evento(
        tipo=EventoAuditoria.Tipo.PACIENTE_CRIADO,
        usuario=usuario,
        paciente=paciente,
        detalhe=paciente.nome_completo,
        request=request,
    )
    return paciente


@transaction.atomic
def atualizar_paciente(*, paciente, dados, usuario, request=None):
    limpos = _validar_dados(dados, paciente=paciente)
    for campo, valor in limpos.items():
        setattr(paciente, campo, valor)
    paciente.save()
    registrar_evento(
        tipo=EventoAuditoria.Tipo.PACIENTE_ATUALIZADO,
        usuario=usuario,
        paciente=paciente,
        detalhe=paciente.nome_completo,
        request=request,
    )
    return paciente
