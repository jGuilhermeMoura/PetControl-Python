
import streamlit as st
from datetime import date, timedelta

from repositories.atendimento_repository import (
    listar_atendimentos,
    atualizar_status_atendimento
)


def mostrar_atendimentos():

    st.title("Atendimentos")
    st.caption("Visualização semanal dos atendimentos do pet shop.")

    hoje = date.today()
    segunda_atual = hoje - timedelta(days=hoje.weekday())

    nomes_dias = [
        "Segunda",
        "Terça",
        "Quarta",
        "Quinta",
        "Sexta",
        "Sábado"
    ]

    if "semana_atendimentos" not in st.session_state:
        st.session_state.semana_atendimentos = segunda_atual

    if "dia_atendimentos" not in st.session_state:
        if hoje.weekday() == 6:
            dia_inicial = segunda_atual + timedelta(days=5)
        else:
            dia_inicial = hoje

        st.session_state.dia_atendimentos = dia_inicial

    inicio_semana = st.session_state.semana_atendimentos
    fim_semana = inicio_semana + timedelta(days=5)

    datas_exibidas = [
        inicio_semana + timedelta(days=i)
        for i in range(6)
    ]

    if st.session_state.dia_atendimentos not in datas_exibidas:
        st.session_state.dia_atendimentos = datas_exibidas[0]

    # ============================================================
    # NAVEGAÇÃO ENTRE SEMANAS
    # ============================================================

    col_anterior, col_titulo, col_proxima = st.columns([1, 4, 1])

    with col_anterior:
        if st.button("◀", key="semana_anterior"):
            st.session_state.semana_atendimentos -= timedelta(days=7)
            st.session_state.dia_atendimentos = (
                st.session_state.semana_atendimentos
            )
            st.rerun()

    with col_titulo:
        st.markdown(
            f"<h4 style='text-align:center'>"
            f"{inicio_semana.strftime('%d/%m/%Y')} até "
            f"{fim_semana.strftime('%d/%m/%Y')}"
            f"</h4>",
            unsafe_allow_html=True
        )

    with col_proxima:
        if st.button("▶", key="proxima_semana"):
            st.session_state.semana_atendimentos += timedelta(days=7)
            st.session_state.dia_atendimentos = (
                st.session_state.semana_atendimentos
            )
            st.rerun()

    # ============================================================
    # BUSCAR ATENDIMENTOS DA SEMANA
    # ============================================================

    atendimentos = listar_atendimentos(
        inicio_semana,
        fim_semana
    )

    atendimentos_por_dia = {}

    for atendimento in atendimentos:
        data_atendimento = atendimento["data"]

        if data_atendimento not in atendimentos_por_dia:
            atendimentos_por_dia[data_atendimento] = []

        atendimentos_por_dia[data_atendimento].append(atendimento)

    # ============================================================
    # CALENDÁRIO SEMANAL
    # ============================================================

    st.divider()
    st.subheader("Calendário semanal")

    # Container exclusivo para personalizar os seletores de dias
    with st.container(key="atendimento_dias"):

        colunas = st.columns(6)

        for indice, coluna in enumerate(colunas):

            data_dia = datas_exibidas[indice]

            quantidade = len(
                atendimentos_por_dia.get(data_dia, [])
            )

            selecionado = (
                st.session_state.dia_atendimentos == data_dia
            )

            with coluna:
                if st.button(
                    f"{nomes_dias[indice]}\n"
                    f"{data_dia.strftime('%d/%m')}\n"
                    f"{quantidade} pets",
                    key=f"dia_{data_dia.isoformat()}",
                    use_container_width=True,
                    type="primary" if selecionado else "secondary"
                ):
                    st.session_state.dia_atendimentos = data_dia
                    st.rerun()

    # ============================================================
    # ATENDIMENTOS DO DIA SELECIONADO
    # ============================================================

    dia_selecionado = st.session_state.dia_atendimentos

    st.divider()

    st.subheader(
        f"Atendimentos de {nomes_dias[dia_selecionado.weekday()]}, "
        f"{dia_selecionado.strftime('%d/%m/%Y')}"
    )

    lista_dia = atendimentos_por_dia.get(dia_selecionado, [])

    if not lista_dia:
        st.info("Nenhum atendimento previsto para este dia.")
        return

    st.caption(f"{len(lista_dia)} atendimento(s) previsto(s)")

    # ============================================================
    # CARTÕES DOS ATENDIMENTOS
    # ============================================================

    for atendimento in lista_dia:

        horario = atendimento["horario"] or "Horário não definido"
        status = atendimento["status"]

        chave = (
            f"{atendimento['origem']}_"
            f"{atendimento['id']}_"
            f"{atendimento['data'].isoformat()}"
        )

        # Identificação individual de cada cartão
        with st.container(
            border=True,
            key=f"pet_card_{chave}"
        ):

            col_pet, col_horario = st.columns([3, 1])

            with col_pet:
                st.markdown(f"**{atendimento['animal']}**")
                st.caption(f"Tutor: {atendimento['dono']}")

            with col_horario:
                st.markdown(f"**{horario}**")

            st.write(f"Serviço: {atendimento['servico']}")

            col_origem, col_status = st.columns(2)

            with col_origem:
                st.caption(f"Origem: {atendimento['origem']}")

            with col_status:
                if status == "Concluído":
                    st.success("Realizado")
                else:
                    st.caption(f"Status: {status}")

            # ====================================================
            # AÇÕES DO ATENDIMENTO
            # ====================================================

            if status != "Concluído" and status != "Cancelado":

                col_realizar, col_cancelar = st.columns(2)

                with col_realizar:
                    if st.button(
                        "✓ Marcar como realizado",
                        key=f"realizar_{chave}",
                        use_container_width=True
                    ):
                        atualizar_status_atendimento(
                            origem=atendimento["origem"],
                            atendimento_id=atendimento["id"],
                            data=atendimento["data"],
                            horario=atendimento["horario"],
                            status="Concluído"
                        )

                        st.success(
                            "Atendimento marcado como realizado!"
                        )
                        st.rerun()

                with col_cancelar:
                    if st.button(
                        "✕ Cancelar atendimento",
                        key=f"cancelar_{chave}",
                        use_container_width=True
                    ):
                        atualizar_status_atendimento(
                            origem=atendimento["origem"],
                            atendimento_id=atendimento["id"],
                            data=atendimento["data"],
                            horario=atendimento["horario"],
                            status="Cancelado"
                        )

                        st.success("Atendimento cancelado!")
                        st.rerun()

            elif status == "Concluído":
                st.caption("Este atendimento já foi realizado.")

            elif status == "Cancelado":
                st.caption("Este atendimento foi cancelado.")
