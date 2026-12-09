import streamlit as st
from datetime import date

from repositories.plano_repository import (
    cadastrar_plano,
    listar_planos,
    cadastrar_adicional,
    desativar_plano
)

from repositories.cliente_repository import listar_clientes
from repositories.animal_repository import listar_animais_por_cliente
from repositories.servico_repository import listar_servicos

DIAS_SEMANA = {
    "Segunda-feira": 0,
    "Terça-feira": 1,
    "Quarta-feira": 2,
    "Quinta-feira": 3,
    "Sexta-feira": 4,
    "Sábado": 5,
}

def mostrar_planos():

    st.title("Planos Recorrentes")
    st.write("Gerencie os pets mensais e semanais.")

    clientes = listar_clientes()
    servicos = listar_servicos()

    if not clientes:
        st.warning("Cadastre um cliente primeiro.")
        return

    if not servicos:
        st.warning("Cadastre um serviço primeiro.")
        return

    st.subheader("Cadastrar plano")

    # ATENÇÃO AQUI: Adicionamos a key="form_planos"
    # É isso que faz o CSS encontrar esse container e pintar de branco.
    with st.container(border=True, key="form_planos"):

        clientes_opcoes = {
            cliente["nome"]: cliente["id"]
            for cliente in clientes
        }

        with st.container(key="planos_select_cliente"):
            cliente_nome = st.selectbox(
                "Cliente",
                options=list(clientes_opcoes.keys())
            )

        cliente_id = clientes_opcoes[cliente_nome]
        animais = listar_animais_por_cliente(cliente_id)

        if not animais:
            st.warning("Este cliente ainda não possui animais cadastrados.")
            return

        animais_opcoes = {
            animal["nome"]: animal["id"]
            for animal in animais
        }

        servicos_opcoes = {
            servico["nome"]: servico["id"]
            for servico in servicos
        }

        with st.container(key="planos_select_pet"):
            animal_nome = st.selectbox(
                "Pet",
                options=list(animais_opcoes.keys())
            )

        st.divider()

        # Configurações do plano
        with st.container(key="planos_select_tipo"):
            tipo = st.selectbox(
                "Tipo de plano",
                ["Mensal", "Semanal"]
            )

        with st.container(key="planos_select_dia"):
            dia_nome = st.selectbox(
                "Dia fixo da semana",
                list(DIAS_SEMANA.keys())
            )

        with st.container(key="planos_select_servico"):
            servico_nome = st.selectbox(
                "Serviço do plano",
                list(servicos_opcoes.keys())
            )

        valor = st.number_input(
            "Valor do plano (R$)",
            min_value=0.01,
            value=200.0 if tipo == "Mensal" else 0.01,
            step=1.0
        )

        with st.container(key="planos_date_inicio"):
            data_inicio = st.date_input(
                "Data de início",
                value=date.today()
            )

        st.divider()

        # Adicionais personalizados
        st.subheader("Adicionais")

        quantidade = st.number_input(
            "Quantidade de adicionais",
            min_value=0,
            max_value=10,
            value=0,
            step=1
        )

        adicionais = []

        for i in range(int(quantidade)):
            st.markdown(f"**Adicional {i + 1}**")

            descricao = st.text_input(
                "Descrição",
                key=f"descricao_{i}"
            )

            preco = st.number_input(
                "Valor (R$)",
                min_value=0.0,
                step=1.0,
                key=f"preco_{i}"
            )

            adicionais.append({
                "descricao": descricao,
                "valor": preco
            })

        st.divider()

        # Botão de Cadastrar (Também deve ficar dentro do container)
        with st.container(key="cadastrar_plano"):
            if st.button("Cadastrar plano", type="primary"):

                if valor <= 0:
                    st.error("Informe um valor válido.")
                    return

                if any(not adicional["descricao"].strip() for adicional in adicionais):
                    st.error("Preencha a descrição de todos os adicionais.")
                    return

                plano_id = cadastrar_plano(
                    animal_id=animais_opcoes[animal_nome],
                    tipo=tipo,
                    dia_semana=DIAS_SEMANA[dia_nome],
                    valor_centavos=round(valor * 100),
                    servico_id=servicos_opcoes[servico_nome],
                    data_inicio=data_inicio.isoformat()
                )

                for adicional in adicionais:
                    cadastrar_adicional(
                        plano_id,
                        adicional["descricao"].strip(),
                        round(adicional["valor"] * 100)
                    )

                st.success("Plano cadastrado com sucesso!")
                st.rerun()

    # FIM DO CONTAINER COM BORDA (O formulário termina aqui)

    st.divider()

    # Listagem (Fora do formulário de cadastro)
    st.subheader("Planos cadastrados")

    planos = listar_planos()

    if planos:
        for plano in planos:
            with st.container(border=True):
                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(f"**{plano['animal']}**")
                    st.caption(f"Cliente: {plano['dono']}")

                    st.write(
                        f"Plano: {plano['tipo']} | "
                        f"Dia: {list(DIAS_SEMANA.keys())[plano['dia_semana']]}"
                    )

                    st.write(f"Serviço: {plano['servico']}")

                    st.write(
                        f"Valor: R$ {plano['valor_centavos'] / 100:.2f}"
                    )

                with col2:
                    if st.button(
                        "Remover",
                        key=f"remover_plano_{plano['id']}",
                        type="secondary"
                    ):
                        st.session_state.plano_remover = plano["id"]
                        st.rerun()

                if st.session_state.get("plano_remover") == plano["id"]:
                    st.warning(
                        f"Deseja realmente encerrar o plano de {plano['animal']}?"
                    )

                    confirmar, cancelar = st.columns(2)

                    with confirmar:
                        if st.button(
                            "Sim, encerrar",
                            key=f"confirmar_{plano['id']}"
                        ):
                            desativar_plano(plano["id"])
                            del st.session_state.plano_remover
                            st.success("Plano encerrado!")
                            st.rerun()

                    with cancelar:
                        if st.button(
                            "Cancelar",
                            key=f"cancelar_{plano['id']}"
                        ):
                            del st.session_state.plano_remover
                            st.rerun()

    else:
        st.info("Nenhum plano cadastrado.")