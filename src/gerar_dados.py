from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(42)


def formatar_moeda_br(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# 1. Tabela de Produtos (com preços em texto e formatos mistos)
produtos_base = [
    (1, "Fone Bluetooth Pro", "Eletrônicos", 249.90, 128.00),
    (2, "Smartwatch Fit S2", "Eletrônicos", 499.00, 265.00),
    (3, "Caixa de Som Portátil", "Eletrônicos", 189.90, 95.00),
    (4, "Cadeira Ergonômica Mesh", "Casa & Escritório", 899.00, 480.00),
    (5, "Luminária LED de Mesa", "Casa & Escritório", 129.90, 54.00),
    (6, "Suporte Articulado Notebook", "Casa & Escritório", 159.00, 68.00),
    (7, "Mochila Impermeável 25L", "Acessórios", 199.90, 82.00),
    (8, "Garrafa Térmica 1L", "Acessórios", 99.90, 39.00),
    (9, "Kit Organizador de Cabos", "Acessórios", 69.90, 24.00),
    (10, "Tênis Corrida Leve", "Esporte", 349.90, 175.00),
    (11, "Tapete Yoga Antiderrapante", "Esporte", 119.90, 49.00),
    (12, "Kit Elásticos de Treino", "Esporte", 89.90, 32.00),
    (13, "Cafeteira Prensa Francesa", "Cozinha", 139.90, 61.00),
    (14, "Balança Digital de Cozinha", "Cozinha", 59.90, 22.00),
    (15, "Conjunto Potes Herméticos", "Cozinha", 149.90, 67.00),
]

df_produtos = pd.DataFrame(
    produtos_base,
    columns=["id_produto", "nome_produto", "categoria", "preco_unitario", "custo_unitario"],
)
# Converte parte dos preços para string monetária BR (simulando erro de exportação)
df_produtos["preco_unitario"] = [
    formatar_moeda_br(v) if i % 2 == 0 else f"{v:.2f}".replace(".", ",")
    for i, v in enumerate(df_produtos["preco_unitario"])
]
df_produtos["custo_unitario"] = [
    formatar_moeda_br(v) if i % 3 == 0 else v
    for i, v in enumerate(df_produtos["custo_unitario"])
]
df_produtos.to_csv(RAW_DIR / "produtos.csv", index=False, encoding="utf-8")

# 2. Tabela de Clientes (estados inconsistentes e segmentos nulos)
estados_sujos = [
    "SP", "sp ", "São Paulo", "SÃO PAULO",
    "RJ", "rj", "Rio de Janeiro",
    "MG", " mg", "Minas Gerais",
    "PR", "Paraná", "RS",
    "BA", "PE",
    "DF", "GO",
    "AM", "PA",
]
pesos_estados = np.array([
    0.10, 0.06, 0.07, 0.05,
    0.06, 0.04, 0.04,
    0.06, 0.03, 0.04,
    0.06, 0.04, 0.07,
    0.06, 0.05,
    0.05, 0.04,
    0.04, 0.04,
])
pesos_estados = pesos_estados / pesos_estados.sum()

n_clientes = 800
ids_clientes = np.arange(1, n_clientes + 1)
segmentos = rng.choice(["Varejo", "Fidelidade", "Corporativo", None], size=n_clientes, p=[0.55, 0.25, 0.14, 0.06])
datas_cadastro = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 700, size=n_clientes), unit="D")

df_clientes = pd.DataFrame({
    "id_cliente": ids_clientes,
    "nome_cliente": [f"Cliente {i:04d}" for i in ids_clientes],
    "estado": rng.choice(estados_sujos, size=n_clientes, p=pesos_estados),
    "segmento": segmentos,
    "data_cadastro": datas_cadastro.strftime("%Y-%m-%d"),
})
df_clientes.to_csv(RAW_DIR / "clientes.csv", index=False, encoding="utf-8")

# 3. Tabela de Vendas (2024-01 a 2026-11, com sazonalidade, nulos, outliers e duplicatas)
n_vendas = 5000
inicio = pd.Timestamp("2024-01-01")
fim = pd.Timestamp("2026-11-30")
total_dias = (fim - inicio).days

# Sazonalidade leve (mais vendas no fim de ano / Black Friday)
pesos_dias = np.ones(total_dias + 1)
for d in range(total_dias + 1):
    mes = (inicio + pd.Timedelta(days=d)).month
    if mes in (11, 12):
        pesos_dias[d] = 1.65
    elif mes in (5, 8):
        pesos_dias[d] = 1.25
pesos_dias /= pesos_dias.sum()

dias_sorteados = rng.choice(np.arange(total_dias + 1), size=n_vendas, p=pesos_dias)
datas_reais = inicio + pd.to_timedelta(dias_sorteados, unit="D")

datas_sujas = []
for i, dt in enumerate(datas_reais):
    if i % 97 == 0:
        datas_sujas.append("data_invalida")
    elif i % 3 == 0:
        datas_sujas.append(dt.strftime("%d/%m/%Y"))
    else:
        datas_sujas.append(dt.strftime("%Y-%m-%d"))

quantidades = rng.choice([1, 2, 3, 4, 5], size=n_vendas, p=[0.48, 0.27, 0.14, 0.07, 0.04]).astype(float)
idx_invalidas = rng.choice(n_vendas, size=35, replace=False)
quantidades[idx_invalidas[:20]] = -1
quantidades[idx_invalidas[20:]] = 999  # outliers absurdos

descontos = rng.choice([0.0, 0.05, 0.10, 0.15, 0.20, np.nan], size=n_vendas, p=[0.45, 0.15, 0.16, 0.10, 0.07, 0.07])
canais = rng.choice(["Site", "App", "Marketplace"], size=n_vendas, p=[0.42, 0.33, 0.25])
status = rng.choice(["Concluído", "Devolvido", "Cancelado"], size=n_vendas, p=[0.84, 0.09, 0.07])

fretes_num = rng.uniform(12.0, 68.0, size=n_vendas).round(2)
fretes_sujos = [
    np.nan if i % 25 == 0 else (formatar_moeda_br(v) if i % 2 == 0 else f"{v:.2f}".replace(".", ","))
    for i, v in enumerate(fretes_num)
]

dias_entrega = np.where(
    status == "Concluído",
    rng.integers(2, 16, size=n_vendas).astype(float),
    np.nan,
)
dias_entrega[rng.choice(n_vendas, size=120, replace=False)] = np.nan

avaliacoes = np.where(
    status == "Concluído",
    rng.choice([1, 2, 3, 4, 5], size=n_vendas, p=[0.04, 0.06, 0.14, 0.34, 0.42]).astype(float),
    np.nan,
)
avaliacoes[rng.choice(n_vendas, size=900, replace=False)] = np.nan

df_vendas = pd.DataFrame({
    "id_pedido": [f"PED-{100000 + i}" for i in range(n_vendas)],
    "data_venda": datas_sujas,
    "id_cliente": rng.choice(ids_clientes, size=n_vendas),
    "id_produto": rng.choice(df_produtos["id_produto"].values, size=n_vendas),
    "quantidade": quantidades,
    "desconto_pct": descontos,
    "canal_venda": canais,
    "status_pedido": status,
    "dias_entrega": dias_entrega,
    "valor_frete": fretes_sujos,
    "avaliacao_cliente": avaliacoes,
})

# Injeta 150 linhas duplicadas propositalmente
duplicatas = df_vendas.sample(n=150, random_state=42)
df_vendas = pd.concat([df_vendas, duplicatas], ignore_index=True).sample(frac=1, random_state=42)
df_vendas.to_csv(RAW_DIR / "vendas.csv", index=False, encoding="utf-8")

print(f"Arquivos gerados em {RAW_DIR} ({len(df_vendas)} linhas em vendas.csv)")
