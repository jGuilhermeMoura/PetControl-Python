import streamlit as st
import pandas as pd

from repositories.servico_repository import (
    cadastrar_servico,
    cadastrar_preco,
    listar_servicos,
    listar_precos
)

def mostrar_servicos():
    st.title("Cadastrar Serviços")
    st.write("Cadastre serviços")

    if "menssagem" not in st.session_state:
        st.session_state.menssagem = None

    if st.session_state.menssagem:
        st.success(st.session_state.menssagem)
        st.session_state.menssagem = None

    with st.form("form_servico"):
        nome = st.text_input("Nome do Serviço")

        st.subheader("Preços por porte")

        preco_pequeno = st.number_input(
            "Porte pequeno (R$)",
            min_value=0.0,
            step=1.0
        )

        preco_medio = st.number_input(
            "Porte médio (R$)",
            min_value=0.0,
            step=1.0
        )

        preco_grande = st.number_input(
            "Porte grande (R$)",
            min_value=0.0,
            step=1.0
        )

        enviar = st.form_submit_button("Cadastrar Serviço")

        if enviar:
            if nome.strip():
                servico_id = cadastrar_servico(nome.strip())

                cadastrar_preco(servico_id, "Pequeno", int(preco_pequeno * 100))
                cadastrar_preco(servico_id, "Médio", int(preco_medio * 100))
                cadastrar_preco(servico_id, "Grande", int(preco_grande * 100))

                st.session_state.menssagem = "Serviço cadastrado com sucesso!"
                st.rerun()
            else:
                st.warning("Informe o nome do serviço.")
    st.divider()

    st.subheader("Serviços Cadastrados")

    precos = listar_precos()

    if precos:
        dados = []

        for item in precos:
            dados.append({
                "Serviço": item["nome"],
                "Porte": item["porte"],
                "Preço": f"R$ {item['preco_centavos'] / 100:.2f}"
            })

        df = pd.DataFrame(dados)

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
        st.info("Nenhum serviço cadastrado")
