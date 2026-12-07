def ip_do_request(request):
    # O Nginx publica o cliente real em X-Real-IP; X-Forwarded-For pode conter
    # valores enviados pelo cliente e só é usado como fallback.
    real = request.META.get("HTTP_X_REAL_IP", "").strip()
    if real:
        return real
    encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR") or None


def user_agent_do_request(request):
    return request.META.get("HTTP_USER_AGENT", "")[:300]
