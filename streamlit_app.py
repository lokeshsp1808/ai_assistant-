import streamlit as st
import pandas as pd
import requests

# Load dataset
df = pd.read_csv("large_sales_data.csv")

def call_phi3(prompt):
    url = "http://localhost:11434/api/generate"

    payload = {
        "model": "phi3",
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_ctx": 512
        }
    }

    response = requests.post(url, json=payload)
    return response.json()["response"]

st.title("📊 SAP AI Business Assistant")

user_input = st.text_input("Ask your business question:")

if st.button("Generate Analysis"):

    total_revenue = df["Revenue"].sum()
    top_customer = df.groupby("Customer")["Revenue"].sum().idxmax()
    top_region = df.groupby("Region")["Revenue"].sum().idxmax()
    top_product = df.groupby("Product")["Revenue"].sum().idxmax()

    structured_prompt = f"""
    You are a business analyst AI.
    Use only the provided data.

    DATA:
    Total Revenue = {total_revenue}
    Top Customer = {top_customer}
    Top Region = {top_region}
    Top Product = {top_product}

    USER QUESTION:
    {user_input}

    Generate executive summary.
    """

    result = call_phi3(structured_prompt)

    st.write("### 📈 Business Analysis")
    st.write(result)