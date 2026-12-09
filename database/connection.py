
import os
import streamlit as st

from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row


def obter_database_url():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        try:
            database_url = st.secrets["DATABASE_URL"]
        except (KeyError, FileNotFoundError):
            raise RuntimeError(
                "DATABASE_URL não foi configurada. "
                "Configure no Render ou no arquivo secrets.toml."
            )

    return database_url


@st.cache_resource
def obter_pool():
    return ConnectionPool(
        conninfo=obter_database_url(),
        min_size=1,
        max_size=5,
        kwargs={"row_factory": dict_row},
        open=True
    )


def conectar():
    return obter_pool().getconn()


def devolver_conexao(conexao):
    try:
        if not conexao.closed:
            conexao.rollback()
    finally:
        obter_pool().putconn(conexao)
