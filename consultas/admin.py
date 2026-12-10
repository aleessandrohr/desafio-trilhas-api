from django.contrib import admin

from consultas.models import Consulta, Especialidade, Medico, Paciente


@admin.register(Especialidade)
class EspecialidadeAdmin(admin.ModelAdmin):
	list_display = ["nome", "valor_base", "ativa"]
	list_filter = ["ativa"]
	search_fields = ["nome"]


@admin.register(Medico)
class MedicoAdmin(admin.ModelAdmin):
	list_display = ["nome", "crm", "telefone", "ativo", "especialidade"]
	list_filter = ["ativo", "especialidade"]
	search_fields = ["nome", "crm"]


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
	list_display = ["nome", "cpf", "data_nascimento", "telefone"]
	list_filter = ["data_nascimento"]
	search_fields = ["nome", "cpf"]


@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
	list_display = [
		"paciente",
		"medico",
		"data_hora",
		"valor",
		"status",
		"observacoes",
	]
	list_filter = ["medico__especialidade", "status"]
	search_fields = ["paciente__nome", "medico__nome"]
