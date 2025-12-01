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

def format_euro(value):
    """Helper function to format values in euros"""
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")
        
    transacoes = carregar_dados("data/transacoes.json")
    
    # --- CORREÇÃO IMPORTANTE: Converter datas de string para objeto datetime ---
    for t in transacoes:
        if isinstance(t['data'], str):
            try:
                t['data'] = datetime.strptime(t['data'], '%Y-%m-%d')
            except ValueError:
                pass # Se a data estiver inválida, mantém como string
    # -------------------------------------------------------------------------

    total_receitas = sum(t["valor"] for t in transacoes if t["tipo"] == "receita")
    total_despesas = sum(t["valor"] for t in transacoes if t["tipo"] == "despesa")
    saldo = total_receitas - total_despesas
    
    return render_template(
        "dashboard.html",
        saldo=saldo,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        transacoes=transacoes,
        format_euro=format_euro
    )

# -------------------- Transações (Com Validação) -------------------- #
@app.route("/transacoes", methods=["GET", "POST"])
def transacoes():
    if "user_id" not in session:
        return redirect("/login")
    
    transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")
    cat_dict = {c['id']: c['nome'] for c in categorias}

    # Converter strings de data para objetos datetime para ordenação correta
    for t in transacoes:
        if isinstance(t['data'], str):
            t['data'] = datetime.strptime(t['data'], '%Y-%m-%d')

    if request.method == "POST":
        descricao = request.form["descricao"]
        valor = float(request.form["valor"])
        data = request.form["data"]
        categoria_id = request.form["categoria"]
        tipo = request.form["tipo"]

        # REQUISITO: Validação de valores negativos
        if valor < 0:
            # Em um cenário real, usaríamos flash messages. 
            # Aqui, impedimos o salvamento.
            return render_template("transacoes.html", 
                                 transacoes=transacoes, 
                                 categorias=categorias, 
                                 cat_dict=cat_dict, 
                                 format_euro=format_euro,
                                 erro="O valor não pode ser negativo.")

        # Gerar ID único (usando timestamp para simplicidade)
        novo_id = f"t{int(datetime.now().timestamp())}"
        
        nova_transacao = {
            "id": novo_id,
            "descricao": descricao,
            "valor": valor,
            "data": data, # Salva como string no JSON
            "categoria_id": categoria_id,
            "tipo": tipo
        }
        
        # Recarregar dados originais para salvar (pois convertemos datas acima)
        dados_originais = carregar_dados("data/transacoes.json")
        dados_originais.append(nova_transacao)
        salvar_dados("data/transacoes.json", dados_originais)
        
        return redirect("/transacoes")

    return render_template(
        "transacoes.html", 
        transacoes=transacoes, 
        categorias=categorias, 
        cat_dict=cat_dict,
        format_euro=format_euro
    )

# -------------------- Relatórios (Com Filtro de Data) -------------------- #
@app.route("/relatorios", methods=["GET", "POST"])
def relatorios():
    if "user_id" not in session:
        return redirect("/login")
        
    transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")
    
    # REQUISITO: Filtro por período definido
    data_inicio = request.form.get('data_inicio')
    data_fim = request.form.get('data_fim')
    
    transacoes_filtradas = []
    
    if data_inicio and data_fim:
        for t in transacoes:
            # Comparação de strings YYYY-MM-DD funciona corretamente
            if data_inicio <= t['data'] <= data_fim:
                transacoes_filtradas.append(t)
    else:
        transacoes_filtradas = transacoes

    # Calcular totais com base nas transações filtradas
    total_receitas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "receita")
    total_despesas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "despesa")
    saldo = total_receitas - total_despesas

    cat_dict = {c["id"]: c["nome"] for c in categorias}

    # Preparar dados para gráficos
    nomes_categorias = []
    valores_categorias = []
    
    for c in categorias:
        total_cat = sum(t["valor"] for t in transacoes_filtradas 
                      if t["categoria_id"] == c["id"] and t["tipo"] == "despesa")
        if total_cat > 0: # Só adiciona ao gráfico se tiver valor
            nomes_categorias.append(c["nome"])
            valores_categorias.append(total_cat)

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
        data_inicio=data_inicio, # Para manter o valor no input
        data_fim=data_fim        # Para manter o valor no input
    )

# -------------------- Gestão de Categorias (CRUD) -------------------- #
@app.route("/categorias", methods=["GET", "POST"])
def gerir_categorias():
    if "user_id" not in session or session.get("perfil") != "administrador":
        return redirect("/dashboard")
    
    categorias = carregar_dados("data/categorias.json")
    
    if request.method == "POST":
        nome_categoria = request.form["nome"]
        
        # Gerar ID único
        novo_id = f"c{int(datetime.now().timestamp())}"
        
        nova_categoria = {
            "id": novo_id,
            "nome": nome_categoria
        }
        
        categorias.append(nova_categoria)
        salvar_dados("data/categorias.json", categorias)
        return redirect("/categorias")
        
    return render_template("categorias.html", categorias=categorias)

@app.route("/categorias/delete/<id>")
def delete_categoria(id):
    if "user_id" not in session or session.get("perfil") != "administrador":
        return redirect("/dashboard")
        
    categorias = carregar_dados("data/categorias.json")
    # Filtra removendo a categoria com o ID selecionado
    categorias = [c for c in categorias if c["id"] != id]
    
    salvar_dados("data/categorias.json", categorias)
    return redirect("/categorias")

# -------------------- Inicialização -------------------- #
if __name__ == "__main__":
    app.run(debug=True)
