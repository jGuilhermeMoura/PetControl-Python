
import streamlit as st
import time

from datetime import date
from decimal import Decimal

from database.connection import conectar, devolver_conexao

from repositories.financeiro_repository import calcular_saldo
from repositories.atendimento_repository import listar_atendimentos


# ============================================================
# FORMATAÇÃO
# ============================================================

def formatar_reais(centavos):
    valor = Decimal(str(centavos or 0)) / Decimal("100")

    formatado = f"{valor:,.2f}"

    formatado = (
        formatado
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )

    return f"R$ {formatado}"


# ============================================================
# CONSULTAS AO BANCO
# ============================================================


def carregar_indicadores():
    conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM clientes WHERE ativo = 1)
                    AS clientes,
                (SELECT COUNT(*) FROM animais WHERE ativo = 1)
                    AS animais,
                (SELECT COUNT(*) FROM planos_recorrentes WHERE ativo = 1)
                    AS planos
            """
        ).fetchone()

        if resultado is None:
            return {
                "clientes": 0,
                "animais": 0,
                "planos": 0,
            }

        return {
            "clientes": resultado["clientes"],
            "animais": resultado["animais"],
            "planos": resultado["planos"],
        }

    finally:
        devolver_conexao(conexao)


# ============================================================
# ATENDIMENTOS
# ============================================================

def carregar_resumo_atendimentos():

    hoje = date.today()
    inicio_mes = hoje.replace(day=1)

    # Buscar todos os atendimentos do mês em uma única chamada
    atendimentos_mes = listar_atendimentos(
        inicio_mes,
        hoje
    )

    # Separar os atendimentos de hoje em memória
    atendimentos_hoje = [
        item
        for item in atendimentos_mes
        if item["data"] == hoje
    ]

    total_hoje = len(atendimentos_hoje)

    concluidos_hoje = sum(
        1
        for item in atendimentos_hoje
        if item["status"] == "Concluído"
    )

    agendados_hoje = sum(
        1
        for item in atendimentos_hoje
        if item["status"] in ("Agendado", "Agendada")
    )

    concluidos_mes = sum(
        1
        for item in atendimentos_mes
        if item["status"] == "Concluído"
    )

    return {
        "total_hoje": total_hoje,
        "agendados_hoje": agendados_hoje,
        "concluidos_hoje": concluidos_hoje,
        "total_mes": len(atendimentos_mes),
        "concluidos_mes": concluidos_mes,
        "lista_hoje": atendimentos_hoje,
    }


# ============================================================
# DASHBOARD
# ============================================================

def mostrar_dashboard():

    st.title("Dashboard")
    st.caption("Visão geral da gestão do PetControl")

    # ========================================================
    # CARREGAMENTO DOS DADOS
    # ========================================================

    try:
        inicio = time.perf_counter()

        indicadores = carregar_indicadores()
        print(f"Indicadores: {time.perf_counter() - inicio:.2f}s")

        inicio = time.perf_counter()

        atendimentos = carregar_resumo_atendimentos()
        print(f"Atendimentos: {time.perf_counter() - inicio:.2f}s")

        inicio = time.perf_counter()

        saldo = calcular_saldo()
        print(f"Saldo: {time.perf_counter() - inicio:.2f}s")

    except Exception as erro:
        st.error("Não foi possível carregar os dados do Dashboard.")
        st.exception(erro)
        return

    # ========================================================
    # VISÃO GERAL
    # ========================================================

    st.subheader("Visão geral do petshop")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Clientes cadastrados",
        indicadores["clientes"]
    )

    col2.metric(
        "Pets cadastrados",
        indicadores["animais"]
    )

    col3.metric(
        "Planos ativos",
        indicadores["planos"]
    )

    st.divider()

    # ========================================================
    # ATENDIMENTOS
    # ========================================================

    st.subheader("Atendimentos")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Hoje",
        atendimentos["total_hoje"]
    )

    col2.metric(
        "Agendados hoje",
        atendimentos["agendados_hoje"]
    )

    col3.metric(
        "Concluídos hoje",
        atendimentos["concluidos_hoje"]
    )

    col4.metric(
        "No mês",
        atendimentos["total_mes"]
    )

    st.caption(
        f'{atendimentos["concluidos_mes"]} atendimento(s) '
        "concluído(s) neste mês."
    )

    # ========================================================
    # AGENDA DE HOJE
    # ========================================================

    st.divider()

    st.subheader("Agenda de hoje")

    lista_hoje = atendimentos["lista_hoje"]

    if not lista_hoje:

        st.info("Não existem atendimentos registrados para hoje.")

    else:

        for item in lista_hoje:

            horario = item.get("horario") or "--:--"
            animal = item.get("animal") or "Pet não informado"
            dono = item.get("dono") or "Cliente não informado"
            servico = item.get("servico") or "Serviço não informado"
            status = item.get("status") or "Sem status"

            col1, col2, col3 = st.columns([1, 3, 2])

            col1.write(f"**{horario}**")

            col2.write(f"**{animal}**")
            col2.caption(f"{dono} · {servico}")

            if status == "Concluído":
                col3.success(status)
            elif status in ("Agendado", "Agendada"):
                col3.info(status)
            else:
                col3.write(status)

    # ========================================================
    # FINANCEIRO
    # ========================================================

    st.divider()

    st.subheader("Financeiro")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Saldo atual",
        formatar_reais(saldo)
    )

    col2.metric(
        "Valor a receber",
        "Não disponível"
    )

    col3.metric(
        "Vendas do mês",
        "Não disponível"
    )

    st.caption(
        "O saldo atual representa o valor registrado no PetControl. "
        "A integração com a SumUp está desativada nesta versão de demonstração."
    )

    st.caption(
        "O saldo atual representa o valor registrado no PetControl. "
        "O valor a receber não está incluído nesse saldo."
    )
