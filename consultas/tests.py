from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Consulta, Especialidade, Medico, Paciente


class ConsultaAPITestCase(APITestCase):
	"""Base com fábricas de relacionamentos para os testes da API."""

	contador = 0

	def relacionamentos(self, paciente_nome="Maria Silva", especialidade="Cardiologia"):
		type(self).contador += 1
		numero = type(self).contador
		especialidade_obj, _ = Especialidade.objects.get_or_create(
			nome=str(especialidade),
			defaults={"descricao": f"Especialidade {especialidade}", "valor_base": 200},
		)
		paciente = Paciente.objects.create(
			nome=paciente_nome,
			cpf=f"{numero:011d}",
			data_nascimento="1995-05-20",
			telefone="98999990000",
		)
		medico = Medico.objects.create(
			nome=f"Dr. Médico {numero}",
			crm=f"CRM{numero}",
			telefone="98988880000",
			especialidade=especialidade_obj,
		)
		return paciente, medico, especialidade_obj

	def criar_consulta(self, **kwargs):
		dados = {
			"paciente_nome": "Maria Silva",
			"especialidade": "Cardiologia",
			"data_hora": timezone.now() + timedelta(days=1),
			"valor": 200.0,
		}
		dados.update(kwargs)
		paciente_nome = dados.pop("paciente_nome", "Maria Silva")
		especialidade = dados.pop("especialidade", "Cardiologia")
		paciente, medico, _ = self.relacionamentos(paciente_nome, especialidade)
		medico_nome = dados.pop("medico_nome", None)
		if medico_nome:
			medico.nome = medico_nome
			medico.save(update_fields=["nome"])
		return Consulta.objects.create(paciente=paciente, medico=medico, **dados)

	def payload(self, **kwargs):
		dados = {
			"paciente_nome": "João Souza",
			"especialidade": "Pediatria",
			"data_hora": (timezone.now() + timedelta(days=2)).isoformat(),
			"valor": 150.0,
			"observacoes": "Primeira consulta",
		}
		dados.update(kwargs)
		paciente_nome = dados.pop("paciente_nome", "João Souza")
		especialidade = dados.pop("especialidade", "Pediatria")
		paciente, medico, _ = self.relacionamentos(paciente_nome, especialidade)
		dados["paciente"] = paciente.pk
		dados["medico"] = medico.pk
		return dados

	def nome_paciente(self, consulta_data):
		return Paciente.objects.get(pk=consulta_data["paciente"]).nome


class CrudConsultaTests(ConsultaAPITestCase):
	def test_listar_retorna_200(self):
		self.criar_consulta()
		resposta = self.client.get("/api/consultas/")
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual(len(resposta.data), 1)

	def test_criar_retorna_201(self):
		resposta = self.client.post("/api/consultas/", self.payload(), format="json")
		self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
		self.assertEqual(Consulta.objects.count(), 1)
		self.assertEqual(resposta.data["status"], Consulta.AGENDADA)

	def test_detalhar_retorna_200(self):
		consulta = self.criar_consulta()
		resposta = self.client.get(f"/api/consultas/{consulta.id}/")
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual(self.nome_paciente(resposta.data), "Maria Silva")

	def test_put_substitui_e_retorna_200(self):
		consulta = self.criar_consulta()
		resposta = self.client.put(
			f"/api/consultas/{consulta.id}/", self.payload(), format="json"
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		consulta.refresh_from_db()
		self.assertEqual(consulta.paciente.nome, "João Souza")

	def test_put_incompleto_retorna_400(self):
		consulta = self.criar_consulta()
		resposta = self.client.put(
			f"/api/consultas/{consulta.id}/",
			{"paciente_nome": "Só o nome"},
			format="json",
		)
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

	def test_patch_altera_parcialmente_e_retorna_200(self):
		consulta = self.criar_consulta()
		resposta = self.client.patch(
			f"/api/consultas/{consulta.id}/", {"valor": 300.0}, format="json"
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		consulta.refresh_from_db()
		self.assertEqual(consulta.valor, 300.0)
		self.assertEqual(consulta.paciente.nome, "Maria Silva")

	def test_delete_retorna_204(self):
		consulta = self.criar_consulta()
		resposta = self.client.delete(f"/api/consultas/{consulta.id}/")
		self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
		self.assertFalse(Consulta.objects.filter(id=consulta.id).exists())

	def test_id_inexistente_retorna_404(self):
		resposta = self.client.get("/api/consultas/9999/")
		self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

	def test_verbo_nao_permitido_retorna_405(self):
		resposta = self.client.delete("/api/consultas/")
		self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class ValidacaoConsultaTests(ConsultaAPITestCase):
	def test_data_passada_retorna_400(self):
		dados = self.payload(data_hora=(timezone.now() - timedelta(days=1)).isoformat())
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("data_hora", resposta.data)

	def test_valor_zero_ou_negativo_retorna_400(self):
		for valor in (0, -10):
			with self.subTest(valor=valor):
				resposta = self.client.post(
					"/api/consultas/", self.payload(valor=valor), format="json"
				)
				self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
				self.assertIn("valor", resposta.data)

	def test_horario_duplicado_mesma_especialidade_retorna_400(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(especialidade="Cardiologia", data_hora=horario)
		dados = self.payload(
			especialidade="Cardiologia",
			data_hora=horario.isoformat(),
		)
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("non_field_errors", resposta.data)

	def test_mesmo_horario_outra_especialidade_retorna_201(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(especialidade="Cardiologia", data_hora=horario)
		dados = self.payload(
			especialidade="Pediatria",
			data_hora=horario.isoformat(),
		)
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

	def test_atualizar_para_horario_ocupado_retorna_400(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(especialidade="Cardiologia", data_hora=horario)
		outra = self.criar_consulta(especialidade="Pediatria")
		resposta = self.client.patch(
			f"/api/consultas/{outra.id}/",
			{
				"medico": Medico.objects.get(especialidade__nome="Cardiologia").pk,
				"data_hora": horario.isoformat(),
			},
			format="json",
		)
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("non_field_errors", resposta.data)

	def test_mesmo_horario_com_anterior_cancelada_retorna_201(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(
			especialidade="Cardiologia",
			data_hora=horario,
			status=Consulta.CANCELADA,
		)
		dados = self.payload(
			especialidade="Cardiologia",
			data_hora=horario.isoformat(),
		)
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

	def test_editar_consulta_cancelada_com_horario_reutilizado_retorna_200(self):
		horario = timezone.now() + timedelta(days=3)
		cancelada = self.criar_consulta(
			especialidade="Cardiologia",
			data_hora=horario,
			status=Consulta.CANCELADA,
		)
		self.criar_consulta(especialidade="Cardiologia", data_hora=horario)
		resposta = self.client.patch(
			f"/api/consultas/{cancelada.id}/",
			{"observacoes": "Paciente remarcou"},
			format="json",
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)

	def test_intervalo_30_minutos_mesma_especialidade(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(especialidade="Cardiologia", data_hora=horario)

		conflito = self.client.post(
			"/api/consultas/",
			self.payload(
				especialidade="Cardiologia",
				data_hora=(horario + timedelta(minutes=15)).isoformat(),
			),
			format="json",
		)
		self.assertEqual(conflito.status_code, status.HTTP_400_BAD_REQUEST)

		livre = self.client.post(
			"/api/consultas/",
			self.payload(
				especialidade="Cardiologia",
				data_hora=(horario + timedelta(minutes=30)).isoformat(),
			),
			format="json",
		)
		self.assertEqual(livre.status_code, status.HTTP_201_CREATED)


class FiltroConsultaTests(ConsultaAPITestCase):
	def setUp(self):
		self.criar_consulta(paciente_nome="Maria Silva")
		self.criar_consulta(
			paciente_nome="Pedro Alves",
			especialidade="Ortopedia",
			status=Consulta.REALIZADA,
		)

	def test_filtro_por_especialidade(self):
		resposta = self.client.get("/api/consultas/?especialidade=ortopedia")
		self.assertEqual(len(resposta.data), 1)
		self.assertEqual(self.nome_paciente(resposta.data[0]), "Pedro Alves")

	def test_filtro_por_status(self):
		resposta = self.client.get("/api/consultas/?status=realizada")
		self.assertEqual(len(resposta.data), 1)
		self.assertEqual(self.nome_paciente(resposta.data[0]), "Pedro Alves")

	def test_filtro_por_paciente(self):
		resposta = self.client.get("/api/consultas/?paciente=maria")
		self.assertEqual(len(resposta.data), 1)
		self.assertEqual(self.nome_paciente(resposta.data[0]), "Maria Silva")

	def test_filtro_com_caractere_numerico_unicode_nao_gera_500(self):
		for param in ("especialidade", "paciente", "medico"):
			with self.subTest(param=param):
				resposta = self.client.get(f"/api/consultas/?{param}=²")
				self.assertEqual(resposta.status_code, status.HTTP_200_OK)


class BuscaEOrdenacaoTests(ConsultaAPITestCase):
	def setUp(self):
		self.criar_consulta(paciente_nome="Maria Silva", valor=300.0)
		self.criar_consulta(
			paciente_nome="Pedro Alves",
			valor=100.0,
			observacoes="Retorno de exame",
		)
		self.criar_consulta(paciente_nome="Ana Costa", valor=200.0)

	def nomes(self, resposta):
		return [self.nome_paciente(item) for item in resposta.data]

	def test_search_por_nome(self):
		resposta = self.client.get("/api/consultas/?search=maria")
		self.assertEqual(self.nomes(resposta), ["Maria Silva"])

	def test_search_por_observacoes(self):
		resposta = self.client.get("/api/consultas/?search=exame")
		self.assertEqual(self.nomes(resposta), ["Pedro Alves"])

	def test_search_sem_resultado_retorna_lista_vazia(self):
		resposta = self.client.get("/api/consultas/?search=inexistente")
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual(resposta.data, [])

	def test_ordering_crescente_por_valor(self):
		resposta = self.client.get("/api/consultas/?ordering=valor")
		self.assertEqual(
			self.nomes(resposta), ["Pedro Alves", "Ana Costa", "Maria Silva"]
		)

	def test_ordering_decrescente_por_valor(self):
		resposta = self.client.get("/api/consultas/?ordering=-valor")
		self.assertEqual(
			self.nomes(resposta), ["Maria Silva", "Ana Costa", "Pedro Alves"]
		)

	def test_ordering_por_nome(self):
		resposta = self.client.get("/api/consultas/?ordering=paciente__nome")
		self.assertEqual(
			self.nomes(resposta), ["Ana Costa", "Maria Silva", "Pedro Alves"]
		)

	def test_search_e_ordering_combinados(self):
		resposta = self.client.get("/api/consultas/?search=a&ordering=-valor")
		self.assertEqual(
			self.nomes(resposta), ["Maria Silva", "Ana Costa", "Pedro Alves"]
		)


class CancelarConsultaTests(ConsultaAPITestCase):
	def test_cancelar_consulta_agendada_retorna_200(self):
		consulta = self.criar_consulta()
		resposta = self.client.post(f"/api/consultas/{consulta.id}/cancelar/")
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual(resposta.data["status"], Consulta.CANCELADA)
		consulta.refresh_from_db()
		self.assertEqual(consulta.status, Consulta.CANCELADA)

	def test_cancelar_consulta_ja_cancelada_retorna_409(self):
		consulta = self.criar_consulta(status=Consulta.CANCELADA)
		resposta = self.client.post(f"/api/consultas/{consulta.id}/cancelar/")
		self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
		self.assertIn("detail", resposta.data)

	def test_cancelar_consulta_realizada_retorna_400(self):
		consulta = self.criar_consulta(status=Consulta.REALIZADA)
		resposta = self.client.post(f"/api/consultas/{consulta.id}/cancelar/")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		consulta.refresh_from_db()
		self.assertEqual(consulta.status, Consulta.REALIZADA)

	def test_cancelar_id_inexistente_retorna_404(self):
		resposta = self.client.post("/api/consultas/9999/cancelar/")
		self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

	def test_cancelar_com_get_retorna_405(self):
		consulta = self.criar_consulta()
		resposta = self.client.get(f"/api/consultas/{consulta.id}/cancelar/")
		self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class ResumoConsultaTests(ConsultaAPITestCase):
	def test_resumo_retorna_total(self):
		self.criar_consulta()
		self.criar_consulta(paciente_nome="Outro")
		resposta = self.client.get("/api/consultas/resumo/")
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual(resposta.data["total_consultas"], 2)

	def test_resumo_sem_consultas_retorna_listas_vazias(self):
		resposta = self.client.get("/api/consultas/resumo/")
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual(
			resposta.data,
			{"total_consultas": 0, "por_especialidade": [], "por_status": []},
		)

	def test_resumo_agrupa_por_especialidade_sem_receita_de_canceladas(self):
		self.criar_consulta(valor=200)
		self.criar_consulta(valor=150.50, status=Consulta.REALIZADA)
		self.criar_consulta(valor=999, status=Consulta.CANCELADA)
		self.criar_consulta(
			especialidade="Ortopedia", valor=300, status=Consulta.CANCELADA
		)
		resposta = self.client.get("/api/consultas/resumo/")
		self.assertEqual(
			resposta.data["por_especialidade"],
			[
				{
					"especialidade": "Cardiologia",
					"total": 3,
					"receita": Decimal("350.50"),
				},
				{"especialidade": "Ortopedia", "total": 1, "receita": Decimal("0")},
			],
		)

	def test_resumo_agrupa_por_status(self):
		self.criar_consulta(valor=200)
		self.criar_consulta(especialidade="Ortopedia", valor=100)
		self.criar_consulta(valor=300, status=Consulta.REALIZADA)
		resposta = self.client.get("/api/consultas/resumo/")
		self.assertEqual(
			resposta.data["por_status"],
			[
				{
					"status": Consulta.AGENDADA,
					"total": 2,
					"valor_total": Decimal("300"),
				},
				{
					"status": Consulta.REALIZADA,
					"total": 1,
					"valor_total": Decimal("300"),
				},
			],
		)


class CrudCadastrosTests(ConsultaAPITestCase):
	def test_crud_especialidades(self):
		criado = self.client.post(
			"/api/especialidades/",
			{"nome": "Dermatologia", "descricao": "Pele", "valor_base": "180.00"},
			format="json",
		)
		self.assertEqual(criado.status_code, status.HTTP_201_CREATED)
		pk = criado.data["id"]
		self.assertEqual(self.client.get("/api/especialidades/").status_code, 200)
		self.assertEqual(self.client.get(f"/api/especialidades/{pk}/").status_code, 200)
		atualizado = self.client.patch(
			f"/api/especialidades/{pk}/", {"descricao": "Pele e cabelos"}, format="json"
		)
		self.assertEqual(atualizado.status_code, status.HTTP_200_OK)
		excluido = self.client.delete(f"/api/especialidades/{pk}/")
		self.assertEqual(excluido.status_code, status.HTTP_204_NO_CONTENT)

	def test_crud_medicos(self):
		especialidade = Especialidade.objects.create(
			nome="Neurologia", descricao="Sistema nervoso", valor_base=250
		)
		dados = {
			"nome": "Dra. Ana",
			"crm": "CRM123",
			"telefone": "98999990000",
			"especialidade": especialidade.pk,
		}
		criado = self.client.post("/api/medicos/", dados, format="json")
		self.assertEqual(criado.status_code, status.HTTP_201_CREATED)
		pk = criado.data["id"]
		self.assertEqual(self.client.get("/api/medicos/").status_code, 200)
		self.assertEqual(self.client.get(f"/api/medicos/{pk}/").status_code, 200)
		atualizado = self.client.patch(
			f"/api/medicos/{pk}/", {"nome": "Dra. Ana Atualizada"}, format="json"
		)
		self.assertEqual(atualizado.status_code, status.HTTP_200_OK)
		self.assertEqual(
			self.client.delete(f"/api/medicos/{pk}/").status_code,
			status.HTTP_204_NO_CONTENT,
		)

	def test_crud_pacientes(self):
		dados = {
			"nome": "Carlos Silva",
			"cpf": "12345678901",
			"data_nascimento": "1990-01-10",
			"telefone": "98999990000",
		}
		criado = self.client.post("/api/pacientes/", dados, format="json")
		self.assertEqual(criado.status_code, status.HTTP_201_CREATED)
		pk = criado.data["id"]
		self.assertEqual(self.client.get("/api/pacientes/").status_code, 200)
		self.assertEqual(self.client.get(f"/api/pacientes/{pk}/").status_code, 200)
		atualizado = self.client.patch(
			f"/api/pacientes/{pk}/", {"nome": "Carlos Atualizado"}, format="json"
		)
		self.assertEqual(atualizado.status_code, status.HTTP_200_OK)
		self.assertEqual(
			self.client.delete(f"/api/pacientes/{pk}/").status_code,
			status.HTTP_204_NO_CONTENT,
		)

	def test_unique_especialidade_retorna_400(self):
		dados = {"nome": "Cardiologia", "descricao": "Coração", "valor_base": "200.00"}
		self.assertEqual(
			self.client.post("/api/especialidades/", dados, format="json").status_code,
			status.HTTP_201_CREATED,
		)
		self.assertEqual(
			self.client.post("/api/especialidades/", dados, format="json").status_code,
			status.HTTP_400_BAD_REQUEST,
		)

	def test_unique_crm_retorna_400(self):
		especialidade = Especialidade.objects.create(
			nome="Oftalmologia", descricao="Olhos", valor_base=200
		)
		dados = {
			"nome": "Médico",
			"crm": "CRM777",
			"telefone": "98999990000",
			"especialidade": especialidade.pk,
		}
		self.assertEqual(
			self.client.post("/api/medicos/", dados, format="json").status_code,
			status.HTTP_201_CREATED,
		)
		self.assertEqual(
			self.client.post("/api/medicos/", dados, format="json").status_code,
			status.HTTP_400_BAD_REQUEST,
		)

	def test_unique_cpf_retorna_400(self):
		dados = {
			"nome": "Paciente",
			"cpf": "12345678901",
			"data_nascimento": "1990-01-10",
			"telefone": "98999990000",
		}
		self.assertEqual(
			self.client.post("/api/pacientes/", dados, format="json").status_code,
			status.HTTP_201_CREATED,
		)
		self.assertEqual(
			self.client.post("/api/pacientes/", dados, format="json").status_code,
			status.HTTP_400_BAD_REQUEST,
		)

	def test_cpf_invalido_retorna_400(self):
		dados = {
			"nome": "Paciente",
			"cpf": "123ABC",
			"data_nascimento": "1990-01-10",
			"telefone": "98999990000",
		}
		resposta = self.client.post("/api/pacientes/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("cpf", resposta.data)

	def test_valor_base_zero_ou_negativo_retorna_400(self):
		for valor in ("0", "-10"):
			with self.subTest(valor=valor):
				resposta = self.client.post(
					"/api/especialidades/",
					{
						"nome": f"Especialidade {valor}",
						"descricao": "Teste",
						"valor_base": valor,
					},
					format="json",
				)
				self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
				self.assertIn("valor_base", resposta.data)

	def test_fk_inexistente_em_consulta_retorna_400(self):
		for campo in ("paciente", "medico"):
			with self.subTest(campo=campo):
				dados = self.payload()
				dados[campo] = 999999
				resposta = self.client.post("/api/consultas/", dados, format="json")
				self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
				self.assertIn(campo, resposta.data)

	def test_vincular_medico_a_especialidade_inativa_retorna_400(self):
		especialidade = Especialidade.objects.create(
			nome="Oftalmologia",
			descricao="Olhos",
			valor_base="200.00",
			ativa=False,
		)
		resposta = self.client.post(
			"/api/medicos/",
			{
				"nome": "Dr. Inativo",
				"crm": "CRM-MA 9901",
				"telefone": "98999990001",
				"especialidade": especialidade.pk,
			},
			format="json",
		)
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("especialidade", resposta.data)

	def test_agendar_consulta_com_medico_inativo_retorna_400(self):
		_, medico, _ = self.relacionamentos(especialidade="Cardiologia")
		medico.ativo = False
		medico.save(update_fields=["ativo"])
		dados = self.payload()
		dados["medico"] = medico.pk
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("medico", resposta.data)

	def test_agendar_consulta_com_especialidade_inativa_retorna_400(self):
		_, medico, especialidade = self.relacionamentos(especialidade="Dermatologia")
		especialidade.ativa = False
		especialidade.save(update_fields=["ativa"])
		dados = self.payload()
		dados["medico"] = medico.pk
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("medico", resposta.data)


class FiltrosPorChaveEstrangeiraTests(ConsultaAPITestCase):
	def setUp(self):
		self.consulta_a = self.criar_consulta(
			paciente_nome="Paciente A", especialidade="Cardiologia"
		)
		self.consulta_b = self.criar_consulta(
			paciente_nome="Paciente B", especialidade="Ortopedia"
		)

	def test_filtro_por_id_paciente(self):
		resposta = self.client.get(
			f"/api/consultas/?paciente={self.consulta_a.paciente_id}"
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual([item["id"] for item in resposta.data], [self.consulta_a.pk])

	def test_filtro_por_id_medico(self):
		resposta = self.client.get(
			f"/api/consultas/?medico={self.consulta_b.medico_id}"
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual([item["id"] for item in resposta.data], [self.consulta_b.pk])

	def test_filtro_por_id_especialidade(self):
		resposta = self.client.get(
			f"/api/consultas/?especialidade={self.consulta_a.medico.especialidade_id}"
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		self.assertEqual([item["id"] for item in resposta.data], [self.consulta_a.pk])


class ExclusaoProtegidaTests(ConsultaAPITestCase):
	def test_nao_exclui_especialidade_com_medico_vinculado(self):
		consulta = self.criar_consulta()
		resposta = self.client.delete(
			f"/api/especialidades/{consulta.medico.especialidade_id}/"
		)
		self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

	def test_nao_exclui_medico_com_consulta_vinculada(self):
		consulta = self.criar_consulta()
		resposta = self.client.delete(f"/api/medicos/{consulta.medico_id}/")
		self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

	def test_nao_exclui_paciente_com_consulta_vinculada(self):
		consulta = self.criar_consulta()
		resposta = self.client.delete(f"/api/pacientes/{consulta.paciente_id}/")
		self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)


class ConstraintsTests(ConsultaAPITestCase):
	def test_banco_rejeita_valor_zero_ou_negativo(self):
		consulta = self.criar_consulta()
		for valor in (0, -10):
			with self.subTest(valor=valor):
				with self.assertRaises(IntegrityError), transaction.atomic():
					Consulta.objects.filter(pk=consulta.pk).update(valor=valor)

	def test_banco_rejeita_valor_base_zero_ou_negativo(self):
		for valor in (0, -10):
			with self.subTest(valor=valor):
				with self.assertRaises(IntegrityError), transaction.atomic():
					Especialidade.objects.create(
						nome="Neurologia",
						descricao="Sistema nervoso",
						valor_base=valor,
					)


class AdminInlinesTests(ConsultaAPITestCase):
	def setUp(self):
		self.client.force_login(
			get_user_model().objects.create_superuser("admin", password="admin")
		)
		self.consulta = self.criar_consulta()

	def test_telas_de_edicao_exibem_inlines(self):
		medico = self.consulta.medico
		casos = (
			("especialidade", medico.especialidade_id, "medicos-0-id"),
			("medico", medico.pk, "consultas-0-id"),
			("paciente", self.consulta.paciente_id, "consultas-0-id"),
		)
		for model, pk, campo in casos:
			with self.subTest(model=model):
				resposta = self.client.get(
					reverse(f"admin:consultas_{model}_change", args=[pk])
				)
				self.assertEqual(resposta.status_code, status.HTTP_200_OK)
				self.assertContains(resposta, f'name="{campo}"')


class FixtureDadosIniciaisTests(APITestCase):
	fixtures = ["dados_iniciais"]

	def test_fixture_carrega_as_quatro_tabelas(self):
		self.assertEqual(Especialidade.objects.count(), 3)
		self.assertEqual(Medico.objects.count(), 4)
		self.assertEqual(Paciente.objects.count(), 4)
		self.assertEqual(Consulta.objects.count(), 6)
