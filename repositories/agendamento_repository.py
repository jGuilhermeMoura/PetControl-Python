
from database.connection import conectar, devolver_conexao


def cadastrar_agendamento(animal_id, data, horario, servicos, observacao=None):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO agendamentos (
                animal_id, data, horario, observacao
            )
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (animal_id, data, horario, observacao)
        )

        agendamento_id = cursor.fetchone()["id"]

        for servico_id, valor_centavos in servicos:
            conexao.execute(
                """
                INSERT INTO agendamento_servicos (
                    agendamento_id, servico_id, valor_centavos
                )
                VALUES (%s, %s, %s)
                """,
                (agendamento_id, servico_id, valor_centavos)
            )

        conexao.commit()
        return agendamento_id

    except Exception:
        conexao.rollback()
        raise

    finally:
        devolver_conexao(conexao)


def listar_agendamentos():
    conexao = conectar()

    try:
        agendamentos = conexao.execute(
            """
            SELECT
                agendamentos.id,
                agendamentos.animal_id,
                animais.nome AS animal,
                clientes.nome AS dono,
                agendamentos.data,
                agendamentos.horario,
                agendamentos.status,
                agendamentos.observacao
            FROM agendamentos
            INNER JOIN animais
                ON agendamentos.animal_id = animais.id
            INNER JOIN clientes
                ON animais.cliente_id = clientes.id
            WHERE agendamentos.status != 'Cancelado'
            ORDER BY agendamentos.data, agendamentos.horario
            """
        ).fetchall()

        return agendamentos

    finally:
        devolver_conexao(conexao)


def listar_servicos_agendamento(agendamento_id):
    conexao = conectar()

    try:
        servicos = conexao.execute(
            """
            SELECT
                servicos.nome,
                agendamento_servicos.valor_centavos
            FROM agendamento_servicos
            INNER JOIN servicos
                ON agendamento_servicos.servico_id = servicos.id
            WHERE agendamento_servicos.agendamento_id = %s
            """,
            (agendamento_id,)
        ).fetchall()

        return servicos

    finally:
        devolver_conexao(conexao)


def cancelar_agendamento(agendamento_id):
    conexao = conectar()

    try:
        conexao.execute(
            """
            UPDATE agendamentos
            SET status = 'Cancelado'
            WHERE id = %s
            """,
            (agendamento_id,)
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)
