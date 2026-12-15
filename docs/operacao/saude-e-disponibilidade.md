# Saúde e disponibilidade

## Endpoint `/health`

O projeto expõe `GET /health` (sem barra final) para verificações de disponibilidade. A view não exige autenticação, não renderiza template e não consulta PostgreSQL, Redis, Celery nem qualquer serviço externo.

| Método | Resposta |
| --- | --- |
| `GET` | `200 OK`, corpo vazio |
| `HEAD` | `200 OK`, corpo vazio |
| Outros | `405 Method Not Allowed` |

A rota é intencionalmente pública e não expõe dados da aplicação. Use-a apenas para sondas de disponibilidade e keep-alive.

## Keep-alive no Render com cron-job.org

O Render pode suspender serviços gratuitos após um período de inatividade. Configure um cron job no cron-job.org para chamar o endpoint a cada 10 minutos:

- URL: `https://<servico>.onrender.com/health`;
- método: `GET`;
- frequência: a cada 10 minutos;
- sucesso esperado: status HTTP `200`;
- autenticação: nenhuma;
- corpo da resposta: vazio (não configure validação de texto).

O domínio do serviço precisa estar em `DJANGO_ALLOWED_HOSTS` no ambiente do Render, por exemplo `meu-servico.onrender.com`. Sem isso, o Django responde `400 Bad Request` antes de executar a view. O domínio HTTPS é terminado pelo Render; não é necessário incluir esquema ou barra final na variável.

### Verificação manual

```bash
# No host; deve imprimir 200
curl -fsS -o /dev/null -w '%{http_code}\n' https://<servico>.onrender.com/health

# Em desenvolvimento local; deve responder 200 com corpo vazio
curl -i http://localhost:8001/health
```

Se o cron-job.org receber `400`, revise `DJANGO_ALLOWED_HOSTS`. Se receber `502` ou `503`, verifique o processo web e os logs do serviço no Render. O endpoint não verifica a saúde do banco de dados por design, para não gerar carga adicional a cada chamada.
