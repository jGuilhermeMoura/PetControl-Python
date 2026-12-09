
import sqlite3
import streamlit as st
import psycopg

from psycopg import sql


TABELAS = [
    "clientes",
    "servicos",
    "animais",
    "precos_servicos",
    "planos_recorrentes",
    "plano_adicionais",
    "plano_ocorrencias",
    "agendamentos",
    "agendamento_servicos",
    "movimentacoes_financeiras",
    "conferencias_saldo",
]


def migrar():
    origem = sqlite3.connect("data/petcontrol.db")
    origem.row_factory = sqlite3.Row

    destino = psycopg.connect(st.secrets["DATABASE_URL"])

    try:
        with destino.transaction():

            # Impede duplicação ou sobrescrita de dados.
            with destino.cursor() as cursor:
                for tabela in TABELAS:
                    cursor.execute(
                        sql.SQL("SELECT COUNT(*) FROM {}").format(
                            sql.Identifier(tabela)
                        )
                    )

                    if cursor.fetchone()[0] > 0:
                        raise RuntimeError(
                            f"A tabela {tabela} já possui dados. "
                            "Migração cancelada."
                        )

            totais = {}

            with destino.cursor() as cursor:
                for tabela in TABELAS:

                    registros = origem.execute(
                        f'SELECT * FROM "{tabela}"'
                    ).fetchall()

                    if not registros:
                        totais[tabela] = 0
                        continue

                    colunas = registros[0].keys()

                    comando = sql.SQL(
                        "INSERT INTO {} ({}) VALUES ({})"
                    ).format(
                        sql.Identifier(tabela),
                        sql.SQL(", ").join(
                            sql.Identifier(coluna)
                            for coluna in colunas
                        ),
                        sql.SQL(", ").join(
                            sql.Placeholder()
                            for _ in colunas
                        ),
                    )

                    valores = [
                        tuple(registro[coluna] for coluna in colunas)
                        for registro in registros
                    ]

                    cursor.executemany(comando, valores)

                    totais[tabela] = len(registros)

            # Sincroniza os geradores de IDs.
            with destino.cursor() as cursor:
                for tabela in TABELAS:
                    cursor.execute(
                        sql.SQL("""
                            SELECT setval(
                                pg_get_serial_sequence(%s, 'id'),
                                COALESCE(MAX(id), 1),
                                MAX(id) IS NOT NULL
                            )
                            FROM {}
                        """).format(sql.Identifier(tabela)),
                        (tabela,),
                    )

        print("\nMigração concluída com sucesso!")

        for tabela, total in totais.items():
            print(f"{tabela}: {total} registro(s)")

        print(f"\nTotal migrado: {sum(totais.values())}")

    finally:
        origem.close()
        destino.close()


if __name__ == "__main__":
    migrar()
