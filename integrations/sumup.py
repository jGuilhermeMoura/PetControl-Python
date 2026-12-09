
import requests

from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

import time

from concurrent.futures import ThreadPoolExecutor


BASE_URL = "https://api.sumup.com"
FUSO_HORARIO = ZoneInfo("America/Fortaleza")

DATA_INICIO = "2026-12-05"

IDS_EVENTOS_IGNORADOS = set()


class SumUpAPIError(Exception):
    pass


# ============================================================
# BUSCAR TRANSAÇÕES
# ============================================================

def buscar_transacoes(api_key, merchant_code, data_inicio=DATA_INICIO):

    url = (
        f"{BASE_URL}/v2.1/merchants/"
        f"{merchant_code}/transactions/history"
    )

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    parametros = {
        "limit": 100,
        "order": "descending",
        "payment_types[]": "POS"
    }

    transacoes = []
    paginas_visitadas = set()
    data_limite = datetime.strptime(
        data_inicio, "%Y-%m-%d"
    ).date()

    while url:

        resposta = requests.get(
            url,
            headers=headers,
            params=parametros,
            timeout=30
        )

        if resposta.status_code != 200:
            raise SumUpAPIError(
                f"Erro {resposta.status_code}: {resposta.text}"
            )

        dados = resposta.json()
        itens = dados.get("items", [])

        datas_pagina = []

        for transacao in itens:

            data = converter_data_sumup(
                transacao.get("timestamp")
            )

            if not data:
                continue

            data_transacao = datetime.strptime(
                data, "%Y-%m-%d"
            ).date()

            datas_pagina.append(data_transacao)

            if data_transacao >= data_limite:
                transacoes.append(transacao)

        # Como a consulta está em ordem decrescente,
        # não precisamos consultar páginas mais antigas.
        if datas_pagina and min(datas_pagina) < data_limite:
            break

        proxima_pagina = next(
            (
                link["href"]
                for link in dados.get("links", [])
                if link.get("rel") == "next"
            ),
            None
        )

        if not proxima_pagina:
            break

        if proxima_pagina in paginas_visitadas:
            raise SumUpAPIError("Página repetida.")

        paginas_visitadas.add(proxima_pagina)

        if proxima_pagina.startswith("?"):
            url = url + proxima_pagina

        elif proxima_pagina.startswith("http"):
            url = proxima_pagina

        else:
            url = url + "?" + proxima_pagina

        parametros = None

    return transacoes


# ============================================================
# BUSCAR DEPÓSITOS
# ============================================================

def buscar_depositos(api_key, merchant_code):

    hoje = datetime.now(FUSO_HORARIO).date()
    inicio = hoje - timedelta(days=90)

    url = (
        f"{BASE_URL}/v1.0/merchants/"
        f"{merchant_code}/payouts"
    )

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    parametros = {
        "start_date": inicio.isoformat(),
        "end_date": hoje.isoformat(),
        "format": "json",
        "limit": 100,
        "order": "desc"
    }

    resposta = requests.get(
        url,
        headers=headers,
        params=parametros,
        timeout=30
    )

    if resposta.status_code != 200:
        raise SumUpAPIError(
            f"Erro ao consultar depósitos: "
            f"{resposta.status_code} - {resposta.text}"
        )

    return resposta.json()


# ============================================================
# BUSCAR DETALHES DE UMA TRANSAÇÃO
# ============================================================

def buscar_detalhe_transacao(
    api_key,
    merchant_code,
    transaction_id=None,
    transaction_code=None
):

    url = (
        f"{BASE_URL}/v2.1/merchants/"
        f"{merchant_code}/transactions"
    )

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    identificadores = []

    if transaction_id:
        identificadores.append({
            "id": transaction_id
        })

    if transaction_code:
        identificadores.append({
            "transaction_code": transaction_code
        })

    for parametros in identificadores:

        resposta = requests.get(
            url,
            headers=headers,
            params=parametros,
            timeout=30
        )

        if resposta.status_code == 200:
            return resposta.json()

        if resposta.status_code != 404:
            raise SumUpAPIError(
                f"Erro ao buscar transação: "
                f"{resposta.status_code} - {resposta.text}"
            )

    raise SumUpAPIError(
        f"Transação não encontrada. "
        f"ID: {transaction_id} | Código: {transaction_code}"
    )


# ============================================================
# CONVERTER DATA DA SUMUP PARA FORTALEZA
# ============================================================

def converter_data_sumup(data_texto):

    if not data_texto:
        return None

    data = datetime.fromisoformat(
        data_texto.replace("Z", "+00:00")
    )

    if data.tzinfo is None:
        data = data.replace(
            tzinfo=ZoneInfo("UTC")
        )

    return data.astimezone(
        FUSO_HORARIO
    ).date().isoformat()


# ============================================================
# BUSCAR RECEBIMENTOS CONFIRMADOS
# ============================================================


def buscar_recebimentos_confirmados(
    api_key,
    merchant_code,
    data_inicio=DATA_INICIO,
    transacoes=None
):
    if transacoes is None:
        transacoes = buscar_transacoes(
            api_key,
            merchant_code,
            data_inicio
        )

    recebimentos = {}
    data_limite = datetime.strptime(
        data_inicio, "%Y-%m-%d"
    ).date()

    transacoes_validas = []

    for transacao in transacoes:
        data_transacao = converter_data_sumup(
            transacao.get("timestamp")
        )

        if not data_transacao:
            continue

        if datetime.strptime(
            data_transacao, "%Y-%m-%d"
        ).date() < data_limite:
            continue

        transaction_id = (
            transacao.get("transaction_id")
            or transacao.get("id")
        )

        transaction_code = transacao.get("transaction_code")

        if transaction_id or transaction_code:
            transacoes_validas.append(
                (transacao, transaction_id, transaction_code)
            )

    def buscar_detalhe(item):
        _, transaction_id, transaction_code = item

        return buscar_detalhe_transacao(
            api_key,
            merchant_code,
            transaction_id,
            transaction_code
        )

    with ThreadPoolExecutor(max_workers=4) as executor:
        detalhes = list(
            executor.map(buscar_detalhe, transacoes_validas)
        )

    for item, detalhe in zip(transacoes_validas, detalhes):
        transacao, transaction_id, transaction_code = item

        eventos = (
            detalhe.get("events")
            or detalhe.get("transaction_events")
            or []
        )

        for evento in eventos:
            tipo = (
                evento.get("type")
                or evento.get("event_type")
            )

            if tipo != "PAYOUT":
                continue

            if evento.get("status") != "PAID_OUT":
                continue

            destino = (
                evento.get("payout_type")
                or detalhe.get("payout_type")
            )

            if destino != "BANK_ACCOUNT":
                continue

            identificador = evento.get("id")
            valor = evento.get("amount")

            if identificador is None or valor is None:
                continue

            identificador = str(identificador)

            if identificador in IDS_EVENTOS_IGNORADOS:
                continue

            valor_centavos = int(
                (
                    Decimal(str(valor)) * 100
                ).quantize(
                    Decimal("1"),
                    rounding=ROUND_HALF_UP
                )
            )

            if valor_centavos <= 0:
                continue

            data_recebimento = (
                evento.get("date")
                or evento.get("paid_out_at")
                or evento.get("due_date")
                or transacao.get("timestamp")
            )

            data_recebimento = converter_data_sumup(
                data_recebimento
            )

            if not data_recebimento:
                continue

            if data_recebimento < data_inicio:
                continue

            recebimentos[identificador] = {
                "identificador": identificador,
                "valor_centavos": valor_centavos,
                "data": data_recebimento,
                "descricao": (
                    f"Recebimento SumUp - "
                    f"{transaction_code or transaction_id}"
                )
            }

    return list(recebimentos.values())



# ============================================================
# BUSCAR VALOR A RECEBER
# ============================================================



def buscar_valor_a_receber(
    api_key,
    merchant_code,
    transacoes=None,
    data_inicio="2026-12-05"
):
    inicio_total = time.perf_counter()

    if transacoes is None:
        transacoes = buscar_transacoes(
            api_key,
            merchant_code
        )

    eventos_pendentes = {}
    total_centavos = 0

    status_pendentes = {
        "PENDING",
        "SCHEDULED",
        "RECONCILED"
    }

    transacoes_filtradas = []

    for transacao in transacoes:
        data_transacao = converter_data_sumup(
            transacao.get("timestamp")
        )

        if not data_transacao or data_transacao < data_inicio:
            continue

        transaction_id = (
            transacao.get("transaction_id")
            or transacao.get("id")
        )

        transaction_code = transacao.get("transaction_code")

        if transaction_id or transaction_code:
            transacoes_filtradas.append(
                (transacao, transaction_id, transaction_code)
            )

    print(
        f"[SUMUP PERF] Transações no histórico: {len(transacoes)}"
    )
    print(
        f"[SUMUP PERF] Transações que precisam de detalhes: "
        f"{len(transacoes_filtradas)}"
    )

    def buscar_detalhe(item):
        _, transaction_id, transaction_code = item

        return buscar_detalhe_transacao(
            api_key,
            merchant_code,
            transaction_id,
            transaction_code
        )

    inicio_detalhes = time.perf_counter()

    with ThreadPoolExecutor(max_workers=4) as executor:
        detalhes = list(
            executor.map(buscar_detalhe, transacoes_filtradas)
        )

    tempo_detalhes = time.perf_counter() - inicio_detalhes

    for item, detalhe in zip(transacoes_filtradas, detalhes):
        transacao, transaction_id, transaction_code = item

        eventos = (
            detalhe.get("events")
            or detalhe.get("transaction_events")
            or []
        )

        for evento in eventos:
            tipo = (
                evento.get("type")
                or evento.get("event_type")
            )

            status = evento.get("status")

            if tipo != "PAYOUT" or status not in status_pendentes:
                continue

            destino = (
                evento.get("payout_type")
                or detalhe.get("payout_type")
            )

            if destino != "BANK_ACCOUNT":
                continue

            identificador = evento.get("id")
            valor = evento.get("amount")

            if identificador is None or valor is None:
                continue

            identificador = str(identificador)
            if identificador in IDS_EVENTOS_IGNORADOS:
                continue

            if identificador in eventos_pendentes:
                continue

            valor_centavos = int(
                (
                    Decimal(str(valor)) * 100
                ).quantize(
                    Decimal("1"),
                    rounding=ROUND_HALF_UP
                )
            )

            if valor_centavos <= 0:
                continue

            data_prevista = (
                evento.get("due_date")
                or evento.get("date")
                or detalhe.get("payout_date")
            )

            eventos_pendentes[identificador] = {
                "identificador": identificador,
                "codigo": (
                    detalhe.get("transaction_code")
                    or transaction_code
                    or str(transaction_id)
                ),
                "valor_centavos": valor_centavos,
                "status": status,
                "data_prevista": data_prevista
            }

            total_centavos += valor_centavos

    print(
        f"[SUMUP PERF] Tempo nas consultas de detalhes: "
        f"{tempo_detalhes:.2f}s"
    )
    print(
        f"[SUMUP PERF] Total de buscar_valor_a_receber: "
        f"{time.perf_counter() - inicio_total:.2f}s"
    )

    return {
        "total_centavos": total_centavos,
        "eventos": sorted(
            eventos_pendentes.values(),
            key=lambda item: (
                item["data_prevista"] or "9999-99-99"
            )
        )
    }
