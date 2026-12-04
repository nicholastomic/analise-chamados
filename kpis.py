from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parent
ARQUIVO = PASTA / "saida" / "chamados_limpo.csv"
PASTA_KPIS = PASTA / "saida" / "kpis"

ORDEM_STATUS = ["Open", "In progress", "Resolved", "Closed"]


def carregar():
    df = pd.read_csv(ARQUIVO, parse_dates=["abertura", "prazo_resolucao", "resolucao"])
    df["status"] = pd.Categorical(df["status"], ORDEM_STATUS, ordered=True)
    return df


def calcular_kpis(df):
    k = {}
    resolvidos = df[df["resolvido"]]

    # --- Os 5 KPIs ---
    # Tempo: mediana em vez de média, porque poucos chamados muito longos puxam a média para cima
    k["resumo"] = pd.DataFrame({
        "kpi": [
            "1. Volume (total de chamados)",
            "2. Estoque (não resolvidos)",
            "3. Tempo de resolução - mediana (h)",
            "4. % SLA estourado (resolvidos)",
            "5. CSAT médio (1 a 5)",
        ],
        "valor": pd.Series(dtype=object, data=[
            len(df),
            int((~df["resolvido"]).sum()),
            round(resolvidos["horas_resolucao"].median(), 1),
            round(resolvidos["estourou_sla"].mean() * 100, 1),
            round(df["csat"].mean(), 2),
        ]),
    })

    # --- Volume por mês ---
    k["volume_mes"] = df.groupby("mes").size().rename("chamados").to_frame()

    # --- Estoque por status ---
    k["status"] = df["status"].value_counts().sort_index().rename("chamados").to_frame()

    # --- Os KPIs por canal ---
    por_canal = df.groupby("canal").agg(chamados=("ticket_id", "count"), csat_medio=("csat", "mean"))
    por_canal["estoque"] = df[~df["resolvido"]].groupby("canal").size()
    por_canal["h_resolucao_mediana"] = resolvidos.groupby("canal")["horas_resolucao"].median()
    por_canal["h_resolucao_media"] = resolvidos.groupby("canal")["horas_resolucao"].mean()
    por_canal["pct_sla_estourado"] = resolvidos.groupby("canal")["estourou_sla"].mean() * 100
    k["por_canal"] = por_canal.round(2).sort_values("chamados", ascending=False)

    return k


def main():
    kpis = calcular_kpis(carregar())
    PASTA_KPIS.mkdir(parents=True, exist_ok=True)
    for nome, tabela in kpis.items():
        print(f"\n=== {nome} ===\n{tabela.to_string()}")
        tabela.to_csv(PASTA_KPIS / f"{nome}.csv", index=(nome != "resumo"))
    print(f"\nCSVs salvos em: {PASTA_KPIS}")


if __name__ == "__main__":
    main()
