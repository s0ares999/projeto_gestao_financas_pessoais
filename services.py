"""Camada de serviços com regras de negócio e orquestração de repositórios."""

from __future__ import annotations
from datetime import datetime, timedelta
import calendar
from typing import Dict, List, Tuple

from models import Utilizador, Categoria, Transacao, Subscricao, Servico
from repositories import (
    UserRepository,
    CategoriaRepository,
    TransacaoRepository,
    SubscricaoRepository,
    ServicoRepository,
)


class AuthService:
    """Serviço de autenticação: registo e login de utilizadores."""
    
    def __init__(self, user_repo: UserRepository):
        """Inicializa o serviço com dependência do repositório de utilizadores."""
        # Injeção de dependência: recebe o repositório como parâmetro
        self.user_repo = user_repo

    def register(self, nome: str, email: str, password: str) -> Utilizador:
        """Cria novo utilizador e persiste no repositório."""
        # Cria instância de Utilizador (ID gerado automaticamente)
        user = Utilizador(nome=nome, email=email, password=password)
        # Persiste o utilizador
        self.user_repo.add(user)
        # Retorna o objeto criado para uso imediato (ex: criar sessão)
        return user

    def login(self, email: str, password: str) -> Utilizador | None:
        """Valida credenciais e retorna utilizador se válido."""
        # Delega a busca ao repositório
        return self.user_repo.find_by_credentials(email, password)


class CategoriaService:
    """Gestão de categorias e salvaguarda da categoria automática de subscrições."""
    
    def __init__(self, categoria_repo: CategoriaRepository):
        """Inicializa com repositório de categorias."""
        self.categoria_repo = categoria_repo

    def listar(self) -> List[Categoria]:
        """Retorna lista de todas as categorias."""
        return self.categoria_repo.all()

    def criar(self, nome: str) -> Categoria:
        """Cria nova categoria com nome fornecido."""
        # Instancia a categoria (ID gerado automaticamente)
        categoria = Categoria(nome=nome)
        # Persiste no repositório
        self.categoria_repo.add(categoria)
        return categoria

    def eliminar(self, categoria_id: str):
        """Remove categoria pelo identificador."""
        self.categoria_repo.delete(categoria_id)

    def obter_ou_criar_subscricoes(self) -> Categoria:
        """Garante existência da categoria 'Subscrições' para lançamentos automáticos."""
        # Tenta buscar categoria existente (com ou sem acento)
        existente = self.categoria_repo.find_by_name("Subscrições") or self.categoria_repo.find_by_name("Subscricoes")
        # Se encontrou, retorna a existente
        if existente:
            return existente
        # Caso contrário, cria nova com ID fixo para consistência
        nova = Categoria(id="cat_subs_auto", nome="Subscrições")
        # Usa upsert para garantir que não cria duplicados
        self.categoria_repo.upsert(nova)
        return nova

    def as_dict(self) -> Dict[str, str]:
        """Retorna mapeamento ID -> Nome para uso em templates."""
        # Dictionary comprehension: constrói dicionário iterando sobre categorias
        return {c.id: c.nome for c in self.listar()}


class ServicoService:
    """Gestão do catálogo de serviços (nomes, ícones e grupos)."""
    
    def __init__(self, servico_repo: ServicoRepository):
        """Inicializa com repositório de serviços."""
        self.servico_repo = servico_repo

    def listar_agrupado(self) -> Dict[str, List[Servico]]:
        """Organiza serviços por grupo para exibição estruturada."""
        # Dicionário onde chave é o grupo e valor é lista de serviços
        agrupado: Dict[str, List[Servico]] = {}
        # Itera sobre todos os serviços
        for s in self.servico_repo.all():
            # Define grupo (usa "Outros" se não especificado)
            grupo = s.grupo or "Outros"
            # setdefault: se a chave não existir, cria lista vazia; depois append
            agrupado.setdefault(grupo, []).append(s)
        return agrupado

    def criar(self, nome: str, icon: str, grupo: str):
        """Adiciona novo serviço ao catálogo, evitando duplicados por nome."""
        # Carrega serviços existentes
        existentes = self.servico_repo.all()
        # Verifica se já existe serviço com mesmo nome (case-insensitive)
        if any(s.nome.lower() == nome.lower() for s in existentes):
            # Se existir, não faz nada (evita duplicados)
            return
        # Cria e persiste novo serviço
        self.servico_repo.add(Servico(nome=nome, icon=icon, grupo=grupo))


class TransactionService:
    """Regras de negócio para transações (CRUD, totais, gráficos e agrupamentos)."""
    
    def __init__(self, trans_repo: TransacaoRepository, categoria_service: CategoriaService):
        """Inicializa com repositórios e serviços dependentes."""
        self.trans_repo = trans_repo
        self.categoria_service = categoria_service

    def listar_por_utilizador(self, user_id: str) -> List[dict]:
        """Lista transações do utilizador com saldo acumulado após cada operação."""
        # Busca transações do utilizador
        transacoes = self.trans_repo.list_by_user(user_id)
        # Ordena por data e ID para ordem cronológica consistente
        transacoes.sort(key=lambda t: (t.data, t.id))

        # Variável para calcular saldo progressivo
        saldo = 0
        apresentados = []
        # Processa cada transação
        for t in transacoes:
            # Atualiza saldo: receitas somam, despesas subtraem
            if t.tipo == "receita":
                saldo += t.valor
            else:
                saldo -= t.valor

            # Normaliza data para datetime se for string
            data_obj = t.data
            if isinstance(data_obj, str):
                try:
                    # Tenta converter string para datetime
                    data_obj = datetime.strptime(data_obj, "%Y-%m-%d")
                except ValueError:
                    # Se falhar, mantém como string
                    pass
            # Formata data para exibição
            data_str = data_obj.strftime("%Y-%m-%d") if isinstance(data_obj, datetime) else str(t.data)
            # Adiciona transação com informações extras
            apresentados.append({
                **t.to_dict(),  # Spread: inclui todos os campos da transação
                "data": data_obj if isinstance(data_obj, datetime) else data_str,
                "data_str": data_str,
                "saldo_apos": saldo,  # Saldo acumulado até este ponto
            })
        # Inverte para mostrar mais recentes primeiro
        apresentados.reverse()
        return apresentados

    def criar(self, user_id: str, descricao: str, valor: float, data: str, categoria_id: str, tipo: str):
        """Cria e persiste nova transação."""
        # Cria objeto Transacao com ID baseado em timestamp
        nova = Transacao(
            descricao=descricao,
            valor=float(valor),  # Garante conversão para float
            data=data,
            categoria_id=categoria_id,
            tipo=tipo,
            user_id=user_id,
            id=f"t{int(datetime.now().timestamp())}",  # ID único baseado em timestamp
        )
        # Persiste no repositório
        self.trans_repo.add(nova)

    def editar(self, transacao_id: str, descricao: str, valor: float, data: str, categoria_id: str, tipo: str):
        """Atualiza campos de uma transação existente."""
        # Carrega todas as transações
        todas = self.trans_repo.all()
        # Procura a transação pelo ID
        for t in todas:
            if t.id == transacao_id:
                # Atualiza os campos
                t.descricao = descricao
                t.valor = float(valor)
                t.data = data
                t.categoria_id = categoria_id
                t.tipo = tipo
                # Interrompe busca após encontrar
                break
        # Persiste todas as transações (incluindo a modificada)
        self.trans_repo.save_all(todas)

    def eliminar(self, transacao_id: str):
        """Remove transação pelo ID."""
        self.trans_repo.delete(transacao_id)

    def totais(self, user_id: str) -> Tuple[float, float, float]:
        """Calcula receitas, despesas e saldo do utilizador."""
        # Carrega transações do utilizador
        transacoes = self.trans_repo.list_by_user(user_id)
        # Sum com generator expression: soma valores condicionalmente
        receitas = sum(t.valor for t in transacoes if t.tipo == "receita")
        despesas = sum(t.valor for t in transacoes if t.tipo == "despesa")
        # Retorna tupla com os três valores
        return receitas, despesas, receitas - despesas

    def grafico_semana(self, user_id: str) -> Tuple[List[str], List[float]]:
        """Gera dados para gráfico de despesas dos últimos 7 dias."""
        hoje = datetime.now()
        transacoes = self.trans_repo.list_by_user(user_id)
        labels, valores = [], []
        # Loop reverso: de 6 dias atrás até hoje
        for i in range(6, -1, -1):
            # Calcula data do dia específico
            data_alvo = hoje - timedelta(days=i)
            data_str = data_alvo.strftime("%Y-%m-%d")
            # Formata label para exibição (dd/mm)
            dia_label = data_alvo.strftime("%d/%m")
            soma = 0
            # Percorre transações buscando as do dia específico
            for t in transacoes:
                data_cmp = t.data
                # Normaliza data para string se for datetime
                if not isinstance(data_cmp, str):
                    data_cmp = data_cmp.strftime("%Y-%m-%d")
                # Se for despesa do dia alvo, soma o valor
                if data_cmp == data_str and t.tipo == "despesa":
                    soma += t.valor
            # Adiciona às listas de labels e valores
            labels.append(dia_label)
            valores.append(soma)
        return labels, valores

    def por_categoria(self, user_id: str, categorias: List[Categoria]):
        """Agrupa despesas por categoria para gráfico de pizza."""
        transacoes = self.trans_repo.list_by_user(user_id)
        nomes, valores = [], []
        # Itera sobre cada categoria
        for c in categorias:
            # Soma despesas desta categoria
            total = sum(t.valor for t in transacoes if t.categoria_id == c.id and t.tipo == "despesa")
            # Só inclui categorias com gastos
            if total > 0:
                nomes.append(c.nome)
                valores.append(total)
        return nomes, valores


class SubscricaoService:
    """Automação de subscrições: CRUD, lançamentos recorrentes e calendário."""
    
    def __init__(self, sub_repo: SubscricaoRepository, trans_repo: TransacaoRepository, categoria_service: CategoriaService):
        """Inicializa com repositórios de subscrições, transações e serviço de categorias."""
        self.sub_repo = sub_repo
        self.trans_repo = trans_repo
        self.categoria_service = categoria_service

    def listar_por_utilizador(self, user_id: str) -> List[Subscricao]:
        """Retorna subscrições ativas do utilizador."""
        return self.sub_repo.list_by_user(user_id)

    def criar(self, user_id: str, nome: str, valor: float, dia: int, icon: str):
        """Cria nova subscrição associada à categoria 'Subscrições'."""
        # Garante que categoria de subscrições existe
        categoria = self.categoria_service.obter_ou_criar_subscricoes()
        # Cria objeto Subscricao com ID baseado em timestamp
        nova = Subscricao(
            nome=nome,
            valor=float(valor),
            dia=int(dia),  # Dia do mês (1-31)
            icon=icon,
            categoria_id=categoria.id,
            user_id=user_id,
            id=f"s{int(datetime.now().timestamp())}"
        )
        self.sub_repo.add(nova)

    def editar(self, sub_id: str, nome: str, valor: float, dia: int, icon: str):
        """Atualiza dados de uma subscrição existente."""
        todas = self.sub_repo.all()
        # Busca e atualiza a subscrição
        for s in todas:
            if s.id == sub_id:
                s.nome = nome
                s.valor = float(valor)
                s.dia = int(dia)
                s.icon = icon
                break
        # Persiste alterações
        self.sub_repo.save_all(todas)

    def eliminar(self, sub_id: str):
        """Remove subscrição (não remove transações já geradas)."""
        self.sub_repo.delete(sub_id)

    def total_mensal(self, user_id: str) -> float:
        """Calcula total mensal de todas as subscrições do utilizador."""
        return sum(s.valor for s in self.sub_repo.list_by_user(user_id))

    def processar_automaticas(self, user_id: str):
        """Cria transações automáticas para subscrições do mês corrente."""
        # Carrega subscrições do utilizador
        subs = self.sub_repo.list_by_user(user_id)
        # Carrega todas as transações (precisa de acesso global para evitar duplicados)
        transacoes_todas = self.trans_repo.all()
        # Filtra apenas transações do utilizador atual
        transacoes_user = [t for t in transacoes_todas if t.user_id == user_id]
        hoje = datetime.now()
        # Descobre último dia do mês atual
        _, ultimo_dia_mes = calendar.monthrange(hoje.year, hoje.month)

        # Processa cada subscrição
        for sub in subs:
            # Ajusta dia de cobrança se for maior que dias no mês
            dia_cobranca = min(sub.dia, ultimo_dia_mes)
            # Flag para verificar se já foi pago este mês
            ja_pago = False
            # Verifica se já existe transação para esta subscrição neste mês
            for t in transacoes_user:
                data_t = t.data
                # Normaliza data para datetime
                if isinstance(data_t, str):
                    try:
                        data_t = datetime.strptime(data_t, "%Y-%m-%d")
                    except ValueError:
                        # Se não conseguir converter, pula esta transação
                        continue
                # Verifica se transação é do mês/ano atual, mesmo nome e valor
                if (
                    data_t.month == hoje.month and
                    data_t.year == hoje.year and
                    t.descricao == sub.nome and
                    abs(t.valor - sub.valor) < 1e-6  # Comparação de floats com tolerância
                ):
                    # Já foi paga, marca flag
                    ja_pago = True
                    break
            # Se já paga, passa para próxima subscrição
            if ja_pago:
                continue

            # Cria nova transação automática
            nova_transacao = Transacao(
                id=f"auto_{int(datetime.now().timestamp())}_{sub.dia}",
                descricao=sub.nome,
                valor=sub.valor,
                data=f"{hoje.year}-{hoje.month:02d}-{dia_cobranca:02d}",  # Formata data como YYYY-MM-DD
                categoria_id=sub.categoria_id,
                tipo="despesa",  # Subscrições são sempre despesas
                user_id=user_id,
            )
            # Adiciona às listas em memória
            transacoes_todas.append(nova_transacao)
            transacoes_user.append(nova_transacao)
        # Persiste todas as transações (incluindo as novas)
        self.trans_repo.save_all(transacoes_todas)

    def calendario_do_mes(self, user_id: str):
        """Gera matriz de calendário com subscrições por dia."""
        hoje = datetime.now()
        # Gera matriz de semanas do mês (0 = dia vazio)
        cal_matrix = calendar.monthcalendar(hoje.year, hoje.month)
        subs = self.sub_repo.list_by_user(user_id)
        # Dicionário: dia -> lista de subscrições
        subs_por_dia: Dict[int, List[Subscricao]] = {}
        # Agrupa subscrições por dia
        for sub in subs:
            subs_por_dia.setdefault(sub.dia, []).append(sub)
        # Calcula total mensal
        total = sum(sub.valor for sub in subs)
        # Retorna tupla com todos os dados necessários para o template
        return cal_matrix, subs_por_dia, calendar.month_name[hoje.month], hoje.year, total


class DashboardService:
    """Agregação de dados para o dashboard (saldo, receitas, despesas e gráficos)."""
    
    def __init__(self, trans_service: TransactionService, categoria_service: CategoriaService):
        """Inicializa com serviços de transações e categorias."""
        self.trans_service = trans_service
        self.categoria_service = categoria_service

    def resumo(self, user_id: str):
        """Agrega todos os dados necessários para exibir no dashboard."""
        # Obtém totais do utilizador
        receitas, despesas, saldo = self.trans_service.totais(user_id)
        # Obtém dados para gráfico de categorias
        nomes, valores = self.trans_service.por_categoria(user_id, self.categoria_service.listar())
        # Retorna dicionário com todos os dados agregados
        return {
            "saldo": saldo,
            "receitas": receitas,
            "despesas": despesas,
            "nomes_categorias": nomes,
            "valores_categorias": valores,
        }
