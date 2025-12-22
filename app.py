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

app = Flask(__name__)
app.secret_key = "chave_secreta"

# -------------------- Inicialização OO -------------------- #

user_repo = UserRepository("data/utilizadores.json")
categoria_repo = CategoriaRepository("data/categorias.json")
transacao_repo = TransacaoRepository("data/transacoes.json")
sub_repo = SubscricaoRepository("data/subscricoes.json")
servico_repo = ServicoRepository("data/servicos.json")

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
    return render_template("index.html")

# -------------------- Registro/Login -------------------- #

@app.route("/register", methods=["GET", "POST"])
def register():
    """Registo de novo utilizador e criação de sessão."""
    if request.method == "POST":
        nome = request.form["nome"]
        email = request.form["email"]
        password = request.form["password"]
        user = auth_service.register(nome, email, password)
        session["user_id"] = user.id
        session["perfil"] = user.perfil
        session["nome"] = user.nome
        return redirect("/dashboard")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    """Autenticação de utilizador existente; cria sessão em caso de sucesso."""
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = auth_service.login(email, password)
        if user:
            session["user_id"] = user.id
            session["perfil"] = user.perfil
            session["nome"] = user.nome
            return redirect("/dashboard")
        error = "Email ou palavra-passe incorretos."
        return render_template("login.html", error=error)
    
    return render_template("login.html")

@app.route("/logout")
def logout():
    """Limpa sessão atual e retorna à página inicial."""
    session.clear()
    return redirect("/")

# -------------------- Dashboard -------------------- #

def format_euro(value):
    """Helper function to format values in euros"""
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")

@app.route("/dashboard")
def dashboard():
    """Painel principal com saldo, totais e últimas transações do utilizador."""
    if "user_id" not in session:
        return redirect("/login")
    user_id = session["user_id"]

    # Processar subscrições automáticas via serviço
    sub_service.processar_automaticas(user_id)

    resumo = dashboard_service.resumo(user_id)

    # Últimas transações (mostra 5 mais recentes)
    transacoes_usuario = transacao_repo.list_by_user(user_id)
    for t in transacoes_usuario:
        if isinstance(t.data, str):
            try:
                t.data = datetime.strptime(t.data, "%Y-%m-%d")
            except ValueError:
                pass
    transacoes_usuario.sort(key=lambda t: (t.data, t.id))
    transacoes_recent = transacoes_usuario[-5:]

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
    if "user_id" not in session:
        return redirect("/login")
    categorias = categoria_service.listar()
    cat_dict = categoria_service.as_dict()

    if request.method == "POST":
        trans_service.criar(
            user_id=session["user_id"],
            descricao=request.form["descricao"],
            valor=float(request.form["valor"]),
            data=request.form["data"],
            categoria_id=request.form["categoria"],
            tipo=request.form["tipo"],
        )
        return redirect("/transacoes")

    transacoes_exibicao = trans_service.listar_por_utilizador(session["user_id"])
    dias_labels, gastos_valores = trans_service.grafico_semana(session["user_id"])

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
    if "user_id" not in session:
        return redirect("/login")
    trans_service.editar(
        transacao_id=request.form["id"],
        descricao=request.form["descricao"],
        valor=float(request.form["valor"]),
        data=request.form["data"],
        categoria_id=request.form["categoria"],
        tipo=request.form["tipo"],
    )
    return redirect("/transacoes")

@app.route("/transacoes/delete/<id>")
def delete_transacao(id):
    """Remove uma transação pelo identificador."""
    if "user_id" not in session:
        return redirect("/login")
    trans_service.eliminar(id)
    return redirect("/transacoes")

# -------------------- Relatórios (Com Filtro de Data) -------------------- #
@app.route("/relatorios", methods=["GET", "POST"])
def relatorios():
    """Gera relatórios com filtro de datas, totais e percentuais por categoria."""
    if "user_id" not in session:
        return redirect("/login")
    transacoes_usuario = transacao_repo.list_by_user(session["user_id"])
    categorias = categoria_service.listar()

    data_inicio = request.form.get('data_inicio')
    data_fim = request.form.get('data_fim')

    transacoes_filtradas = []
    for t in transacoes_usuario:
        data_cmp = t.data
        if isinstance(data_cmp, str):
            try:
                data_cmp = datetime.strptime(data_cmp, "%Y-%m-%d")
            except ValueError:
                pass
        if data_inicio and data_fim:
            try:
                if data_inicio <= data_cmp.strftime("%Y-%m-%d") <= data_fim:
                    transacoes_filtradas.append(t.to_dict())
            except Exception:
                continue
        else:
            transacoes_filtradas.append(t.to_dict())

    total_receitas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "receita")
    total_despesas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "despesa")
    saldo = total_receitas - total_despesas

    cat_dict = {c.id: c.nome for c in categorias}
    nomes_categorias, valores_categorias = trans_service.por_categoria(session["user_id"], categorias)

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
    if "user_id" not in session or session.get("perfil") != "administrador":
        return redirect("/dashboard")
    categorias = categoria_service.listar()

    if request.method == "POST":
        categoria_service.criar(request.form["nome"])
        return redirect("/categorias")
        
    return render_template("categorias.html", categorias=[c.to_dict() for c in categorias])

@app.route("/categorias/delete/<id>")
def delete_categoria(id):
    """Exclui uma categoria existente (admin)."""
    if "user_id" not in session or session.get("perfil") != "administrador":
        return redirect("/dashboard")
    categoria_service.eliminar(id)
    return redirect("/categorias")

@app.route("/categorias/nova_transacao", methods=["POST"])
def nova_categoria_transacao():
    """Cria categoria a partir do formulário de transação."""
    if "user_id" not in session:
        return redirect("/login")
    nome = request.form["nome"]
    categoria_service.criar(nome)
    return redirect("/transacoes")

# -------------------- Subscrições -------------------- #
@app.route("/subscricoes", methods=["GET", "POST"])
def subscricoes():
    """Gestão de subscrições e calendário mensal."""
    if "user_id" not in session:
        return redirect("/login")
    servicos_por_grupo = {k: [s.to_dict() for s in v] for k, v in servico_service.listar_agrupado().items()}
    subs_usuario = [s.to_dict() for s in sub_service.listar_por_utilizador(session["user_id"])]

    if request.method == "POST":
        sub_service.criar(
            user_id=session["user_id"],
            nome=request.form["nome"],
            valor=float(request.form["valor"]),
            dia=int(request.form["dia"]),
            icon=request.form["icon"],
        )
        return redirect("/subscricoes")

    cal_matrix, subs_por_dia, nome_mes, ano, total_mensal = sub_service.calendario_do_mes(session["user_id"])
    # converter subs_por_dia values to list of dicts
    subs_por_dia_dict = {d: [s.to_dict() for s in lst] for d, lst in subs_por_dia.items()}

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
    if "user_id" not in session:
        return redirect("/login")
    servico_service.criar(
        nome=request.form["novo_servico_nome"],
        icon=request.form["novo_servico_icon"],
        grupo=request.form["novo_servico_grupo"],
    )
    return redirect("/subscricoes")

@app.route("/subscricoes/delete/<id>")
def delete_subscricao(id):
    """Remove uma subscrição existente."""
    if "user_id" not in session:
        return redirect("/login")
    sub_service.eliminar(id)
    return redirect("/subscricoes")

@app.route("/subscricoes/edit", methods=["POST"])
def edit_subscricao():
    """Edita uma subscrição existente."""
    if "user_id" not in session:
        return redirect("/login")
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
    app.run(debug=True)
