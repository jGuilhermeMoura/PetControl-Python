from pathlib import Path
from database.connection import conectar, devolver_conexao


BASE_DIR = Path(__file__).resolve().parent.parent


def inicializar_banco():
    schema_path = BASE_DIR / "database" / "schema_postgresql.sql"

    sql = schema_path.read_text(encoding="utf-8")

    conexao = conectar()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(sql)

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        devolver_conexao(conexao)

    print("Banco PostgreSQL inicializado com sucesso!")


if __name__ == "__main__":
    inicializar_banco()