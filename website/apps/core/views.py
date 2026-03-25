from django.http import HttpResponse
from django.shortcuts import render


def home_page(request) -> HttpResponse:
    return render(request, template_name="core/index.html", context={})
