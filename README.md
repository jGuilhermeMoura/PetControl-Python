# PetControl

Sistema de gerenciamento para pet shops, desenvolvido em Python com Streamlit e PostgreSQL.

O PetControl centraliza operações administrativas, financeiras e comerciais de um pet shop em uma única aplicação.

## Funcionalidades

- **Dashboard:** visão geral das informações do negócio.
- **Agenda:** gerenciamento de agendamentos.
- **Atendimentos:** registro e acompanhamento dos serviços.
- **Financeiro:** controle de entradas e saídas.
- **Relatórios:** consulta e análise de informações financeiras.
- **Clientes:** cadastro e gerenciamento de clientes.
- **Animais:** cadastro e gerenciamento de animais.
- **Serviços:** gerenciamento de serviços e preços.
- **Planos:** gerenciamento de planos recorrentes e adicionais.

## Tecnologias utilizadas

- Python
- Streamlit
- PostgreSQL
- Psycopg 3
- Pandas
- Plotly
- Pillow
- Requests

## Estrutura do projeto

```text
petcontrol/
├── app.py
├── database/
├── integrations/
├── images/
├── modules/
├── repositories/
├── styles/
├── requirements.txt
└── README.md
```

## Como executar localmente

### 1. Clone o repositório

```bash
git clone URL_DO_REPOSITORIO
cd petcontrol
```

### 2. Crie um ambiente virtual

```bash
python -m venv venv
```

Ative o ambiente:

**Linux/macOS:**
```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure o PostgreSQL

Instale e inicie o PostgreSQL em sua máquina.

Crie um banco de dados e um usuário para o PetControl.

### 5. Configure as variáveis de ambiente

Crie uma cópia do arquivo `.streamlit/secrets.toml.example` com o nome `secrets.toml`.

Configure a conexão:

```toml
DATABASE_URL = "postgresql://usuario:senha@localhost:5432/petcontrol"
```

Substitua os valores pelos dados do seu PostgreSQL.

O arquivo `secrets.toml` é local e não deve ser enviado ao GitHub.

### 6. Inicialize o banco de dados

```bash
python -m database.initialize
```

Esse comando cria a estrutura necessária no PostgreSQL.

### 7. Execute a aplicação

```bash
streamlit run app.py
```

## Integração com a SumUp

O projeto mantém uma implementação de integração com a API da SumUp, demonstrando a possibilidade de conectar o sistema a serviços externos.

A integração não é necessária para executar a demonstração local do PetControl.

Para utilizar os recursos da API em uma configuração própria, são necessárias as credenciais:

- `SUMUP_API_KEY`
- `SUMUP_MERCHANT_CODE`

Essas credenciais devem ser configuradas por variáveis de ambiente ou pelo sistema de secrets do Streamlit. Nunca insira credenciais reais diretamente no código.

## Observações

- É necessário possuir um banco PostgreSQL configurado.
- A demonstração local começa com um banco próprio, sem conexão com os dados de produção.
- Os registros criados durante os testes pertencem ao banco local configurado pelo usuário.
- Nunca compartilhe arquivos de credenciais ou tokens.

## Sobre o projeto

Projeto independente desenvolvido para aplicar conhecimentos de Python, programação estruturada, integração com banco de dados, consultas SQL, desenvolvimento web e integração com APIs externas.