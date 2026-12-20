"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.db import DatabaseError, connection
from api.recovery import page as recovery_page


def health_check(request):
    return JsonResponse({'status': 'ok', 'service': 'Ready Candidate API'})


def test_view(request):
    """Simple endpoint to verify API is reachable and CORS is working."""
    return JsonResponse({'message': 'working', 'service': 'Ready Candidate API', 'version': '1.0'})


def readiness_check(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse({'status': 'ready'})


urlpatterns = [
    path('admin/password-recovery/', recovery_page, name='admin-password-recovery'),
    path('', health_check, name='health_check'),
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('api/test/', test_view, name='test'),
    path('api/ready/', readiness_check, name='readiness'),
]

