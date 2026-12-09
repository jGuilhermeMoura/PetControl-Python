
from datetime import date
import time

from database.connection import conectar, devolver_conexao
from repositories.plano_repository import gerar_ocorrencias_recorrentes


def listar_atendimentos(data_inicio, data_fim):
    inicio_total = time.perf_counter()
    atendimentos = []

    inicio = time.perf_counter()
    recorrentes = gerar_ocorrencias_recorrentes()
    print(f"[PERF] Gerar recorrentes: {time.perf_counter() - inicio:.2f}s")

    for ocorrencia in recorrentes:
        data_visita = ocorrencia["data"]

        if data_inicio <= data_visita <= data_fim:
            atendimentos.append({
                "origem": "Recorrente",
                "id": ocorrencia["plano_id"],
                "animal_id": ocorrencia["animal_id"],
                "animal": ocorrencia["animal"],
                "dono": ocorrencia["dono"],
                "servico": ocorrencia["servico"],
                "data": data_visita,
                "horario": ocorrencia["horario"],
                "tipo": ocorrencia["tipo"],
                "status": ocorrencia["status"]
            })

    conexao = conectar()

    try:
        inicio = time.perf_counter()

        avulsos = conexao.execute(
            """
            SELECT
                a.id,
                a.animal_id,
                an.nome AS animal,
                c.nome AS dono,
                a.data,
                a.horario,
                a.status,
                COALESCE(
                    STRING_AGG(s.nome, ', ' ORDER BY s.nome),
                    ''
                ) AS servico
            FROM agendamentos a
            INNER JOIN animais an ON a.animal_id = an.id
            INNER JOIN clientes c ON an.cliente_id = c.id
            LEFT JOIN agendamento_servicos ags ON a.id = ags.agendamento_id
            LEFT JOIN servicos s ON ags.servico_id = s.id
            WHERE a.status != 'Cancelado'
                AND a.data >= %s
                AND a.data <= %s
            GROUP BY
                a.id, a.animal_id, an.nome, c.nome,
                a.data, a.horario, a.status
            """,
            (data_inicio.isoformat(), data_fim.isoformat())
        ).fetchall()

        print(f"[PERF] Consulta avulsos: {time.perf_counter() - inicio:.2f}s")

        for agendamento in avulsos:
            data_visita = date.fromisoformat(agendamento["data"])

            atendimentos.append({
                "origem": "Avulso",
                "id": agendamento["id"],
                "animal_id": agendamento["animal_id"],
                "animal": agendamento["animal"],
                "dono": agendamento["dono"],
                "servico": agendamento["servico"],
                "data": data_visita,
                "horario": agendamento["horario"],
                "tipo": "Avulso",
                "status": agendamento["status"]
            })

    finally:
        devolver_conexao(conexao)

    atendimentos.sort(
        key=lambda a: (a["data"], a["horario"] or "23:59")
    )

    print(f"[PERF] Total listar_atendimentos: {time.perf_counter() - inicio_total:.2f}s")

    return atendimentos


def atualizar_status_atendimento(
    origem,
    atendimento_id,
    data,
    horario,
    status
):
    conexao = conectar()

    try:
        if origem == "Recorrente":
            conexao.execute(
                """
                INSERT INTO plano_ocorrencias (
                    plano_id, data, horario, status
                )
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (plano_id, data)
                DO UPDATE SET
                    horario = EXCLUDED.horario,
                    status = EXCLUDED.status
                """,
                (
                    atendimento_id,
                    data.isoformat(),
                    horario,
                    status
                )
            )

        elif origem == "Avulso":
            conexao.execute(
                """
                UPDATE agendamentos
                SET status = %s
                WHERE id = %s
                """,
                (status, atendimento_id)
            )

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        devolver_conexao(conexao)
