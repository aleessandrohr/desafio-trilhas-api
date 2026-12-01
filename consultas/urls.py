from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ConsultaViewSet, resumo_consultas

router = DefaultRouter()
router.register("consultas", ConsultaViewSet, basename="consulta")

urlpatterns = [
	path("consultas/resumo/", resumo_consultas, name="resumo-consultas"),
	path("", include(router.urls)),
]