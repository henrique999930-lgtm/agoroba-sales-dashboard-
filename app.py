import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

# -------------------------------
# Configurações iniciais do app
# -------------------------------
st.set_page_config(page_title="Sales Insight Dashboard", layout="wide")

# -------------------------------
# Função para carregar dados
# -------------------------------
@st.cache_data
def load_data():
    conn = sqlite3.connect("database/sales_insight.db")
    daily_revenue = pd.read_sql("SELECT * FROM daily_revenue", conn)
    silver_data = pd.read_sql("SELECT * FROM sales_silver", conn)
    conn.close()
    return daily_revenue, silver_data

daily_revenue, silver_data = load_data()

# -------------------------------
# Título e introdução
# -------------------------------
st.title("📊 Sales Insight Dashboard")
st.markdown("""
Este dashboard mostra informações de vendas processadas pelo pipeline **ETL**.
""")

# -------------------------------
# Métricas de destaque
# -------------------------------
total_sales = silver_data["sales_amount"].sum()
total_orders = silver_data["order_id"].nunique()
avg_ticket = total_sales / total_orders if total_orders else 0

col1, col2, col3 = st.columns(3)
col1.metric("💰 Total de Vendas", f"R$ {total_sales:,.2f}")
col2.metric("📦 Total de Pedidos", total_orders)
col3.metric("💳 Ticket Médio", f"R$ {avg_ticket:,.2f}")

# -------------------------------
# Gráfico de Receita Diária
# -------------------------------
fig_revenue = px.bar(
    daily_revenue,
    x="order_date",
    y="sales_amount",
    title="Receita Diária",
    labels={"order_date": "Data", "sales_amount": "Receita (R$)"},
    color="sales_amount",
    color_continuous_scale="Blues"
)
st.plotly_chart(fig_revenue, use_container_width=True)

# -------------------------------
# Gráfico de Vendas por Categoria
# -------------------------------
fig_category = px.pie(
    silver_data,
    names="category",
    values="sales_amount",
    title="Vendas por Categoria"
)
st.plotly_chart(fig_category, use_container_width=True)

# -------------------------------
# Tabela de dados
# -------------------------------
st.subheader("📄 Dados Detalhados (Silver Layer)")
st.dataframe(silver_data)

# -------------------------------
# Fim do app
# -------------------------------
st.success("Dashboard carregado com sucesso!")
