# Desafio Trilhas API — Clínica Médica

API REST desenvolvida com **Django** e **Django REST Framework** para o agendamento de consultas de uma clínica médica, usando **MySQL 8.4** em Docker, gerenciada com **uv** e padronizada com **Ruff**. O sistema controla cadastros de especialidades, médicos, pacientes e consultas, evita conflitos de horário em uma janela de 30 minutos na mesma especialidade, valida datas passadas e valores inválidos, e oferece filtros, busca, ordenação, resumo agregado e cancelamento com regras de negócio.

## Grupo

**Tema:** Clínica Médica (`consultas`)  
**Grupo:** 11

### Integrantes e papéis

- **Alessandro Henrique Ramos** — Líder / Integrador (estrutura inicial com `uv` e `Ruff`, Docker Compose, MySQL, `.env`, revisão de PRs e documentação geral)
- **Jaime Victor Azevedo Carneiro Santos** — Modelagem (models `Especialidade`, `Medico`, `Paciente` e `Consulta`, migrations, Django Admin e documentação do modelo de dados)
- **Pytwer Nevison Carvalho Martins** — API (serializers, validações, viewsets, rotas e documentação de endpoints)
- **Laertty Lima Bizerra** — API / Filtros e integridade (filtros por relacionamento e texto, `select_related`, tratamento `409 Conflict` para `PROTECT` e documentação de filtros)
- **Luis Carlos Colins Soares** — Qualidade e extras (ação `cancelar`, busca e ordenação, agregações no `/resumo/`, constraints, inlines, fixture, prints, evidência no DBeaver e suíte de testes automatizados)

---

## Pré-requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker e Docker Compose *(utilizamos `mysql:8.4` no `docker-compose.yml` porque o Django 6.1 exige MySQL 8.4 ou superior)*
- No Ubuntu/Debian (para compilar o `mysqlclient`): `sudo apt install -y pkg-config default-libmysqlclient-dev`

---

## Como rodar o projeto

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/aleessandrohr/desafio-trilhas-api.git
   cd desafio-trilhas-api
   ```

2. **Crie o arquivo de variáveis de ambiente:**
   ```bash
   cp .env.example .env
   ```

3. **Suba o banco MySQL no Docker e aguarde o `healthcheck` ficar `healthy`:**
   ```bash
   docker compose up -d --wait
   docker compose ps
   ```

4. **Instale as dependências:**
   ```bash
   uv sync
   ```

5. **Aplique as migrações do banco de dados:**
   ```bash
   uv run python manage.py migrate
   ```

   Opcionalmente, carregue os [dados de exemplo](#dados-de-exemplo-fixture).

6. **Crie um usuário admin:**
   ```bash
   uv run python manage.py createsuperuser
   ```

7. **Inicie o servidor de desenvolvimento:**
   ```bash
   uv run python manage.py runserver
   ```
   O servidor ficará disponível em `http://127.0.0.1:8000/`.

8. **Execute os testes:**
   ```bash
   uv run python manage.py test
   ```

> **Alternativa com `venv` e `pip`:** `git clone https://github.com/aleessandrohr/desafio-trilhas-api.git && cd desafio-trilhas-api && cp .env.example .env && docker compose up -d --wait && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt && python manage.py migrate && python manage.py runserver`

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

### Evidência visual no DBeaver

A captura abaixo mostra as quatro tabelas do aplicativo no navegador do banco
e o diagrama ER gerado pelo DBeaver:

![Tabelas e diagrama ER no DBeaver](docs/dbeaver-tabelas-e-diagrama.png)

#### Prints individuais (Entrega 2)

**Tabela `consultas_especialidade`:**

![Especialidades no DBeaver](docs/dbeaver-especialidade.png)

**Tabela `consultas_medico`:**

![Médicos no DBeaver](docs/dbeaver-medico.png)

**Tabela `consultas_paciente`:**

![Pacientes no DBeaver](docs/dbeaver-paciente.png)

**Tabela `consultas_consulta`:**

![Consultas no DBeaver](docs/dbeaver-consulta.png)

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
| `GET` | `/api/consultas/` | Lista consultas; aceita filtros, busca e ordenação. | `200 OK` |
| `POST` | `/api/consultas/` | Cria uma consulta. | `201 Created`, `400 Bad Request` |
| `GET` | `/api/consultas/{id}/` | Exibe uma consulta. | `200 OK`, `404 Not Found` |
| `PUT` / `PATCH` | `/api/consultas/{id}/` | Substitui ou atualiza parcialmente uma consulta. | `200 OK`, `400 Bad Request`, `404 Not Found` |
| `DELETE` | `/api/consultas/{id}/` | Remove uma consulta. | `204 No Content`, `404 Not Found` |
| `POST` | `/api/consultas/{id}/cancelar/` | Cancela uma consulta agendada. | `200 OK`, `400 Bad Request`, `404 Not Found`, `405 Method Not Allowed`, `409 Conflict` |
| `GET` | `/api/consultas/resumo/` | Retorna o total de consultas e os totais e valores por especialidade e por status. | `200 OK`, `405 Method Not Allowed` |
| `GET`, `POST` | `/api/especialidades/` | Lista ou cadastra especialidades. | `200 OK`, `201 Created`, `400 Bad Request` |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/especialidades/{id}/` | Exibe, atualiza ou remove uma especialidade (`409` se houver médicos vinculados). | `200 OK`, `204 No Content`, `400 Bad Request`, `404 Not Found`, `409 Conflict` |
| `GET`, `POST` | `/api/medicos/` | Lista ou cadastra médicos. | `200 OK`, `201 Created`, `400 Bad Request` |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/medicos/{id}/` | Exibe, atualiza ou remove um médico (`409` se houver consultas vinculadas). | `200 OK`, `204 No Content`, `400 Bad Request`, `404 Not Found`, `409 Conflict` |
| `GET`, `POST` | `/api/pacientes/` | Lista ou cadastra pacientes. | `200 OK`, `201 Created`, `400 Bad Request` |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/pacientes/{id}/` | Exibe, atualiza ou remove um paciente (`409` se houver consultas vinculadas). | `200 OK`, `204 No Content`, `400 Bad Request`, `404 Not Found`, `409 Conflict` |

### Filtros

| Parâmetro | Exemplo | Descrição |
|-----------|---------|-----------|
| `especialidade` | `/api/consultas/?especialidade=Cardiologia` ou `?especialidade=1` | Filtra pelo nome da especialidade (sem diferenciar maiúsculas/minúsculas) ou pelo ID. |
| `especialidade_id` | `/api/consultas/?especialidade_id=1` | Filtra pelo ID da especialidade do médico. |
| `status` | `/api/consultas/?status=realizada` | Filtra pelo status da consulta. |
| `paciente` | `/api/consultas/?paciente=maria` ou `?paciente=1` | Filtra pelo nome parcial do paciente ou pelo ID. |
| `paciente_id` | `/api/consultas/?paciente_id=1` | Filtra pelo ID do paciente. |
| `medico` | `/api/consultas/?medico=joao` ou `?medico=1` | Filtra pelo nome parcial do médico ou pelo ID. |
| `medico_id` | `/api/consultas/?medico_id=1` | Filtra pelo ID do médico. |
| `search` | `/api/consultas/?search=maria` | Busca em nome de paciente, nome de médico e observações. |
| `ordering` | `/api/consultas/?ordering=-valor` | Ordena por campo; use `-` para ordem decrescente. |

Os filtros podem ser combinados. Os parâmetros `especialidade_id`,
`paciente_id` e `medico_id` devem ser números inteiros; um valor inválido
retorna `400 Bad Request`.

```http
GET /api/consultas/?especialidade=Cardiologia&paciente=maria&status=agendada&ordering=-data_hora
```

Campos aceitos em `ordering`: `data_hora`, `valor`, `paciente__nome`,
`medico__especialidade__nome` e `status`. A ordenação padrão é `data_hora`.

### Dados e validações

Os serializers recebem e retornam os campos abaixo. IDs são gerados pelo banco
e são somente leitura.

| Recurso | Campos graváveis | Validações específicas |
|---------|------------------|------------------------|
| Especialidade | `nome`, `descricao`, `valor_base`, `ativa` | `valor_base` precisa ser maior que zero. |
| Médico | `nome`, `crm`, `telefone`, `ativo`, `especialidade` | `especialidade` é o ID de uma especialidade existente e ativa. |
| Paciente | `nome`, `cpf`, `data_nascimento`, `telefone` | `cpf` precisa conter exatamente 11 dígitos numéricos. |
| Consulta | `paciente`, `medico`, `data_hora`, `valor`, `status`, `observacoes` | IDs de paciente e médico devem existir (médico e especialidade ativos); data futura e valor maior que zero. |

Quando o ID de paciente ou médico enviado para uma consulta não existe, a API
retorna `400 Bad Request` com uma mensagem em português.

Consultas de médicos da mesma especialidade precisam ter pelo menos 30 minutos
de intervalo. A regra ignora consultas canceladas e a própria consulta durante
uma atualização por `PUT` ou `PATCH`. Um conflito retorna `400 Bad Request`.

Especialidades com médicos vinculados, médicos com consultas vinculadas e
pacientes com consultas vinculadas não podem ser excluídos; a resposta é
`409 Conflict` com uma mensagem em português.

---

### Exemplos do CRUD e resumo

Cadastre primeiro uma especialidade, um médico associado a ela e um paciente.
Use os IDs retornados nas respostas para criar a consulta.

**Criar especialidade** - `POST /api/especialidades/`

Requisição:

```json
{
  "nome": "Cardiologia",
  "descricao": "Especialidade cardíaca",
  "valor_base": "250.00",
  "ativa": true
}
```

Resposta `201 Created`:

```json
{
  "id": 1,
  "nome": "Cardiologia",
  "descricao": "Especialidade cardíaca",
  "valor_base": "250.00",
  "ativa": true
}
```

**Criar médico** - `POST /api/medicos/`

Requisição:

```json
{
  "nome": "Dra. Ana Costa",
  "crm": "CRM-MA 1001",
  "telefone": "98999990001",
  "ativo": true,
  "especialidade": 1
}
```

Resposta `201 Created`:

```json
{
  "id": 1,
  "nome": "Dra. Ana Costa",
  "crm": "CRM-MA 1001",
  "telefone": "98999990001",
  "ativo": true,
  "especialidade": 1
}
```

**Criar paciente** - `POST /api/pacientes/`

Requisição:

```json
{
  "nome": "Maria Silva",
  "cpf": "12345678901",
  "data_nascimento": "1990-05-20",
  "telefone": "98999990002"
}
```

Resposta `201 Created`:

```json
{
  "id": 1,
  "nome": "Maria Silva",
  "cpf": "12345678901",
  "data_nascimento": "1990-05-20",
  "telefone": "98999990002"
}
```

**Criar consulta** - `POST /api/consultas/`

Requisição:

```json
{
  "paciente": 1,
  "medico": 1,
  "data_hora": "2026-12-28T14:30:00-03:00",
  "valor": "200.00",
  "observacoes": "Primeira consulta"
}
```

Resposta `201 Created`:

```json
{
  "id": 1,
  "paciente": 1,
  "medico": 1,
  "data_hora": "2026-12-28T14:30:00-03:00",
  "valor": "200.00",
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
    "paciente": 1,
    "medico": 1,
    "data_hora": "2026-12-28T14:30:00-03:00",
    "valor": "200.00",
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
  "paciente": 1,
  "medico": 1,
  "data_hora": "2026-12-28T14:30:00-03:00",
  "valor": "200.00",
  "status": "agendada",
  "observacoes": "Primeira consulta"
}
```

**Substituir consulta** - `PUT /api/consultas/1/`

Requisição:

```json
{
  "paciente": 1,
  "medico": 2,
  "data_hora": "2026-12-29T10:00:00-03:00",
  "valor": "250.00",
  "status": "agendada",
  "observacoes": "Horário remarcado"
}
```

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente": 1,
  "medico": 2,
  "data_hora": "2026-12-29T10:00:00-03:00",
  "valor": "250.00",
  "status": "agendada",
  "observacoes": "Horário remarcado"
}
```

**Atualizar parcialmente** - `PATCH /api/consultas/1/`

Requisição:

```json
{
  "valor": "300.00"
}
```

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente": 1,
  "medico": 2,
  "data_hora": "2026-12-29T10:00:00-03:00",
  "valor": "300.00",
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

---

### Exemplos de erros (validação, proteção e 404)

**Erro de validação (data no passado e valor inválido)** - `POST /api/consultas/`

Requisição:

```json
{
  "paciente": 1,
  "medico": 1,
  "data_hora": "2025-01-10T10:00:00-03:00",
  "valor": "0.00"
}
```

Resposta `400 Bad Request`:

```json
{
  "data_hora": [
    "A data e hora da consulta devem ser futuras."
  ],
  "valor": [
    "O valor da consulta deve ser maior que zero."
  ]
}
```

**Erro de conflito de horário (30 minutos na mesma especialidade)** - `POST /api/consultas/`

Resposta `400 Bad Request`:

```json
{
  "non_field_errors": [
    "Já existe uma consulta para esta especialidade em um intervalo de 30 minutos."
  ]
}
```

**Erro de chave estrangeira inexistente** - `POST /api/consultas/`

Resposta `400 Bad Request`:

```json
{
  "medico": [
    "Médico inexistente."
  ]
}
```

**Excluir registro em uso (PROTECT)** - `DELETE /api/medicos/1/`

Resposta `409 Conflict`:

```json
{
  "detail": "Não é possível excluir esse médico(a), pois tem consultas vinculadas a ele(a)."
}
```

---

## Ação extra, busca e ordenação

### Regra de negócio do cancelamento

Só é possível cancelar consultas com status `agendada` via `POST /api/consultas/{id}/cancelar/`:

- consulta agendada: vira `cancelada` e retorna **200**;
- consulta já cancelada: retorna **409** (conflito);
- consulta já realizada: retorna **400** (requisição inválida);
- id inexistente: retorna **404**;
- qualquer verbo diferente de POST: retorna **405**.

### Exemplos de requisição e resposta

**Cancelar consulta agendada** - `POST /api/consultas/1/cancelar/` (sem corpo)

Resposta `200 OK`:

```json
{
  "id": 1,
  "paciente": 1,
  "medico": 1,
  "data_hora": "2026-12-28T14:30:00-03:00",
  "valor": "200.00",
  "status": "cancelada",
  "observacoes": ""
}
```

**Cancelar consulta já cancelada** - `POST /api/consultas/1/cancelar/`

Resposta `409 Conflict`:

```json
{
  "detail": "Esta consulta já está cancelada."
}
```

**Cancelar consulta já realizada** - `POST /api/consultas/2/cancelar/`

Resposta `400 Bad Request`:

```json
{
  "detail": "Não é possível cancelar uma consulta já realizada."
}
```

**Cancelar id inexistente** - `POST /api/consultas/9999/cancelar/`

Resposta `404 Not Found`:

```json
{
  "detail": "No Consulta matches the given query."
}
```

**Buscar por texto** - `GET /api/consultas/?search=maria`

Resposta `200 OK`:

```json
[
  {
    "id": 1,
    "paciente": 1,
    "medico": 1,
    "data_hora": "2026-12-28T14:30:00-03:00",
    "valor": "200.00",
    "status": "agendada",
    "observacoes": ""
  }
]
```

**Ordenar por valor (decrescente)** - `GET /api/consultas/?ordering=-valor`

Resposta `200 OK`:

```json
[
  {
    "id": 4,
    "paciente": 4,
    "medico": 4,
    "data_hora": "2027-03-15T08:30:00-03:00",
    "valor": "300.00",
    "status": "agendada",
    "observacoes": ""
  },
  {
    "id": 1,
    "paciente": 1,
    "medico": 1,
    "data_hora": "2026-12-28T14:30:00-03:00",
    "valor": "200.00",
    "status": "agendada",
    "observacoes": "Primeira consulta"
  }
]
```

---

## Testes automatizados

Os testes ficam em `consultas/tests.py` e usam um banco temporário no MySQL (`test_db_clinica`, sem alterar o banco principal).

```bash
uv run python manage.py test
```

O resultado esperado é `OK` ao final. Eles cobrem:

- CRUD completo das 4 entidades (`200`, `201`, `204`) e erros `400`, `404`, `405` e `409`;
- validações dos serializers (data no passado, valor e `valor_base` menores ou iguais a zero, CPF com 11 dígitos, médico/especialidade inativos, FK inexistente e conflito de 30 minutos na mesma especialidade ignorando canceladas);
- filtros por `especialidade`, `status`, `paciente`, `medico` e `*_id`;
- busca (`?search=`) e ordenação (`?ordering=`);
- ação `cancelar` (`200`, `400`, `404`, `405` e `409`);
- exclusão protegida (`PROTECT` retornando `409 Conflict`);
- rota auxiliar `/api/consultas/resumo/` (total geral, por especialidade e por status);
- constraints do banco (`valor` e `valor_base` maiores que zero);
- inlines do admin e carga da fixture `dados_iniciais`.

Para rodar só uma parte:

```bash
uv run python manage.py test consultas.tests.CancelarConsultaTests
```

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
