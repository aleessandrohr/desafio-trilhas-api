from django.contrib import admin

from consultas.models import Consulta


@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
	list_display = [
		"paciente_nome",
		"especialidade",
		"data_hora",
		"valor",
		"status",
		"observacoes",
	]
	list_filter = ["especialidade", "status"]
	search_fields = ["paciente_nome"]
