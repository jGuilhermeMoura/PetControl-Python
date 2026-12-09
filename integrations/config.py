
import os
import streamlit as st

MODO_DEMONSTRACAO = True

def obter_credenciais_sumup():
    api_key = os.getenv("SUMUP_API_KEY")
    merchant_code = os.getenv("SUMUP_MERCHANT_CODE")

    # Fallback para o ambiente local
    if not api_key or not merchant_code:
        try:
            api_key = api_key or st.secrets["SUMUP_API_KEY"]
            merchant_code = merchant_code or st.secrets["SUMUP_MERCHANT_CODE"]
        except Exception:
            pass

    if not api_key or not merchant_code:
        raise RuntimeError(
            "Credenciais da SumUp não configuradas. "
            "Verifique SUMUP_API_KEY e SUMUP_MERCHANT_CODE."
        )

    return api_key, merchant_code
