import json
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
FRONTEND_DATA_DIR = BASE_DIR / "docs" / "data"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DATA_DIR.mkdir(parents=True, exist_ok=True)

MAPA_ESTADOS = {
    "SP": ("SP", "Sudeste"), "SÃO PAULO": ("SP", "Sudeste"), "SAO PAULO": ("SP", "Sudeste"),
    "RJ": ("RJ", "Sudeste"), "RIO DE JANEIRO": ("RJ", "Sudeste"),
    "MG": ("MG", "Sudeste"), "MINAS GERAIS": ("MG", "Sudeste"),
    "PR": ("PR", "Sul"), "PARANÁ": ("PR", "Sul"), "PARANA": ("PR", "Sul"),
    "RS": ("RS", "Sul"),
    "BA": ("BA", "Nordeste"), "PE": ("PE", "Nordeste"),
    "DF": ("DF", "Centro-Oeste"), "GO": ("GO", "Centro-Oeste"),
    "AM": ("AM", "Norte"), "PA": ("PA", "Norte"),
}


def limpar_moeda(valor):
    if pd.isna(valor):
        return np.nan
    s = str(valor).replace("R$", "").strip()
    if not s or s.lower() == "nan":
        return np.nan
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return pd.to_numeric(s, errors="coerce")


def converter_data(valor):
    if pd.isna(valor):
        return pd.NaT
    s = str(valor).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return pd.to_datetime(s, format=fmt)
        except ValueError:
            continue
    return pd.NaT


def executar_etl():
    df_vendas = pd.read_csv(RAW_DIR / "vendas.csv", encoding="utf-8")
    df_clientes = pd.read_csv(RAW_DIR / "clientes.csv", encoding="utf-8")
    df_produtos = pd.read_csv(RAW_DIR / "produtos.csv", encoding="utf-8")

    auditoria = {
        "registros_brutos": int(len(df_vendas)),
        "duplicatas_removidas": 0,
        "datas_invalidas": 0,
        "qtd_invalidas": 0,
        "estados_padronizados": 0,
        "nulos_tratados": 0,
        "moedas_padronizadas": 0,
    }

    # --- 1. Limpeza de Produtos ---
    for col in ("preco_unitario", "custo_unitario"):
        mascara_texto = df_produtos[col].astype(str).str.contains(r"R\$|,", regex=True, na=False)
        auditoria["moedas_padronizadas"] += int(mascara_texto.sum())
        df_produtos[col] = df_produtos[col].apply(limpar_moeda)

    # --- 2. Limpeza de Clientes ---
    estados_brutos = df_clientes["estado"].astype(str)
    chave_estado = estados_brutos.str.strip().str.upper()
    df_clientes["uf"] = chave_estado.map(lambda x: MAPA_ESTADOS.get(x, ("ND", "Indefinido"))[0])
    df_clientes["regiao"] = chave_estado.map(lambda x: MAPA_ESTADOS.get(x, ("ND", "Indefinido"))[1])
    auditoria["estados_padronizados"] = int((estados_brutos != df_clientes["uf"]).sum())

    nulos_segmento = int(df_clientes["segmento"].isna().sum())
    df_clientes["segmento"] = df_clientes["segmento"].fillna("Varejo")
    auditoria["nulos_tratados"] += nulos_segmento

    # --- 3. Limpeza de Vendas ---
    antes_dup = len(df_vendas)
    df_vendas = df_vendas.drop_duplicates(subset=["id_pedido"], keep="first").copy()
    auditoria["duplicatas_removidas"] = int(antes_dup - len(df_vendas))

    df_vendas["data_venda"] = df_vendas["data_venda"].apply(converter_data)
    auditoria["datas_invalidas"] = int(df_vendas["data_venda"].isna().sum())
    df_vendas = df_vendas.dropna(subset=["data_venda"])

    df_vendas["quantidade"] = pd.to_numeric(df_vendas["quantidade"], errors="coerce")
    mascara_qtd_invalida = df_vendas["quantidade"].isna() | (df_vendas["quantidade"] <= 0) | (df_vendas["quantidade"] > 50)
    auditoria["qtd_invalidas"] = int(mascara_qtd_invalida.sum())
    df_vendas = df_vendas[~mascara_qtd_invalida].copy()
    df_vendas["quantidade"] = df_vendas["quantidade"].astype(int)

    mascara_frete_texto = df_vendas["valor_frete"].astype(str).str.contains(r"R\$|,", regex=True, na=False)
    auditoria["moedas_padronizadas"] += int(mascara_frete_texto.sum())
    df_vendas["valor_frete"] = df_vendas["valor_frete"].apply(limpar_moeda)

    nulos_frete = int(df_vendas["valor_frete"].isna().sum())
    nulos_desc = int(df_vendas["desconto_pct"].isna().sum())
    df_vendas["valor_frete"] = df_vendas["valor_frete"].fillna(df_vendas["valor_frete"].median())
    df_vendas["desconto_pct"] = df_vendas["desconto_pct"].fillna(0.0)
    auditoria["nulos_tratados"] += nulos_frete + nulos_desc

    # --- 4. Merge relacional e Engenharia de Atributos ---
    df = (
        df_vendas
        .merge(df_clientes[["id_cliente", "uf", "regiao", "segmento"]], on="id_cliente", how="left")
        .merge(df_produtos, on="id_produto", how="left")
    )

    df["ano"] = df["data_venda"].dt.year.astype(int)
    df["ano_mes"] = df["data_venda"].dt.strftime("%Y-%m")
    df["receita_bruta"] = df["quantidade"] * df["preco_unitario"]
    df["receita_liquida"] = df["receita_bruta"] * (1 - df["desconto_pct"])
    df["custo_total"] = df["quantidade"] * df["custo_unitario"]
    df["lucro_liquido"] = df["receita_liquida"] - df["custo_total"]

    # Colunas auxiliares para somas ponderadas exatas no JS (evita "média de médias")
    concluido = df["status_pedido"] == "Concluído"
    df["receita_val"] = np.where(concluido, df["receita_liquida"], 0.0)
    df["lucro_val"] = np.where(concluido, df["lucro_liquido"], 0.0)
    df["frete_val"] = np.where(concluido, df["valor_frete"], 0.0)
    df["aval_val"] = np.where(concluido & df["avaliacao_cliente"].notna(), df["avaliacao_cliente"], 0.0)
    df["aval_cnt"] = np.where(concluido & df["avaliacao_cliente"].notna(), 1, 0)
    df["dias_val"] = np.where(concluido & df["dias_entrega"].notna(), df["dias_entrega"], 0.0)
    df["dias_cnt"] = np.where(concluido & df["dias_entrega"].notna(), 1, 0)

    auditoria["registros_limpos"] = int(len(df))

    # Salva base limpa para inspeção ou análises extras em notebooks
    colunas_saida = [
        "id_pedido", "data_venda", "ano", "ano_mes", "uf", "regiao", "segmento",
        "nome_produto", "categoria", "canal_venda", "status_pedido", "quantidade",
        "preco_unitario", "desconto_pct", "receita_liquida", "lucro_liquido",
        "valor_frete", "dias_entrega", "avaliacao_cliente",
    ]
    df[colunas_saida].to_csv(PROCESSED_DIR / "vendas_limpas.csv", index=False, encoding="utf-8")

    # --- 5. Cubos agregados compactos para filtros dinâmicos sem backend ---
    cubo_vendas = (
        df.groupby(["ano", "ano_mes", "regiao", "categoria", "status_pedido"], as_index=False)
        .agg(
            pedidos=("id_pedido", "count"),
            itens=("quantidade", "sum"),
            receita=("receita_val", "sum"),
            lucro=("lucro_val", "sum"),
            frete=("frete_val", "sum"),
            soma_avaliacao=("aval_val", "sum"),
            qtd_avaliacao=("aval_cnt", "sum"),
            soma_dias=("dias_val", "sum"),
            qtd_dias=("dias_cnt", "sum"),
        )
        .rename(columns={"status_pedido": "status"})
    )
    for col in ("receita", "lucro", "frete", "soma_avaliacao", "soma_dias"):
        cubo_vendas[col] = cubo_vendas[col].fillna(0).round(2)

    df_concluidos = df[concluido]
    cubo_canais = (
        df_concluidos.groupby(["ano", "regiao", "categoria", "canal_venda"], as_index=False)
        .agg(pedidos=("id_pedido", "count"), receita=("receita_liquida", "sum"))
        .rename(columns={"canal_venda": "canal"})
    )
    cubo_canais["receita"] = cubo_canais["receita"].fillna(0).round(2)

    cubo_produtos = (
        df_concluidos.groupby(["ano", "regiao", "categoria", "nome_produto"], as_index=False)
        .agg(
            pedidos=("id_pedido", "count"),
            receita=("receita_liquida", "sum"),
            lucro=("lucro_liquido", "sum"),
        )
        .rename(columns={"nome_produto": "produto"})
    )
    cubo_produtos["receita"] = cubo_produtos["receita"].fillna(0).round(2)
    cubo_produtos["lucro"] = cubo_produtos["lucro"].fillna(0).round(2)

    payload = {
        "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "auditoria": auditoria,
        "filtros": {
            "anos": sorted(df["ano"].unique().tolist()),
            "regioes": sorted(df["regiao"].unique().tolist()),
            "categorias": sorted(df["categoria"].unique().tolist()),
        },
        "cubo_vendas": cubo_vendas.to_dict(orient="records"),
        "cubo_canais": cubo_canais.to_dict(orient="records"),
        "cubo_produtos": cubo_produtos.to_dict(orient="records"),
    }

    saida_json = FRONTEND_DATA_DIR / "dashboard_data.json"
    with open(saida_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, allow_nan=False)

    print(f"ETL concluído! {auditoria['registros_brutos']} brutos -> {auditoria['registros_limpos']} limpos.")
    print(f"JSON exportado em {saida_json}")


if __name__ == "__main__":
    executar_etl()
