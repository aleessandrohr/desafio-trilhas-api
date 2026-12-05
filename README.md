## Grupo

**Tema:** Clínica Médica (consultas)
**Grupo:** 11

### Integrantes

- Pytwer Nevison Carvalho Martins
- Jaime Victor Azevedo Carneiro Santos
- Luis Carlos Colins Soares
- Laertty Lima Bizerra

---

# Desafio Trilhas API — Clínica Médica

Estrutura inicial da API desenvolvida com **Django** e **Django REST Framework**, gerenciada com **uv** e padronizada com **Ruff**.

## Pré-requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

---

## Como rodar o projeto

1. **Crie o arquivo de variáveis de ambiente:**
   ```bash
   cp .env.example .env
   ```

2. **Instale as dependências:**
   ```bash
   uv sync
   ```

3. **Aplique as migrações do banco de dados:**
   ```bash
   uv run python manage.py migrate
   ```

4. **Crie um usuário admin:**
   ```bash
   uv run python manage.py createsuperuser
   ```

5. **Inicie o servidor de desenvolvimento:**
   ```bash
   uv run python manage.py runserver
   ```
   O servidor ficará disponível em `http://127.0.0.1:8000/`.

5. **Executar os testes:**
   ```bash
   uv run python manage.py test
   ```

---

## Testes automatizados

Os testes ficam em `consultas/tests.py` e usam um banco temporário (não alteram o `db.sqlite3`).

```bash
uv run python manage.py test
```

O resultado esperado é `OK` ao final. Eles cobrem:

- CRUD completo (200, 201, 204) e erros 400, 404 e 405;
- validações do serializer (data no passado e valor menor ou igual a zero);
- filtros por `especialidade`, `status` e `paciente`;
- busca (`?search=`) e ordenação (`?ordering=`);
- ação `cancelar` (200, 404, 405 e 409);
- rota auxiliar `/api/consultas/resumo/`.

Para rodar só uma parte:

```bash
uv run python manage.py test consultas.tests.CancelarConsultaTests
```

---

## Ação extra, busca e ordenação

### Endpoints

| Verbo | Rota | Descrição | Status |
|-------|------|-----------|--------|
| POST | `/api/consultas/{id}/cancelar/` | Cancela uma consulta agendada | 200, 404, 405, 409 |
| GET | `/api/consultas/?search=<texto>` | Busca em `paciente_nome` e `observacoes` | 200 |
| GET | `/api/consultas/?ordering=<campo>` | Ordena a listagem (use `-` para ordem decrescente) | 200 |

Campos aceitos em `?ordering=`: `data_hora`, `valor`, `paciente_nome`, `especialidade` e `status`. Sem o parâmetro, a ordem padrão é `data_hora`.

`?search=` e `?ordering=` podem ser combinados entre si e com os filtros `especialidade`, `status` e `paciente`.
Exemplo: `GET /api/consultas/?search=maria&ordering=-valor&status=agendada`

### Regra de negócio do cancelamento

Só é possível cancelar consultas com status `agendada`:

- consulta agendada: vira `cancelada` e retorna **200**;
- consulta já cancelada: retorna **409** (conflito);
- consulta já realizada: retorna **409** (conflito);
- id inexistente: retorna **404**;
- qualquer verbo diferente de POST: retorna **405**.

### Exemplos de requisição e resposta

**Cancelar consulta agendada** — `POST /api/consultas/1/cancelar/` (sem corpo)

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente_nome": "Maria Silva",
  "especialidade": "cardiologia",
  "data_hora": "2026-12-10T14:30:00-03:00",
  "valor": 200.0,
  "status": "cancelada",
  "observacoes": ""
}
```

**Cancelar consulta já cancelada** — `POST /api/consultas/1/cancelar/`

Resposta `409 Conflict`:

```json
{
  "detail": "Esta consulta já está cancelada."
}
```

**Cancelar consulta já realizada** — `POST /api/consultas/2/cancelar/`

Resposta `409 Conflict`:

```json
{
  "detail": "Não é possível cancelar uma consulta já realizada."
}
```

**Cancelar id inexistente** — `POST /api/consultas/9999/cancelar/`

Resposta `404 Not Found`:

```json
{
  "detail": "No Consulta matches the given query."
}
```

**Buscar por texto** — `GET /api/consultas/?search=maria`

Resposta `200 OK`:

```json
[
  {
    "id": 1,
    "paciente_nome": "Maria Silva",
    "especialidade": "cardiologia",
    "data_hora": "2026-12-10T14:30:00-03:00",
    "valor": 200.0,
    "status": "agendada",
    "observacoes": ""
  }
]
```

**Ordenar por valor (decrescente)** — `GET /api/consultas/?ordering=-valor`

Resposta `200 OK`: a lista completa, com a consulta de maior `valor` primeiro.

### Prints dos testes

![Cancelar consulta](docs/cancelar.png)
![Busca e ordenação](docs/search-ordering.png)
![Testes automatizados](docs/testes.png)

---

## Comandos úteis para o desenvolvimento

- **Verificar lint e ordenação de imports:**
  ```bash
  uv run ruff check .
  ```
- **Corrigir problemas automáticos de lint/imports:**
  ```bash
  uv run ruff check --fix .
  ```
- **Formatar o código:**
  ```bash
  uv run ruff format .
  ```
- **Adicionar nova dependência e atualizar o `requirements.txt`:**
  ```bash
  uv add <pacote>
  uv export --format requirements-txt --no-hashes --no-dev --no-emit-project -o requirements.txt
  ```

---

## Documentação completa dos endpoints

Base da API: `/api/`

| Verbo | Rota | Descrição | Status |
|-------|------|-----------|--------|
| `GET` | `/api/consultas/` | Lista todas as consultas. Aceita os filtros `especialidade`, `status`, `paciente`, `search` e `ordering`. | `200 OK` |
| `POST` | `/api/consultas/` | Cria uma nova consulta. | `201 Created`, `400 Bad Request` |
| `GET` | `/api/consultas/{id}/` | Exibe os dados de uma consulta específica. | `200 OK`, `404 Not Found` |
| `PUT` | `/api/consultas/{id}/` | Substitui todos os dados de uma consulta existente. | `200 OK`, `400 Bad Request`, `404 Not Found` |
| `PATCH` | `/api/consultas/{id}/` | Atualiza parcialmente uma consulta existente. | `200 OK`, `400 Bad Request`, `404 Not Found` |
| `DELETE` | `/api/consultas/{id}/` | Remove uma consulta existente. | `204 No Content`, `404 Not Found` |
| `POST` | `/api/consultas/{id}/cancelar/` | Cancela uma consulta agendada. | `200 OK`, `400 Bad Request`, `404 Not Found`, `409 Conflict` |
| `GET` | `/api/consultas/resumo/` | Retorna o número total de consultas cadastradas. | `200 OK` |

### Filtros

| Parâmetro | Exemplo | Descrição |
|-----------|---------|-----------|
| `especialidade` | `/api/consultas/?especialidade=ortopedia` | Filtra pela especialidade da consulta. |
| `status` | `/api/consultas/?status=realizada` | Filtra pelo status da consulta. |
| `paciente` | `/api/consultas/?paciente=maria` | Filtra pelo nome do paciente. |

Os filtros podem ser combinados na mesma requisição, por exemplo:

```http
GET /api/consultas/?especialidade=ortopedia&status=agendada
