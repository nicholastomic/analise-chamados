import sqlite3
from pathlib import Path

import pandas as pd

from kpis import ARQUIVO, carregar

PASTA = Path(__file__).resolve().parent
BANCO = PASTA / "saida" / "chamados.db"

# --- Schema ---
SCHEMA = """
DROP TABLE IF EXISTS chamados;
CREATE TABLE chamados (
    ticket_id       INTEGER PRIMARY KEY,
    status          TEXT,
    canal           TEXT,
    abertura        TEXT,
    prazo_resolucao TEXT,
    resolucao       TEXT,
    sla_resolucao   TEXT,
    csat            REAL,
    resolvido       INTEGER,
    mes             TEXT,
    horas_resolucao REAL,
    estourou_sla    INTEGER
);

-- Meta FICTÍCIA de % de chamados resolvidos dentro do SLA, por canal
DROP TABLE IF EXISTS meta_sla;
CREATE TABLE meta_sla (
    canal           TEXT PRIMARY KEY,
    meta_pct_no_sla REAL
);
INSERT INTO meta_sla VALUES ('Chat', 85), ('Email', 80), ('Phone', 80);
"""

# --- Consultas ---
CONSULTAS = {
    "1) Volume por mês (GROUP BY)": """
        SELECT mes, COUNT(*) AS chamados
        FROM chamados
        GROUP BY mes
        ORDER BY mes
    """,
    "2) Estoque por status (WHERE)": """
        SELECT status, COUNT(*) AS chamados
        FROM chamados
        WHERE resolvido = 0
        GROUP BY status
    """,
    "3) KPIs por canal (AVG, CASE WHEN)": """
        SELECT canal,
               COUNT(*)                                                  AS chamados,
               SUM(CASE WHEN resolvido = 0 THEN 1 ELSE 0 END)            AS estoque,
               ROUND(AVG(horas_resolucao), 2)                            AS h_resolucao_media,
               ROUND(AVG(CASE WHEN resolvido = 1 THEN estourou_sla END) * 100, 1) AS pct_sla_estourado,
               ROUND(AVG(csat), 2)                                       AS csat_medio
        FROM chamados
        GROUP BY canal
        ORDER BY chamados DESC
    """,
    "4) Top 3 meses com mais chamados (ORDER BY, LIMIT)": """
        SELECT mes, COUNT(*) AS chamados
        FROM chamados
        GROUP BY mes
        ORDER BY chamados DESC
        LIMIT 3
    """,
    "5) Ranking de meses por CSAT (CTE + RANK)": """
        WITH csat_mes AS (
            SELECT mes, ROUND(AVG(csat), 2) AS csat_medio
            FROM chamados
            GROUP BY mes
        )
        SELECT mes, csat_medio,
               RANK() OVER (ORDER BY csat_medio DESC) AS ranking
        FROM csat_mes
        ORDER BY ranking
    """,
    "6) Variação mês a mês (LAG, AVG OVER)": """
        WITH volume AS (
            SELECT mes, COUNT(*) AS chamados
            FROM chamados
            GROUP BY mes
        )
        SELECT mes, chamados,
               LAG(chamados) OVER (ORDER BY mes)            AS mes_anterior,
               chamados - LAG(chamados) OVER (ORDER BY mes) AS variacao,
               ROUND(AVG(chamados) OVER (), 1)              AS media_geral
        FROM volume
        ORDER BY mes
    """,
    "7) SLA x meta fictícia por canal (JOIN)": """
        SELECT c.canal,
               ROUND(AVG(1 - c.estourou_sla) * 100, 1) AS pct_no_sla,
               m.meta_pct_no_sla,
               CASE WHEN AVG(1 - c.estourou_sla) * 100 >= m.meta_pct_no_sla
                    THEN 'Bateu' ELSE 'Não bateu' END  AS resultado
        FROM chamados c
        JOIN meta_sla m ON m.canal = c.canal
        WHERE c.resolvido = 1
        GROUP BY c.canal, m.meta_pct_no_sla
    """,
}


def criar_banco():
    con = sqlite3.connect(BANCO)
    con.executescript(SCHEMA)
    df = pd.read_csv(ARQUIVO)
    df[["resolvido", "estourou_sla"]] = df[["resolvido", "estourou_sla"]].astype(int)
    df.to_sql("chamados", con, if_exists="append", index=False)
    return con


def rodar_consultas(con):
    for titulo, sql in CONSULTAS.items():
        print(f"\n--- {titulo} ---\n{pd.read_sql(sql, con).to_string(index=False)}")


def valor_sql(con, sql):
    return pd.read_sql(sql, con).iloc[0, 0]


def conferir(con):
    # --- SQL x pandas ---
    df = carregar()
    resolvidos = df[df["resolvido"]]
    testes = {
        "volume": (
            valor_sql(con, "SELECT COUNT(*) FROM chamados"),
            len(df),
        ),
        "estoque": (
            valor_sql(con, "SELECT COUNT(*) FROM chamados WHERE resolvido = 0"),
            (~df["resolvido"]).sum(),
        ),
        "média horas resolução": (
            round(valor_sql(con, "SELECT AVG(horas_resolucao) FROM chamados"), 2),
            round(df["horas_resolucao"].mean(), 2),
        ),
        "% SLA estourado": (
            round(valor_sql(con, "SELECT AVG(estourou_sla) * 100 FROM chamados WHERE resolvido = 1"), 1),
            round(resolvidos["estourou_sla"].mean() * 100, 1),
        ),
        "CSAT médio": (
            round(valor_sql(con, "SELECT AVG(csat) FROM chamados"), 2),
            round(df["csat"].mean(), 2),
        ),
    }
    print("\n=== Conferência SQL x pandas ===")
    for nome, (sql, pdv) in testes.items():
        print(f"{nome:<22} SQL={sql:<10} pandas={pdv:<10} {'OK' if sql == pdv else 'DIFERENTE'}")


def main():
    con = criar_banco()
    rodar_consultas(con)
    conferir(con)
    con.close()
    print(f"\nBanco: {BANCO}")


if __name__ == "__main__":
    main()
