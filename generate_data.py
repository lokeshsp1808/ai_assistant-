import pandas as pd
import random
from faker import Faker

fake = Faker()

# Configuration
num_records = 200
customers = ["TCS", "Infosys", "Wipro", "HCL", "Tech Mahindra", "IBM", "Accenture", "HP", "Dell"]
products = ["Server", "Router", "Cloud Service", "Software License", "Security Suite"]
regions = ["India", "USA", "UK", "Germany", "Singapore"]

data = []

for i in range(1, num_records + 1):
    customer = random.choice(customers)
    product = random.choice(products)
    region = random.choice(regions)
    revenue = random.randint(10000, 200000)
    quantity = random.randint(1, 50)
    date = fake.date_between(start_date="-1y", end_date="today")

    data.append([
        i,
        customer,
        product,
        region,
        quantity,
        revenue,
        date
    ])

columns = ["Order_ID", "Customer", "Product", "Region", "Quantity", "Revenue", "Date"]

df = pd.DataFrame(data, columns=columns)

df.to_csv("large_sales_data.csv", index=False)

print("Dataset generated successfully: large_sales_data.csv")