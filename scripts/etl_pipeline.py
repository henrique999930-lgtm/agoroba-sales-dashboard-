# scripts/etl_pipeline.py
#!/usr/bin/env python3
import os
from pathlib import Path
import sqlite3
import pandas as pd

BASE = Path(__file__).resolve().parents[1]  # pasta sales-insight
RAW_CSV = BASE / "data" / "bronze" / "sales_data.csv"
SILVER_PQ = BASE / "data" / "silver" / "sales_silver.parquet"
GOLD_PQ = BASE / "data" / "gold" / "daily_revenue.parquet"
DB_PATH = BASE / "database" / "sales_insight.db"

def ensure_dirs():
    (BASE / "data" / "bronze").mkdir(parents=True, exist_ok=True)
    (BASE / "data" / "silver").mkdir(parents=True, exist_ok=True)
    (BASE / "data" / "gold").mkdir(parents=True, exist_ok=True)
    (BASE / "database").mkdir(parents=True, exist_ok=True)

def load_raw():
    if not RAW_CSV.exists():
        raise FileNotFoundError(f"Arquivo raw não encontrado: {RAW_CSV}")
    # tenta parsear order_date se existir
    try:
        df = pd.read_csv(RAW_CSV, parse_dates=["order_date"], dayfirst=False)
    except Exception:
        df = pd.read_csv(RAW_CSV)
    return df

def clean_and_enrich(df: pd.DataFrame) -> pd.DataFrame:
    # padroniza nomes de colunas
    df.columns = [c.strip() for c in df.columns]

    # trim strings
    for c in df.select_dtypes(include=["object"]).columns:
        df[c] = df[c].astype(str).str.strip()

    # parse date, se possível
    if "order_date" in df.columns:
        df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    # converter numéricos conhecidos
    for col in ("quantity", "unit_price", "price", "revenue", "sales_amount"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # garantir quantity numérico
    if "quantity" not in df.columns:
        df["quantity"] = 0
    else:
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0)

    # criar/calc sales_amount com regras seguras
    if "sales_amount" in df.columns:
        df["sales_amount"] = pd.to_numeric(df["sales_amount"], errors="coerce").fillna(0)
        print("[INFO] Coluna 'sales_amount' já existente.")
    elif "revenue" in df.columns:
        df["sales_amount"] = pd.to_numeric(df["revenue"], errors="coerce").fillna(0)
        print("[INFO] Usando coluna 'revenue' como sales_amount.")
    elif "unit_price" in df.columns:
        df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0)
        df["sales_amount"] = df["quantity"] * df["unit_price"]
        print("[INFO] Calculado sales_amount = quantity * unit_price.")
    elif "price" in df.columns:
        df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0)
        df["sales_amount"] = df["quantity"] * df["price"]
        print("[INFO] Calculado sales_amount = quantity * price.")
    else:
        df["sales_amount"] = 0
        print("[WARN] Nenhuma coluna de preço encontrada. sales_amount preenchido com 0.")

    # remover duplicatas
    df = df.drop_duplicates()

    return df

def save_silver(df: pd.DataFrame):
    try:
        df.to_parquet(SILVER_PQ, index=False)
    except Exception as e:
        print("[ERRO] Falha ao salvar parquet (silver). Se necessário instale pyarrow: pip install pyarrow")
        raise
    print(f"[SILVER] Salvo parquet em: {SILVER_PQ}")

def save_gold_and_db(df: pd.DataFrame):
    # agregação diária (sum)
    if "order_date" in df.columns:
        df["order_date"] = pd.to_datetime(df["order_date"]).dt.date
    else:
        # se não existe order_date, cria uma com fecha fictícia (evita crash)
        df["order_date"] = pd.to_datetime("today").date()

    daily = df.groupby("order_date", as_index=False).agg(
        sales_amount=("sales_amount", "sum"),
        total_orders=("order_id", "nunique")
    ).sort_values("order_date")

    try:
        daily.to_parquet(GOLD_PQ, index=False)
    except Exception:
        print("[ERRO] Falha ao salvar parquet (gold). Se necessário instale pyarrow: pip install pyarrow")
        raise
    print(f"[GOLD] Salvo parquet em: {GOLD_PQ}")

    # salvar ambas as tabelas no sqlite
    conn = sqlite3.connect(DB_PATH)
    # salvar silver como sales_silver no sqlite (para app ler)
    df.to_sql("sales_silver", conn, if_exists="replace", index=False)
    # salvar tabela aggregated daily
    daily.to_sql("daily_revenue", conn, if_exists="replace", index=False)
    conn.close()
    print(f"[DB] Tabelas salvas em: {DB_PATH}")

def run_etl():
    ensure_dirs()
    print("[BRONZE] Carregando CSV bruto...")
    df_raw = load_raw()
    print("[SILVER] Limpando e enriquecendo...")
    df_silver = clean_and_enrich(df_raw)
    save_silver(df_silver)
    print("[GOLD] Agregando e salvando gold + banco...")
    save_gold_and_db(df_silver)
    print("[DONE] ETL concluído com sucesso!")

if __name__ == "__main__":
    run_etl()
