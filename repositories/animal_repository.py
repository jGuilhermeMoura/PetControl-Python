
from database.connection import conectar, devolver_conexao


def cadastrar_animal(cliente_id, nome, raca, porte, observacao):
    conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO animais
            (cliente_id, nome, raca, porte, observacao)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (cliente_id, nome, raca, porte, observacao),
        )

        conexao.commit()
    finally:
        devolver_conexao(conexao)


def listar_animais():
    conexao = conectar()

    try:
        animais = conexao.execute(
            """
            SELECT
                animais.id,
                animais.nome AS animais,
                animais.raca,
                animais.porte,
                animais.observacao,
                clientes.nome AS dono
            FROM animais
            INNER JOIN clientes
                ON animais.cliente_id = clientes.id
            WHERE animais.ativo = 1
            ORDER BY animais.nome
            """
        ).fetchall()

        return animais
    finally:
        devolver_conexao(conexao)


def desativar_animal(animal_id):
    conexao = conectar()

    try:
        conexao.execute(
            """
            UPDATE animais
            SET ativo = 0
            WHERE id = %s
            """,
            (animal_id,),
        )

        conexao.commit()
    finally:
        devolver_conexao(conexao)


def listar_animais_por_cliente(cliente_id):
    conexao = conectar()

    try:
        animais = conexao.execute(
            """
            SELECT id, nome
            FROM animais
            WHERE cliente_id = %s
            AND ativo = 1
            ORDER BY nome
            """,
            (cliente_id,),
        ).fetchall()

        return animais
    finally:
        devolver_conexao(conexao)


def buscar_animal_por_id(animal_id):
    conexao = conectar()

    try:
        animal = conexao.execute(
            """
            SELECT
                animais.id,
                animais.nome,
                animais.porte,
                animais.cliente_id,
                clientes.nome AS dono
            FROM animais
            INNER JOIN clientes
                ON animais.cliente_id = clientes.id
            WHERE animais.id = %s
            AND animais.ativo = 1
            """,
            (animal_id,),
        ).fetchone()

        return animal
    finally:
        devolver_conexao(conexao)
