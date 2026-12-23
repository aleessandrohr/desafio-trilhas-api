from django.db.models import Count, F, ProtectedError, Q, Sum
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Consulta, Especialidade, Medico, Paciente
from .serializers import (
	ConsultaSerializer,
	EspecialidadeSerializer,
	MedicoSerializer,
	PacienteSerializer,
)


class ExclusaoProtegidaMixin:
	mensagem_protecao = (
		"Não é possível excluir esse registro, pois ele ainda está em uso."
	)

	def destroy(self, request, *args, **kwargs):
		try:
			return super().destroy(request, *args, **kwargs)
		except ProtectedError:
			return Response(
				{"detail": self.mensagem_protecao},
				status=status.HTTP_409_CONFLICT,
			)


class EspecialidadeViewSet(ExclusaoProtegidaMixin, viewsets.ModelViewSet):
	queryset = Especialidade.objects.all()
	serializer_class = EspecialidadeSerializer
	mensagem_protecao = (
		"Não é possível excluir essa especialidade, pois tem médicos utilizando ela."
	)


class MedicoViewSet(ExclusaoProtegidaMixin, viewsets.ModelViewSet):
	queryset = Medico.objects.all()
	serializer_class = MedicoSerializer
	mensagem_protecao = (
		"Não é possível excluir esse médico(a), pois tem consultas vinculadas a ele(a)."
	)


class PacienteViewSet(ExclusaoProtegidaMixin, viewsets.ModelViewSet):
	queryset = Paciente.objects.all()
	serializer_class = PacienteSerializer
	mensagem_protecao = (
		"Não é possível excluir este paciente, pois tem consultas vinculadas a ele."
	)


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

	def parametro_id(self, nome):
		valor = self.request.query_params.get(nome)
		if valor is None or valor == "":
			return None
		try:
			return int(valor)
		except ValueError:
			raise ValidationError(
				{nome: f"O parâmetro {nome} deve ser um número inteiro."}
			) from None

	def get_queryset(self):
		queryset = Consulta.objects.select_related("paciente", "medico__especialidade")
		params = self.request.query_params

		# Aceita ID da FK e mantém compatibilidade com filtros textuais da Entrega 1.
		especialidade = params.get("especialidade")
		if especialidade:
			if especialidade.isascii() and especialidade.isdigit():
				queryset = queryset.filter(medico__especialidade_id=int(especialidade))
			else:
				queryset = queryset.filter(
					medico__especialidade__nome__iexact=especialidade
				)

		# Filtro por status (Exemplo: consultas/?status=agendada)
		status_consulta = params.get("status")
		if status_consulta:
			status_validos = [valor for valor, _ in Consulta.STATUS_CHOICES]
			if status_consulta not in status_validos:
				raise ValidationError(
					{"status": f"Status inválido. Utilize um destes status: {', '.join(status_validos)}."}
				)
			queryset = queryset.filter(status=status_consulta)

		paciente = params.get("paciente")
		if paciente:
			if paciente.isascii() and paciente.isdigit():
				queryset = queryset.filter(paciente_id=int(paciente))
			else:
				queryset = queryset.filter(paciente__nome__icontains=paciente)

		medico = params.get("medico")
		if medico:
			if medico.isascii() and medico.isdigit():
				queryset = queryset.filter(medico_id=int(medico))
			else:
				queryset = queryset.filter(medico__nome__icontains=medico)

		# Filtro por id do paciente (Exemplo: consultas/?paciente_id=1)
		paciente_id = self.parametro_id("paciente_id")
		if paciente_id is not None:
			queryset = queryset.filter(paciente_id=paciente_id)

		# Filtro por id do medico (Exemplo: consultas/?medico_id=1)
		medico_id = self.parametro_id("medico_id")
		if medico_id is not None:
			queryset = queryset.filter(medico_id=medico_id)

		# Filtro por id da especialidade (Exemplo: consultas/?especialidade_id=1)
		especialidade_id = self.parametro_id("especialidade_id")
		if especialidade_id is not None:
			queryset = queryset.filter(medico__especialidade_id=especialidade_id)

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
	# Retorna o total geral e os totais agrupados por especialidade e por status.
	por_especialidade = (
		Consulta.objects.values(especialidade=F("medico__especialidade__nome"))
		.annotate(
			total=Count("id"),
			# Consultas canceladas contam no total, mas não geram receita.
			receita=Sum("valor", filter=~Q(status=Consulta.CANCELADA), default=0),
		)
		.order_by("especialidade")
	)
	por_status = (
		Consulta.objects.values("status")
		.annotate(total=Count("id"), valor_total=Sum("valor"))
		.order_by("status")
	)
	return Response(
		{
			"total_consultas": Consulta.objects.count(),
			"por_especialidade": list(por_especialidade),
			"por_status": list(por_status),
		}
	)
