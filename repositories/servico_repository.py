
from database.connection import conectar, devolver_conexao


def cadastrar_servico(nome):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO servicos (nome)
            VALUES (%s)
            RETURNING id
            """,
            (nome,)
        )

        servico_id = cursor.fetchone()["id"]
        conexao.commit()

        return servico_id

    finally:
        devolver_conexao(conexao)


def listar_servicos():
    conexao = conectar()

    try:
        servicos = conexao.execute(
            """
            SELECT *
            FROM servicos
            WHERE ativo = 1
            ORDER BY nome
            """
        ).fetchall()

        return servicos

    finally:
        devolver_conexao(conexao)


def cadastrar_preco(servico_id, porte, preco_centavos):
    conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO precos_servicos (servico_id, porte, preco_centavos)
            VALUES (%s, %s, %s)
            """,
            (servico_id, porte, preco_centavos)
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)


def listar_precos():
    conexao = conectar()

    try:
        precos = conexao.execute(
            """
            SELECT
                servicos.nome,
                precos_servicos.porte,
                precos_servicos.preco_centavos
            FROM precos_servicos
            INNER JOIN servicos
                ON precos_servicos.servico_id = servicos.id
            ORDER BY servicos.nome, precos_servicos.porte
            """
        ).fetchall()

        return precos

    finally:
        devolver_conexao(conexao)


def listar_precos_por_porte(porte):
    conexao = conectar()

    try:
        precos = conexao.execute(
            """
            SELECT
                servicos.id AS servico_id,
                servicos.nome AS servico,
                precos_servicos.preco_centavos
            FROM precos_servicos
            INNER JOIN servicos
                ON precos_servicos.servico_id = servicos.id
            WHERE precos_servicos.porte = %s
            AND servicos.ativo = 1
            ORDER BY servicos.nome
            """,
            (porte,)
        ).fetchall()

        return precos

    finally:
        devolver_conexao(conexao)
