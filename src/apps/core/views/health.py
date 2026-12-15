from django.http import HttpResponse
from django.views.decorators.http import require_safe


@require_safe
def health_view(request):
    return HttpResponse(status=200)
