from django.db import migrations
from django.utils import timezone

NOME_FORMULARIO = "Névoa Mental do Climatério"
DESCRICAO_FORMULARIO = (
    "Rastreio de queixas de névoa mental no climatério, relação hormonal, sono, "
    "sobrecarga emocional, condições clínicas/medicamentos e sinais de alerta neurológico."
)
SECOES = [
    (
        "1. Características da névoa mental do climatério",
        [
            "Esqueço palavras durante uma conversa.",
            "Tenho dificuldade para lembrar nomes de pessoas.",
            "Entro em um ambiente e esqueço o que fui fazer.",
            "Perco a linha de raciocínio durante uma conversa.",
            "Tenho dificuldade para manter a concentração durante a leitura.",
            "Tenho dificuldade para realizar várias tarefas ao mesmo tempo.",
            "Sinto que meu raciocínio está mais lento.",
            "Lembro posteriormente daquilo que havia esquecido.",
            "Minha memória apresenta dias bons e dias ruins.",
        ],
    ),
    (
        "2. Relação com as alterações hormonais",
        [
            "Os esquecimentos começaram na época das alterações menstruais.",
            "Apresento irregularidade menstrual.",
            "Tenho ondas de calor.",
            "Tenho sudorese noturna.",
            "Meu sono piorou recentemente.",
            "Apresento maior irritabilidade.",
            "Percebo aumento da ansiedade.",
            "Sinto cansaço ou indisposição mental.",
        ],
    ),
    (
        "3. Sono e qualidade do descanso",
        [
            "Durmo menos de seis horas por noite.",
            "Acordo várias vezes durante a noite.",
            "Acordo cansada, mesmo após dormir.",
            "Ronco ou alguém já percebeu pausas na minha respiração durante o sono.",
            "Apresento sonolência durante o dia.",
            "Minha memória melhora quando durmo bem.",
        ],
    ),
    (
        "4. Ansiedade, depressão e sobrecarga mental",
        [
            "Estou passando por um período de estresse intenso.",
            "Tenho preocupação excessiva.",
            "Sinto que minha cabeça não consegue desligar.",
            "Perdi o interesse por atividades que antes me davam prazer.",
            "Tenho me sentido triste ou desmotivada.",
            "Estou sobrecarregada com responsabilidades profissionais ou familiares.",
            "Minha memória piora quando estou ansiosa.",
        ],
    ),
    (
        "5. Outras condições clínicas e medicamentos",
        [
            "Tenho problemas na tireoide.",
            "Tenho histórico de anemia ou deficiência de vitamina B12.",
            "Realizei cirurgia bariátrica ou tenho restrições alimentares importantes.",
            "Tenho diabetes ou episódios de hipoglicemia.",
            "Utilizo medicamentos para dormir ou tranquilizantes.",
            "Utilizo medicamentos que provocam sonolência.",
            "Consumo bebidas alcoólicas frequentemente.",
            "Tenho histórico familiar de demência, especialmente antes dos 65 anos.",
            "Apresentei piora da memória após iniciar ou modificar algum medicamento.",
        ],
    ),
    (
        "6. Sinais de alerta neurológico",
        [
            "Esqueço completamente conversas ou acontecimentos recentes.",
            "Repito perguntas sem perceber que já as fiz.",
            "Tenho dificuldade para realizar tarefas profissionais que antes dominava.",
            "Já me perdi em lugares conhecidos.",
            "Tenho dificuldade para administrar minhas contas ou medicamentos.",
            "Mesmo quando alguém me dá uma pista, não consigo lembrar do acontecimento.",
            "Familiares ou colegas perceberam mudanças importantes na minha memória.",
            "Minha memória está piorando progressivamente.",
            "Apresentei mudanças importantes de personalidade ou comportamento.",
            "Tenho apresentado dificuldade crescente para compreender conversas ou instruções.",
        ],
    ),
]
CONSENTIMENTO = "Autorizo o uso das informações para fins de atendimento clínico."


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
    for titulo, opcoes in SECOES:
        Campo.objects.create(
            versao=versao,
            ordem=ordem,
            tipo="cabecalho",
            rotulo=titulo,
            obrigatorio=False,
        )
        ordem += 1
        Campo.objects.create(
            versao=versao,
            ordem=ordem,
            tipo="selecao_multipla",
            rotulo=titulo.split(". ", 1)[1],
            obrigatorio=False,
            opcoes=opcoes,
        )
        ordem += 1

    Campo.objects.create(
        versao=versao,
        ordem=ordem,
        tipo="consentimento",
        rotulo=CONSENTIMENTO,
        obrigatorio=True,
    )


def remover_formulario(apps, schema_editor):
    Formulario = apps.get_model("anamnese", "Formulario")
    Formulario.objects.filter(nome=NOME_FORMULARIO).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("anamnese", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(criar_formulario, remover_formulario),
    ]
