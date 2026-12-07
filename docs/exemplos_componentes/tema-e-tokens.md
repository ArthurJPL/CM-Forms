# Tema e tokens

## Quando usar

Referência de todas as cores, raios e fontes do sistema. Todo componente usa estes tokens por meio das
classes semânticas do DaisyUI/Tailwind (`bg-primary`, `text-base-content`, `rounded-box`...).

## Onde ficam

`src/apps/theme/static_src/src/styles.css`:

- `@plugin "daisyui/theme" { ... }` — tema DaisyUI (nome, cores, raios, borda);
- `@theme { ... }` — fontes (`--font-sans`, `--font-mono`) e outros tokens do Tailwind;
- utilitários `shadow-soft`, `shadow-soft-lg`, `bg-soft-gradient`/variações e `text-soft-gradient`.

O tema ativo é o do atributo `data-theme` em `src/templates/base.html` e `base_publica.html` (`base`).

> **Estado no projeto:** identidade baseada no **Soft UI Dashboard** (sidebar fixa, cards brancos,
> gradiente azul névoa → ciano Doppler, sombras suaves e cantos arredondados), implementada com DaisyUI.
> As telas usam os tokens abaixo; não use hexadecimais nem `style="..."` nos templates.

## Cores

| Token DaisyUI | Classe | Valor | Uso no Design System |
|---|---|---|---|
| `--color-base-100` | `bg-base-100` | `#ffffff` | cards, sidebar e inputs |
| `--color-base-200` | `bg-base-200` | `#f8f9fa` | fundo da página (com gradientes radiais suaves) |
| `--color-base-300` | `border-base-300` | `#e9ecef` | bordas e divisores |
| `--color-base-content` | `text-base-content` | `#344767` | texto principal |
| `--color-primary` | `btn-primary`, `text-primary` | `#4f6d8a` | ação principal e item ativo da navegação (azul névoa) |
| `--color-secondary` | `bg-secondary` | `#64748b` | textos secundários e ícones |
| `--color-accent` | `bg-accent` | `#cffafe` | destaques suaves (fundo de ícones, ciano claro) |
| `--color-neutral` | `text-neutral` | `#344767` | títulos e cabeçalhos |
| `--color-info` | `alert-info` | `#17c1e8` | informação e destaque ciano Doppler |
| `--color-success` | `alert-success` | `#82d616` | sucesso, gradiente verde |
| `--color-warning` | `alert-warning` | `#fbcf33` | atenção, gradiente amarelo/vermelho |
| `--color-error` | `alert-error` | `#ea0606` | erro |

## Raios e borda

| Token | Classe | Valor | Uso |
|---|---|---|---|
| `--radius-box` | `rounded-box` | `1rem` | cards amplos, sidebar |
| `--radius-field` | `rounded-field` | `0.5rem` | botões e inputs |
| `--radius-selector` | `rounded-selector` | `0.5rem` | checkboxes, badges |
| `--border` | — | `1px` | espessura padrão dos componentes |
| `--depth`, `--noise` | — | `0` | sem profundidade/noise do DaisyUI |

## Tipografia

| Token | Classe | Fonte | Uso |
|---|---|---|---|
| `--font-sans` | `font-sans` | Open Sans (Google Fonts) com fallback do sistema | texto geral |
| `--font-mono` | `font-mono` | monoespaçada do sistema | números, datas, códigos |

## Utilitários do tema

| Utilitário | Efeito |
|---|---|
| `shadow-soft` | sombra suave dos cards e da sidebar |
| `shadow-soft-lg` | sombra mais pronunciada para destaques/dropdowns |
| `bg-soft-gradient` | gradiente azul névoa → ciano Doppler profundo (`#4f6d8a` → `#087f9c`) |
| `bg-soft-gradient-info` | gradiente azul → ciano vivo (status) |
| `bg-soft-gradient-success` | gradiente verde |
| `bg-soft-gradient-warning` | gradiente vermelho → amarelo |
| `text-soft-gradient` | texto com o gradiente azul névoa/ciano Doppler |
