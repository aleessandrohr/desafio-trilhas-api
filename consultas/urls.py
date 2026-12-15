from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
	ConsultaViewSet,
	EspecialidadeViewSet,
	MedicoViewSet,
	PacienteViewSet,
	resumo_consultas,
)

router = DefaultRouter()
# O router cria automaticamente as rotas CRUD para o conjunto de consultas.
router.register("consultas", ConsultaViewSet, basename="consulta")
router.register("especialidades", EspecialidadeViewSet, basename="especialidade")
router.register("medicos", MedicoViewSet, basename="medico")
router.register("pacientes", PacienteViewSet, basename="paciente")

urlpatterns = [
	# Rota auxiliar para consultar o total de consultas.
	path("consultas/resumo/", resumo_consultas, name="resumo-consultas"),
	# Inclui as rotas CRUD geradas pelo DefaultRouter.
	path("", include(router.urls)),
]
