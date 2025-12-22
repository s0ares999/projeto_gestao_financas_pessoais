# Gestor de Finanças Pessoais

Bem-vindo ao **Gestor de Finanças Pessoais**, uma aplicação web intuitiva desenvolvida para ajudar os utilizadores a controlar as suas receitas, despesas e subscrições de forma eficiente.

## 🚀 Funcionalidades Principais

A aplicação oferece um conjunto robusto de ferramentas para a gestão financeira:

- **Painel de Controlo (Dashboard)**:
  - Visão geral do saldo atual.
  - Resumo de total de receitas e despesas.
  - Gráficos visuais para análise de gastos por categoria.
- **Gestão de Transações**:
  - Adicionar, editar e eliminar receitas e despesas.
  - Categorização de movimentos (ex: Alimentação, Transporte, Salário).
  - Visualização de histórico com filtros.
- **Gestão de Subscrições Mensais**:
  - Controlo de pagamentos recorrentes (ex: Netflix, Spotify, Ginásio).
  - **Processamento Automático**: O sistema gera automaticamente a transação de despesa no dia do pagamento definido.
  - Gestão inteligente de datas (ajuste automático para meses mais curtos).
- **Relatórios Detalhados**:
  - Filtragem de movimentos por intervalo de datas.
  - Análise detalhada de para onde vai o seu dinheiro.
- **Autenticação Segura**:
  - Registo e Login de utilizadores.
  - Dados isolados por utilizador.

## 🛠️ Tecnologias Utilizadas

- **Backend**: Python, Flask
- **Frontend**: HTML5, CSS3, JavaScript
- **Base de Dados**: Sistema de armazenamento em ficheiros JSON (leve e portátil)

## 📦 Instalação e Configuração

Para executar este projeto localmente, siga os passos abaixo:

### Pré-requisitos

- **Python 3.10+** instalado (testado em 3.13).

### Passo a Passo

1. **Clonar o repositório**

  ```bash
  git clone https://github.com/s0ares999/projeto_gestao_financas_pessoais.git
  cd projeto_gestao_financas_pessoais
  ```

2. **Criar e ativar o ambiente virtual** (exemplo PowerShell no Windows)

  ```pwsh
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```

  macOS/Linux:

  ```bash
  python -m venv .venv
  source .venv/bin/activate
  ```

3. **Instalar dependências**

  ```bash
  pip install flask
  ```

4. **Executar a aplicação**

  ```bash
  python app.py
  ```

5. **Aceder à aplicação**

  Abra o navegador em `http://127.0.0.1:5000`.

## 📂 Estrutura do Projeto

- `app.py`: Ficheiro principal da aplicação Flask, contém as rotas e lógica.
- `models.py`: Definição das classes de domínio (Utilizador, Transação, Categoria, Subscrição, Serviço) com `to_dict/from_dict`.
- `repositories.py`: Repositórios responsáveis por persistência em JSON (Utilizador, Categoria, Transação, Subscrição, Serviço).
- `services.py`: Serviços de domínio (autenticação, categorias, transações, subscrições, dashboard, serviços) que encapsulam regras de negócio.
- `utils.py`: Funções auxiliares legadas para leitura e escrita nos ficheiros JSON.
- `data/`: Pasta onde os dados dos utilizadores são armazenados (JSON).
- `templates/`: Ficheiros HTML (Páginas da aplicação).
- `static/`: Ficheiros estáticos (CSS, imagens).

### 🧭 Nova Arquitetura Orientada a Objetos

- **Modelos (dataclasses)**: Entidades simples (`Utilizador`, `Categoria`, `Transacao`, `Subscricao`, `Servico`) com `to_dict/from_dict`, garantindo serialização consistente para JSON.
- **Repositórios**: Camada de acesso a dados em JSON isolada por agregado (`UserRepository`, `CategoriaRepository`, `TransacaoRepository`, `SubscricaoRepository`, `ServicoRepository`), permitindo trocar a persistência futuramente sem afetar regras de negócio.
- **Serviços**: Regras de negócio concentradas (`AuthService`, `CategoriaService`, `TransactionService`, `SubscricaoService`, `DashboardService`, `ServicoService`), incluindo cálculos de saldo, gráficos, processamento automático de subscrições e validações.
- **Rotas finas** (`app.py`): Apenas orquestram entrada/saída web, delegando a lógica para os serviços. Facilita testes e manutenção.
- **Persistência atual**: Ficheiros JSON em `data/`, mantidos por repositórios; formato de data ISO `YYYY-MM-DD` para segurança e comparações.
- **Formatação/UX**: Templates Jinja2 em `templates/` e estilos em `static/` consomem apenas DTOs simples vindos dos serviços.

### 🔀 Fluxo técnico resumido

1) Request chega a uma rota em `app.py` → 2) a rota chama um serviço (ex.: `TransactionService.criar`) → 3) o serviço valida/regras e persiste via repositório → 4) a rota envia para o template apenas dados serializados/prontos (dicts, strings, números). As camadas não se conhecem diretamente (UI não fala com repositório), reduzindo acoplamento.

### 📁 Organização rápida

- `models.py`: dataclasses de domínio e helpers de serialização.
- `repositories.py`: leitura/escrita JSON para cada agregado.
- `services.py`: regras de negócio e cálculos (saldo, gráficos, subs automáticas, auth, etc.).
- `app.py`: rotas Flask enxutas que apenas orquestram serviços.
- `data/`: armazenamento JSON (utilizadores, categorias, transações, subscrições, serviços).

## Organização da solução e decisões de arquitetura
- **Responsabilidades separadas**: modelo descreve dados; repositório persiste; serviço aplica regras; rota apenas orquestra. Menos acoplamento, mais clareza.
- **Evolução segura**: se a persistência mudar (ex.: JSON → base de dados), a alteração fica concentrada nos repositórios; serviços e rotas mantêm-se.
- **Testabilidade**: serviços podem ser exercitados com repositórios falsos/mocks, sem levantar o servidor web nem manipular ficheiros reais.
- **Coerência de domínio**: dataclasses centralizam formato (IDs, datas ISO), evitando divergências de serialização e facilitando validações.
- **Leitura/manutenção**: rotas finas deixam o fluxo explícito — entrada HTTP → serviço → repositório → resposta.

## Fluxo e uso em contexto real
- **Objetivo**: dar visão integrada das finanças pessoais (saldo, receitas, despesas, compromissos recorrentes) e apoiar decisão com relatórios.
- **Fluxo técnico**: request chega à rota → serviço aplica regra → repositório lê/grava → rota renderiza template com DTOs simples.
- **Cenários práticos**: organização mensal (renda, transporte, alimentação), acompanhamento de subscrições (Netflix, internet, renda) com lançamento automático, relatórios por categoria/intervalo para identificar onde cortar ou ajustar orçamento.

## Alinhamento com o enunciado da disciplina
- **Gestão de utilizadores**: registo, login, perfis (normal/administrador), atributos id/nome/email/password/perfil; sessão isola dados por utilizador.
- **Transações**: receitas e despesas com id, descrição, valor, data (ISO), categoria e tipo; validação básica de valor; cálculo de saldo e saldo acumulado.
- **Categorias**: criação/listagem/remoção; dicionário de categorias para exibição; categoria automática de subscrições.
- **Relatórios**: totais de receitas/despesas, saldo, filtro por intervalo de datas, percentagem por categoria, gráficos (Chart.js) e tabelas.
- **Persistência**: ficheiros JSON carregados no arranque e salvos após operações; repositórios isolam I/O.
- **Interface web**: gestão de transações (listar, adicionar, editar, apagar), subscrições, categorias (admin), dashboard e relatórios (tabelas/gráficos) em Flask + HTML/CSS + JS.
- **Tratamento básico de exceções**: fallback de datas, criação garantida da categoria de subscrições, validações simples de valor/tipo; (hash de password ainda por implementar).
- **Tecnologias sugeridas respeitadas**: Python + Flask; HTML/CSS/JS; Git/GitHub; VS Code; JSON para persistência.

## Benefícios práticos da arquitetura
- Mudanças localizadas (ex.: alterar cálculo de saldo ou lógica de subscrições só no serviço).
- Menos duplicação de lógica entre rotas; uma regra vive num único ponto.
- Debug direcionado (dados? repositório; regra? serviço; layout? template).
- Portabilidade futura (REST API ou DB) reaproveitando serviços.

## Limitações atuais
- Persistência em ficheiros JSON (sem transações/concorrência). Trocar para DB exigirá apenas nova implementação de repositórios.
- Passwords sem hash (a corrigir na camada de serviço/Auth).
- Sem testes automatizados; serviços são candidatos ideais para testes unitários.

## Próximos passos sugeridos
- Migrar persistência para base relacional ou NoSQL se houver necessidade de escalabilidade/concorRência.
- Adicionar hashing de passwords e validações de entrada.
- Criar suíte de testes (unit/integration) para serviços e rotas.
- Melhorar locking/concorRência se JSON for mantido.
- Paginação/exportação (CSV/Excel) nos relatórios.

## 👤 Autor

Desenvolvido por **Pedro Soares**.
**www.pedrosoares-portfolio.pt**
