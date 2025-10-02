import json

def carregar_dados(arquivo):
    try:
        with open(arquivo, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def salvar_dados(arquivo, dados):
    with open(arquivo, "w") as f:
        json.dump(dados, f, indent=4)

def buscar_usuario(email, senha):
    usuarios = carregar_dados("data/usuarios.json")
    for u in usuarios:
        if u["email"] == email and u["password"] == senha:
            return u
    return None

def buscar_categoria(id):
    categorias = carregar_dados("data/categorias.json")
    for c in categorias:
        if c["id"] == id:
            return c
    return None
