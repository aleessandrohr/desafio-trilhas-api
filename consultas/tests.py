from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Consulta


class ConsultaAPITestCase(APITestCase):
	"""Base com dados de exemplo e atalhos usados pelos testes."""

	def criar_consulta(self, **kwargs):
		dados = {
			"paciente_nome": "Maria Silva",
			"especialidade": Consulta.CARDIOLOGIA,
			"data_hora": timezone.now() + timedelta(days=1),
			"valor": 200.0,
		}
		dados.update(kwargs)
		return Consulta.objects.create(**dados)

	def payload(self, **kwargs):
		dados = {
			"paciente_nome": "João Souza",
			"especialidade": Consulta.PEDIATRIA,
			"data_hora": (timezone.now() + timedelta(days=2)).isoformat(),
			"valor": 150.0,
			"observacoes": "Primeira consulta",
		}
		dados.update(kwargs)
		return dados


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
		self.assertEqual(resposta.data["paciente_nome"], "Maria Silva")

	def test_put_substitui_e_retorna_200(self):
		consulta = self.criar_consulta()
		resposta = self.client.put(
			f"/api/consultas/{consulta.id}/", self.payload(), format="json"
		)
		self.assertEqual(resposta.status_code, status.HTTP_200_OK)
		consulta.refresh_from_db()
		self.assertEqual(consulta.paciente_nome, "João Souza")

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
		self.assertEqual(consulta.paciente_nome, "Maria Silva")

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
		self.criar_consulta(especialidade=Consulta.CARDIOLOGIA, data_hora=horario)
		dados = self.payload(
			especialidade=Consulta.CARDIOLOGIA,
			data_hora=horario.isoformat(),
		)
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("non_field_errors", resposta.data)

	def test_mesmo_horario_outra_especialidade_retorna_201(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(especialidade=Consulta.CARDIOLOGIA, data_hora=horario)
		dados = self.payload(
			especialidade=Consulta.PEDIATRIA,
			data_hora=horario.isoformat(),
		)
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

	def test_atualizar_para_horario_ocupado_retorna_400(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(especialidade=Consulta.CARDIOLOGIA, data_hora=horario)
		outra = self.criar_consulta(especialidade=Consulta.PEDIATRIA)
		resposta = self.client.patch(
			f"/api/consultas/{outra.id}/",
			{"especialidade": Consulta.CARDIOLOGIA, "data_hora": horario.isoformat()},
			format="json",
		)
		self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("non_field_errors", resposta.data)

	def test_mesmo_horario_com_anterior_cancelada_retorna_201(self):
		horario = timezone.now() + timedelta(days=3)
		self.criar_consulta(
			especialidade=Consulta.CARDIOLOGIA,
			data_hora=horario,
			status=Consulta.CANCELADA,
		)
		dados = self.payload(
			especialidade=Consulta.CARDIOLOGIA,
			data_hora=horario.isoformat(),
		)
		resposta = self.client.post("/api/consultas/", dados, format="json")
		self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)


class FiltroConsultaTests(ConsultaAPITestCase):
	def setUp(self):
		self.criar_consulta(paciente_nome="Maria Silva")
		self.criar_consulta(
			paciente_nome="Pedro Alves",
			especialidade=Consulta.ORTOPEDIA,
			status=Consulta.REALIZADA,
		)

	def test_filtro_por_especialidade(self):
		resposta = self.client.get("/api/consultas/?especialidade=ortopedia")
		self.assertEqual(len(resposta.data), 1)
		self.assertEqual(resposta.data[0]["paciente_nome"], "Pedro Alves")

	def test_filtro_por_status(self):
		resposta = self.client.get("/api/consultas/?status=realizada")
		self.assertEqual(len(resposta.data), 1)
		self.assertEqual(resposta.data[0]["paciente_nome"], "Pedro Alves")

	def test_filtro_por_paciente(self):
		resposta = self.client.get("/api/consultas/?paciente=maria")
		self.assertEqual(len(resposta.data), 1)
		self.assertEqual(resposta.data[0]["paciente_nome"], "Maria Silva")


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
		return [item["paciente_nome"] for item in resposta.data]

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
		resposta = self.client.get("/api/consultas/?ordering=paciente_nome")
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
		self.assertEqual(resposta.data, {"total_consultas": 2})
