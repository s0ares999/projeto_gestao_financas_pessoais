"""Aplicação Flask para gestão de finanças pessoais (rotas e integração de serviços)."""

from flask import Flask, render_template, request, redirect, session
from datetime import datetime, timedelta

from repositories import (
    UserRepository,
    CategoriaRepository,
    TransacaoRepository,
    SubscricaoRepository,
    ServicoRepository,
)
from services import (
    AuthService,
    CategoriaService,
    TransactionService,
    SubscricaoService,
    ServicoService,
    DashboardService,
)

# Cria instância da aplicação Flask
app = Flask(__name__)
# Define chave secreta para criptografar sessões
app.secret_key = "chave_secreta"

# -------------------- Inicialização OO -------------------- #

# Instancia repositórios apontando para ficheiros JSON específicos
user_repo = UserRepository("data/utilizadores.json")
categoria_repo = CategoriaRepository("data/categorias.json")
transacao_repo = TransacaoRepository("data/transacoes.json")
sub_repo = SubscricaoRepository("data/subscricoes.json")
servico_repo = ServicoRepository("data/servicos.json")

# Instancia serviços injetando as dependências necessárias
categoria_service = CategoriaService(categoria_repo)
trans_service = TransactionService(transacao_repo, categoria_service)
auth_service = AuthService(user_repo)
sub_service = SubscricaoService(sub_repo, transacao_repo, categoria_service)
servico_service = ServicoService(servico_repo)
dashboard_service = DashboardService(trans_service, categoria_service)

# -------- Rotas -------- #

@app.route("/")
def index():
    """Página inicial com acesso a login/registro."""
    # Renderiza template da página inicial
    return render_template("index.html")

# -------------------- Registro/Login -------------------- #

@app.route("/register", methods=["GET", "POST"])
def register():
    """Registo de novo utilizador e criação de sessão."""
    # Verifica se é submissão do formulário
    if request.method == "POST":
        # Extrai dados do formulário
        nome = request.form["nome"]
        email = request.form["email"]
        password = request.form["password"]
        # Regista o utilizador via serviço
        user = auth_service.register(nome, email, password)
        # Cria sessão para o utilizador recém-registado
        session["user_id"] = user.id
        session["perfil"] = user.perfil
        session["nome"] = user.nome
        # Redireciona para o dashboard
        return redirect("/dashboard")
    # Se for GET, mostra o formulário de registro
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    """Autenticação de utilizador existente; cria sessão em caso de sucesso."""
    # Verifica se é submissão do formulário
    if request.method == "POST":
        # Extrai credenciais do formulário
        email = request.form["email"]
        password = request.form["password"]
        # Tenta autenticar via serviço
        user = auth_service.login(email, password)
        # Se autenticação bem-sucedida
        if user:
            # Cria sessão para o utilizador
            session["user_id"] = user.id
            session["perfil"] = user.perfil
            session["nome"] = user.nome
            # Redireciona para dashboard
            return redirect("/dashboard")
        # Se falhou, prepara mensagem de erro
        error = "Email ou palavra-passe incorretos."
        # Renderiza login novamente com mensagem de erro
        return render_template("login.html", error=error)
    
    # Se for GET, mostra formulário de login
    return render_template("login.html")

@app.route("/logout")
def logout():
    """Limpa sessão atual e retorna à página inicial."""
    # Remove todos os dados da sessão
    session.clear()
    # Redireciona para página inicial
    return redirect("/")

# -------------------- Dashboard -------------------- #

def format_euro(value):
    """Helper function to format values in euros"""
    # Formata número com separadores e símbolo do euro
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")

@app.route("/dashboard")
def dashboard():
    """Painel principal com saldo, totais e últimas transações do utilizador."""
    # Verifica se utilizador está autenticado
    if "user_id" not in session:
        # Se não, redireciona para login
        return redirect("/login")
    # Obtém ID do utilizador da sessão
    user_id = session["user_id"]

    # Processar subscrições automáticas via serviço
    sub_service.processar_automaticas(user_id)

    # Obtém resumo agregado via serviço de dashboard
    resumo = dashboard_service.resumo(user_id)

    # Últimas transações (mostra 5 mais recentes)
    transacoes_usuario = transacao_repo.list_by_user(user_id)
    # Normaliza datas para datetime
    for t in transacoes_usuario:
        if isinstance(t.data, str):
            try:
                t.data = datetime.strptime(t.data, "%Y-%m-%d")
            except ValueError:
                # Se falhar conversão, mantém como está
                pass
    # Ordena por data e ID
    transacoes_usuario.sort(key=lambda t: (t.data, t.id))
    # Pega as 5 mais recentes (últimas da lista ordenada)
    transacoes_recent = transacoes_usuario[-5:]

    # Renderiza template com todos os dados
    return render_template(
        "dashboard.html",
        saldo=resumo["saldo"],
        total_receitas=resumo["receitas"],
        total_despesas=resumo["despesas"],
        transacoes=transacoes_recent,
        format_euro=format_euro,
        nomes_categorias=resumo["nomes_categorias"],
        valores_categorias=resumo["valores_categorias"]
    )

# -------------------- Transações (Com Validação) -------------------- #
@app.route("/transacoes", methods=["GET", "POST"])
def transacoes():
    """Lista, cria e exibe análises de transações do utilizador autenticado."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Carrega dados necessários
    categorias = categoria_service.listar()
    cat_dict = categoria_service.as_dict()

    # Se for submissão de nova transação
    if request.method == "POST":
        # Cria transação via serviço
        trans_service.criar(
            user_id=session["user_id"],
            descricao=request.form["descricao"],
            valor=float(request.form["valor"]),
            data=request.form["data"],
            categoria=request.form["categoria"],
            tipo=request.form["tipo"],
        )
        # Redireciona para recarregar a página (padrão POST-Redirect-GET)
        return redirect("/transacoes")

    # Carrega transações para exibição
    transacoes_exibicao = trans_service.listar_por_utilizador(session["user_id"])
    # Obtém dados para gráfico de gastos da semana
    dias_labels, gastos_valores = trans_service.grafico_semana(session["user_id"])

    # Renderiza template com todos os dados
    return render_template(
        "transacoes.html",
        transacoes=transacoes_exibicao,
        categorias=[c.to_dict() for c in categorias],
        cat_dict=cat_dict,
        format_euro=format_euro,
        dias_labels=dias_labels,
        gastos_valores=gastos_valores
    )

@app.route("/transacoes/edit", methods=["POST"])
def edit_transacao():
    """Edita uma transação existente."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Atualiza transação via serviço
    trans_service.editar(
        transacao_id=request.form["id"],
        descricao=request.form["descricao"],
        valor=float(request.form["valor"]),
        data=request.form["data"],
        categoria_id=request.form["categoria"],
        tipo=request.form["tipo"],
    )
    # Redireciona de volta para lista de transações
    return redirect("/transacoes")

@app.route("/transacoes/delete/<id>")
def delete_transacao(id):
    """Remove uma transação pelo identificador."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Remove via serviço
    trans_service.eliminar(id)
    return redirect("/transacoes")

# -------------------- Relatórios (Com Filtro de Data) -------------------- #
@app.route("/relatorios", methods=["GET", "POST"])
def relatorios():
    """Gera relatórios com filtro de datas, totais e percentuais por categoria."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Carrega dados necessários
    transacoes_usuario = transacao_repo.list_by_user(session["user_id"])
    categorias = categoria_service.listar()

    # Obtém filtros de data do formulário (se existirem)
    data_inicio = request.form.get('data_inicio')
    data_fim = request.form.get('data_fim')

    # Lista para transações filtradas
    transacoes_filtradas = []
    # Processa cada transação
    for t in transacoes_usuario:
        data_cmp = t.data
        # Normaliza data para datetime
        if isinstance(data_cmp, str):
            try:
                data_cmp = datetime.strptime(data_cmp, "%Y-%m-%d")
            except ValueError:
                # Se falhar, pula esta transação
                pass
        # Se há filtros de data aplicados
        if data_inicio and data_fim:
            try:
                # Verifica se data está no intervalo
                if data_inicio <= data_cmp.strftime("%Y-%m-%d") <= data_fim:
                    transacoes_filtradas.append(t.to_dict())
            except Exception:
                # Se houver erro na comparação, pula
                continue
        else:
            # Se não há filtro, inclui todas
            transacoes_filtradas.append(t.to_dict())

    # Calcula totais das transações filtradas
    total_receitas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "receita")
    total_despesas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "despesa")
    saldo = total_receitas - total_despesas

    # Cria dicionário de categorias para lookup
    cat_dict = {c.id: c.nome for c in categorias}
    # Obtém dados para gráfico por categoria
    nomes_categorias, valores_categorias = trans_service.por_categoria(session["user_id"], categorias)

    # Renderiza template com dados do relatório
    return render_template(
        "relatorios.html",
        saldo=saldo,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        transacoes=transacoes_filtradas,
        cat_dict=cat_dict,
        nomes_categorias=nomes_categorias,
        valores_categorias=valores_categorias,
        format_euro=format_euro,
        data_inicio=data_inicio,
        data_fim=data_fim
    )

# -------------------- Gestão de Categorias (CRUD) -------------------- #
@app.route("/categorias", methods=["GET", "POST"])
def gerir_categorias():
    """CRUD de categorias (acesso restrito a administradores)."""
    # Verifica autenticação E autorização (perfil admin)
    if "user_id" not in session or session.get("perfil") != "administrador":
        # Se não for admin, redireciona para dashboard
        return redirect("/dashboard")
    # Carrega categorias existentes
    categorias = categoria_service.listar()

    # Se for criação de nova categoria
    if request.method == "POST":
        # Cria via serviço
        categoria_service.criar(request.form["nome"])
        # Redireciona para recarregar lista
        return redirect("/categorias")
    
    # Renderiza gestão de categorias
    return render_template("categorias.html", categorias=[c.to_dict() for c in categorias])

@app.route("/categorias/delete/<id>")
def delete_categoria(id):
    """Exclui uma categoria existente (admin)."""
    # Verifica autorização
    if "user_id" not in session or session.get("perfil") != "administrador":
        return redirect("/dashboard")
    # Remove categoria
    categoria_service.eliminar(id)
    return redirect("/categorias")

@app.route("/categorias/nova_transacao", methods=["POST"])
def nova_categoria_transacao():
    """Cria categoria a partir do formulário de transação."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Extrai nome da nova categoria
    nome = request.form["nome"]
    # Cria categoria
    categoria_service.criar(nome)
    # Redireciona de volta para transações
    return redirect("/transacoes")

# -------------------- Subscrições -------------------- #
@app.route("/subscricoes", methods=["GET", "POST"])
def subscricoes():
    """Gestão de subscrições e calendário mensal."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Carrega catálogo de serviços agrupado
    servicos_por_grupo = {k: [s.to_dict() for s in v] for k, v in servico_service.listar_agrupado().items()}
    # Carrega subscrições do utilizador
    subs_usuario = [s.to_dict() for s in sub_service.listar_por_utilizador(session["user_id"])]

    # Se for criação de nova subscrição
    if request.method == "POST":
        # Cria via serviço
        sub_service.criar(
            user_id=session["user_id"],
            nome=request.form["nome"],
            valor=float(request.form["valor"]),
            dia=int(request.form["dia"]),
            icon=request.form["icon"],
        )
        return redirect("/subscricoes")

    # Obtém dados do calendário do mês
    cal_matrix, subs_por_dia, nome_mes, ano, total_mensal = sub_service.calendario_do_mes(session["user_id"])
    # Converte subscrições por dia para dicionários
    subs_por_dia_dict = {d: [s.to_dict() for s in lst] for d, lst in subs_por_dia.items()}

    # Renderiza template com todos os dados
    return render_template(
        "subscricoes.html",
        subscricoes=subs_usuario,
        calendario=cal_matrix,
        subs_por_dia=subs_por_dia_dict,
        mes=nome_mes,
        ano=ano,
        total_mensal=total_mensal,
        format_euro=format_euro,
        servicos_por_grupo=servicos_por_grupo
    )

# --- NOVA ROTA: Adicionar Serviço ---
@app.route("/servicos/novo", methods=["POST"])
def novo_servico():
    """Cria um novo serviço (nome, ícone, grupo) para sugestões em subscrições."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Cria serviço via serviço (evita duplicados internamente)
    servico_service.criar(
        nome=request.form["novo_servico_nome"],
        icon=request.form["novo_servico_icon"],
        grupo=request.form["novo_servico_grupo"],
    )
    # Redireciona de volta para subscrições
    return redirect("/subscricoes")

@app.route("/subscricoes/delete/<id>")
def delete_subscricao(id):
    """Remove uma subscrição existente."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Remove via serviço
    sub_service.eliminar(id)
    return redirect("/subscricoes")

@app.route("/subscricoes/edit", methods=["POST"])
def edit_subscricao():
    """Edita uma subscrição existente."""
    # Verifica autenticação
    if "user_id" not in session:
        return redirect("/login")
    # Atualiza via serviço
    sub_service.editar(
        sub_id=request.form["id"],
        nome=request.form["nome"],
        valor=float(request.form["valor"]),
        dia=int(request.form["dia"]),
        icon=request.form["icon"],
    )
    return redirect("/subscricoes")

# -------------------- Inicialização -------------------- #
if __name__ == "__main__":
    # Inicia servidor Flask em modo debug (reinicia automaticamente em alterações)
    app.run(debug=True)
