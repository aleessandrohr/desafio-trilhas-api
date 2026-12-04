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
