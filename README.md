<<<<<<< HEAD
# EcoVarejo Analytics — Pipeline ETL em Pandas + Dashboard Web

Projeto prático ponta a ponta de análise de dados de um e-commerce omnichannel fictício brasileiro. O **Python/Pandas** executa todo o tratamento, limpeza, cruzamento relacional e agregação dos dados (ETL), exportando um cubo JSON leve consumido por um painel interativo em **HTML, CSS e JavaScript puro** (pronto para rodar em `localhost` ou no **GitHub Pages**).

## Arquitetura do Projeto

```text
src/gerar_dados.py  ──►  data/raw/*.csv (dados brutos com sujeira proposital)
                                │
                                ▼
src/etl_pandas.py   ──►  data/processed/vendas_limpas.csv
                    └──► docs/data/dashboard_data.json  ──►  docs/ (HTML + CSS + JS)
```

## Estrutura de Pastas

```text
ecovarejo-analytics/
├── data/
│   ├── raw/                     # CSVs fictícios (produtos, clientes e vendas)
│   └── processed/               # Base final consolidada (vendas_limpas.csv)
├── docs/                        # Frontend estático (pronto para GitHub Pages)
│   ├── css/style.css
│   ├── js/app.js
│   ├── data/dashboard_data.json
│   └── index.html
├── src/
│   ├── gerar_dados.py           # Gerador de dados fictícios (reprodutível)
│   └── etl_pandas.py            # Limpeza, feature engineering e cubos JSON
├── iniciar_localhost.py         # Sobe o servidor local e abre o navegador
├── requirements.txt
├── .gitignore
└── README.md
```

## Como Executar em Localhost (Apresentação Rápida)

O projeto já acompanha os CSVs e o `docs/data/dashboard_data.json` gerados, então você pode abrir o painel imediatamente:

```bash
python iniciar_localhost.py
```

O script inicia um servidor HTTP em `http://127.0.0.1:8000` (ou na próxima porta livre) e abre o navegador automaticamente. Pressione `Ctrl + C` no terminal para encerrar.

*(Alternativa sem o launcher: `python -m http.server 8000 --directory docs` e acesse `http://localhost:8000`.)*

> **Nota:** o dashboard carrega **Chart.js** e a fonte **Inter** via CDN, portanto é necessária conexão com a internet ao abrir no navegador.

## Como Reexecutar o Pipeline ETL (Opcional)

Se quiser demonstrar o processamento em Python ao vivo durante a apresentação:

```bash
# 1. (Opcional) Crie e ative um ambiente virtual
python -m venv .venv

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Gere os dados brutos fictícios (com inconsistências propositais)
python src/gerar_dados.py

# 4. Execute o ETL em Pandas e atualize o JSON do dashboard
python src/etl_pandas.py
```

## Tratamento de Dados e Auditoria (Resultado da Base Atual)

| Métrica de Qualidade | Quantidade |
| :--- | ---: |
| Registros brutos em `vendas.csv` | 5150 |
| Duplicatas removidas (`id_pedido`) | 150 |
| Datas inválidas descartadas | 52 |
| Quantidades inválidas/outliers removidos (`<= 0` ou `> 50`) | 35 |
| Estados padronizados (ex.: `"sp "`, `"São Paulo"` → `"SP"`) | 302 |
| Valores monetários normalizados (`"R$ 199,90"` → `float`) | 4738 |
| Nulos imputados (segmento, frete pela mediana, desconto = `0`) | 584 |
| **Registros válidos após ETL** | **4913** |

### Decisões Técnicas de Destaque
* **Prevenção de "média de médias":** no cubo `dashboard_data.json`, avaliação média e prazo médio de entrega são armazenados como soma + contagem (`soma_avaliacao`/`qtd_avaliacao` e `soma_dias`/`qtd_dias`), garantindo médias ponderadas exatas ao combinar qualquer filtro no JavaScript.
* **Encoding explícito UTF-8:** leitura e gravação de CSVs e JSON em UTF-8 para evitar problemas de acentuação entre Windows, macOS e Linux.
* **Separação clara entre ETL e apresentação:** o frontend consome apenas o JSON agregado, ficando leve e sem necessidade de backend.

## Dicionário de Dados (`data/processed/vendas_limpas.csv`)

| Coluna | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_pedido` | string | Identificador único do pedido (`PED-100000`...) |
| `data_venda` | date | Data padronizada do pedido (`YYYY-MM-DD`) |
| `ano` / `ano_mes` | int / string | Chaves temporais derivadas para agregação |
| `uf` / `regiao` | string | UF padronizada e macrorregião geográfica |
| `segmento` | string | `Varejo`, `Fidelidade` ou `Corporativo` |
| `nome_produto` / `categoria` | string | Descrição e categoria do item vendido |
| `canal_venda` | string | `Site`, `App` ou `Marketplace` |
| `status_pedido` | string | `Concluído`, `Devolvido` ou `Cancelado` |
| `quantidade` | int | Unidades vendidas no pedido (após remoção de outliers) |
| `preco_unitario` | float | Preço unitário normalizado em BRL |
| `desconto_pct` | float | Percentual de desconto aplicado (`0.0` a `0.20`) |
| `receita_liquida` | float | `quantidade * preco_unitario * (1 - desconto_pct)` |
| `lucro_liquido` | float | `receita_liquida - (quantidade * custo_unitario)` |
| `valor_frete` | float | Valor do frete normalizado em BRL |
| `dias_entrega` | float | Prazo de entrega em dias (pedidos concluídos) |
| `avaliacao_cliente` | float | Nota de 1 a 5 (pedidos concluídos) |

---
*Projeto demonstrativo com dados 100% fictícios gerados via Python/NumPy.*
=======
# EcoVarejoAnalytics
Analytics Dashboard — Painel interativo para visualização e acompanhamento estratégico do desempenho anual de vendas.
>>>>>>> aec374294aff084843d434ca26e271d7b0c5bcb1
