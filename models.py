"""Modelos de domínio (dataclasses) usados na aplicação de finanças pessoais."""

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


def _ensure_str_date(data):
    """Garantir que datas são gravadas como string ISO (yyyy-mm-dd)."""
    # Verifica se o objeto recebido é uma instância de datetime
    if isinstance(data, datetime):
        # Converte o datetime para string no formato ISO
        return data.strftime("%Y-%m-%d")
    # Se não for datetime, retorna o valor original (já deve ser string)
    return data


@dataclass
class Utilizador:
    """Representa um utilizador do sistema com perfil, email e credenciais simples."""
    # Atributos obrigatórios do utilizador
    nome: str
    email: str
    password: str
    # Atributo com valor padrão - todos os utilizadores começam como "normal"
    perfil: str = "normal"
    # Atributo gerado automaticamente usando UUID para garantir unicidade
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        """Converte o objeto Utilizador para dicionário para serialização JSON."""
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        """Método estático que cria uma instância de Utilizador a partir de um dicionário."""
        # Extrai os dados do dicionário e cria um novo objeto Utilizador
        return Utilizador(
            nome=data["nome"],
            email=data["email"],
            password=data["password"],
            # Usa .get() para fornecer valor padrão caso a chave não exista
            perfil=data.get("perfil", "normal"),
            id=data.get("id", str(uuid.uuid4()))
        )


@dataclass
class Categoria:
    """Categoria de classificação de transações ou subscrições."""
    # Nome da categoria (ex: "Alimentação", "Transporte")
    nome: str
    # Identificador único gerado automaticamente
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        """Serializa a categoria para dicionário."""
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        """Deserializa um dicionário para criar uma instância de Categoria."""
        return Categoria(nome=data["nome"], id=data.get("id", str(uuid.uuid4())))


@dataclass
class Transacao:
    """Movimentação financeira (receita ou despesa) associada a uma categoria e utilizador."""
    # Descrição da transação (ex: "Compra no supermercado")
    descricao: str
    # Valor monetário da transação
    valor: float
    # Data pode ser string ou datetime - será normalizada para string
    data: str | datetime
    # Referência à categoria desta transação
    categoria_id: str
    # Tipo define se é entrada ou saída de dinheiro
    tipo: str  # receita ou despesa
    # Referência ao utilizador dono desta transação (opcional para compatibilidade)
    user_id: Optional[str] = None
    # Identificador único da transação
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        """Converte a transação para dicionário, garantindo que data seja string."""
        # Converte todos os atributos para dicionário
        payload = asdict(self)
        # Garante que a data é sempre guardada como string ISO
        payload["data"] = _ensure_str_date(self.data)
        return payload

    @staticmethod
    def from_dict(data: dict):
        """Cria uma instância de Transacao a partir de dados deserializados."""
        return Transacao(
            descricao=data["descricao"],
            # Garante que o valor é float (pode vir como string do JSON)
            valor=float(data["valor"]),
            data=data.get("data"),
            categoria_id=data["categoria_id"],
            tipo=data["tipo"],
            user_id=data.get("user_id"),
            id=data.get("id", str(uuid.uuid4()))
        )


@dataclass
class Subscricao:
    """Compromisso recorrente (ex.: internet, streaming) que gera lançamentos automáticos."""
    # Nome do serviço (ex: "Netflix", "Ginásio")
    nome: str
    # Valor mensal da subscrição
    valor: float
    # Dia do mês em que ocorre a cobrança (1-31)
    dia: int
    # Ícone visual para representar o serviço
    icon: str
    # Categoria onde serão lançadas as transações automáticas
    categoria_id: str
    # Dono da subscrição
    user_id: Optional[str] = None
    # Identificador único
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        """Serializa a subscrição para persistência."""
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        """Reconstrói uma subscrição a partir de dados JSON."""
        return Subscricao(
            nome=data["nome"],
            # Garante conversão para tipos numéricos corretos
            valor=float(data["valor"]),
            dia=int(data["dia"]),
            icon=data["icon"],
            categoria_id=data["categoria_id"],
            user_id=data.get("user_id"),
            id=data.get("id", str(uuid.uuid4()))
        )


@dataclass
class Servico:
    """Catálogo de serviços/ícones usados para facilitar o cadastro de subscrições."""
    # Nome do serviço disponível no catálogo
    nome: str
    # Ícone associado ao serviço
    icon: str
    # Agrupamento lógico (ex: "Streaming", "Utilidades")
    grupo: str = "Outros"

    def to_dict(self):
        """Converte o serviço para formato persistível."""
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        """Cria instância de Servico a partir de dicionário."""
        return Servico(
            nome=data["nome"],
            icon=data["icon"],
            grupo=data.get("grupo", "Outros")
        )
