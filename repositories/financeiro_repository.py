
from database.connection import conectar, devolver_conexao


def registrar_movimentacao(
    descricao,
    tipo,
    valor_centavos,
    categoria,
    data,
    origem="MANUAL",
    identificador_externo=None
):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO movimentacoes_financeiras (
                descricao,
                tipo,
                valor_centavos,
                categoria,
                data,
                origem,
                identificador_externo
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                descricao,
                tipo,
                valor_centavos,
                categoria,
                data,
                origem,
                identificador_externo
            )
        )

        movimentacao_id = cursor.fetchone()["id"]
        conexao.commit()

        return movimentacao_id

    finally:
        devolver_conexao(conexao)


def listar_movimentacoes(data_inicio=None, data_fim=None):
    conexao = conectar()

    try:
        consulta = """
            SELECT *
            FROM movimentacoes_financeiras
            WHERE 1 = 1
        """

        parametros = []

        if data_inicio:
            consulta += " AND data >= %s"
            parametros.append(data_inicio)

        if data_fim:
            consulta += " AND data <= %s"
            parametros.append(data_fim)

        consulta += " ORDER BY data DESC, id DESC"

        cursor = conexao.execute(consulta, parametros)

        return cursor.fetchall()

    finally:
        devolver_conexao(conexao)


def calcular_saldo():
    conexao = conectar()

    try:
        resultado = conexao.execute(
            """
            SELECT
                COALESCE(SUM(
                    CASE
                        WHEN tipo = 'ENTRADA' THEN valor_centavos
                        WHEN tipo = 'SAIDA' THEN -valor_centavos
                        ELSE 0
                    END
                ), 0) AS saldo
            FROM movimentacoes_financeiras
            """,
        ).fetchone()

        return resultado["saldo"]

    finally:
        devolver_conexao(conexao)


def excluir_movimentacao(movimentacao_id):
    conexao = conectar()

    try:
        conexao.execute(
            """
            DELETE FROM movimentacoes_financeiras
            WHERE id = %s
            AND origem = 'MANUAL'
            """,
            (movimentacao_id,)
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)


def salvar_conferencia(saldo_informado_centavos, data):
    conexao = conectar()

    try:
        saldo_calculado = conexao.execute(
            """
            SELECT COALESCE(SUM(
                CASE
                    WHEN tipo = 'ENTRADA' THEN valor_centavos
                    WHEN tipo = 'SAIDA' THEN -valor_centavos
                    ELSE 0
                END
            ), 0) AS saldo
            FROM movimentacoes_financeiras
            """,
        ).fetchone()["saldo"]

        diferenca = saldo_informado_centavos - saldo_calculado

        cursor = conexao.execute(
            """
            INSERT INTO conferencias_saldo (
                data,
                saldo_calculado_centavos,
                saldo_informado_centavos,
                diferenca_centavos
            )
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (
                data,
                saldo_calculado,
                saldo_informado_centavos,
                diferenca
            )
        )

        conferencia_id = cursor.fetchone()["id"]
        conexao.commit()

        return conferencia_id

    finally:
        devolver_conexao(conexao)


def registrar_saldo_inicial():
    conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO movimentacoes_financeiras (
                descricao,
                tipo,
                valor_centavos,
                categoria,
                data,
                origem,
                identificador_externo
            )
            VALUES (
                %s, %s, %s, %s,
                (CURRENT_TIMESTAMP AT TIME ZONE 'America/Fortaleza')::date::text,
                %s, %s
            )
            ON CONFLICT (origem, identificador_externo)
            DO NOTHING
            """,
            (
                "Saldo inicial da Conta Digital SumUp",
                "ENTRADA",
                8681,
                "SALDO_INICIAL",
                "MANUAL",
                "SALDO_INICIAL"
            )
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)


def registrar_movimentacao_sumup(
    descricao,
    valor_centavos,
    data,
    identificador_externo
):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO movimentacoes_financeiras (
                descricao,
                tipo,
                valor_centavos,
                categoria,
                data,
                origem,
                identificador_externo
            )
            VALUES (%s, 'ENTRADA', %s, 'SUMUP', %s, 'SUMUP', %s)
            ON CONFLICT (origem, identificador_externo)
            DO NOTHING
            """,
            (
                descricao,
                valor_centavos,
                data,
                identificador_externo
            )
        )

        conexao.commit()

        return cursor.rowcount > 0

    finally:
        devolver_conexao(conexao)


def atualizar_descricao_movimentacao(movimentacao_id, nova_descricao):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            UPDATE movimentacoes_financeiras
            SET descricao = %s
            WHERE id = %s
            AND origem = 'SUMUP'
            """,
            (nova_descricao, movimentacao_id)
        )

        conexao.commit()

        return cursor.rowcount > 0

    finally:
        devolver_conexao(conexao)


def diagnosticar_movimentacoes_sumup():
    conexao = conectar()

    try:
        linhas = conexao.execute(
            """
            SELECT
                id,
                descricao,
                valor_centavos,
                data,
                origem,
                identificador_externo
            FROM movimentacoes_financeiras
            WHERE origem = 'SUMUP'
               OR identificador_externo = 'SALDO_INICIAL'
            ORDER BY data, id
            """
        ).fetchall()

        return linhas

    finally:
        devolver_conexao(conexao)


def excluir_movimentacao_sumup_por_identificador(identificador):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            DELETE FROM movimentacoes_financeiras
            WHERE origem = 'SUMUP'
            AND identificador_externo = %s
            """,
            (identificador,)
        )

        conexao.commit()

        return cursor.rowcount > 0

    finally:
        devolver_conexao(conexao)
