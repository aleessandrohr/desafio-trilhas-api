from django.utils import timezone
from rest_framework import serializers

from .models import Consulta


class ConsultaSerializer(serializers.ModelSerializer):
	class Meta:
		model = Consulta
		# Lista explicitamente os campos disponibilizados pela API.
		fields = [
			"id",
			"paciente_nome",
			"especialidade",
			"data_hora",
			"valor",
			"status",
			"observacoes",
		]
		# O ID é gerado automaticamente pelo banco e não pode ser definido pela API.
		read_only_fields = ["id"]
		# Validações de unicidade e integridade do modelo.
		validators = [
			serializers.UniqueTogetherValidator(
				queryset=Consulta.objects.exclude(status=Consulta.CANCELADA),
				fields=["especialidade", "data_hora"],
				message="Já existe uma consulta para esta especialidade nesse horário.",
			)
		]

	def validate_data_hora(self, value):
		# Impede o cadastro de consultas em uma data ou horário passado.
		if value <= timezone.now():
			raise serializers.ValidationError(
				"A data e hora da consulta devem ser futuras."
			)

		return value

	def validate_valor(self, value):
		# O valor da consulta precisa ser positivo.
		if value <= 0:
			raise serializers.ValidationError(
				"O valor da consulta deve ser maior que zero."
			)
		return value
