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
        self.user_repo = user_repo

    def register(self, nome: str, email: str, password: str) -> Utilizador:
        user = Utilizador(nome=nome, email=email, password=password)
        self.user_repo.add(user)
        return user

    def login(self, email: str, password: str) -> Utilizador | None:
        return self.user_repo.find_by_credentials(email, password)


class CategoriaService:
    """Gestão de categorias e salvaguarda da categoria automática de subscrições."""
    def __init__(self, categoria_repo: CategoriaRepository):
        self.categoria_repo = categoria_repo

    def listar(self) -> List[Categoria]:
        return self.categoria_repo.all()

    def criar(self, nome: str) -> Categoria:
        categoria = Categoria(nome=nome)
        self.categoria_repo.add(categoria)
        return categoria

    def eliminar(self, categoria_id: str):
        self.categoria_repo.delete(categoria_id)

    def obter_ou_criar_subscricoes(self) -> Categoria:
        existente = self.categoria_repo.find_by_name("Subscrições") or self.categoria_repo.find_by_name("Subscricoes")
        if existente:
            return existente
        nova = Categoria(id="cat_subs_auto", nome="Subscrições")
        self.categoria_repo.upsert(nova)
        return nova

    def as_dict(self) -> Dict[str, str]:
        return {c.id: c.nome for c in self.listar()}


class ServicoService:
    """Gestão do catálogo de serviços (nomes, ícones e grupos)."""
    def __init__(self, servico_repo: ServicoRepository):
        self.servico_repo = servico_repo

    def listar_agrupado(self) -> Dict[str, List[Servico]]:
        agrupado: Dict[str, List[Servico]] = {}
        for s in self.servico_repo.all():
            grupo = s.grupo or "Outros"
            agrupado.setdefault(grupo, []).append(s)
        return agrupado

    def criar(self, nome: str, icon: str, grupo: str):
        # evitar duplicados por nome
        existentes = self.servico_repo.all()
        if any(s.nome.lower() == nome.lower() for s in existentes):
            return
        self.servico_repo.add(Servico(nome=nome, icon=icon, grupo=grupo))


class TransactionService:
    """Regras de negócio para transações (CRUD, totais, gráficos e agrupamentos)."""
    def __init__(self, trans_repo: TransacaoRepository, categoria_service: CategoriaService):
        self.trans_repo = trans_repo
        self.categoria_service = categoria_service

    def listar_por_utilizador(self, user_id: str) -> List[dict]:
        transacoes = self.trans_repo.list_by_user(user_id)
        transacoes.sort(key=lambda t: (t.data, t.id))

        saldo = 0
        apresentados = []
        for t in transacoes:
            if t.tipo == "receita":
                saldo += t.valor
            else:
                saldo -= t.valor

            data_obj = t.data
            if isinstance(data_obj, str):
                try:
                    data_obj = datetime.strptime(data_obj, "%Y-%m-%d")
                except ValueError:
                    pass
            data_str = data_obj.strftime("%Y-%m-%d") if isinstance(data_obj, datetime) else str(t.data)
            apresentados.append({
                **t.to_dict(),
                "data": data_obj if isinstance(data_obj, datetime) else data_str,
                "data_str": data_str,
                "saldo_apos": saldo,
            })
        apresentados.reverse()
        return apresentados

    def criar(self, user_id: str, descricao: str, valor: float, data: str, categoria_id: str, tipo: str):
        nova = Transacao(
            descricao=descricao,
            valor=float(valor),
            data=data,
            categoria_id=categoria_id,
            tipo=tipo,
            user_id=user_id,
            id=f"t{int(datetime.now().timestamp())}",
        )
        self.trans_repo.add(nova)

    def editar(self, transacao_id: str, descricao: str, valor: float, data: str, categoria_id: str, tipo: str):
        todas = self.trans_repo.all()
        for t in todas:
            if t.id == transacao_id:
                t.descricao = descricao
                t.valor = float(valor)
                t.data = data
                t.categoria_id = categoria_id
                t.tipo = tipo
                break
        self.trans_repo.save_all(todas)

    def eliminar(self, transacao_id: str):
        self.trans_repo.delete(transacao_id)

    def totais(self, user_id: str) -> Tuple[float, float, float]:
        transacoes = self.trans_repo.list_by_user(user_id)
        receitas = sum(t.valor for t in transacoes if t.tipo == "receita")
        despesas = sum(t.valor for t in transacoes if t.tipo == "despesa")
        return receitas, despesas, receitas - despesas

    def grafico_semana(self, user_id: str) -> Tuple[List[str], List[float]]:
        hoje = datetime.now()
        transacoes = self.trans_repo.list_by_user(user_id)
        labels, valores = [], []
        for i in range(6, -1, -1):
            data_alvo = hoje - timedelta(days=i)
            data_str = data_alvo.strftime("%Y-%m-%d")
            dia_label = data_alvo.strftime("%d/%m")
            soma = 0
            for t in transacoes:
                data_cmp = t.data
                if not isinstance(data_cmp, str):
                    data_cmp = data_cmp.strftime("%Y-%m-%d")
                if data_cmp == data_str and t.tipo == "despesa":
                    soma += t.valor
            labels.append(dia_label)
            valores.append(soma)
        return labels, valores

    def por_categoria(self, user_id: str, categorias: List[Categoria]):
        transacoes = self.trans_repo.list_by_user(user_id)
        nomes, valores = [], []
        for c in categorias:
            total = sum(t.valor for t in transacoes if t.categoria_id == c.id and t.tipo == "despesa")
            if total > 0:
                nomes.append(c.nome)
                valores.append(total)
        return nomes, valores


class SubscricaoService:
    """Automação de subscrições: CRUD, lançamentos recorrentes e calendário."""
    def __init__(self, sub_repo: SubscricaoRepository, trans_repo: TransacaoRepository, categoria_service: CategoriaService):
        self.sub_repo = sub_repo
        self.trans_repo = trans_repo
        self.categoria_service = categoria_service

    def listar_por_utilizador(self, user_id: str) -> List[Subscricao]:
        return self.sub_repo.list_by_user(user_id)

    def criar(self, user_id: str, nome: str, valor: float, dia: int, icon: str):
        categoria = self.categoria_service.obter_ou_criar_subscricoes()
        nova = Subscricao(
            nome=nome,
            valor=float(valor),
            dia=int(dia),
            icon=icon,
            categoria_id=categoria.id,
            user_id=user_id,
            id=f"s{int(datetime.now().timestamp())}"
        )
        self.sub_repo.add(nova)

    def editar(self, sub_id: str, nome: str, valor: float, dia: int, icon: str):
        todas = self.sub_repo.all()
        for s in todas:
            if s.id == sub_id:
                s.nome = nome
                s.valor = float(valor)
                s.dia = int(dia)
                s.icon = icon
                break
        self.sub_repo.save_all(todas)

    def eliminar(self, sub_id: str):
        self.sub_repo.delete(sub_id)

    def total_mensal(self, user_id: str) -> float:
        return sum(s.valor for s in self.sub_repo.list_by_user(user_id))

    def processar_automaticas(self, user_id: str):
        subs = self.sub_repo.list_by_user(user_id)
        transacoes_todas = self.trans_repo.all()
        transacoes_user = [t for t in transacoes_todas if t.user_id == user_id]
        hoje = datetime.now()
        _, ultimo_dia_mes = calendar.monthrange(hoje.year, hoje.month)

        for sub in subs:
            dia_cobranca = min(sub.dia, ultimo_dia_mes)
            ja_pago = False
            for t in transacoes_user:
                data_t = t.data
                if isinstance(data_t, str):
                    try:
                        data_t = datetime.strptime(data_t, "%Y-%m-%d")
                    except ValueError:
                        continue
                if (
                    data_t.month == hoje.month and
                    data_t.year == hoje.year and
                    t.descricao == sub.nome and
                    abs(t.valor - sub.valor) < 1e-6
                ):
                    ja_pago = True
                    break
            if ja_pago:
                continue

            # criar transacao
            nova_transacao = Transacao(
                id=f"auto_{int(datetime.now().timestamp())}_{sub.dia}",
                descricao=sub.nome,
                valor=sub.valor,
                data=f"{hoje.year}-{hoje.month:02d}-{dia_cobranca:02d}",
                categoria_id=sub.categoria_id,
                tipo="despesa",
                user_id=user_id,
            )
            transacoes_todas.append(nova_transacao)
            transacoes_user.append(nova_transacao)
        # Persistir
        self.trans_repo.save_all(transacoes_todas)

    def calendario_do_mes(self, user_id: str):
        hoje = datetime.now()
        cal_matrix = calendar.monthcalendar(hoje.year, hoje.month)
        subs = self.sub_repo.list_by_user(user_id)
        subs_por_dia: Dict[int, List[Subscricao]] = {}
        for sub in subs:
            subs_por_dia.setdefault(sub.dia, []).append(sub)
        total = sum(sub.valor for sub in subs)
        return cal_matrix, subs_por_dia, calendar.month_name[hoje.month], hoje.year, total


class DashboardService:
    """Agregação de dados para o dashboard (saldo, receitas, despesas e gráficos)."""
    def __init__(self, trans_service: TransactionService, categoria_service: CategoriaService):
        self.trans_service = trans_service
        self.categoria_service = categoria_service

    def resumo(self, user_id: str):
        receitas, despesas, saldo = self.trans_service.totais(user_id)
        nomes, valores = self.trans_service.por_categoria(user_id, self.categoria_service.listar())
        return {
            "saldo": saldo,
            "receitas": receitas,
            "despesas": despesas,
            "nomes_categorias": nomes,
            "valores_categorias": valores,
        }
