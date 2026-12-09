
from database.connection import conectar, devolver_conexao


def cadastrar_cliente(nome, telefone):
    conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO clientes (nome, telefone)
            VALUES (%s, %s)
            """,
            (nome, telefone),
        )

        conexao.commit()
    finally:
        devolver_conexao(conexao)


def remover_cliente(id):
    conexao = conectar()

    try:
        conexao.execute(
            """
            UPDATE clientes
            SET ativo = 0
            WHERE id = %s
            """,
            (id,),
        )

        conexao.commit()
    finally:
        devolver_conexao(conexao)


def listar_clientes():
    conexao = conectar()

    try:
        clientes = conexao.execute(
            "SELECT * FROM clientes WHERE ativo = 1"
        ).fetchall()

        return clientes
    finally:
        devolver_conexao(conexao)


def buscar_cliente_por_telefone(telefone):
    conexao = conectar()

    try:
        cliente = conexao.execute(
            """
            SELECT *
            FROM clientes
            WHERE telefone = %s AND ativo = 1
            """,
            (telefone,),
        ).fetchone()

        return cliente
    finally:
        devolver_conexao(conexao)
