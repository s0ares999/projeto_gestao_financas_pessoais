from flask import Flask, render_template, request, redirect, session
from models import Utilizador, Categoria, Transacao
from utils import carregar_dados, salvar_dados, buscar_usuario, buscar_categoria
from datetime import datetime

app = Flask(__name__)
app.secret_key = "chave_secreta"

# -------- Rotas -------- #

@app.route("/")
def index():
    return render_template("index.html")

# -------------------- Registro/Login -------------------- #

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nome = request.form["nome"]
        email = request.form["email"]
        password = request.form["password"]
        usuario = Utilizador(nome, email, password)
        usuarios = carregar_dados("data/usuarios.json")
        usuarios.append(usuario.__dict__)
        salvar_dados("data/usuarios.json", usuarios)
        return redirect("/login")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        senha = request.form["password"]
        user = buscar_usuario(email, senha)
        if user:
            session["user_id"] = user["id"]
            session["perfil"] = user["perfil"]
            return redirect("/dashboard")
        else:
            return "Login falhou"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# -------------------- Dashboard -------------------- #

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")
    transacoes = carregar_dados("data/transacoes.json")
    saldo = sum([t["valor"] if t["tipo"]=="receita" else -t["valor"] for t in transacoes])
    return render_template("dashboard.html", saldo=saldo)

# -------------------- Transações -------------------- #

@app.route("/transacoes", methods=["GET", "POST"])
def transacoes():
    if "user_id" not in session:
        return redirect("/login")
    transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")
    
    # Criar dicionário id -> nome
    cat_dict = {c['id']: c['nome'] for c in categorias}

    if request.method == "POST":
        descricao = request.form["descricao"]
        valor = float(request.form["valor"])
        data = request.form["data"]
        categoria_id = request.form["categoria"]
        tipo = request.form["tipo"]
        transacao = Transacao(descricao, valor, data, categoria_id, tipo)
        transacoes.append(transacao.__dict__)
        salvar_dados("data/transacoes.json", transacoes)
        return redirect("/transacoes")

    return render_template("transacoes.html", transacoes=transacoes, categorias=categorias, cat_dict=cat_dict)

@app.route("/transacoes/delete/<id>")
def deletar_transacao(id):
    transacoes = carregar_dados("data/transacoes.json")
    transacoes = [t for t in transacoes if t["id"] != id]
    salvar_dados("data/transacoes.json", transacoes)
    return redirect("/transacoes")

# -------------------- Categorias (Administrador) -------------------- #

@app.route("/categorias", methods=["GET", "POST"])
def categorias():
    if "user_id" not in session or session["perfil"] != "administrador":
        return redirect("/login")
    categorias = carregar_dados("data/categorias.json")
    if request.method == "POST":
        nome = request.form["nome"]
        categoria = Categoria(nome)
        categorias.append(categoria.__dict__)
        salvar_dados("data/categorias.json", categorias)
        return redirect("/categorias")
    return render_template("categorias.html", categorias=categorias)

@app.route("/categorias/delete/<id>")
def deletar_categoria(id):
    categorias = carregar_dados("data/categorias.json")
    categorias = [c for c in categorias if c["id"] != id]
    salvar_dados("data/categorias.json", categorias)
    return redirect("/categorias")

# -------------------- Relatórios -------------------- #

@app.route("/relatorios")
def relatorios():
    if "user_id" not in session:
        return redirect("/login")
    
    transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")

    # Criar dicionário id -> nome
    cat_dict = {c['id']: c['nome'] for c in categorias}

    total_receitas = sum(t["valor"] for t in transacoes if t["tipo"]=="receita")
    total_despesas = sum(t["valor"] for t in transacoes if t["tipo"]=="despesa")
    saldo = total_receitas - total_despesas

    return render_template(
        "relatorios.html",
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        saldo=saldo,
        transacoes=transacoes,
        cat_dict=cat_dict
    )

# -------------------- Inicialização -------------------- #
if __name__ == "__main__":
    app.run(debug=True)
