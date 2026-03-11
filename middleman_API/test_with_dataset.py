import pandas as pd
import requests
import json
import time

API_URL = "http://localhost:8080/api/v1/chat"
DATASET_PATH = "../large_sales_data.csv"

def test_api_with_dataset(num_samples=5):
    try:
        # Load the dataset
        print(f"Loading dataset from: {DATASET_PATH}")
        df = pd.read_csv(DATASET_PATH)
        
        # Take a sample of rows
        sample_df = df.head(num_samples)
        
        print(f"\n--- Testing API with {num_samples} samples ---")
        
        for index, row in sample_df.iterrows():
            print(f"\n[Test {index + 1}/{num_samples}]")
            
            # Format the data into a prompt for the LLM
            user_input = (
                f"Analyze this sales record: Customer '{row['Customer']}' "
                f"bought {row['Quantity']} units of '{row['Product']}' "
                f"in {row['Region']} generating ${row['Revenue']} on {row['Date']}. "
                "Is this a high value transaction?"
            )
            
            payload = {"user_input": user_input}
            print(f"Sending input: {user_input}")
            
            # Send the POST request to the API
            start_time = time.time()
            response = requests.post(API_URL, json=payload)
            end_time = time.time()
            
            if response.status_code == 200:
                result = response.json()
                print(f"[Success] ({end_time - start_time:.2f}s)")
                print(f"LLM Response: {result.get('llm_response')}")
            else:
                print(f"[Error] {response.status_code}")
                print(response.text)
                
            # Small delay between requests to avoid overwhelming the local model
            time.sleep(1)
            
    except Exception as e:
        print(f"Error occurred during testing: {str(e)}")

if __name__ == "__main__":
    test_api_with_dataset()
