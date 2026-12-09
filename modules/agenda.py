
import streamlit as st
from datetime import date, time

from repositories.cliente_repository import listar_clientes
from repositories.animal_repository import (
    listar_animais_por_cliente,
    buscar_animal_por_id
)
from repositories.servico_repository import listar_precos_por_porte
from repositories.agendamento_repository import cadastrar_agendamento


def mostrar_agenda():

    with st.container(key="agenda_form"):

        st.title("Agenda")
        st.write("Cadastre os agendamentos dos pets.")

        if "menssagem" not in st.session_state:
            st.session_state.menssagem = None

        if st.session_state.menssagem:
            st.success(st.session_state.menssagem)
            st.session_state.menssagem = None

        clientes = listar_clientes()

        if not clientes:
            st.warning("Cadastre um cliente antes de criar um agendamento.")
            return

        # Seleção do cliente
        clientes_dict = {
            c["id"]: c["nome"]
            for c in clientes
        }

        with st.container(key="agenda_select_cliente"):
            cliente_id = st.selectbox(
                "Cliente",
                options=list(clientes_dict.keys()),
                format_func=lambda x: clientes_dict[x]
            )

        # Seleção do pet
        animais = listar_animais_por_cliente(cliente_id)

        if not animais:
            st.warning("Este cliente ainda não possui animais cadastrados.")
            return

        animais_dict = {
            a["id"]: a["nome"]
            for a in animais
        }

        with st.container(key="agenda_select_pet"):
            animal_id = st.selectbox(
                "Pet",
                options=list(animais_dict.keys()),
                format_func=lambda x: animais_dict[x]
            )

        animal = buscar_animal_por_id(animal_id)

        if not animal or not animal["porte"]:
            st.warning("Cadastre o porte deste animal antes de agendá-lo.")
            return

        st.caption(f"Porte identificado: {animal['porte']}")

        # Data e horário
        with st.container(key="agenda_date_agendamento"):
            data_agendamento = st.date_input(
                "Data do atendimento",
                value=date.today(),
                min_value=date.today()
            )

        with st.container(key="agenda_horario"):
            horario = st.time_input(
                "Horário",
                value=time(8, 0)
            )

        # Serviços disponíveis para o porte
        precos = listar_precos_por_porte(animal["porte"])

        if not precos:
            st.warning(
                "Não existem serviços com preços cadastrados para este porte."
            )
            return

        precos_dict = {
            p["servico_id"]: {
                "nome": p["servico"],
                "valor": p["preco_centavos"]
            }
            for p in precos
        }

        st.subheader("Serviços")

        with st.container(key="agenda_servicos"):
            servicos_selecionados = st.multiselect(
                "Selecione os serviços do atendimento",
                options=list(precos_dict.keys()),
                format_func=lambda x: precos_dict[x]["nome"]
            )

        total_centavos = sum(
            precos_dict[servico_id]["valor"]
            for servico_id in servicos_selecionados
        )

        st.write(f"**Total: R$ {total_centavos / 100:.2f}**")

        observacao = st.text_area("Observações")

        if st.button("Cadastrar agendamento", key="cadastrar_agendamento"):
            if not servicos_selecionados:
                st.error("Selecione pelo menos um serviço.")
            else:
                servicos = [
                    (servico_id, precos_dict[servico_id]["valor"])
                    for servico_id in servicos_selecionados
                ]

                try:
                    agendamento_id = cadastrar_agendamento(
                        animal_id,
                        data_agendamento.isoformat(),
                        horario.strftime("%H:%M"),
                        servicos,
                        observacao
                    )

                    st.session_state.menssagem = (
                        "Agendamento realizado com sucesso!"
                    )
                    st.rerun()

                except Exception as erro:
                    st.error("Não foi possível cadastrar o agendamento.")
                    st.exception(erro)
