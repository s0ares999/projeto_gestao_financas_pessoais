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
        
        # 1. Cria o objeto (O ID é gerado automaticamente dentro da classe Utilizador)
        novo_utilizador = Utilizador(nome, email, password)
        
        # 2. Carrega a lista do ficheiro correto: utilizadores.json
        utilizadores = carregar_dados("data/utilizadores.json")
        
        # 3. Adiciona à lista de utilizadores
        utilizadores.append(novo_utilizador.__dict__)
        
        # 4. Salva no ficheiro correto
        salvar_dados("data/utilizadores.json", utilizadores)
        
        # 5. CORREÇÃO DO ERRO: Usa o ID do objeto criado (novo_utilizador.id)
        # em vez da variável 'novo_id' que não existia.
        session["user_id"] = novo_utilizador.id
        session["perfil"] = "utilizador"
        session["nome"] = nome
        
        return redirect("/dashboard")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        
        utilizadores = carregar_dados("data/utilizadores.json")
        
        for u in utilizadores:
            if u["email"] == email and u["password"] == password:
                session["user_id"] = u["id"]
                session["perfil"] = u["perfil"]
                session["nome"] = u["nome"]  # <--- ADICIONE ESTA LINHA
                return redirect("/dashboard")
                
        # ... código de erro ...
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
        
    todas_transacoes = carregar_dados("data/transacoes.json")
    
    # --- FILTRO DE UTILIZADOR ---
    # Só carrega transações que tenham o user_id igual ao da sessão
    transacoes = [t for t in todas_transacoes if t.get("user_id") == session["user_id"]]
    
    # Converter datas
    for t in transacoes:
        if isinstance(t['data'], str):
            try:
                t['data'] = datetime.strptime(t['data'], '%Y-%m-%d')
            except ValueError: pass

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
    
    todas_transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")
    cat_dict = {c['id']: c['nome'] for c in categorias}

    transacoes_usuario = [t for t in todas_transacoes if t.get("user_id") == session["user_id"]]

    # Preparar lista para exibição (converter datas)
    transacoes_exibicao = []
    for t in transacoes_usuario:
        t_copy = t.copy()
        if isinstance(t_copy['data'], str):
            try:
                t_copy['data'] = datetime.strptime(t_copy['data'], '%Y-%m-%d')
            except ValueError: pass
        transacoes_exibicao.append(t_copy)

    # --- LÓGICA DO SALDO ACUMULADO ---
    # 1. Ordenar por data (Crescente) para calcular o saldo corretamente
    transacoes_exibicao.sort(key=lambda x: x['data'])

    saldo_acumulado = 0
    for t in transacoes_exibicao:
        if t['tipo'] == 'receita':
            saldo_acumulado += t['valor']
        else:
            saldo_acumulado -= t['valor']
        
        # Adiciona este campo temporário apenas para mostrar na tabela
        t['saldo_apos'] = saldo_acumulado

    # 2. Ordenar por data (Decrescente) para exibição (mais recentes primeiro)
    transacoes_exibicao.sort(key=lambda x: x['data'], reverse=True)
    # ----------------------------------

    if request.method == "POST":
        descricao = request.form["descricao"]
        valor = float(request.form["valor"])
        data = request.form["data"]
        categoria_id = request.form["categoria"]
        tipo = request.form["tipo"]

        if valor < 0:
            return render_template("transacoes.html", 
                                 transacoes=transacoes_exibicao, 
                                 categorias=categorias, 
                                 cat_dict=cat_dict, 
                                 format_euro=format_euro, 
                                 erro="Valor negativo inválido.")

        novo_id = f"t{int(datetime.now().timestamp())}"
        
        nova_transacao = {
            "id": novo_id,
            "user_id": session["user_id"],
            "descricao": descricao,
            "valor": valor,
            "data": data,
            "categoria_id": categoria_id,
            "tipo": tipo
        }
        
        todas_transacoes.append(nova_transacao)
        salvar_dados("data/transacoes.json", todas_transacoes)
        
        return redirect("/transacoes")

    return render_template(
        "transacoes.html", 
        transacoes=transacoes_exibicao, 
        categorias=categorias, 
        cat_dict=cat_dict,
        format_euro=format_euro
    )

# -------------------- Relatórios (Com Filtro de Data) -------------------- #
@app.route("/relatorios", methods=["GET", "POST"])
def relatorios():
    if "user_id" not in session:
        return redirect("/login")
        
    todas_transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")
    
    # --- FILTRO DE UTILIZADOR ---
    transacoes_usuario = [t for t in todas_transacoes if t.get("user_id") == session["user_id"]]
    
    data_inicio = request.form.get('data_inicio')
    data_fim = request.form.get('data_fim')
    
    transacoes_filtradas = []
    
    if data_inicio and data_fim:
        for t in transacoes_usuario:
            if data_inicio <= t['data'] <= data_fim:
                transacoes_filtradas.append(t)
    else:
        transacoes_filtradas = transacoes_usuario

    total_receitas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "receita")
    total_despesas = sum(t["valor"] for t in transacoes_filtradas if t["tipo"] == "despesa")
    saldo = total_receitas - total_despesas

    cat_dict = {c["id"]: c["nome"] for c in categorias}

    nomes_categorias = []
    valores_categorias = []
    
    for c in categorias:
        total_cat = sum(t["valor"] for t in transacoes_filtradas 
                      if t["categoria_id"] == c["id"] and t["tipo"] == "despesa")
        if total_cat > 0:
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
        data_inicio=data_inicio,
        data_fim=data_fim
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
