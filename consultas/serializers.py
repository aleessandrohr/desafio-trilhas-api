from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import Consulta, Especialidade, Medico, Paciente


class EspecialidadeSerializer(serializers.ModelSerializer):
	class Meta:
		model = Especialidade
		fields = ["id", "nome", "descricao", "valor_base", "ativa"]
		read_only_fields = ["id"]

	def validate_valor_base(self, value):
		if value <= 0:
			raise serializers.ValidationError(
				"O valor base da especialidade deve ser maior que zero."
			)
		return value


class MedicoSerializer(serializers.ModelSerializer):
	class Meta:
		model = Medico
		fields = ["id", "nome", "crm", "telefone", "ativo", "especialidade"]
		read_only_fields = ["id"]

	def validate_especialidade(self, value):
		if not value.ativa:
			raise serializers.ValidationError(
				"Não é possível vincular um médico a uma especialidade inativa."
			)
		return value


class PacienteSerializer(serializers.ModelSerializer):
	class Meta:
		model = Paciente
		fields = ["id", "nome", "cpf", "data_nascimento", "telefone"]
		read_only_fields = ["id"]

	def validate_cpf(self, value):
		if len(value) != 11 or not value.isdigit():
			raise serializers.ValidationError(
				"O CPF deve conter exatamente 11 dígitos numéricos."
			)
		return value


class ConsultaSerializer(serializers.ModelSerializer):
	paciente = serializers.PrimaryKeyRelatedField(
		queryset=Paciente.objects.all(),
		error_messages={
			"does_not_exist": "Paciente inexistente.",
			"incorrect_type": "O identificador do paciente deve ser um número inteiro.",
		},
	)
	medico = serializers.PrimaryKeyRelatedField(
		queryset=Medico.objects.all(),
		error_messages={
			"does_not_exist": "Médico inexistente.",
			"incorrect_type": "O identificador do médico deve ser um número inteiro.",
		},
	)

	class Meta:
		model = Consulta
		fields = [
			"id",
			"paciente",
			"medico",
			"data_hora",
			"valor",
			"status",
			"observacoes",
		]
		read_only_fields = ["id"]

	def validate(self, attrs):
		status_consulta = attrs.get(
			"status",
			self.instance.status if self.instance else Consulta.AGENDADA,
		)
		if status_consulta == Consulta.CANCELADA:
			return attrs

		data_hora = attrs.get(
			"data_hora",
			self.instance.data_hora if self.instance else None,
		)
		medico = attrs.get("medico", self.instance.medico if self.instance else None)

		if data_hora is None or medico is None:
			return attrs

		intervalo = timedelta(minutes=30)
		conflitos = (
			Consulta.objects.filter(
				medico__especialidade=medico.especialidade,
				data_hora__gt=data_hora - intervalo,
				data_hora__lt=data_hora + intervalo,
			)
			.exclude(status=Consulta.CANCELADA)
		)

		if self.instance is not None:
			conflitos = conflitos.exclude(pk=self.instance.pk)

		if conflitos.exists():
			raise serializers.ValidationError(
				"Já existe uma consulta para esta especialidade "
				"em um intervalo de 30 minutos."
			)

		return attrs

	def validate_medico(self, value):
		if not value.ativo:
			raise serializers.ValidationError(
				"Não é possível agendar consulta com um médico inativo."
			)
		if not value.especialidade.ativa:
			raise serializers.ValidationError(
				"Não é possível agendar consulta para uma especialidade inativa."
			)
		return value

	def validate_data_hora(self, value):
		if value <= timezone.now():
			raise serializers.ValidationError(
				"A data e hora da consulta devem ser futuras."
			)

		return value

	def validate_valor(self, value):
		if value <= 0:
			raise serializers.ValidationError(
				"O valor da consulta deve ser maior que zero."
			)
		return value
