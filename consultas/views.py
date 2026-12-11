from rest_framework import filters, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from .models import Consulta, Especialidade, Medico, Paciente
from .serializers import (
	ConsultaSerializer,
	EspecialidadeSerializer,
	MedicoSerializer,
	PacienteSerializer,
)


class EspecialidadeViewSet(viewsets.ModelViewSet):
	queryset = Especialidade.objects.all()
	serializer_class = EspecialidadeSerializer


class MedicoViewSet(viewsets.ModelViewSet):
	queryset = Medico.objects.all()
	serializer_class = MedicoSerializer


class PacienteViewSet(viewsets.ModelViewSet):
	queryset = Paciente.objects.all()
	serializer_class = PacienteSerializer


class ConsultaViewSet(viewsets.ModelViewSet):
	# O ModelViewSet fornece todas as operações CRUD.
	serializer_class = ConsultaSerializer

	# Habilita busca (?search=) e ordenação (?ordering=) na listagem.
	filter_backends = [filters.SearchFilter, filters.OrderingFilter]
	# Campos pesquisados por ?search= (Exemplo: consultas/?search=maria)
	search_fields = ["paciente__nome", "medico__nome", "observacoes"]
	# Campos permitidos em ?ordering= (Exemplo: consultas/?ordering=-valor)
	ordering_fields = [
		"data_hora",
		"valor",
		"paciente__nome",
		"medico__especialidade__nome",
		"status",
	]
	# Sem ?ordering=, mantém a ordenação padrão do model (data_hora).
	ordering = ["data_hora"]

	def get_queryset(self):
		queryset = Consulta.objects.all()
		params = self.request.query_params

		# Filtro por especialidade (Exemplo: consultas/?especialidade=cardiologia)
		especialidade = params.get("especialidade")
		if especialidade:
			queryset = queryset.filter(
				medico__especialidade__nome__iexact=especialidade
			)

		# Filtro por status (Exemplo: consultas/?status=agendada)
		status_consulta = params.get("status")
		if status_consulta:
			queryset = queryset.filter(status=status_consulta)

		# Filtro por nome do paciente (Exemplo: consultas/?paciente=maria)
		paciente = params.get("paciente")
		if paciente:
			queryset = queryset.filter(paciente__nome__icontains=paciente)

		return queryset

	@action(detail=True, methods=["post"])
	def cancelar(self, request, pk=None):
		# Ação extra: POST /api/consultas/{id}/cancelar/
		consulta = self.get_object()

		if consulta.status == Consulta.CANCELADA:
			return Response(
				{"detail": "Esta consulta já está cancelada."},
				status=status.HTTP_409_CONFLICT,
			)

		if consulta.status == Consulta.REALIZADA:
			return Response(
				{"detail": "Não é possível cancelar uma consulta já realizada."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		consulta.status = Consulta.CANCELADA
		consulta.save(update_fields=["status"])
		return Response(
			self.get_serializer(consulta).data,
			status=status.HTTP_200_OK,
		)


@api_view(["GET"])
def resumo_consultas(request):
	# Conta as consultas cadastradas e retorna o total em formato JSON.
	total = Consulta.objects.count()
	return Response({"total_consultas": total})