from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import pandas as pd
import uvicorn
import openai
import sqlite3
import re

app = FastAPI(
    title="SAP-LLM Middleman API",
    description="Middleware API sitting between SAP Box and the Phi-3 LLM.",
    version="1.0.0"
)

# Add CORS Middleware to allow requests from other devices on the network
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the static directory for the Frontend UI
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize OpenAI client 
client = openai.OpenAI(
    base_url="http://localhost:11434/v1", 
    api_key="ollama" 
)

# Load the mock "SAP HANA" Database into memory
print("Loading mock SAP HANA Database...")
try:
    sales_df = pd.read_csv("../large_sales_data.csv")
    print(f"Dataset loaded with {len(sales_df)} records.")
    
    # Create an in-memory SQLite database to simulate querying SAP HANA
    db_conn = sqlite3.connect(':memory:', check_same_thread=False)
    sales_df.to_sql('SALES', db_conn, index=False, if_exists='replace')
    print("Database connection 'SALES' table successfully created in memory.")
except Exception as e:
    print(f"Warning: Could not load the dataset. Database queries may fail. Error: {e}")
    sales_df = pd.DataFrame()
    db_conn = None

def classify_intent(user_input: str) -> str:
    """Uses Phi-3 to act as an intelligent router."""
    prompt = f"""You are a specialized routing algorithm. Based on the user's input, return ONLY one of two words:
1. 'DATABASE_QUERY' - if the input implies a question about sales data, revenue, quantities, products, regions, or specific companies.
2. 'GENERAL_CHAT' - if the input is a general question, casual chat, or asking for an explanation of a concept.

User Input: "{user_input}"
Your classification (return exactly one word):"""

    try:
        response = client.chat.completions.create(
            model="phi3", 
            messages=[{"role": "user", "content": prompt}],
            max_tokens=5,
            temperature=0
        )
        reply = response.choices[0].message.content.strip().upper()
        if "DATABASE" in reply:
            return "DATABASE_QUERY"
        else:
            return "GENERAL_CHAT"
    except:
        # Fallback to general chat if classification fails
        return "GENERAL_CHAT"

class SAPRequest(BaseModel):
    user_input: str
    history: List[Dict[str, str]] = []
    
class APIResponse(BaseModel):
    llm_response: str
    status: str

@app.get("/")
async def root():
    # Serve the frontend UI instead of the JSON message
    return FileResponse("static/index.html")

@app.post("/api/v1/chat", response_model=APIResponse)
async def chat_with_phi3(request: SAPRequest):
    try:
        user_input = request.user_input
        print(f"Received input from SAP: {user_input}")

        # 1. Action: Traffic Cop
        intent = classify_intent(user_input)
        print(f"Routing Intent Detected: {intent}")

        # 2. Action: Branching Logic
        if intent == "DATABASE_QUERY" and db_conn is not None:
            # --- Dynamic LLM-to-SQL Agent Flow ---
            
            # Step A: Ask the LLM to write a SQL query for the user's question
            sql_prompt = f"""You are a data expert. Write a strict SQLite query to answer the user's question.
The table is named SALES with columns: Order_ID, Customer, Product, Region, Quantity, Revenue, Date.
Only return the raw SQL string, no markdown, no explanations.

User Question: {user_input}
SQL Query:"""
            
            sql_response = client.chat.completions.create(
                model="phi3",
                messages=[{"role": "user", "content": sql_prompt}],
                max_tokens=600,
                temperature=0
            )
            raw_sql = sql_response.choices[0].message.content.strip()
            
            # Clean up the SQL (sometimes Phi-3 outputs markdown despite instructions)
            raw_sql = raw_sql.replace("```sqlite", "").replace("```sql", "").replace("```", "").strip()
            print(f"Generated SQL: {raw_sql}")
            
            # Step B: Execute the SQL against our mock SAP HANA DB
            try:
                result_df = pd.read_sql_query(raw_sql, db_conn)
                # Convert the result into a readable text format for the LLM
                db_context = result_df.to_string(index=False)
                if len(result_df) == 0:
                    db_context = "No results found."
            except Exception as sql_e:
                print(f"SQL execution failed: {sql_e}")
                db_context = f"Failed to query database: {sql_e}"
                
            print(f"Database Result:\n{db_context}")
            
            # Step C: Synthesize the final answer
            system_prompt = "You are a helpful SAP business assistant. Synthesize the raw database numbers into a fluid, conversational answer directly addressing the user's question."
            user_prompt = f"User Question: {user_input}\nContext from Database:\n{db_context}\n\nProvide the final answer in full:"
            
        else:
            # Standard General Chat
            system_prompt = (
                "You are an expert SAP Consultant and business assistant connected to an SAP system. "
                "You possess deep knowledge of all SAP products, including SAP ERP, SAP S/4HANA (an in-memory, cloud-based ERP suite), HANA database technology, and enterprise architecture. "
                "Provide helpful, accurate, and fluid conversational answers regarding SAP terminology, business processes, or general enterprise concepts. "
                "CRITICAL INSTRUCTION: If the user provides a specific length constraint (e.g., '200 words', 'in one paragraph', or 'detailed explanation'), "
                "you MUST stringently expand or condense your answer to meet that exact criteria."
            )
            user_prompt = user_input

        # 3. Action: Call the Phi-3 model with the correct prompt path
        messages = [{"role": "system", "content": system_prompt}]
        for msg in request.history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_prompt})

        response = client.chat.completions.create(
            model="phi3", 
            messages=messages,
            max_tokens=4000,
            temperature=0.7,
            extra_body={"options": {"num_predict": 4000}}
        )
        
        llm_reply = response.choices[0].message.content.strip().replace("\n\n", "\n")
        
        print(f"Phi-3 Response: {llm_reply}")
        
        return APIResponse(
            llm_response=llm_reply,
            status="success"
        )
        
    except Exception as e:
        print(f"Error calling LLM: {str(e)}")
        # Fallback if connection fails
        return APIResponse(
            llm_response=f"[API Error - Ensure Phi-3 is running] I received your prompt: '{request.user_input}'. Error: {str(e)}",
            status="error"
        )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
