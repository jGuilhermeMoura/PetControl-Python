
import streamlit as st
from pathlib import Path

from modules.clientes import mostrar
from modules.animais import mostrar_animais
from modules.servicos import mostrar_servicos
from modules.planos import mostrar_planos
from modules.agenda import mostrar_agenda
from modules.atendimento import mostrar_atendimentos
from modules.relatorio import mostrar_relatorio
from modules.financeiro import mostrar_financeiro
from modules.dashboard import mostrar_dashboard

from PIL import Image

icone = Image.open("images/logo.png")


st.set_page_config(
    page_title="Sonhos de Pet",
    page_icon=icone,
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# CSS
# ============================================================

def carregar_css():
    caminho = Path(__file__).parent / "styles" / "global.css"

    with open(caminho, encoding="utf-8") as arquivo:
        st.markdown(
            f"<style>{arquivo.read()}</style>",
            unsafe_allow_html=True
        )


carregar_css()


# ============================================================
# NAVEGAÇÃO
# ============================================================

paginas = [
    "Dashboard",
    "Agenda",
    "Atendimentos",
    "Financeiro",
    "Relatório",
    "Clientes",
    "Animais",
    "Serviços",
    "Planos"
]


if "pagina_atual" not in st.session_state:
    st.session_state.pagina_atual = "Dashboard"


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <div class="brand-container">
            <div class="brand-name">PetControl</div>
            <div class="brand-subtitle">GESTÃO PARA PETSHOP</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown('<div class="menu-label">MENU PRINCIPAL</div>',
                unsafe_allow_html=True)

    for nome in paginas:

        selecionado = st.session_state.pagina_atual == nome

        if st.button(
            nome,
            key=f"menu_{nome}",
            use_container_width=True,
            type="primary" if selecionado else "secondary"
        ):
            st.session_state.pagina_atual = nome
            st.rerun()


# ============================================================
# CONTEÚDO DOS MÓDULOS
# ============================================================

pagina = st.session_state.pagina_atual

if pagina == "Dashboard":
    mostrar_dashboard()

elif pagina == "Agenda":
    mostrar_agenda()

elif pagina == "Atendimentos":
    mostrar_atendimentos()

elif pagina == "Financeiro":
    mostrar_financeiro()

elif pagina == "Relatório":
    mostrar_relatorio()

elif pagina == "Clientes":
    mostrar()

elif pagina == "Animais":
    mostrar_animais()

elif pagina == "Serviços":
    mostrar_servicos()

elif pagina == "Planos":
    mostrar_planos()

else:
    st.header(pagina)
    st.info("Módulo em desenvolvimento!")
