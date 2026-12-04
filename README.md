# Análise de Chamados de Suporte

Projeto de estudo que simula o trabalho de um analista de dados de atendimento: pegar uma base de chamados, limpar os dados, calcular indicadores (KPIs), consultar com SQL e gerar um relatório automático.

## Os dados

- 2.330 chamados de suporte técnico abertos em 2023
- Cada linha é um chamado, com status, canal (Email, Chat ou Telefone), data de abertura, data de resolução, prazo de SLA e nota de satisfação

## O que o projeto faz

| Arquivo | O que faz |
|---|---|
| `limpeza.py` | Seleciona as colunas úteis, converte datas, remove duplicatas e cria colunas novas (mês, horas até resolver, se estourou o SLA) |
| `kpis.py` | Calcula os 5 KPIs, no geral e por canal |
| `banco.py` | Cria um banco SQLite, roda 7 consultas SQL e confere se os números batem com o pandas |
| `relatorio.py` | Gera um Excel, gráficos e um resumo em texto |

## Os 5 KPIs

| KPI | O que mede |
|---|---|
| **Volume** | Quantos chamados chegaram |
| **Estoque** | Quantos ainda não foram resolvidos |
| **Tempo de resolução** | Quantas horas leva para resolver (mediana) |
| **% SLA estourado** | Quantos chamados passaram do prazo combinado |
| **CSAT** | Nota de satisfação do cliente (1 a 5) |

**SLA** é o prazo combinado para resolver o chamado. **CSAT** é a nota que o cliente dá depois do atendimento.

Usei a **mediana** para o tempo em vez da média porque poucos chamados muito demorados puxam a média para cima. Aqui a média é 33h e a mediana é 22h: a mediana mostra melhor o chamado "típico".

## Resultados

### Geral

| KPI | Valor |
|---|---|
| Volume | 2.330 chamados |
| Estoque | 418 chamados (18%) |
| Tempo de resolução (mediana) | 21,9 horas |
| % SLA estourado | 19,1% |
| CSAT médio | 3,51 |

### Por canal

| Canal | Chamados | Estoque | Resolução (mediana) | % SLA estourado | CSAT |
|---|---|---|---|---|---|
| Email | 1.234 | 222 | 29,1h | 16,3% | 3,51 |
| Chat | 850 | 148 | 15,3h | 23,1% | 3,54 |
| Telefone | 246 | 48 | 31,4h | 19,7% | 3,42 |

### O que os números mostram (neste dataset)

- **Email** é o canal principal: mais da metade dos chamados.
- **Chat** resolve na metade do tempo dos outros canais, mas é o que **mais estoura o SLA**. Provavelmente o prazo do chat é mais curto. Isso mostra por que é importante olhar mais de um KPI ao mesmo tempo.
- O **volume** fica estável ao longo do ano, perto de 200 chamados por mês.
- O **CSAT** é parecido entre os canais, em torno de 3,5.

### Conferência SQL x pandas

Os mesmos KPIs foram calculados em Python e em SQL, e todos bateram:

| Teste | SQL | pandas |
|---|---|---|
| Volume | 2330 | 2330 ✅ |
| Estoque | 418 | 418 ✅ |
| Média de horas de resolução | 33,24 | 33,24 ✅ |
| % SLA estourado | 19,1 | 19,1 ✅ |
| CSAT médio | 3,51 | 3,51 ✅ |

### Gráficos

![Chamados por mês](saida/graficos/01_volume_mes.png)
![Chamados por status](saida/graficos/02_status.png)
![Tempo de resolução por canal](saida/graficos/03_resolucao_canal.png)

## SQL usado

As consultas ficam no `banco.py` e praticam:

- `GROUP BY` e `WHERE`: volume por mês e estoque
- `CASE WHEN` e `AVG`: KPIs por canal
- `ORDER BY` e `LIMIT`: meses com mais chamados
- **CTE** (`WITH`) e `RANK`: ranking de meses por satisfação
- **Window functions** (`LAG`, `AVG OVER`): variação de um mês para o outro
- `JOIN`: comparação do SLA com uma meta **fictícia** por canal (Chat 85%, Email 80%, Telefone 80%)

## Como rodar

```
python -m pip install pandas matplotlib openpyxl

python limpeza.py
python kpis.py
python banco.py
python relatorio.py
```

Os resultados vão para a pasta `saida/`: dados limpos, banco SQLite, KPIs em CSV, relatório em Excel e gráficos.

## Tecnologias

Python (pandas, matplotlib, openpyxl) · SQL (SQLite) · Excel

## Limitações

- O dataset parece sintético, então os padrões não representam uma empresa real.
- Não há dados de reabertura de chamado nem de resolução no primeiro contato.
