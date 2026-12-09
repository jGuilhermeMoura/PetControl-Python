import streamlit as st

from repositories.cliente_repository import (
    cadastrar_cliente,
    listar_clientes,
    buscar_cliente_por_telefone
)

def mostrar ():
    st.title("Cadastro de Clientes")
    st.write(
        "Cadastre e consulte clientes\n"
    )

    if "menssagem" not in st.session_state:
        st.session_state.menssagem = None

    if st.session_state.menssagem:
        st.success(st.session_state.menssagem)
        st.session_state.menssagem = None

    with st.form("form_cliente"):
        nome = st.text_input("Nome do Cliente")
        telefone = st.text_input("Telefone do Cliente")

        enviar = st.form_submit_button("Cadastrar Cliente")

        if enviar:
            telefone_limpo = telefone.strip()

            if not nome.strip():
                st.error("O nome do cliente é obrigatório.")
            elif not telefone.strip():
                st.error("O telefone do cliente é obrigatório.")
            elif buscar_cliente_por_telefone(telefone_limpo):
                st.error("Cliente já cadastrado com esse telefone.")

            else:
                cadastrar_cliente(
                nome.strip(),
                telefone.strip()
            )
                st.session_state.menssagem = "Cliente cadastrado com sucesso!"
                st.rerun()

    st.divider()
