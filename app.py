from flask import Flask, render_template, request, redirect, session
from models import Utilizador, Categoria, Transacao
from utils import carregar_dados, salvar_dados, buscar_usuario, buscar_categoria
from datetime import datetime, timedelta
import calendar

app = Flask(__name__)
app.secret_key = "chave_secreta"

# -------------------- Funções Auxiliares -------------------- #

def obter_id_categoria_subscricoes():
    """
    Procura a categoria 'Subscrições'. Se não existir, cria-a.
    Retorna o ID dessa categoria.
    """
    categorias = carregar_dados("data/categorias.json")
    
    # 1. Tenta encontrar
    for c in categorias:
        if c["nome"].lower() == "subscrições" or c["nome"].lower() == "subscricoes":
            return c["id"]
            
    # 2. Se não existir, cria
    novo_id = "cat_subs_auto"
    nova_categoria = {
        "id": novo_id,
        "nome": "Subscrições"
    }
    categorias.append(nova_categoria)
    salvar_dados("data/categorias.json", categorias)
    return novo_id

def processar_subscricoes_automaticas(user_id):
    """
    Verifica se as subscrições do mês atual já foram lançadas.
    Lida com meses mais curtos (ex: Sub dia 31 em Fevereiro cobra no dia 28).
    """
    subs = carregar_dados("data/subscricoes.json")
    transacoes = carregar_dados("data/transacoes.json")
    
    hoje = datetime.now()
    alteracao_feita = False

    # Descobrir quantos dias tem o mês atual (ex: Abril = 30, Fev = 28)
    # monthrange retorna (dia_semana, total_dias)
    _, ultimo_dia_mes = calendar.monthrange(hoje.year, hoje.month)

    minhas_subs = [s for s in subs if s.get("user_id") == user_id]

    for sub in minhas_subs:
        # --- LÓGICA INTELIGENTE DE DATA ---
        # Se a sub é dia 31, mas o mês acaba a 30, o dia de cobrança passa a ser 30.
        dia_cobranca = min(sub['dia'], ultimo_dia_mes)
        
        # 1. Verificar se já chegámos ao dia de cobrança
        if hoje.day >= dia_cobranca:
            
            # 2. Verificar se JÁ EXISTE transação neste mês
            ja_pago = False
            for t in transacoes:
                try:
                    if isinstance(t['data'], str):
                        data_t = datetime.strptime(t['data'], '%Y-%m-%d')
                    else:
                        data_t = t['data']
                except: continue 

                if (t.get('user_id') == user_id and
                    t['descricao'] == sub['nome'] and
                    t['valor'] == sub['valor'] and
                    data_t.month == hoje.month and
                    data_t.year == hoje.year):
                    ja_pago = True
                    break
            
            # 3. Criar a transação se ainda não existe
            if not ja_pago:
                cat_id = sub.get('categoria_id')
                if not cat_id:
                    cat_id = obter_id_categoria_subscricoes()

                nova_transacao = {
                    "id": f"auto_{int(datetime.now().timestamp())}_{sub['dia']}",
                    "user_id": user_id,
                    "descricao": sub['nome'],
                    "valor": sub['valor'],
                    # IMPORTANTE: Usar dia_cobranca para não criar datas inválidas (ex: 30 de Fev)
                    "data": f"{hoje.year}-{hoje.month:02d}-{dia_cobranca:02d}", 
                    "categoria_id": cat_id,
                    "tipo": "despesa"
                }
                transacoes.append(nova_transacao)
                alteracao_feita = True
                print(f"💰 Subscrição processada: {sub['nome']} (Dia ajustado: {dia_cobranca})")

    if alteracao_feita:
        salvar_dados("data/transacoes.json", transacoes)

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
                
        # Se o loop terminar sem encontrar o utilizador
        error = "Email ou palavra-passe incorretos."
        return render_template("login.html", error=error)
    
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
    
    # Processar subscrições automáticas
    processar_subscricoes_automaticas(session["user_id"])
        
    todas_transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json") # Carregar categorias
    
    # Filtra transações do utilizador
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
    
    # --- CÁLCULO DO GRÁFICO (Isto tem de estar antes do return) ---
    nomes_categorias = []
    valores_categorias = []
    
    for c in categorias:
        total_cat = sum(t["valor"] for t in transacoes 
                      if t["categoria_id"] == c["id"] and t["tipo"] == "despesa")
        if total_cat > 0:
            nomes_categorias.append(c["nome"])
            valores_categorias.append(total_cat)
    # -------------------------------------------------------------

    return render_template(
        "dashboard.html",
        saldo=saldo,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        transacoes=transacoes,
        format_euro=format_euro,
        # ESTAS DUAS LINHAS SÃO OBRIGATÓRIAS:
        nomes_categorias=nomes_categorias,
        valores_categorias=valores_categorias
    )

# -------------------- Transações (Com Validação) -------------------- #
@app.route("/transacoes", methods=["GET", "POST"])
def transacoes():
    if "user_id" not in session:
        return redirect("/login")
        
    transacoes = carregar_dados("data/transacoes.json")
    categorias = carregar_dados("data/categorias.json")
    
    # --- CRÍTICO: Criar dicionário para mapear ID -> Nome na tabela ---
    cat_dict = {c["id"]: c["nome"] for c in categorias}
    # -----------------------------------------------------------------

    if request.method == "POST":
        descricao = request.form["descricao"]
        valor = float(request.form["valor"])
        data = request.form["data"]
        categoria_id = request.form["categoria"]
        tipo = request.form["tipo"]
        
        nova_transacao = {
            "id": f"t{int(datetime.now().timestamp())}",
            "user_id": session["user_id"],
            "descricao": descricao,
            "valor": valor,
            "data": data,
            "categoria_id": categoria_id,
            "tipo": tipo
        }
        
        transacoes.append(nova_transacao)
        salvar_dados("data/transacoes.json", transacoes)
        return redirect("/transacoes")
    
    transacoes_usuario = [t for t in transacoes if t.get("user_id") == session["user_id"]]
    
    # Preparar lista para exibição (Converter datas)
    transacoes_exibicao = []
    for t in transacoes_usuario:
        t_copy = t.copy()
        
        if isinstance(t_copy['data'], str):
            try:
                data_obj = datetime.strptime(t_copy['data'], '%Y-%m-%d')
                t_copy['data'] = data_obj
                t_copy['data_str'] = t_copy['data'].strftime('%Y-%m-%d')
            except ValueError: 
                t_copy['data_str'] = t_copy['data']
        else:
            t_copy['data_str'] = t_copy['data'].strftime('%Y-%m-%d')
            
        transacoes_exibicao.append(t_copy)

    # --- LÓGICA DO SALDO (Corrigida) ---
    # Ordena por Data e ID para cálculo correto
    transacoes_exibicao.sort(key=lambda x: (x['data'], x['id']))

    saldo_acumulado = 0
    for t in transacoes_exibicao:
        if t['tipo'] == 'receita':
            saldo_acumulado += t['valor']
        else:
            saldo_acumulado -= t['valor']
        t['saldo_apos'] = saldo_acumulado

    # Inverte para mostrar a mais recente em cima
    transacoes_exibicao.reverse()

    # --- LÓGICA DO GRÁFICO (Últimos 7 Dias) ---
    hoje = datetime.now()
    dias_labels = []
    gastos_valores = []
    
    for i in range(6, -1, -1):
        data_alvo = hoje - timedelta(days=i)
        data_str = data_alvo.strftime('%Y-%m-%d')
        dia_nome = data_alvo.strftime('%d/%m')
        
        soma_dia = 0
        for t in transacoes_usuario:
            # Garante comparação segura de strings
            t_val_str = t['data']
            if not isinstance(t_val_str, str):
                t_val_str = t['data'].strftime('%Y-%m-%d')
                
            if t_val_str == data_str and t['tipo'] == 'despesa':
                soma_dia += t['valor']
        
        dias_labels.append(dia_nome)
        gastos_valores.append(soma_dia)

    return render_template(
        "transacoes.html",
        transacoes=transacoes_exibicao,
        categorias=categorias,
        cat_dict=cat_dict, # <--- ISTO ESTAVA A FALTAR!
        format_euro=format_euro,
        dias_labels=dias_labels,
        gastos_valores=gastos_valores
    )

@app.route("/transacoes/edit", methods=["POST"])
def edit_transacao():
    if "user_id" not in session:
        return redirect("/login")
        
    transacoes = carregar_dados("data/transacoes.json")
    
    id_transacao = request.form["id"]
    
    for t in transacoes:
        if t["id"] == id_transacao:
            t["descricao"] = request.form["descricao"]
            t["valor"] = float(request.form["valor"])
            t["data"] = request.form["data"] # Atualiza a data aqui
            t["categoria_id"] = request.form["categoria"]
            t["tipo"] = request.form["tipo"]
            break
            
    salvar_dados("data/transacoes.json", transacoes)
    return redirect("/transacoes")

@app.route("/transacoes/delete/<id>")
def delete_transacao(id):
    if "user_id" not in session:
        return redirect("/login")
        
    transacoes = carregar_dados("data/transacoes.json")
    
    # Filtra a lista mantendo apenas as transações que NÃO têm o ID que queremos apagar
    # Isto é mais seguro do que tentar remover pelo índice
    nova_lista = [t for t in transacoes if t["id"] != id]
    
    # Se o tamanho mudou, é porque apagámos algo
    if len(nova_lista) < len(transacoes):
        salvar_dados("data/transacoes.json", nova_lista)
        print(f"Transação {id} apagada com sucesso.")
    
    return redirect("/transacoes")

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

@app.route("/categorias/nova_transacao", methods=["POST"])
def nova_categoria_transacao():
    if "user_id" not in session:
        return redirect("/login")
        
    nome = request.form["nome"]
    categorias = carregar_dados("data/categorias.json")
    
    # Gera ID simples
    novo_id = f"c{len(categorias) + 1}_{int(datetime.now().timestamp())}"
    
    nova_categoria = {
        "id": novo_id,
        "nome": nome
    }
    
    categorias.append(nova_categoria)
    salvar_dados("data/categorias.json", categorias)
    
    return redirect("/transacoes")

# -------------------- Subscrições -------------------- #
@app.route("/subscricoes", methods=["GET", "POST"])
def subscricoes():
    if "user_id" not in session:
        return redirect("/login")

    todas_subs = carregar_dados("data/subscricoes.json")
    # Carregar serviços dinâmicos
    servicos = carregar_dados("data/servicos.json")
    
    # Agrupar serviços por grupo para o <optgroup>
    servicos_por_grupo = {}
    for s in servicos:
        g = s.get("grupo", "Outros")
        if g not in servicos_por_grupo:
            servicos_por_grupo[g] = []
        servicos_por_grupo[g].append(s)

    subs_usuario = [s for s in todas_subs if s.get("user_id") == session["user_id"]]

    if request.method == "POST":
        nome = request.form["nome"]
        valor = float(request.form["valor"])
        dia = int(request.form["dia"])
        icon = request.form["icon"]
        
        # --- ALTERAÇÃO AQUI ---
        # Em vez de pedir ao user, obtemos o ID automaticamente
        categoria_id = obter_id_categoria_subscricoes()
        # ----------------------
        
        nova_sub = {
            "id": f"s{int(datetime.now().timestamp())}",
            "user_id": session["user_id"],
            "nome": nome,
            "valor": valor,
            "dia": dia,
            "icon": icon,
            "categoria_id": categoria_id # Guarda o ID da categoria "Subscrições"
        }
        
        todas_subs.append(nova_sub)
        salvar_dados("data/subscricoes.json", todas_subs)
        return redirect("/subscricoes")

    # --- Lógica do Calendário ---
    hoje = datetime.now()
    ano = hoje.year
    mes = hoje.month
    nome_mes = calendar.month_name[mes]
    cal_matrix = calendar.monthcalendar(ano, mes)
    
    subs_por_dia = {}
    total_mensal = 0
    for sub in subs_usuario:
        total_mensal += sub['valor']
        d = sub['dia']
        if d not in subs_por_dia: subs_por_dia[d] = []
        subs_por_dia[d].append(sub)

    return render_template(
        "subscricoes.html",
        subscricoes=subs_usuario,
        calendario=cal_matrix,
        subs_por_dia=subs_por_dia,
        mes=nome_mes,
        ano=ano,
        total_mensal=total_mensal,
        format_euro=format_euro,
        servicos_por_grupo=servicos_por_grupo # <--- Passar para o template
    )

# --- NOVA ROTA: Adicionar Serviço ---
@app.route("/servicos/novo", methods=["POST"])
def novo_servico():
    if "user_id" not in session:
        return redirect("/login")
        
    nome = request.form["novo_servico_nome"]
    icon = request.form["novo_servico_icon"]
    grupo = request.form["novo_servico_grupo"]
    
    servicos = carregar_dados("data/servicos.json")
    
    # Verifica se já existe
    if not any(s['nome'].lower() == nome.lower() for s in servicos):
        servicos.append({
            "nome": nome,
            "icon": icon,
            "grupo": grupo
        })
        salvar_dados("data/servicos.json", servicos)
        
    return redirect("/subscricoes")

@app.route("/subscricoes/delete/<id>")
def delete_subscricao(id):
    if "user_id" not in session:
        return redirect("/login")
        
    todas_subs = carregar_dados("data/subscricoes.json")
    todas_subs = [s for s in todas_subs if s["id"] != id]
    salvar_dados("data/subscricoes.json", todas_subs)
    
    return redirect("/subscricoes")

@app.route("/subscricoes/edit", methods=["POST"])
def edit_subscricao():
    if "user_id" not in session:
        return redirect("/login")
        
    todas_subs = carregar_dados("data/subscricoes.json")
    id_sub = request.form["id"]
    
    for s in todas_subs:
        if s["id"] == id_sub:
            s["nome"] = request.form["nome"]
            s["valor"] = float(request.form["valor"])
            s["dia"] = int(request.form["dia"])
            s["icon"] = request.form["icon"]
            # A categoria mantém-se a mesma (automática)
            break
            
    salvar_dados("data/subscricoes.json", todas_subs)
    return redirect("/subscricoes")

# -------------------- Inicialização -------------------- #
if __name__ == "__main__":
    app.run(debug=True)
