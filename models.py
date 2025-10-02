import uuid
from datetime import datetime

class Utilizador:
    def __init__(self, nome, email, password, perfil="normal"):
        self.id = str(uuid.uuid4())
        self.nome = nome
        self.email = email
        self.password = password
        self.perfil = perfil

class Categoria:
    def __init__(self, nome):
        self.id = str(uuid.uuid4())
        self.nome = nome

class Transacao:
    def __init__(self, descricao, valor, data, categoria_id, tipo):
        self.id = str(uuid.uuid4())
        self.descricao = descricao
        self.valor = valor
        self.data = data
        self.categoria_id = categoria_id
        self.tipo = tipo  # receita ou despesa
