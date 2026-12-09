import streamlit as st
from datetime import date

from repositories.financeiro_repository import (
    registrar_movimentacao,
    listar_movimentacoes,
    calcular_saldo,
    excluir_movimentacao,
    atualizar_descricao_movimentacao
)


def formatar_reais(centavos):
    return (
        f"R$ {centavos / 100:,.2f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def mostrar_financeiro():
    with st.container(key="financeiro_page"):

        st.header("Financeiro")

        if "menssagem" not in st.session_state:
            st.session_state.menssagem = None

        if st.session_state.menssagem:
            st.success(st.session_state.menssagem)
            st.session_state.menssagem = None

        saldo = calcular_saldo()

        st.metric(
            "Saldo financeiro do PetControl",
            formatar_reais(saldo)
        )

        st.divider()

        aba_entrada, aba_saida, aba_historico = st.tabs([
            "+ Entrada",
            "- Saída",
            "Histórico"
        ])

        # ====================================================
        # ENTRADA
        # ====================================================

        with aba_entrada:
            st.subheader("Registrar entrada")

            with st.form("form_entrada"):

                descricao = st.text_input("Descrição")

                valor = st.number_input(
                    "Valor (R$)",
                    min_value=0.01,
                    step=1.00,
                    format="%.2f"
                )

                with st.container(key="financeiro_select_categoria_entrada"):
                    categoria = st.selectbox(
                        "Categoria",
                        ["Serviço", "Outros"],
                        key="categoria_entrada"
                    )

                with st.container(key="financeiro_date_entrada"):
                    data = st.date_input(
                        "Data",
                        value=date.today(),
                        key="data_entrada"
                    )

                enviar = st.form_submit_button(
                    "Registrar entrada"
                )

                if enviar:
                    if not descricao.strip():
                        st.error("Informe uma descrição.")

                    else:
                        registrar_movimentacao(
                            descricao=descricao.strip(),
                            tipo="ENTRADA",
                            valor_centavos=round(valor * 100),
                            categoria=categoria,
                            data=data.isoformat()
                        )

                        st.session_state.menssagem = (
                            "Entrada registrada"
                        )
                        st.rerun()

        # ====================================================
        # SAÍDA
        # ====================================================

        with aba_saida:
            st.subheader("Registrar saída")

            with st.form("form_saida"):

                descricao = st.text_input(
                    "Descrição",
                    key="descricao_saida"
                )

                valor = st.number_input(
                    "Valor (R$)",
                    min_value=0.01,
                    step=1.00,
                    format="%.2f",
                    key="valor_saida"
                )

                with st.container(key="financeiro_select_categoria_saida"):
                    categoria = st.selectbox(
                        "Categoria",
                        ["PIX", "Despesas", "Outros"],
                        key="categoria_saida"
                    )

                with st.container(key="financeiro_date_saida"):
                    data = st.date_input(
                        "Data",
                        value=date.today(),
                        key="data_saida"
                    )

                enviar = st.form_submit_button(
                    "Registrar saída"
                )

                if enviar:
                    if not descricao.strip():
                        st.error("Informe uma descrição.")

                    else:
                        registrar_movimentacao(
                            descricao=descricao.strip(),
                            tipo="SAIDA",
                            valor_centavos=round(valor * 100),
                            categoria=categoria,
                            data=data.isoformat()
                        )

                        st.session_state.menssagem = (
                            "Saída registrada"
                        )
                        st.rerun()

        # ====================================================
        # HISTÓRICO
        # ====================================================

        with aba_historico:
            st.subheader("Histórico de movimentações")

            with st.container(key="financeiro_date_historico"):
                data_historico = st.date_input(
                    "Escolher dia do histórico",
                    value=date.today(),
                    key="data_historico"
                )

            movimentacoes = listar_movimentacoes()

            movimentacoes_do_dia = [
                mov
                for mov in movimentacoes
                if mov["data"] == data_historico.isoformat()
            ]

            st.caption(
                f"Movimentações de "
                f"{data_historico.strftime('%d/%m/%Y')}"
            )

            if not movimentacoes_do_dia:
                st.info(
                    "Nenhuma movimentação registrada neste dia."
                )

            else:
                total_entradas = sum(
                    mov["valor_centavos"]
                    for mov in movimentacoes_do_dia
                    if mov["tipo"] == "ENTRADA"
                )

                total_saidas = sum(
                    mov["valor_centavos"]
                    for mov in movimentacoes_do_dia
                    if mov["tipo"] == "SAIDA"
                )

                col1, col2 = st.columns(2)

                col1.metric(
                    "Entradas",
                    formatar_reais(total_entradas)
                )

                col2.metric(
                    "Saídas",
                    formatar_reais(total_saidas)
                )

                st.divider()

                for mov in movimentacoes_do_dia:

                    em_edicao = (
                        st.session_state.get(
                            "movimentacao_em_edicao"
                        ) == mov["id"]
                    )

                    # ----------------------------------------
                    # EDIÇÃO DA DESCRIÇÃO
                    # ----------------------------------------

                    if em_edicao:

                        nova_descricao = st.text_input(
                            "Editar descrição",
                            value=mov["descricao"],
                            key=f"descricao_editada_{mov['id']}"
                        )

                        col1, col2 = st.columns(2)

                        if col1.button(
                            "Salvar",
                            key=f"salvar_descricao_{mov['id']}",
                            type="primary"
                        ):
                            if not (nova_descricao or "").strip():
                                st.error(
                                    "A descrição não pode ficar vazia."
                                )

                            else:
                                atualizar_descricao_movimentacao(
                                    mov["id"],
                                    (nova_descricao or "").strip()
                                )

                                st.session_state.pop(
                                    "movimentacao_em_edicao",
                                    None
                                )

                                st.rerun()

                        if col2.button(
                            "Cancelar",
                            key=f"cancelar_descricao_{mov['id']}"
                        ):
                            st.session_state.pop(
                                "movimentacao_em_edicao",
                                None
                            )
                            st.rerun()

                    # ----------------------------------------
                    # EXIBIÇÃO DA MOVIMENTAÇÃO
                    # ----------------------------------------

                    else:

                        col1, col2, col3, col4 = st.columns(
                            [3, 1.5, 2, 1]
                        )

                        entrada = mov["tipo"] == "ENTRADA"

                        simbolo = "↙" if entrada else "↗"

                        col1.write(
                            f"{simbolo} **{mov['descricao']}**"
                        )

                        col2.write(
                            "Entrada" if entrada else "Saída"
                        )

                        col3.write(
                            formatar_reais(mov["valor_centavos"])
                        )

                        if mov["categoria"] == "SALDO_INICIAL":
                            col4.write("Inicial")

                        elif mov["origem"] == "SUMUP":

                            if col4.button(
                                "✎",
                                key=f"editar_{mov['id']}",
                                help="Editar descrição"
                            ):
                                st.session_state.movimentacao_em_edicao = (
                                    mov["id"]
                                )
                                st.rerun()
