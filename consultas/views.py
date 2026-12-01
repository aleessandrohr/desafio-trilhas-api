from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Consulta
from .serializers import ConsultaSerializer


class ConsultaViewSet(viewsets.ModelViewSet):
	# O ModelViewSet fornece as operações de listar, criar, detalhar, atualizar e excluir.
	queryset = Consulta.objects.all()
	serializer_class = ConsultaSerializer


@api_view(["GET"])
def resumo_consultas(request):
	# Conta as consultas cadastradas e retorna o total em formato JSON.
	total = Consulta.objects.count()
	return Response({"total_consultas": total})