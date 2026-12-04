from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parent
ENTRADA = PASTA / "chamados_suporte.csv"
SAIDA = PASTA / "saida" / "chamados_limpo.csv"

COLUNAS = {
    "Ticket ID": "ticket_id",
    "Status": "status",
    "Source": "canal",
    "Created time": "abertura",
    "Expected SLA to resolve": "prazo_resolucao",
    "Resolution time": "resolucao",
    "SLA For Resolution": "sla_resolucao",
    "Survey results": "csat",
}


def limpar(df):
    # --- Seleção e renomeação ---
    df = df[list(COLUNAS)].rename(columns=COLUNAS)

    # --- Padronização de textos ---
    for col in ["status", "canal", "sla_resolucao"]:
        df[col] = df[col].str.strip()

    # --- Duplicatas ---
    df = df.drop_duplicates(subset="ticket_id")

    # --- Datas ---
    for col in ["abertura", "prazo_resolucao", "resolucao"]:
        df[col] = pd.to_datetime(df[col], format="mixed", errors="coerce")

    # --- Colunas derivadas ---
    # Nulos esperados: chamado não resolvido não tem resolução; CSAT só existe nos fechados
    df["resolvido"] = df["status"].isin(["Resolved", "Closed"])
    df["mes"] = df["abertura"].dt.to_period("M").astype(str)
    df["horas_resolucao"] = ((df["resolucao"] - df["abertura"]).dt.total_seconds() / 3600).round(2)
    df["estourou_sla"] = df["sla_resolucao"].eq("SLA Violated")

    return df


def main():
    bruto = pd.read_csv(ENTRADA)
    limpo = limpar(bruto)
    SAIDA.parent.mkdir(exist_ok=True)
    limpo.to_csv(SAIDA, index=False)

    print(f"Linhas: {len(bruto)} -> {len(limpo)}")
    print(f"Colunas: {bruto.shape[1]} -> {limpo.shape[1]}")
    print(f"Salvo em: {SAIDA}")


if __name__ == "__main__":
    main()
