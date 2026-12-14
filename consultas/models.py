from django.core.validators import RegexValidator
from django.db import models


class Especialidade(models.Model):
	nome = models.CharField(max_length=60, unique=True)
	descricao = models.TextField()
	valor_base = models.DecimalField(max_digits=8, decimal_places=2)
	ativa = models.BooleanField(default=True)

	class Meta:
		ordering = ["nome"]
		constraints = [
			models.CheckConstraint(
				condition=models.Q(valor_base__gt=0),
				name="especialidade_valor_base_positivo",
				violation_error_message=(
					"O valor base da especialidade deve ser maior que zero."
				),
			),
		]

	def __str__(self):
		return self.nome


class Medico(models.Model):
	nome = models.CharField(max_length=120)
	crm = models.CharField(max_length=15, unique=True)
	telefone = models.CharField(max_length=15)
	ativo = models.BooleanField(default=True)
	especialidade = models.ForeignKey(
		Especialidade,
		on_delete=models.PROTECT,
		related_name="medicos",
	)

	class Meta:
		ordering = ["nome"]

	def __str__(self):
		return f"{self.nome} ({self.crm})"


class Paciente(models.Model):
	nome = models.CharField(max_length=120)
	cpf = models.CharField(
		max_length=11,
		unique=True,
		validators=[RegexValidator(r"^\d{11}$", "O CPF deve ter 11 dígitos.")],
	)
	data_nascimento = models.DateField()
	telefone = models.CharField(max_length=15)

	class Meta:
		ordering = ["nome"]

	def __str__(self):
		return self.nome


class Consulta(models.Model):
	AGENDADA = "agendada"
	REALIZADA = "realizada"
	CANCELADA = "cancelada"
	STATUS_CHOICES = [
		(AGENDADA, "Agendada"),
		(REALIZADA, "Realizada"),
		(CANCELADA, "Cancelada"),
	]

	paciente = models.ForeignKey(
		Paciente,
		on_delete=models.PROTECT,
		related_name="consultas",
	)
	medico = models.ForeignKey(
		Medico,
		on_delete=models.PROTECT,
		related_name="consultas",
	)
	data_hora = models.DateTimeField()
	valor = models.DecimalField(max_digits=10, decimal_places=2)
	status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=AGENDADA)
	observacoes = models.CharField(max_length=255, blank=True)

	class Meta:
		ordering = ["data_hora"]
		constraints = [
			models.CheckConstraint(
				condition=models.Q(valor__gt=0),
				name="consulta_valor_positivo",
				violation_error_message="O valor da consulta deve ser maior que zero.",
			),
		]
		indexes = [
			# Atende a ordenação padrão por data_hora e a checagem de conflito de
			# horário, que busca um intervalo de data_hora e ignora as canceladas.
			models.Index(
				fields=["data_hora", "status"],
				name="consulta_data_status_idx",
			),
		]

	def __str__(self):
		return f"{self.paciente} - {self.medico} ({self.data_hora})"
