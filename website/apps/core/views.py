from django.http import HttpResponse
from django.shortcuts import render

from apps.core.contexts import analytics_context
from apps.payments.contexts import active_products


def home_page(request) -> HttpResponse:
    context = {
        **active_products(request),
        **analytics_context(request),
    }
    return render(request, template_name="core/index.html", context=context)
