from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Consulta
from .serializers import ConsultaSerializer


class ConsultaViewSet(viewsets.ModelViewSet):
	# O ModelViewSet fornece as operações de listar, criar, detalhar, atualizar e excluir.
	serializer_class = ConsultaSerializer

	def get_queryset(self):
		queryset = Consulta.objects.all()
		params = self.request.query_params

		#Filtro por especialidade (Exemplo: consultas/?especialidade=cardiologia)
		especialidade = params.get("especialidade")
		if especialidade:
			queryset = queryset.filter(especialidade = especialidade)

		#Filtro por status (Exemplo: consultas/?status=agendada)
		status = params.get("status")
		if status:
			queryset = queryset.filter(status = status)

		#Filtro por nome do paciente (Exemplo: consultas/?paciente=maria)
		paciente = params.get("paciente")
		if paciente:
			queryset = queryset.filter(paciente_nome__icontains=paciente)

		return queryset


@api_view(["GET"])
def resumo_consultas(request):
	# Conta as consultas cadastradas e retorna o total em formato JSON.
	total = Consulta.objects.count()
	return Response({"total_consultas": total})