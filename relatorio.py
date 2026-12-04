from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from kpis import calcular_kpis, carregar

PASTA = Path(__file__).resolve().parent / "saida"
GRAFICOS = PASTA / "graficos"


def salvar_grafico(serie, titulo, arquivo, tipo="bar", ylabel="Chamados"):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    extra = {"marker": "o"} if tipo == "line" else {}
    serie.plot(kind=tipo, ax=ax, color="#3b6ea5", **extra)
    ax.set_title(titulo)
    ax.set_xlabel("")
    ax.set_ylabel(ylabel)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.3)
    plt.xticks(rotation=45 if tipo == "line" else 0, ha="right" if tipo == "line" else "center")
    fig.tight_layout()
    fig.savefig(GRAFICOS / arquivo, dpi=120)
    plt.close(fig)


def tabela_md(df):
    df = df.reset_index()
    cab = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "---|" * len(df.columns)
    corpo = ["| " + " | ".join(map(str, linha)) + " |" for linha in df.itertuples(index=False)]
    return "\n".join([cab, sep, *corpo])


def main():
    GRAFICOS.mkdir(parents=True, exist_ok=True)
    k = calcular_kpis(carregar())

    # --- Excel ---
    abas = {
        "KPIs": k["resumo"].set_index("kpi"),
        "Por canal": k["por_canal"],
        "Volume por mês": k["volume_mes"],
        "Status": k["status"],
    }
    with pd.ExcelWriter(PASTA / "relatorio_chamados.xlsx", engine="openpyxl") as w:
        for nome, tabela in abas.items():
            tabela.to_excel(w, sheet_name=nome)
            for coluna in w.sheets[nome].columns:
                w.sheets[nome].column_dimensions[coluna[0].column_letter].width = 36

    # --- Gráficos ---
    salvar_grafico(k["volume_mes"]["chamados"], "Chamados por mês (2023)", "01_volume_mes.png", "line")
    salvar_grafico(k["status"]["chamados"], "Chamados por status", "02_status.png")
    salvar_grafico(k["por_canal"]["h_resolucao_mediana"], "Mediana de horas até resolução por canal",
                   "03_resolucao_canal.png", ylabel="Horas")

    # --- Resumo em Markdown ---
    linhas = [
        "# Resumo de chamados", "",
        "> Dataset público do Kaggle (Technical Support Dataset), aparentemente **sintético**.", "",
        "## KPIs", "", tabela_md(k["resumo"].set_index("kpi")), "",
        "## Por canal", "", tabela_md(k["por_canal"]), "",
        "## Gráficos", "",
    ]
    linhas += [f"![{p.stem}](graficos/{p.name})" for p in sorted(GRAFICOS.glob("*.png"))]
    (PASTA / "resumo.md").write_text("\n".join(linhas), encoding="utf-8")

    print(f"Relatório gerado em: {PASTA}")


if __name__ == "__main__":
    main()
