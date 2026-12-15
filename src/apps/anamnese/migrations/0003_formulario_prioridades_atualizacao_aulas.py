from django.db import migrations
from django.utils import timezone

NOME_FORMULARIO = "Prioridades na atualização das aulas"
DESCRICAO_FORMULARIO = (
    "Levantamento das prioridades para atualização das aulas: fundamentos tecnológicos "
    "e vasculares, órgãos sólidos e trato gastrintestinal superior e sistema geniturinário, "
    "parede e prática clínica."
)
PRIORIDADES = [
    (
        "1. Fundamentos Tecnológicos e Vasculares",
        "Abrange os conceitos essenciais da física do ultrassom, técnicas de imagem, "
        "anatomia de cortes e avaliação vascular splâncnica.",
        [
            (
                "Módulo I",
                [
                    "Física da Ultrassonografia e Equipamentos",
                    "Semiologia Ecográfica",
                    "Cortes Ultrassonográficos",
                    "Doppler na Hipertensão Porta e suas Colaterais",
                ],
            ),
        ],
    ),
    (
        "2. Órgãos Sólidos e Trato Gastrintestinal Superior",
        "Focado na avaliação do parênquima hepático, sistema biliar, pâncreas, "
        "espaços peritoneais e retroperitônio.",
        [
            (
                "Módulo II",
                [
                    "Vesícula Biliar e Vias Biliares",
                    "Sistematização do Abdome Superior e Fígado",
                ],
            ),
            (
                "Módulo III",
                [
                    "Compartimentos Peritoneais",
                    "Retroperitônio",
                    "Anatomia e Patologias do Pâncreas",
                ],
            ),
        ],
    ),
    (
        "3. Sistema Geniturinário, Parede e Prática Clínica",
        "Voltado à avaliação renal, trato urinário inferior, estruturas pélvicas/masculinas, "
        "parede abdominal e correlações para prevenção de erros.",
        [
            (
                "Módulo IV",
                [
                    "Anatomia e Nefropatias Parenquimatosas",
                    "Cistos Renais",
                    "Tumores Renais",
                ],
            ),
            (
                "Módulo V",
                [
                    "Ultrassonografia da Bexiga",
                    "Ultrassonografia das Adrenais",
                ],
            ),
            (
                "Módulo VI",
                [
                    "Vesículas Seminais",
                    "Parede Abdominal",
                    "Erros Usuais em Medicina Interna",
                ],
            ),
        ],
    ),
]


def criar_formulario(apps, schema_editor):
    Formulario = apps.get_model("anamnese", "Formulario")
    FormularioVersao = apps.get_model("anamnese", "FormularioVersao")
    Campo = apps.get_model("anamnese", "Campo")

    if Formulario.objects.filter(nome=NOME_FORMULARIO).exists():
        return

    formulario = Formulario.objects.create(
        nome=NOME_FORMULARIO,
        descricao=DESCRICAO_FORMULARIO,
        ativo=True,
    )
    versao = FormularioVersao.objects.create(
        formulario=formulario,
        numero=1,
        status="publicada",
        publicada_em=timezone.now(),
    )

    ordem = 1
    for titulo, descricao, modulos in PRIORIDADES:
        Campo.objects.create(
            versao=versao,
            ordem=ordem,
            tipo="cabecalho",
            rotulo=titulo,
            texto_ajuda=descricao,
            obrigatorio=False,
        )
        ordem += 1
        for rotulo_modulo, aulas in modulos:
            Campo.objects.create(
                versao=versao,
                ordem=ordem,
                tipo="selecao_multipla",
                rotulo=f"{rotulo_modulo} — aulas prioritárias",
                obrigatorio=False,
                opcoes=aulas,
            )
            ordem += 1


def remover_formulario(apps, schema_editor):
    Formulario = apps.get_model("anamnese", "Formulario")
    Formulario.objects.filter(nome=NOME_FORMULARIO).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("anamnese", "0002_formulario_nevoa_mental_climaterio"),
    ]

    operations = [
        migrations.RunPython(criar_formulario, remover_formulario),
    ]
