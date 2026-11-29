from django.db import models


class Consulta(models.Model):
	CARDIOLOGIA = "cardiologia"
	DERMATOLOGIA = "dermatologia"
	PEDIATRIA = "pediatria"
	CLINICA_GERAL = "clinica_geral"
	ORTOPEDIA = "ortopedia"
	ESPECIALIDADE_CHOICES = [
		(CARDIOLOGIA, "Cardiologia"),
		(DERMATOLOGIA, "Dermatologia"),
		(PEDIATRIA, "Pediatria"),
		(CLINICA_GERAL, "Clínica geral"),
		(ORTOPEDIA, "Ortopedia"),
	]

	AGENDADA = "agendada"
	REALIZADA = "realizada"
	CANCELADA = "cancelada"
	STATUS_CHOICES = [
		(AGENDADA, "Agendada"),
		(REALIZADA, "Realizada"),
		(CANCELADA, "Cancelada"),
	]

	paciente_nome = models.CharField(max_length=120)
	especialidade = models.CharField(max_length=30, choices=ESPECIALIDADE_CHOICES)
	data_hora = models.DateTimeField()
	valor = models.FloatField()
	status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=AGENDADA)
	observacoes = models.CharField(max_length=255, blank=True)

	class Meta:
		ordering = ["data_hora"]

	def __str__(self):
		return f"{self.paciente_nome} - {self.especialidade} ({self.data_hora})"
