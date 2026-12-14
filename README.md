## Grupo

**Tema:** Clínica Médica (consultas)
**Grupo:** 11

### Integrantes

- Alessandro Henrique Ramos
- Pytwer Nevison Carvalho Martins
- Jaime Victor Azevedo Carneiro Santos
- Luis Carlos Colins Soares
- Laertty Lima Bizerra

---

# Desafio Trilhas API — Clínica Médica

API REST desenvolvida com **Django** e **Django REST Framework** para o agendamento de consultas de uma clínica médica, gerenciada com **uv** e padronizada com **Ruff**. O sistema evita horários duplicados na mesma especialidade, valida datas passadas e valores inválidos, e permite filtrar, buscar, ordenar e cancelar consultas.

## Pré-requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker e Docker Compose
- No Ubuntu/Debian (para compilar o `mysqlclient`): `sudo apt install -y pkg-config default-libmysqlclient-dev`

---

## Como rodar o projeto

1. **Crie o arquivo de variáveis de ambiente:**
   ```bash
   cp .env.example .env
   ```

2. **Suba o banco MySQL no Docker e aguarde o `healthcheck` ficar `healthy`:**
   ```bash
   docker compose up -d --wait
   docker compose ps
   ```

3. **Instale as dependências:**
   ```bash
   uv sync
   ```

4. **Aplique as migrações do banco de dados:**
   ```bash
   uv run python manage.py migrate
   ```

   Opcionalmente, carregue os [dados de exemplo](#dados-de-exemplo-fixture).

5. **Crie um usuário admin:**
   ```bash
   uv run python manage.py createsuperuser
   ```

6. **Inicie o servidor de desenvolvimento:**
   ```bash
   uv run python manage.py runserver
   ```
   O servidor ficará disponível em `http://127.0.0.1:8000/`.

7. **Executar os testes:**
   ```bash
   uv run python manage.py test
   ```

> **Alternativa com `venv` e `pip`:** `cp .env.example .env && docker compose up -d --wait && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt && python manage.py migrate && python manage.py runserver`

---

## Testes automatizados

Os testes ficam em `consultas/tests.py` e usam um banco temporário no MySQL (`test_db_clinica`, sem alterar o banco principal).

```bash
uv run python manage.py test
```

O resultado esperado é `OK` ao final. Eles cobrem:

- CRUD completo (200, 201, 204) e erros 400, 404 e 405;
- validações do serializer (data no passado, valor menor ou igual a zero e horário duplicado na mesma especialidade);
- filtros por `especialidade`, `status` e `paciente`;
- busca (`?search=`) e ordenação (`?ordering=`);
- ação `cancelar` (200, 400, 404, 405 e 409);
- rota auxiliar `/api/consultas/resumo/` (total geral, por especialidade e por status);
- constraints do banco (`valor` e `valor_base` maiores que zero);
- inlines do admin e carga da fixture `dados_iniciais`.

Para rodar só uma parte:

```bash
uv run python manage.py test consultas.tests.CancelarConsultaTests
```

---

## Ação extra, busca e ordenação

### Endpoints

| Verbo | Rota | Descrição | Status |
|-------|------|-----------|--------|
| POST | `/api/consultas/{id}/cancelar/` | Cancela uma consulta agendada | 200, 400, 404, 405, 409 |
| GET | `/api/consultas/?search=<texto>` | Busca em `paciente__nome`, `medico__nome` e `observacoes` | 200 |
| GET | `/api/consultas/?ordering=<campo>` | Ordena a listagem (use `-` para ordem decrescente) | 200 |

Campos aceitos em `?ordering=`: `data_hora`, `valor`, `paciente__nome`, `medico__especialidade__nome` e `status`. Sem o parâmetro, a ordem padrão é `data_hora`.

`?search=` e `?ordering=` podem ser combinados entre si e com os filtros `especialidade`, `especialidade_id`, `status` e `paciente` e `paciente_id` e `medico_id`.
Exemplo: `GET /api/consultas/?search=maria&ordering=-valor&status=agendada`

### Regra de negócio do cancelamento

Só é possível cancelar consultas com status `agendada`:

- consulta agendada: vira `cancelada` e retorna **200**;
- consulta já cancelada: retorna **409** (conflito);
- consulta já realizada: retorna **400** (requisição inválida);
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

Resposta `400 Bad Request`:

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

## Dados de exemplo (fixture)

O arquivo `consultas/fixtures/dados_iniciais.json` traz dados fictícios das 4 tabelas: 3 especialidades, 4 médicos, 4 pacientes e 6 consultas. Com as migrations aplicadas, carregue com:

```bash
uv run python manage.py loaddata dados_iniciais
```

> **Atenção:** os registros têm `id` fixo (a partir de 1). Se já existirem registros com esses ids, eles serão sobrescritos. Use em um banco vazio.

---

## Backup e restauração do MySQL

Os comandos usam o container `mysql-clinica`, definido no `docker-compose.yml`, e as variáveis de ambiente que já existem dentro dele.

**Gerar o backup** em `backup.sql`:

```bash
docker exec mysql-clinica sh -c 'mysqldump -uroot -p$MYSQL_ROOT_PASSWORD --single-transaction --default-character-set=utf8mb4 $MYSQL_DATABASE > /tmp/backup.sql'
docker cp mysql-clinica:/tmp/backup.sql ./backup.sql
```

**Restaurar o backup:**

```bash
docker cp ./backup.sql mysql-clinica:/tmp/backup.sql
docker exec mysql-clinica sh -c 'mysql -uroot -p$MYSQL_ROOT_PASSWORD --default-character-set=utf8mb4 $MYSQL_DATABASE < /tmp/backup.sql'
```

**Conferir o resultado:**

```bash
docker exec mysql-clinica sh -c 'mysql -uroot -p$MYSQL_ROOT_PASSWORD $MYSQL_DATABASE -e "SELECT COUNT(*) FROM consultas_consulta"'
```

- `--single-transaction` gera uma cópia consistente sem bloquear as tabelas.
- O arquivo é gravado dentro do container e copiado com `docker cp` para evitar que o redirecionamento do PowerShell altere a codificação.
- A restauração apaga e recria as tabelas contidas no backup; os dados atuais delas são perdidos.
- O backup contém dados de pacientes. Por isso, `backup*.sql` está no `.gitignore`.

---

## Modelo de dados

Os models ficam em `consultas/models.py`. As migrations foram regeneradas do zero.

### Diagrama ER

```mermaid
erDiagram
    ESPECIALIDADE ||--o{ MEDICO : "possui"
    MEDICO ||--o{ CONSULTA : "atende"
    PACIENTE ||--o{ CONSULTA : "agenda"

    ESPECIALIDADE {
        bigint id PK
        varchar nome UK
        text descricao
        decimal valor_base "maior que 0"
        boolean ativa
    }
    MEDICO {
        bigint id PK
        varchar nome
        varchar crm UK
        varchar telefone
        boolean ativo
        bigint especialidade_id FK
    }
    PACIENTE {
        bigint id PK
        varchar nome
        varchar cpf UK
        date data_nascimento
        varchar telefone
    }
    CONSULTA {
        bigint id PK
        bigint paciente_id FK
        bigint medico_id FK
        datetime data_hora
        decimal valor "maior que 0"
        varchar status
        varchar observacoes
    }
```

### Relacionamentos e `on_delete`

| Relação | FK | `on_delete` | Motivo |
|---------|----|-------------|--------|
| `Medico` → `Especialidade` (N:1) | `especialidade_id` | `PROTECT` | Todo médico precisa de uma especialidade; excluí-la não pode apagar os médicos nem deixá-los sem vínculo. |
| `Consulta` → `Medico` (N:1) | `medico_id` | `PROTECT` | Preserva o histórico de atendimentos e a receita. Para um médico que saiu da clínica, use `ativo=False`. |
| `Consulta` → `Paciente` (N:1) | `paciente_id` | `PROTECT` | Preserva o histórico de consultas do paciente contra exclusões acidentais. |

`CASCADE` apagaria o histórico junto com o cadastro, e `SET_NULL` deixaria registros sem médico, paciente ou especialidade. Com `PROTECT`, a API responde `409 Conflict` ao tentar excluir um registro em uso.

### Especialidade

Representa uma especialidade médica da clínica. A ordem padrão das listagens é `nome`.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | `BigAutoField` (PK) | Identificador gerado automaticamente. |
| `nome` | `CharField` (máx. 60, único) | Nome da especialidade. |
| `descricao` | `TextField` | Descrição da especialidade. |
| `valor_base` | `DecimalField` (8, 2) | Valor base das consultas da especialidade; maior que zero. |
| `ativa` | `BooleanField` (padrão: `True`) | Indica se a especialidade está ativa. |

### Medico

Representa um médico da clínica. A ordem padrão das listagens é `nome`.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | `BigAutoField` (PK) | Identificador gerado automaticamente. |
| `nome` | `CharField` (máx. 120) | Nome do médico. |
| `crm` | `CharField` (máx. 15, único) | CRM do médico. |
| `telefone` | `CharField` (máx. 15) | Telefone de contato. |
| `ativo` | `BooleanField` (padrão: `True`) | Indica se o médico está ativo. |
| `especialidade` | FK → `Especialidade` | Especialidade do médico (`PROTECT`, `related_name="medicos"`). |

### Paciente

Representa um paciente da clínica. A ordem padrão das listagens é `nome`.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | `BigAutoField` (PK) | Identificador gerado automaticamente. |
| `nome` | `CharField` (máx. 120) | Nome do paciente. |
| `cpf` | `CharField` (máx. 11, único) | CPF com exatamente 11 dígitos. |
| `data_nascimento` | `DateField` | Data de nascimento. |
| `telefone` | `CharField` (máx. 15) | Telefone de contato. |

### Consulta

Representa o agendamento de uma consulta. A ordem padrão das listagens é `data_hora`.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | `BigAutoField` (PK) | Identificador gerado automaticamente. |
| `paciente` | FK → `Paciente` | Paciente da consulta (`PROTECT`, `related_name="consultas"`). |
| `medico` | FK → `Medico` | Médico da consulta (`PROTECT`, `related_name="consultas"`). |
| `data_hora` | `DateTimeField` | Data e hora da consulta. |
| `valor` | `DecimalField` (10, 2) | Valor da consulta; maior que zero. |
| `status` | `CharField` com choices | Situação da consulta; padrão: `agendada`. |
| `observacoes` | `CharField` (máx. 255) | Observações adicionais; opcional (`blank=True`). |

**Status possíveis:** `agendada` (padrão), `realizada`, `cancelada`.

### Constraints e índice

| Nome | Tabela | Regra | Motivo |
|------|--------|-------|--------|
| `especialidade_valor_base_positivo` | `Especialidade` | `CHECK (valor_base > 0)` | Garante a regra no banco, mesmo fora da API. |
| `consulta_valor_positivo` | `Consulta` | `CHECK (valor > 0)` | Garante a regra no banco, mesmo fora da API. |
| `consulta_data_status_idx` | `Consulta` | `INDEX (data_hora, status)` | Atende a ordenação padrão por `data_hora` e a checagem de conflito de horário, que busca um intervalo de `data_hora` e ignora as canceladas. |

> A migration `0002` falha se já houver registros com `valor` ou `valor_base` menor ou igual a zero. Corrija-os antes de rodar o `migrate`.

---

## Documentação completa dos endpoints

Base da API: `/api/`

| Verbo | Rota | Descrição | Status |
|-------|------|-----------|--------|
| `GET` | `/api/consultas/` | Lista todas as consultas. Aceita os filtros `especialidade`, `especialidade_id`, `status`, `paciente`, `paciente_id`, `medico_id`, `search` e `ordering`. | `200 OK` |
| `POST` | `/api/consultas/` | Cria uma nova consulta. | `201 Created`, `400 Bad Request` |
| `GET` | `/api/consultas/{id}/` | Exibe os dados de uma consulta específica. | `200 OK`, `404 Not Found` |
| `PUT` | `/api/consultas/{id}/` | Substitui todos os dados de uma consulta existente. | `200 OK`, `400 Bad Request`, `404 Not Found` |
| `PATCH` | `/api/consultas/{id}/` | Atualiza parcialmente uma consulta existente. | `200 OK`, `400 Bad Request`, `404 Not Found` |
| `DELETE` | `/api/consultas/{id}/` | Remove uma consulta existente. | `204 No Content`, `404 Not Found` |
| `POST` | `/api/consultas/{id}/cancelar/` | Cancela uma consulta agendada. | `200 OK`, `400 Bad Request`, `404 Not Found`, `409 Conflict` |
| `GET` | `/api/consultas/resumo/` | Retorna o total de consultas e os totais e valores por especialidade e por status. | `200 OK` |
| `DELETE` | `/api/especialidades/{id}/`, `/api/medicos/{id}/` e `/api/pacientes/{id}/` | Remove o registro. Se estiver em uso (médicos ou consultas vinculados), retorna `409` com mensagem personalizada. | `204 No Content`, `404 Not Found`, `409 Conflict` |

### Filtros

| Parâmetro | Exemplo | Descrição |
|-----------|---------|-----------|
| `especialidade` | `/api/consultas/?especialidade=ortopedia` | Filtra pela especialidade da consulta. |
| `status` | `/api/consultas/?status=realizada` | Filtra pelo status da consulta. |
| `paciente` | `/api/consultas/?paciente=maria` | Filtra pelo nome do paciente. |
| `paciente_id` | `/api/consultas/?paciente_id=1` | Filtra pelo ID do paciente. |
| `medico_id` | `/api/consultas/?medico_id=1` | Filtra pelo ID do médico. |
| `especialidade_id` | `/api/consultas/?especialidade_id=1` | Filtra pelo ID da especialidade do médico. |

Os filtros podem ser combinados na mesma requisição, por exemplo:

```http
GET /api/consultas/?especialidade=ortopedia&status=agendada
```

Nos filtros por ID, um valor que não seja número inteiro retorna 400 Bad Request.

### Exemplos do CRUD e resumo

**Criar consulta** - `POST /api/consultas/`

Requisição:

```json
{
  "paciente_nome": "Maria Silva",
  "especialidade": "cardiologia",
  "data_hora": "2026-12-10T14:30:00-03:00",
  "valor": 200.0,
  "observacoes": "Primeira consulta"
}
```

Resposta `201 Created`:

```json
{
  "id": 1,
  "paciente_nome": "Maria Silva",
  "especialidade": "cardiologia",
  "data_hora": "2026-12-10T14:30:00-03:00",
  "valor": 200.0,
  "status": "agendada",
  "observacoes": "Primeira consulta"
}
```

**Listar consultas** - `GET /api/consultas/`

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
    "observacoes": "Primeira consulta"
  }
]
```

**Detalhar consulta** - `GET /api/consultas/1/`

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente_nome": "Maria Silva",
  "especialidade": "cardiologia",
  "data_hora": "2026-12-10T14:30:00-03:00",
  "valor": 200.0,
  "status": "agendada",
  "observacoes": "Primeira consulta"
}
```

**Substituir consulta** - `PUT /api/consultas/1/`

Requisição:

```json
{
  "paciente_nome": "Maria Silva",
  "especialidade": "dermatologia",
  "data_hora": "2026-12-12T10:00:00-03:00",
  "valor": 250.0,
  "status": "agendada",
  "observacoes": "Horário remarcado"
}
```

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente_nome": "Maria Silva",
  "especialidade": "dermatologia",
  "data_hora": "2026-12-12T10:00:00-03:00",
  "valor": 250.0,
  "status": "agendada",
  "observacoes": "Horário remarcado"
}
```

**Atualizar parcialmente** - `PATCH /api/consultas/1/`

Requisição:

```json
{
  "valor": 300.0
}
```

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente_nome": "Maria Silva",
  "especialidade": "dermatologia",
  "data_hora": "2026-12-12T10:00:00-03:00",
  "valor": 300.0,
  "status": "agendada",
  "observacoes": "Horário remarcado"
}
```

**Remover consulta** - `DELETE /api/consultas/1/`

Resposta `204 No Content` (sem corpo).

**Resumo** - `GET /api/consultas/resumo/`

Resposta `200 OK`:

```json
{
  "total_consultas": 6,
  "por_especialidade": [
    { "especialidade": "Cardiologia", "total": 2, "receita": 550.0 },
    { "especialidade": "Ortopedia", "total": 2, "receita": 440.0 },
    { "especialidade": "Pediatria", "total": 2, "receita": 180.0 }
  ],
  "por_status": [
    { "status": "agendada", "total": 3, "valor_total": 700.0 },
    { "status": "cancelada", "total": 1, "valor_total": 180.0 },
    { "status": "realizada", "total": 2, "valor_total": 470.0 }
  ]
}
```

Em `por_especialidade`, `total` inclui todas as consultas, mas `receita` soma apenas as agendadas e realizadas. Em `por_status`, `valor_total` é a soma dos valores de cada status, inclusive das canceladas. Especialidades e status sem consultas não aparecem.
