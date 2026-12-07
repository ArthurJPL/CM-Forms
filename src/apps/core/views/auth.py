from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST


def login_view(request):
    if request.user.is_authenticated:
        return redirect("anamnese:painel")

    erro = None
    email = ""
    proximo = request.POST.get("next") or request.GET.get("next", "")
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        senha = request.POST.get("password", "")

        user = authenticate(request, username=email, password=senha)
        if user is not None:
            auth_login(request, user)
            if proximo and url_has_allowed_host_and_scheme(
                proximo,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(proximo)
            return redirect("anamnese:painel")
        erro = "E-mail ou senha inválidos."

    return render(request, "core/login.html", {"erro": erro, "email": email, "proximo": proximo})


@require_POST
def logout_view(request):
    auth_logout(request)
    return redirect("login")
