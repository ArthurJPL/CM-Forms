# Módulo `anamnese`

## Objetivo

Gerencia pacientes, modelos de anamnese versionados, links públicos de uso único e as respostas
enviadas pelo paciente. A clínica cadastra o paciente, escolhe uma versão publicada do formulário e
envia um link; o paciente responde sem login, uma única vez, enquanto o link estiver válido. A equipe
consulta as respostas, baixa anexos/assinaturas e exporta CSV.

## Modelos

| Model | Arquivo | Campos principais | Observações |
| --- | --- | --- | --- |
| `Paciente` | `src/apps/anamnese/models/paciente.py` | `nome_completo`, `cpf`, `data_nascimento`, `telefone`, `email`, `observacoes`, `ativo` | CPF único de 11 dígitos, normalizado e validado por `utils/cpf.py`; `nome_publico` e `cpf_mascarado` limitam o que aparece no link |
| `Formulario` | `src/apps/anamnese/models/formulario.py` | `nome`, `descricao`, `ativo`, `criado_por` | Agrupa versões; `versao_publicada_atual` é a última publicada |
| `FormularioVersao` | `src/apps/anamnese/models/formulario.py` | `formulario`, `numero`, `status`, `publicada_em` | Rascunho editável ou publicada (imutável); `unique_versao_por_formulario` |
| `Campo` | `src/apps/anamnese/models/campo.py` | `versao`, `ordem`, `tipo`, `rotulo`, `obrigatorio`, `opcoes`, `configuracao`, condição | `<select>` de tipos e operadores condicionais; `unique_campo_por_ordem_na_versao` |
| `LinkFormulario` | `src/apps/anamnese/models/link.py` | `token`, `paciente`, `versao`, `expira_em`, `revogado_em`, `respondido_em` | Uso único, token de 32 bytes URL-safe; status calculado em `status_atual` |
| `Resposta` | `src/apps/anamnese/models/resposta.py` | `link`, `versao`, `paciente`, `respondido_em`, `ip`, `consentimento_lgpd` | Um link gera no máximo uma resposta (`OneToOne`) |
| `RespostaCampo` | `src/apps/anamnese/models/resposta.py` | `resposta`, `campo`, valores escalares, `opcoes` JSON | `unique_campo_por_resposta`; `valor_exibicao` formata cada tipo |
| `AnexoResposta` | `src/apps/anamnese/models/resposta.py` | `resposta_campo`, `arquivo`, `nome_original`, `tipo_mime`, `tamanho` | Upload em `privado/AAAA/MM/<uuid>_<nome>`; nunca servido por URL pública |
| `EventoAuditoria` | `src/apps/anamnese/models/evento.py` | `tipo`, `usuario`, `paciente`, `formulario`, `link`, `resposta`, `detalhe`, `ip`, `criado_em` | Trilha de criação/acesso/exportação, sem dado clínico no detalhe |

## Rotas e permissões

| Rota (nome) | URL | View | Método | Acesso |
| --- | --- | --- | --- | --- |
| `anamnese:painel` | `/painel/` | `views.painel` | GET | `@login_required` |
| `anamnese:pacientes` | `/pacientes/` | `views.pacientes` | GET | `@login_required` |
| `anamnese:paciente_criar` | `/pacientes/novo/` | `views.paciente_criar` | GET/POST | `@login_required` |
| `anamnese:paciente_detalhe` | `/pacientes/<id>/` | `views.paciente_detalhe` | GET | `@login_required` |
| `anamnese:paciente_editar` | `/pacientes/<id>/editar/` | `views.paciente_editar` | GET/POST | `@login_required` |
| `anamnese:link_criar` | `/pacientes/<id>/links/novo/` | `views.link_criar` | GET/POST | `@login_required` |
| `anamnese:links` | `/links/` | `views.links` | GET | `@login_required` |
| `anamnese:link_revogar` / `link_reativar` | `/links/<id>/revogar/` etc. | `views.link_revogar` / `link_reativar` | POST | `@login_required` |
| `anamnese:formularios` | `/formularios/` | `views.formularios` | GET | `@gestor_requerido` |
| `anamnese:formulario_criar` / `formulario_editar` | `/formularios/novo/` etc. | `views.formulario_criar` / `formulario_editar` | GET/POST | `@gestor_requerido` |
| `anamnese:formulario_versao` | `/formularios/<id>/versao/` | `views.formulario_versao` | GET | `@gestor_requerido` |
| `anamnese:campo_criar` / `campo_editar` / `campo_excluir` / `campo_mover` | `/formularios/<id>/versao/campos/...` | `views.campo_*` | POST | `@gestor_requerido` |
| `anamnese:formulario_publicar` | `/formularios/<id>/versao/publicar/` | `views.formulario_publicar` | POST | `@gestor_requerido` |
| `anamnese:formulario_duplicar` | `/formularios/<id>/duplicar/` | `views.formulario_duplicar` | POST | `@gestor_requerido` |
| `anamnese:respostas` | `/respostas/` | `views.respostas` | GET | `@login_required` |
| `anamnese:resposta_detalhe` | `/respostas/<id>/` | `views.resposta_detalhe` | GET | `@login_required` |
| `anamnese:resposta_exportar` | `/respostas/<id>/exportar/` | `views.resposta_exportar` | GET | `@login_required` |
| `anamnese:formulario_exportar` | `/formularios/<id>/exportar/` | `views.formulario_exportar` | GET | `@login_required` |
| `anamnese:anexo_baixar` | `/anexos/<id>/` | `views.anexo_baixar` | GET | `@gestor_requerido` |
| `anamnese:formulario_publico` | `/f/<token>/` | `views.formulario_publico` | GET/POST | público, token de uso único |

## Regras de negócio

### Formulários e versionamento

- A migration de dados `0002_formulario_nevoa_mental_climaterio` cria e publica o formulário
  "Névoa Mental do Climatério" (6 seções em múltipla escolha e consentimento LGPD) em qualquer
  ambiente que rode `migrate`; a migration é idempotente e reversível.
- `services/formularios.py` valida nome/rótulo/tipo, opções (mínimo 2), escala (1–11 pontos) e a
  condição de exibição (campo anterior, operador válido e valor quando exigido).
- Rascunho aceita edição; publicar congela a versão. Abrir o construtor depois de publicado cria uma
  nova versão numerada, copiando os campos e remapeando as condições.
- Publicar exige ao menos um campo não cabeçalho, opções nos campos de seleção e condições apontando
  para campos anteriores da mesma versão.
- Mover campo revalida a ordem das condições dentro da transação.

### Pacientes, links e respostas

- CPF é normalizado para 11 dígitos, valida dígitos verificadores, rejeita sequências repetidas e é
  único; o e-mail é opcional.
- `data_nascimento` é opcional; quando informada, deve ficar entre `hoje − 115 anos` e `hoje`
  (fuso `America/Sao_Paulo`), bloqueando datas futuras. O limite considera 29/02 e vale no cadastro,
  na edição e no Django Admin (`Paciente.clean`; helper em `utils/datas.py`).
- Só versão publicada gera link; validade padrão de 7 dias, entre 1 e 365.
- `services/links.py` revoga/reativa links pendentes e registra eventos; link respondido não pode ser
  revogado nem reativado.
- `services/respostas.py` bloqueia link respondido, revogado ou expirado (inclusive por corrida, com
  `select_for_update`), avalia condições em cadeia, valida cada campo visível, grava valores e anexos
  na mesma transação e marca `respondido_em`.
- Uploads aceitam PDF/JPG/JPEG/PNG de até 10 MB (máximo de 5 por campo); assinatura é PNG em base64 de
  até 1 MB. O consentimento LGPD é derivado dos campos do tipo `consentimento`.
- Em produção, `media/` é um volume nomeado (`media_files`) inicializado por `media-init` no
  `docker-compose.yml`; em desenvolvimento, fica em `./media` pelo bind do repositório. Nenhum dos
  dois é publicado pelo Nginx.
- O link público mostra primeiro + último nome e CPF mascarado; nome completo e CPF só aparecem para
  usuários autenticados. A resposta funciona uma vez e devolve 410 para link respondido/revogado/expirado.
- Acesso público tem rate limit em cache (60 GETs/min por token/IP; 10 POSTs/h por IP) e respostas com
  `Cache-Control: no-store` e `X-Robots-Tag: noindex`.
- O endpoint público é `csrf_exempt`: o token de 32 bytes é a credencial de uso único e o formulário
  precisa funcionar em navegadores embutidos e previews que enviam `Origin: null`. As rotas internas
  continuam sujeitas ao `CsrfViewMiddleware`.

### Exportação

- CSV consolidado por formulário ou resposta, UTF-8 com BOM, separador `;`, uma coluna por campo/versão
  e células neutralizadas contra formula injection (`utils/csv.py`).
- O download de anexo é restrito a gestores e registra `ARQUIVO_BAIXADO`; cada CSV exportado registra
  `CSV_EXPORTADO`.

## Tarefas assíncronas

Não há tasks Celery no MVP. Relatórios/lembretes futuros devem entrar em `tasks.py`, chamar `services/`
e fechar conexões ao terminar.

## Templates

- `src/templates/base.html` — layout autenticado Soft UI (sidebar, header, mensagens e navegação por
  `secao_ativa`); `base_publica.html` — layout do link público.
- `anamnese/painel.html`, `pacientes/`, `links/`, `formularios/`, `respostas/` — telas internas.
- `anamnese/publico/` — formulário público, campos, sucesso e link inválido. O JS de
  `publico/formulario.html` replica a visibilidade condicional do servidor e envia a assinatura como
  PNG base64.
- Partials: `partials/paginacao.html`, `partials/campo_form.html`, `partials/script_copiar.html`.
- Componentes/utilitários do tema: `shadow-soft`, `bg-soft-gradient` e variações em `styles.css`.

## Testes

- `src/tests/anamnese/unit/` — CPF, limites de data de nascimento, condições
  (`valor_bruto`/`avaliar_condicao`) e proteção de CSV.
- `src/tests/anamnese/integration/` — painel, pacientes, links, construtor/publicação, respostas,
  exportação, fluxo público (GET/POST, 400/404/410), anexos e permissões (403 de colaborador).
- Execute com `make test` ou
  `docker compose -f docker-compose.dev.yml run --rm --no-deps django-web python manage.py test tests.anamnese`.
