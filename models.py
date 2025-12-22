"""Modelos de domínio (dataclasses) usados na aplicação de finanças pessoais."""

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


def _ensure_str_date(data):
    """Garantir que datas são gravadas como string ISO (yyyy-mm-dd)."""
    if isinstance(data, datetime):
        return data.strftime("%Y-%m-%d")
    return data


@dataclass
class Utilizador:
    """Representa um utilizador do sistema com perfil, email e credenciais simples."""
    nome: str
    email: str
    password: str
    perfil: str = "normal"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        return Utilizador(
            nome=data["nome"],
            email=data["email"],
            password=data["password"],
            perfil=data.get("perfil", "normal"),
            id=data.get("id", str(uuid.uuid4()))
        )


@dataclass
class Categoria:
    """Categoria de classificação de transações ou subscrições."""
    nome: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        return Categoria(nome=data["nome"], id=data.get("id", str(uuid.uuid4())))


@dataclass
class Transacao:
    """Movimentação financeira (receita ou despesa) associada a uma categoria e utilizador."""
    descricao: str
    valor: float
    data: str | datetime
    categoria_id: str
    tipo: str  # receita ou despesa
    user_id: Optional[str] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        payload = asdict(self)
        payload["data"] = _ensure_str_date(self.data)
        return payload

    @staticmethod
    def from_dict(data: dict):
        return Transacao(
            descricao=data["descricao"],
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
    nome: str
    valor: float
    dia: int
    icon: str
    categoria_id: str
    user_id: Optional[str] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        return Subscricao(
            nome=data["nome"],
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
    nome: str
    icon: str
    grupo: str = "Outros"

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(data: dict):
        return Servico(
            nome=data["nome"],
            icon=data["icon"],
            grupo=data.get("grupo", "Outros")
        )
