
from database.connection import conectar, devolver_conexao
from datetime import date, timedelta
import calendar
import time


def cadastrar_plano(
    animal_id,
    tipo,
    dia_semana,
    valor_centavos,
    servico_id,
    data_inicio
):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            """
            INSERT INTO planos_recorrentes (
                animal_id,
                tipo,
                dia_semana,
                valor_centavos,
                servico_id,
                data_inicio
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                animal_id,
                tipo,
                dia_semana,
                valor_centavos,
                servico_id,
                data_inicio
            )
        )

        plano_id = cursor.fetchone()["id"]
        conexao.commit()

        return plano_id

    finally:
        devolver_conexao(conexao)


def listar_planos():
    conexao = conectar()

    try:
        planos = conexao.execute(
            """
            SELECT
                planos_recorrentes.id,
                animais.nome AS animal,
                clientes.nome AS dono,
                planos_recorrentes.tipo,
                planos_recorrentes.dia_semana,
                planos_recorrentes.valor_centavos,
                servicos.nome AS servico,
                planos_recorrentes.data_inicio
            FROM planos_recorrentes
            INNER JOIN animais
                ON planos_recorrentes.animal_id = animais.id
            INNER JOIN clientes
                ON animais.cliente_id = clientes.id
            INNER JOIN servicos
                ON planos_recorrentes.servico_id = servicos.id
            WHERE planos_recorrentes.ativo = 1
            ORDER BY planos_recorrentes.dia_semana
            """
        ).fetchall()

        return planos

    finally:
        devolver_conexao(conexao)


def cadastrar_adicional(plano_id, descricao, valor_centavos):
    conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO plano_adicionais (
                plano_id,
                descricao,
                valor_centavos
            )
            VALUES (%s, %s, %s)
            """,
            (plano_id, descricao, valor_centavos)
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)


def listar_adicionais(plano_id):
    conexao = conectar()

    try:
        adicionais = conexao.execute(
            """
            SELECT id, descricao, valor_centavos
            FROM plano_adicionais
            WHERE plano_id = %s
            AND ativo = 1
            ORDER BY descricao
            """,
            (plano_id,)
        ).fetchall()

        return adicionais

    finally:
        devolver_conexao(conexao)


def desativar_plano(plano_id):
    conexao = conectar()

    try:
        conexao.execute(
            """
            UPDATE planos_recorrentes
            SET ativo = 0
            WHERE id = %s
            """,
            (plano_id,)
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)


def listar_ocorrencias(plano_id):
    conexao = conectar()

    try:
        ocorrencias = conexao.execute(
            """
            SELECT id, plano_id, data, horario, status, observacao
            FROM plano_ocorrencias
            WHERE plano_id = %s
            """,
            (plano_id,)
        ).fetchall()

        return ocorrencias

    finally:
        devolver_conexao(conexao)


def salvar_ocorrencia(
    plano_id,
    data,
    horario=None,
    status="Agendada",
    observacao=None
):
    conexao = conectar()

    try:
        conexao.execute(
            """
            INSERT INTO plano_ocorrencias (
                plano_id, data, horario, status, observacao
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (plano_id, data)
            DO UPDATE SET
                horario = EXCLUDED.horario,
                status = EXCLUDED.status,
                observacao = EXCLUDED.observacao
            """,
            (plano_id, data, horario, status, observacao)
        )

        conexao.commit()

    finally:
        devolver_conexao(conexao)


def gerar_ocorrencias_recorrentes():
    inicio_total = time.perf_counter()
    hoje = date.today()

    mes = hoje.month + 3
    ano = hoje.year + (mes - 1) // 12
    mes = (mes - 1) % 12 + 1

    ultimo_dia = calendar.monthrange(ano, mes)[1]
    limite = date(ano, mes, min(hoje.day, ultimo_dia))

    inicio = time.perf_counter()
    conexao = conectar()
    print(f"[RECORRENTES PERF] Conectar: {time.perf_counter() - inicio:.2f}s")

    try:
        inicio = time.perf_counter()

        planos = conexao.execute(
            """
            SELECT
                p.id,
                p.animal_id,
                p.tipo,
                p.dia_semana,
                p.data_inicio,
                p.data_fim,
                a.nome AS animal,
                c.nome AS dono,
                s.nome AS servico
            FROM planos_recorrentes p
            INNER JOIN animais a ON p.animal_id = a.id
            INNER JOIN clientes c ON a.cliente_id = c.id
            INNER JOIN servicos s ON p.servico_id = s.id
            WHERE p.ativo = 1
            """
        ).fetchall()

        print(
            f"[RECORRENTES PERF] Buscar planos ({len(planos)}): "
            f"{time.perf_counter() - inicio:.2f}s"
        )

        if not planos:
            return []

        plano_ids = [plano["id"] for plano in planos]

        inicio = time.perf_counter()

        ocorrencias = conexao.execute(
            """
            SELECT plano_id, data, horario, status
            FROM plano_ocorrencias
            WHERE plano_id = ANY(%s)
              AND data >= %s
              AND data <= %s
            """,
            (plano_ids, hoje.isoformat(), limite.isoformat())
        ).fetchall()

        print(
            f"[RECORRENTES PERF] Buscar ocorrências "
            f"({len(ocorrencias)}): {time.perf_counter() - inicio:.2f}s"
        )

        inicio = time.perf_counter()

        ocorrencias_por_data = {
            (item["plano_id"], item["data"]): item
            for item in ocorrencias
        }

        resultado = []

        for plano in planos:
            inicio_plano = date.fromisoformat(plano["data_inicio"])

            fim = (
                date.fromisoformat(plano["data_fim"])
                if plano["data_fim"]
                else limite
            )

            data_atual = max(hoje, inicio_plano)
            fim_periodo = min(fim, limite)

            if data_atual > fim_periodo:
                continue

            dias_ate_ocorrencia = (
                plano["dia_semana"] - data_atual.weekday()
            ) % 7

            data_atual += timedelta(days=dias_ate_ocorrencia)

            while data_atual <= fim_periodo:
                chave = (plano["id"], data_atual.isoformat())
                ocorrencia = ocorrencias_por_data.get(chave)

                if not ocorrencia or ocorrencia["status"] not in (
                    "Pulada",
                    "Cancelado"
                ):
                    resultado.append({
                        "plano_id": plano["id"],
                        "animal_id": plano["animal_id"],
                        "animal": plano["animal"],
                        "dono": plano["dono"],
                        "servico": plano["servico"],
                        "tipo": plano["tipo"],
                        "data": data_atual,
                        "horario": (
                            ocorrencia["horario"]
                            if ocorrencia else None
                        ),
                        "status": (
                            ocorrencia["status"]
                            if ocorrencia else "Agendada"
                        )
                    })

                data_atual += timedelta(days=7)

        print(
            f"[RECORRENTES PERF] Processamento Python "
            f"({len(resultado)} resultados): "
            f"{time.perf_counter() - inicio:.2f}s"
        )

        print(
            f"[RECORRENTES PERF] Total: "
            f"{time.perf_counter() - inicio_total:.2f}s"
        )

        return resultado

    finally:
        devolver_conexao(conexao)
