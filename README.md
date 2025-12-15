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

- **Python 3.x** instalado.

### Passo a Passo

1.  **Clonar o Repositório**

    ```bash
    git clone https://github.com/s0ares999/projeto_gestao_financas_pessoais.git
    cd projeto_gestao_financas_pessoais
    ```

2.  **Criar um Ambiente Virtual (Opcional, mas recomendado)**

    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Instalar Dependências**
    O projeto necessita do framework Flask.

    ```bash
    pip install flask
    ```

4.  **Executar a Aplicação**

    ```bash
    python app.py
    ```

5.  **Aceder à Aplicação**
    Abra o seu navegador e visite: `http://127.0.0.1:5000`

## 📂 Estrutura do Projeto

- `app.py`: Ficheiro principal da aplicação Flask, contém as rotas e lógica.
- `models.py`: Definição das classes (Utilizador, Transação, Categoria).
- `utils.py`: Funções auxiliares para leitura e escrita nos ficheiros JSON.
- `data/`: Pasta onde os dados dos utilizadores são armazenados (JSON).
- `templates/`: Ficheiros HTML (Páginas da aplicação).
- `static/`: Ficheiros estáticos (CSS, imagens).

## 👤 Autor

Desenvolvido por **Pedro Soares**.
