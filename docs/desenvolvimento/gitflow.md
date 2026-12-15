# Gitflow

O repositório usa Gitflow com `main` como linha de produção e `develop` como linha de integração.

## Branches permanentes

- `main`: código em produção. Recebe apenas merge de `release/*` ou `hotfix/*`, sempre por pull request, e cada entrega é marcada com tag `vX.Y.Z`.
- `develop`: integração das próximas entregas. Recebe merges de `feature/*`, `release/*` e `hotfix/*` por pull request.

## Branches temporárias

- `feature/<descricao>`: sai de `develop` e volta para `develop` via pull request.
- `release/<versao>`: sai de `develop` quando o conjunto de entregas está pronto; recebe apenas correções de homologação e é mesclada em `main` e `develop`.
- `hotfix/<descricao>`: sai de `main` para corrigir produção; é mesclada em `main` (com nova tag) e em `develop`.

## Fluxo

```bash
git checkout develop
git pull origin develop
git checkout -b feature/minha-entrega
# desenvolver e commitar
git push -u origin feature/minha-entrega
# abrir pull request para develop
```

Para publicar uma versão:

```bash
git checkout develop
git pull origin develop
git checkout -b release/1.2.0
# ajustes finais de versão; abrir pull request para main
git checkout main
git pull origin main
git merge --no-ff release/1.2.0
git tag -a v1.2.0 -m "v1.2.0"
git push origin main --tags
git checkout develop
git merge --no-ff release/1.2.0
git push origin develop
git branch -d release/1.2.0
```

## Proteções recomendadas no GitHub

- `main`: exigir pull request, revisão e status checks; bloquear push direto e force push.
- `develop`: exigir pull request e status checks; bloquear force push.
- Não usar `main` como branch padrão de desenvolvimento local; commits novos partem de `develop`.
