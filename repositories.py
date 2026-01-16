"""Repositórios responsáveis por persistir entidades em ficheiros JSON."""

import json
from pathlib import Path
from typing import List, Optional
from models import Utilizador, Categoria, Transacao, Subscricao, Servico


class JSONRepository:
    """Repositório base que lê/escreve listas de dicionários em ficheiros JSON."""
    def __init__(self, file_path: str):
        """Inicializa o repositório com o caminho do ficheiro de dados."""
        # Converte string para objeto Path para manipulação mais robusta
        self.file_path = Path(file_path)
        # Cria o diretório pai se não existir (ex: data/)
        # parents=True cria todos os diretórios intermediários necessários
        # exist_ok=True evita erro se o diretório já existir
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self) -> List[dict]:
        """Método protegido que lê o ficheiro JSON e retorna lista de dicionários."""
        # Verifica se o ficheiro existe antes de tentar ler
        if not self.file_path.exists():
            # Se não existir, retorna lista vazia (primeira execução)
            return []
        # Abre o ficheiro em modo leitura com encoding UTF-8
        with self.file_path.open("r", encoding="utf-8") as f:
            try:
                # Tenta fazer parse do JSON
                return json.load(f)
            except json.JSONDecodeError:
                # Se o JSON estiver corrompido ou vazio, retorna lista vazia
                # Evita crash da aplicação em caso de ficheiro inválido
                return []

    def _write(self, data: List[dict]):
        """Método protegido que escreve lista de dicionários no ficheiro JSON."""
        # Abre o ficheiro em modo escrita (sobrescreve conteúdo anterior)
        with self.file_path.open("w", encoding="utf-8") as f:
            # Serializa os dados para JSON com indentação para legibilidade
            json.dump(data, f, indent=4)


class UserRepository(JSONRepository):
    """Persistência de utilizadores (criar, listar, localizar por credenciais)."""
    
    def all(self) -> List[Utilizador]:
        """Retorna todos os utilizadores como objetos Utilizador."""
        # Lê os dados brutos e converte cada dicionário para objeto Utilizador
        return [Utilizador.from_dict(u) for u in self._read()]

    def add(self, user: Utilizador):
        """Adiciona um novo utilizador ao repositório."""
        # Carrega dados existentes
        data = self._read()
        # Adiciona o novo utilizador convertido para dicionário
        data.append(user.to_dict())
        # Persiste a lista atualizada
        self._write(data)

    def find_by_credentials(self, email: str, password: str) -> Optional[Utilizador]:
        """Busca utilizador por email e password para autenticação."""
        # Itera sobre todos os utilizadores no ficheiro
        for u in self._read():
            # Verifica se email e password coincidem
            if u.get("email") == email and u.get("password") == password:
                # Retorna o utilizador como objeto se encontrado
                return Utilizador.from_dict(u)
        # Retorna None se não encontrar correspondência
        return None

    def find_by_id(self, user_id: str) -> Optional[Utilizador]:
        """Busca utilizador pelo identificador único."""
        # Percorre todos os utilizadores
        for u in self._read():
            # Compara o ID
            if u.get("id") == user_id:
                return Utilizador.from_dict(u)
        # Não encontrado
        return None


class CategoriaRepository(JSONRepository):
    """Persistência de categorias, com apoio a criação, remoção e upsert."""
    
    def all(self) -> List[Categoria]:
        """Lista todas as categorias existentes."""
        return [Categoria.from_dict(c) for c in self._read()]

    def add(self, categoria: Categoria):
        """Adiciona nova categoria ao repositório."""
        data = self._read()
        data.append(categoria.to_dict())
        self._write(data)

    def delete(self, categoria_id: str):
        """Remove uma categoria pelo ID."""
        # Filtra todas as categorias exceto a que tem o ID fornecido
        # List comprehension cria nova lista sem o elemento a remover
        data = [c for c in self._read() if c.get("id") != categoria_id]
        self._write(data)

    def find_by_name(self, nome: str) -> Optional[Categoria]:
        """Busca categoria por nome (case-insensitive)."""
        # Percorre todas as categorias
        for c in self._read():
            # Compara nomes em minúsculas para ignorar diferenças de capitalização
            if c.get("nome", "").lower() == nome.lower():
                return Categoria.from_dict(c)
        return None

    def find_by_id(self, categoria_id: str) -> Optional[Categoria]:
        """Busca categoria pelo identificador."""
        for c in self._read():
            if c.get("id") == categoria_id:
                return Categoria.from_dict(c)
        return None

    def upsert(self, categoria: Categoria):
        """Update ou Insert: atualiza se existe, insere se não existe."""
        data = self._read()
        # Flag para controlar se a categoria foi encontrada
        found = False
        # Enumera para ter acesso ao índice durante a iteração
        for idx, c in enumerate(data):
            # Se encontrar categoria com mesmo ID
            if c.get("id") == categoria.id:
                # Substitui a categoria na posição encontrada
                data[idx] = categoria.to_dict()
                found = True
                # Interrompe o loop pois já encontrou
                break
        # Se não encontrou, adiciona como nova
        if not found:
            data.append(categoria.to_dict())
        # Persiste as alterações
        self._write(data)


class TransacaoRepository(JSONRepository):
    """Persistência de transações financeiras (CRUD e filtros por utilizador)."""
    
    def all(self) -> List[Transacao]:
        """Retorna todas as transações do sistema."""
        return [Transacao.from_dict(t) for t in self._read()]

    def add(self, transacao: Transacao):
        """Adiciona uma nova transação."""
        data = self._read()
        data.append(transacao.to_dict())
        self._write(data)

    def save_all(self, transacoes: List[Transacao]):
        """Substitui todo o conteúdo do ficheiro com a lista fornecida."""
        # Útil para operações em lote ou atualizações massivas
        self._write([t.to_dict() for t in transacoes])

    def delete(self, transacao_id: str):
        """Remove transação pelo ID."""
        # Filtra mantendo todas exceto a que tem o ID fornecido
        data = [t for t in self._read() if t.get("id") != transacao_id]
        self._write(data)

    def update(self, transacao: Transacao):
        """Atualiza uma transação existente."""
        data = self._read()
        # Procura e substitui a transação com o mesmo ID
        for idx, t in enumerate(data):
            if t.get("id") == transacao.id:
                data[idx] = transacao.to_dict()
                # Interrompe após encontrar (não deve haver duplicados)
                break
        self._write(data)

    def list_by_user(self, user_id: str) -> List[Transacao]:
        """Filtra transações pertencentes a um utilizador específico."""
        # List comprehension com condição: só inclui se user_id corresponder
        return [Transacao.from_dict(t) for t in self._read() if t.get("user_id") == user_id]


class SubscricaoRepository(JSONRepository):
    """Persistência de subscrições recorrentes (CRUD e filtro por utilizador)."""
    
    def all(self) -> List[Subscricao]:
        """Lista todas as subscrições do sistema."""
        return [Subscricao.from_dict(s) for s in self._read()]

    def add(self, sub: Subscricao):
        """Adiciona nova subscrição."""
        data = self._read()
        data.append(sub.to_dict())
        self._write(data)

    def delete(self, sub_id: str):
        """Remove subscrição pelo ID."""
        data = [s for s in self._read() if s.get("id") != sub_id]
        self._write(data)

    def update(self, sub: Subscricao):
        """Atualiza subscrição existente."""
        data = self._read()
        for idx, s in enumerate(data):
            if s.get("id") == sub.id:
                data[idx] = sub.to_dict()
                break
        self._write(data)

    def save_all(self, subs: List[Subscricao]):
        """Substitui todas as subscrições (usado em processamento em lote)."""
        self._write([s.to_dict() for s in subs])

    def list_by_user(self, user_id: str) -> List[Subscricao]:
        """Filtra subscrições de um utilizador específico."""
        return [Subscricao.from_dict(s) for s in self._read() if s.get("user_id") == user_id]


class ServicoRepository(JSONRepository):
    """Persistência do catálogo de serviços (usado como sugestões de subscrições)."""
    
    def all(self) -> List[Servico]:
        """Lista todos os serviços disponíveis no catálogo."""
        return [Servico.from_dict(s) for s in self._read()]

    def add(self, servico: Servico):
        """Adiciona novo serviço ao catálogo."""
        data = self._read()
        data.append(servico.to_dict())
        self._write(data)
