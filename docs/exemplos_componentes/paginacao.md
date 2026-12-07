# Paginação

## Quando usar

No rodapé de listas paginadas da área autenticada (pacientes, links, respostas). Não use em listas
curtas ou dentro de cards que já tenham rodapé de ações.

## Dependências

- partial `anamnese/partials/paginacao.html`;
- contexto da view: `pagina` (retorno de `views._comum.paginar`) e `querystring` (filtros atuais sem
  `page`, de `querystring_sem_page`).

## HTML

```django
{% include "anamnese/partials/paginacao.html" %}
```

O partial não renderiza nada quando existe apenas uma página.

## Classes

| Classe | Papel |
| --- | --- |
| `join`, `join-item` | agrupa os controles de navegação |
| `btn`, `btn-sm` | botões compactos de página anterior/próxima |
| `btn-disabled` | indica ausência de página anterior/próxima |
| `btn-active` | posição atual (`n / total`) |
| `border-t`, `text-xs` | separador e tipografia discreta do rodapé |

## Acessibilidade

- Use os links com texto "Anterior"/"Próxima" (não apenas ícones).
- Estados sem página são `<span>` com `btn-disabled`, evitando links inativos no teclado.
- Preserve os filtros da querystring para que a paginação não perca a busca.
