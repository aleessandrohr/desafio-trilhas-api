from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Consulta
from .serializers import ConsultaSerializer


class ConsultaViewSet(viewsets.ModelViewSet):
	queryset = Consulta.objects.all()
	serializer_class = ConsultaSerializer


@api_view(["GET"])
def resumo_consultas(request):
	total = Consulta.objects.count()
	return Response({"total_consultas": total})