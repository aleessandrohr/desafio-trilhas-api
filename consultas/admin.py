from django.contrib import admin

from consultas.models import Consulta, Especialidade, Medico, Paciente


class MedicoInline(admin.TabularInline):
	model = Medico
	extra = 0
	show_change_link = True


class ConsultaInline(admin.TabularInline):
	model = Consulta
	extra = 0
	show_change_link = True


@admin.register(Especialidade)
class EspecialidadeAdmin(admin.ModelAdmin):
	list_display = ["nome", "valor_base", "ativa"]
	list_filter = ["ativa"]
	search_fields = ["nome"]
	inlines = [MedicoInline]


@admin.register(Medico)
class MedicoAdmin(admin.ModelAdmin):
	list_display = ["nome", "crm", "telefone", "ativo", "especialidade"]
	list_filter = ["ativo", "especialidade"]
	search_fields = ["nome", "crm"]
	inlines = [ConsultaInline]


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
	list_display = ["nome", "cpf", "data_nascimento", "telefone"]
	list_filter = ["data_nascimento"]
	search_fields = ["nome", "cpf"]
	inlines = [ConsultaInline]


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
