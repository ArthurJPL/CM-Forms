# Marca

## Quando usar

No topo das telas principais (sidebar autenticada, login e formulário público) e como favicon. Use a
versão colorida sobre fundos claros e a versão branca sobre o gradiente do tema. Não recorte nem
recolora a marca fora das variantes abaixo.

## Dependências

- `{% load static %}` no template;
- `src/static/img/logo.svg` — versão colorida (`#508187`) para fundos claros;
- `src/static/img/logo-branca.svg` — versão branca para fundos em gradiente;
- `src/static/img/favicon.svg` — somente o símbolo da marca, referenciado no `<head>`.

## HTML

```django
{% load static %}

<link rel="icon" type="image/svg+xml" href="{% static 'img/favicon.svg' %}">

<!-- Fundo claro -->
<img src="{% static 'img/logo.svg' %}" alt="{{ app_nome }}" class="h-10 w-auto">

<!-- Fundo em gradiente -->
<img src="{% static 'img/logo-branca.svg' %}" alt="{{ app_nome }}" class="h-9 w-auto max-w-full">
```

## Classes

| Classe | Papel |
| --- | --- |
| `h-*`, `w-auto` | define a altura e preserva a proporção original da marca |
| `max-w-full`, `max-w-[220px]` | impede que a marca ultrapasse o espaço disponível |
| `shrink-0` | evita compressão da logo em cabeçalhos flexíveis |
| `lg:hidden` | alterna a marca compacta do cabeçalho mobile |

## Acessibilidade

- Use `alt="{{ app_nome }}"` na logo; quando ela estiver dentro de um link que já descreve o destino,
  mantenha o texto alternativo e um `aria-label` no link apenas se houver informação adicional.
- Não use a logo como único rótulo de ações; ela não substitui títulos nem links de navegação.
