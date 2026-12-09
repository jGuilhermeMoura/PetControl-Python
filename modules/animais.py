import streamlit as st
import pandas as pd

from repositories.animal_repository import(
    cadastrar_animal,
    listar_animais,
    desativar_animal
)

from repositories.cliente_repository import listar_clientes

def mostrar_animais():
    st.title("Cadastro de Pets")

    if "menssagem" not in st.session_state:
            st.session_state.menssagem = None

    if st.session_state.menssagem:
        st.success(st.session_state.menssagem)
        st.session_state.menssagem = None

    clientes = listar_clientes()

    if not clientes:
        st.warning("Cadastre um cliente antes de cadastrar um pet.")
        return

    with st.form("form_animal"):

        nome = st.text_input("Nome do pet")

        opcoes_clientes = {
            cliente["nome"] + f" (ID: {cliente['id']})": cliente["id"]
            for cliente in clientes
        }

        with st.container(key="animais_select_dono"):
            dono = st.selectbox(
                "Propietário",
                options=list(opcoes_clientes.keys())
            )

        raca = st.text_input("Raça")

        with st.container(key="animais_select_porte"):
            porte = st.selectbox(
                "Porte",
                ["Pequeno", "Médio", "Grande"]
            )

        observacao = st.text_area("Observações")

        enviar = st.form_submit_button("Cadastrar Pet")

        if enviar:
            if not nome.strip():
                st.error("Informe o nome do animal")
            else:
                cadastrar_animal(
                    opcoes_clientes[dono],
                    nome.strip(),
                    raca.strip(),
                    porte,
                    observacao.strip()
                )

                st.session_state.menssagem = "Pet cadastrado com sucesso!"
                st.rerun()
    st.divider()

    st.subheader("Pets Cadastrados")

    animais = listar_animais()

    if animais:
        df = pd.DataFrame([dict(animal) for animal in animais])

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
                    ],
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
                    ],
                },
                {
                    "selector": "td",
                    "props": [
                        ("background-color", "#FFFFFF"),
                        ("color", "#35434E"),
                        ("padding", "11px"),
                        ("border-bottom", "1px solid #DCE4EA"),
                    ],
                },
                {
                    "selector": "tr:hover td",
                    "props": [
                        ("background-color", "#F0F8FD"),
                    ],
                },
            ])
        )

        st.table(estilo)
    else:
        st.info("Nenhum animal cadastrado.")
