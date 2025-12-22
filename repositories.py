"""Repositórios responsáveis por persistir entidades em ficheiros JSON."""

import json
from pathlib import Path
from typing import List, Optional
from models import Utilizador, Categoria, Transacao, Subscricao, Servico


class JSONRepository:
    """Repositório base que lê/escreve listas de dicionários em ficheiros JSON."""
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self) -> List[dict]:
        if not self.file_path.exists():
            return []
        with self.file_path.open("r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []

    def _write(self, data: List[dict]):
        with self.file_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)


class UserRepository(JSONRepository):
    """Persistência de utilizadores (criar, listar, localizar por credenciais)."""
    def all(self) -> List[Utilizador]:
        return [Utilizador.from_dict(u) for u in self._read()]

    def add(self, user: Utilizador):
        data = self._read()
        data.append(user.to_dict())
        self._write(data)

    def find_by_credentials(self, email: str, password: str) -> Optional[Utilizador]:
        for u in self._read():
            if u.get("email") == email and u.get("password") == password:
                return Utilizador.from_dict(u)
        return None

    def find_by_id(self, user_id: str) -> Optional[Utilizador]:
        for u in self._read():
            if u.get("id") == user_id:
                return Utilizador.from_dict(u)
        return None


class CategoriaRepository(JSONRepository):
    """Persistência de categorias, com apoio a criação, remoção e upsert."""
    def all(self) -> List[Categoria]:
        return [Categoria.from_dict(c) for c in self._read()]

    def add(self, categoria: Categoria):
        data = self._read()
        data.append(categoria.to_dict())
        self._write(data)

    def delete(self, categoria_id: str):
        data = [c for c in self._read() if c.get("id") != categoria_id]
        self._write(data)

    def find_by_name(self, nome: str) -> Optional[Categoria]:
        for c in self._read():
            if c.get("nome", "").lower() == nome.lower():
                return Categoria.from_dict(c)
        return None

    def find_by_id(self, categoria_id: str) -> Optional[Categoria]:
        for c in self._read():
            if c.get("id") == categoria_id:
                return Categoria.from_dict(c)
        return None

    def upsert(self, categoria: Categoria):
        data = self._read()
        found = False
        for idx, c in enumerate(data):
            if c.get("id") == categoria.id:
                data[idx] = categoria.to_dict()
                found = True
                break
        if not found:
            data.append(categoria.to_dict())
        self._write(data)


class TransacaoRepository(JSONRepository):
    """Persistência de transações financeiras (CRUD e filtros por utilizador)."""
    def all(self) -> List[Transacao]:
        return [Transacao.from_dict(t) for t in self._read()]

    def add(self, transacao: Transacao):
        data = self._read()
        data.append(transacao.to_dict())
        self._write(data)

    def save_all(self, transacoes: List[Transacao]):
        self._write([t.to_dict() for t in transacoes])

    def delete(self, transacao_id: str):
        data = [t for t in self._read() if t.get("id") != transacao_id]
        self._write(data)

    def update(self, transacao: Transacao):
        data = self._read()
        for idx, t in enumerate(data):
            if t.get("id") == transacao.id:
                data[idx] = transacao.to_dict()
                break
        self._write(data)

    def list_by_user(self, user_id: str) -> List[Transacao]:
        return [Transacao.from_dict(t) for t in self._read() if t.get("user_id") == user_id]


class SubscricaoRepository(JSONRepository):
    """Persistência de subscrições recorrentes (CRUD e filtro por utilizador)."""
    def all(self) -> List[Subscricao]:
        return [Subscricao.from_dict(s) for s in self._read()]

    def add(self, sub: Subscricao):
        data = self._read()
        data.append(sub.to_dict())
        self._write(data)

    def delete(self, sub_id: str):
        data = [s for s in self._read() if s.get("id") != sub_id]
        self._write(data)

    def update(self, sub: Subscricao):
        data = self._read()
        for idx, s in enumerate(data):
            if s.get("id") == sub.id:
                data[idx] = sub.to_dict()
                break
        self._write(data)

    def save_all(self, subs: List[Subscricao]):
        self._write([s.to_dict() for s in subs])

    def list_by_user(self, user_id: str) -> List[Subscricao]:
        return [Subscricao.from_dict(s) for s in self._read() if s.get("user_id") == user_id]


class ServicoRepository(JSONRepository):
    """Persistência do catálogo de serviços (usado como sugestões de subscrições)."""
    def all(self) -> List[Servico]:
        return [Servico.from_dict(s) for s in self._read()]

    def add(self, servico: Servico):
        data = self._read()
        data.append(servico.to_dict())
        self._write(data)
