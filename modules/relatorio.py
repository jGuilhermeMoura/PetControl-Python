import re
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo


from repositories.financeiro_repository import (
    calcular_saldo,
    listar_movimentacoes
)


# ============================================================
# CONFIGURAÇÕES VISUAIS DOS GRÁFICOS
# Altere estas cores para personalizar os gráficos.
# ============================================================

GRAFICO_FUNDO = "#F4F6F9"
GRAFICO_PLOT_FUNDO = "#F4F6F9"
GRAFICO_COR_SERIE = "#4CBBFF"
GRAFICO_COR_TEXTO = "#202A33"
GRAFICO_COR_EIXO = "#C8D4DD"
GRAFICO_COR_GRADE = "#DCE4EA"
GRAFICO_COR_HOVER = "#FFFFFF"
GRAFICO_COR_BORDA_HOVER = "#4CBBFF"

GRAFICO_FONTE = "Inter, Segoe UI, sans-serif"
GRAFICO_TAMANHO_FONTE = 12
GRAFICO_TAMANHO_TITULO = 16
GRAFICO_ALTURA = 350

# ============================================================
# CONFIGURAÇÕES GERAIS
# ============================================================

FUSO_HORARIO = ZoneInfo("America/Fortaleza")
MOEDA_ZERO = Decimal("0")


# ============================================================
# CACHE E CONSULTAS
# ============================================================

@st.cache_data(ttl=60)
def carregar_movimentacoes():
    movimentacoes = listar_movimentacoes()

    registros = []

    for item in movimentacoes:
        registros.append({
            "data": date.fromisoformat(item["data"]),
            "tipo": item["tipo"],
            "descricao": item["descricao"],
            "categoria": item["categoria"],
            "valor": (
                Decimal(str(item["valor_centavos"]))
                / Decimal("100")
            ),
            "origem": item["origem"]
        })

    return registros


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def gerar_chave(texto):
    texto = str(texto).lower()
    texto = re.sub(r"[^a-z0-9]+", "_", texto)
    return texto.strip("_")


def converter_data(timestamp):
    if not timestamp:
        return None

    data = datetime.fromisoformat(
        str(timestamp).replace("Z", "+00:00")
    )

    if data.tzinfo is None:
        data = data.replace(tzinfo=ZoneInfo("UTC"))

    return data.astimezone(FUSO_HORARIO)


def formatar_reais(valor):
    valor = Decimal(str(valor or 0))

    formatado = f"{valor:,.2f}"

    formatado = (
        formatado
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )

    return f"R$ {formatado}"


# ============================================================
# TABELAS
# ============================================================

def mostrar_tabela(dados, chave):
    if not dados:
        st.info("Nenhum registro encontrado.")
        return

    df = pd.DataFrame(dados)

    # Estilização da tabela HTML gerada pelo Pandas.
    # As cores podem ser alteradas nas configurações abaixo.

    estilo = (
        df.style
        .set_table_styles([
            {
                "selector": "table",
                "props": [
                    ("width", "100%"),
                    ("border-collapse", "collapse"),
                    ("background-color", "#FFFFFF"),
                    ("font-family", "Inter, Segoe UI, sans-serif"),
                    ("font-size", "13px"),
                    ("border", "1px solid #DCE4EA"),
                ]
            },
            {
                "selector": "th",
                "props": [
                    ("background-color", "#EAF3F8"),
                    ("color", "#202A33"),
                    ("font-weight", "700"),
                    ("padding", "12px"),
                    ("border-bottom", "1px solid #DCE4EA"),
                    ("text-align", "left"),
                ]
            },
            {
                "selector": "td",
                "props": [
                    ("background-color", "#FFFFFF"),
                    ("color", "#35434E"),
                    ("padding", "11px"),
                    ("border-bottom", "1px solid #DCE4EA"),
                ]
            },
            {
                "selector": "tr:hover td",
                "props": [
                    ("background-color", "#F0F8FD"),
                ]
            },
        ])
    )

    with st.container(key=f"relatorio_tabela_{chave}"):
        st.table(estilo)


# ============================================================
# PREPARAÇÃO DAS VENDAS
# ============================================================

def preparar_transacoes(transacoes):
    resultado = []

    for transacao in transacoes:

        status = transacao.get("status", "")

        if status not in ("SUCCESSFUL", "REFUNDED"):
            continue

        if transacao.get("currency") != "BRL":
            continue

        data_hora = converter_data(
            transacao.get("timestamp")
        )

        if data_hora is None:
            continue

        valor = Decimal(
            str(transacao.get("amount", 0) or 0)
        )

        reembolso = Decimal(
            str(transacao.get("refunded_amount", 0) or 0)
        )

        if transacao.get("type", "PAYMENT") == "REFUND":
            bruto = MOEDA_ZERO
            reembolso = valor
        else:
            bruto = valor

            if status == "REFUNDED" and reembolso == MOEDA_ZERO:
                reembolso = valor

        liquido = max(
            MOEDA_ZERO,
            bruto - reembolso
        )

        resultado.append({
            "data": data_hora.date(),
            "data_hora": data_hora,
            "codigo": transacao.get("transaction_code", ""),
            "cartao": transacao.get("card_type", "Não informado"),
            "status": status,
            "bruto": bruto,
            "reembolso": reembolso,
            "liquido": liquido,
        })

    resultado.sort(
        key=lambda item: item["data_hora"],
        reverse=True
    )

    return resultado


def filtrar_por_periodo(registros, inicio, fim):
    return [
        registro
        for registro in registros
        if inicio <= registro["data"] <= fim
    ]


# ============================================================
# GRÁFICOS PLOTLY
# ============================================================

def mostrar_grafico_periodo(
    registros,
    campo_valor,
    inicio,
    fim,
    titulo
):
    if inicio > fim:
        return

    agrupar_por_mes = (fim - inicio).days > 60
    valores = {}

    for registro in registros:
        dia = registro["data"]

        if agrupar_por_mes:
            periodo = dia.replace(day=1)
        else:
            periodo = dia

        valores[periodo] = (
            valores.get(periodo, MOEDA_ZERO)
            + registro[campo_valor]
        )

    periodos = []

    if agrupar_por_mes:
        atual = inicio.replace(day=1)
        ultimo = fim.replace(day=1)

        while atual <= ultimo:
            periodos.append(atual)

            if atual.month == 12:
                atual = date(atual.year + 1, 1, 1)
            else:
                atual = date(atual.year, atual.month + 1, 1)

    else:
        atual = inicio

        while atual <= fim:
            periodos.append(atual)
            atual += timedelta(days=1)

    rotulos = [
        periodo.strftime("%m/%Y")
        if agrupar_por_mes
        else periodo.strftime("%d/%m")
        for periodo in periodos
    ]

    valores_grafico = [
        float(valores.get(periodo, MOEDA_ZERO))
        for periodo in periodos
    ]

    figura = go.Figure()

    figura.add_trace(
        go.Bar(
            x=rotulos,
            y=valores_grafico,
            name="Valor",
            marker=dict(
                color=GRAFICO_COR_SERIE,
                line=dict(
                    color=GRAFICO_COR_SERIE,
                    width=1
                )
            ),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Valor: R$ %{y:,.2f}"
                "<extra></extra>"
            )
        )
    )

    figura.update_layout(
        title=dict(
            text=titulo,
            font=dict(
                family=GRAFICO_FONTE,
                size=GRAFICO_TAMANHO_TITULO,
                color=GRAFICO_COR_TEXTO
            )
        ),
        height=GRAFICO_ALTURA,
        paper_bgcolor=GRAFICO_FUNDO,
        plot_bgcolor=GRAFICO_PLOT_FUNDO,
        font=dict(
            family=GRAFICO_FONTE,
            size=GRAFICO_TAMANHO_FONTE,
            color=GRAFICO_COR_TEXTO
        ),
        margin=dict(
            l=20,
            r=20,
            t=65,
            b=35
        ),
        showlegend=False,
        hoverlabel=dict(
            bgcolor=GRAFICO_COR_HOVER,
            bordercolor=GRAFICO_COR_BORDA_HOVER,
            font=dict(
                color=GRAFICO_COR_TEXTO,
                family=GRAFICO_FONTE
            )
        ),
        xaxis=dict(
            title=None,
            showgrid=False,
            showline=True,
            linecolor=GRAFICO_COR_EIXO,
            tickfont=dict(color=GRAFICO_COR_TEXTO)
        ),
        yaxis=dict(
            title="Valor em R$",
            showgrid=True,
            gridcolor=GRAFICO_COR_GRADE,
            zeroline=False,
            tickfont=dict(color=GRAFICO_COR_TEXTO),
            title_font=dict(color=GRAFICO_COR_TEXTO),
            tickprefix="R$ "
        )
    )

    chave = gerar_chave(titulo)

    with st.container(key=f"relatorio_grafico_{chave}"):
        st.plotly_chart(
            figura,
            use_container_width=True,
            config={
                "displayModeBar": True,
                "displaylogo": False,
                "responsive": True
            },
            key=f"grafico_plotly_{chave}"
        )


# ============================================================
# RELATÓRIO DE VENDAS
# ============================================================

def mostrar_vendas_periodo(
    titulo,
    transacoes,
    inicio,
    fim
):
    selecionadas = filtrar_por_periodo(
        transacoes,
        inicio,
        fim
    )

    bruto = sum(
        (item["bruto"] for item in selecionadas),
        MOEDA_ZERO
    )

    reembolsos = sum(
        (item["reembolso"] for item in selecionadas),
        MOEDA_ZERO
    )

    liquido = sum(
        (item["liquido"] for item in selecionadas),
        MOEDA_ZERO
    )

    chave = gerar_chave(titulo)

    st.subheader(titulo)

    with st.container(key=f"relatorio_metricas_vendas_{chave}"):
        col1, col2, col3 = st.columns(3)

        col1.metric("Vendas brutas", formatar_reais(bruto))
        col2.metric("Reembolsos", formatar_reais(reembolsos))
        col3.metric(
            "Vendas após reembolsos",
            formatar_reais(liquido)
        )

    st.caption(f"{len(selecionadas)} transação(ões)")

    if not selecionadas:
        with st.container(key=f"relatorio_aviso_vendas_{chave}"):
            st.info("Nenhuma venda encontrada neste período.")
        return

    mostrar_grafico_periodo(
        registros=selecionadas,
        campo_valor="bruto",
        inicio=inicio,
        fim=fim,
        titulo=f"Faturamento de vendas - {titulo}"
    )

    linhas = [
        {
            "Data": item["data_hora"].strftime("%d/%m/%Y %H:%M"),
            "Código": item["codigo"],
            "Cartão": item["cartao"],
            "Status": item["status"],
            "Valor bruto": formatar_reais(item["bruto"]),
            "Reembolso": formatar_reais(item["reembolso"]),
            "Líquido": formatar_reais(item["liquido"]),
        }
        for item in selecionadas
    ]

    mostrar_tabela(linhas, f"vendas_{chave}")


# ============================================================
# PREPARAÇÃO DOS DEPÓSITOS
# ============================================================

def preparar_depositos(recebimentos):
    unicos = {}

    for recebimento in recebimentos:

        identificador = recebimento.get("identificador")
        data_texto = recebimento.get("data")

        try:
            data_deposito = date.fromisoformat(
                str(data_texto)[:10]
            )

            valor_centavos = int(
                recebimento.get("valor_centavos", 0)
            )

        except (TypeError, ValueError):
            continue

        if valor_centavos <= 0:
            continue

        unicos[str(identificador)] = {
            "data": data_deposito,
            "identificador": str(identificador),
            "valor": Decimal(valor_centavos) / Decimal("100"),
            "descricao": recebimento.get(
                "descricao",
                "Depósito SumUp"
            ),
        }

    return sorted(
        unicos.values(),
        key=lambda item: (
            item["data"],
            item["identificador"]
        ),
        reverse=True
    )


# ============================================================
# RELATÓRIO DE DEPÓSITOS
# ============================================================

def mostrar_depositos_periodo(
    titulo,
    depositos,
    inicio,
    fim
):
    selecionados = [
        deposito
        for deposito in depositos
        if inicio <= deposito["data"] <= fim
    ]

    total = sum(
        (item["valor"] for item in selecionados),
        MOEDA_ZERO
    )

    chave = gerar_chave(titulo)

    st.subheader(titulo)

    with st.container(key=f"relatorio_metricas_depositos_{chave}"):
        col1, col2 = st.columns(2)

        col1.metric("Total depositado", formatar_reais(total))
        col2.metric("Quantidade de depósitos", len(selecionados))

    if not selecionados:
        with st.container(key=f"relatorio_aviso_depositos_{chave}"):
            st.info("Nenhum depósito confirmado neste período.")
        return

    mostrar_grafico_periodo(
        registros=selecionados,
        campo_valor="valor",
        inicio=inicio,
        fim=fim,
        titulo=f"Depósitos recebidos - {titulo}"
    )

    linhas = [
        {
            "Data": item["data"].strftime("%d/%m/%Y"),
            "ID do evento": item["identificador"],
            "Descrição": item["descricao"],
            "Valor depositado": formatar_reais(item["valor"]),
        }
        for item in selecionados
    ]

    mostrar_tabela(linhas, f"depositos_{chave}")


# ============================================================
# FILTROS DE PERÍODO
# ============================================================

def mostrar_filtros_periodo(
    registros,
    funcao_exibir,
    prefixo
):
    hoje = datetime.now(FUSO_HORARIO).date()

    inicio_semana = hoje - timedelta(days=hoje.weekday())
    fim_semana = inicio_semana + timedelta(days=6)

    inicio_mes = hoje.replace(day=1)

    if hoje.month == 12:
        proximo_mes = date(hoje.year + 1, 1, 1)
    else:
        proximo_mes = date(hoje.year, hoje.month + 1, 1)

    fim_mes = proximo_mes - timedelta(days=1)

    inicio_ano = hoje.replace(month=1, day=1)
    fim_ano = hoje.replace(month=12, day=31)

    chave = gerar_chave(prefixo)

    with st.container(key=f"relatorio_filtros_periodo_{chave}"):

        aba_hoje, aba_dia, aba_semana, aba_mes, aba_ano = st.tabs([
            "Hoje",
            "Dia escolhido",
            "Semana",
            "Mês",
            "Ano"
        ])

        with aba_hoje:
            funcao_exibir(
                f"{prefixo} de hoje",
                registros,
                hoje,
                hoje
            )

        with aba_dia:
            with st.container(key=f"relatorio_date_dia_escolhido_{chave}"):
                dia_escolhido = st.date_input(
                    "Escolher data",
                    value=hoje,
                    key=f"{chave}_dia_escolhido",
                )

            funcao_exibir(
                f"{prefixo} de {dia_escolhido.strftime('%d/%m/%Y')}",
                registros,
                dia_escolhido,
                dia_escolhido
            )

        with aba_semana:
            funcao_exibir(
                f"{prefixo} da semana",
                registros,
                inicio_semana,
                fim_semana
            )

        with aba_mes:
            funcao_exibir(
                f"{prefixo} do mês",
                registros,
                inicio_mes,
                fim_mes
            )

        with aba_ano:
            funcao_exibir(
                f"{prefixo} do ano",
                registros,
                inicio_ano,
                fim_ano
            )



# ============================================================
# EXIBIÇÃO DAS MOVIMENTAÇÕES FINANCEIRAS
# ============================================================

def mostrar_movimentacoes_periodo(
    titulo,
    movimentacoes,
    inicio,
    fim
):
    selecionadas = filtrar_por_periodo(
        movimentacoes,
        inicio,
        fim
    )

    entradas = sum(
        (
            item["valor"]
            for item in selecionadas
            if item["tipo"] == "ENTRADA"
        ),
        MOEDA_ZERO
    )

    saidas = sum(
        (
            item["valor"]
            for item in selecionadas
            if item["tipo"] == "SAIDA"
        ),
        MOEDA_ZERO
    )

    resultado = entradas - saidas

    chave = gerar_chave(titulo)

    st.subheader(titulo)

    with st.container(key=f"relatorio_metricas_{chave}"):
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Entradas",
            formatar_reais(entradas)
        )

        col2.metric(
            "Saídas",
            formatar_reais(saidas)
        )

        col3.metric(
            "Resultado líquido",
            formatar_reais(resultado)
        )

    st.caption(
        f"{len(selecionadas)} movimentação(ões)"
    )

    if not selecionadas:
        st.info("Nenhuma movimentação encontrada neste período.")
        return

    registros_grafico = [
        {
            **item,
            "valor_grafico": (
                item["valor"]
                if item["tipo"] == "ENTRADA"
                else -item["valor"]
            )
        }
        for item in selecionadas
    ]

    mostrar_grafico_periodo(
        registros=registros_grafico,
        campo_valor="valor_grafico",
        inicio=inicio,
        fim=fim,
        titulo=f"Resultado financeiro - {titulo}"
    )

    linhas = [
        {
            "Data": item["data"].strftime("%d/%m/%Y"),
            "Descrição": item["descricao"],
            "Tipo": item["tipo"],
            "Categoria": item["categoria"],
            "Valor": formatar_reais(
                item["valor"]
                if item["tipo"] == "ENTRADA"
                else -item["valor"]
            ),
            "Origem": item["origem"]
        }
        for item in selecionadas
    ]

    mostrar_tabela(linhas, f"movimentacoes_{chave}")


# ============================================================
# TELA PRINCIPAL
# ============================================================

def mostrar_relatorio():
    with st.container(key="relatorio_page"):

        movimentacoes = carregar_movimentacoes()

        saldo_centavos = calcular_saldo()

        total_entradas = sum(
            (
                item["valor"]
                for item in movimentacoes
                if item["tipo"] == "ENTRADA"
            ),
            MOEDA_ZERO
        )

        total_saidas = sum(
            (
                item["valor"]
                for item in movimentacoes
                if item["tipo"] == "SAIDA"
            ),
            MOEDA_ZERO
        )

        st.title("Relatório financeiro")

        st.caption(
            "Acompanhamento das entradas e saídas registradas no PetControl."
        )

        if st.button(
            "Atualizar relatório",
            key="atualizar_relatorio"
        ):
            carregar_movimentacoes.clear()
            st.rerun()

        with st.container(key="relatorio_metricas_principais"):

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Saldo atual",
                formatar_reais(
                    Decimal(str(saldo_centavos)) / Decimal("100")
                )
            )

            col2.metric(
                "Total de entradas",
                formatar_reais(total_entradas)
            )

            col3.metric(
                "Total de saídas",
                formatar_reais(total_saidas)
            )

        st.divider()

        mostrar_filtros_periodo(
            movimentacoes,
            mostrar_movimentacoes_periodo,
            "Movimentações"
        )
