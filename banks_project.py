from bs4 import BeautifulSoup
import requests
import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime

url = 'https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks'
table_attribs = ["Bank_Name", "MC_USD_Billion"]
db_name = 'Banks.db'
conn = sqlite3.connect(db_name)
table_name = 'Largest_banks'
csv_path = './Largest_banks_data.csv'
#By market capitalization
def extract(url, table_attribs):
    page = requests.get(url).text
    data = BeautifulSoup(page,'html.parser')
    df = pd.DataFrame(columns=table_attribs)
    tables = data.find_all('tbody')
    rows = tables[0].find_all('tr')
    data_list = []
    for row in rows:
        col = row.find_all('td')
        if len(col)!=0:
           if col[1].find('a') is not None:
                bank_name = col[1].get_text(strip=True)
                market_cap_raw = col[2].get_text()
                market_cap_clean = float(market_cap_raw[:-1].strip())
                data_dict = {"Bank_Name": bank_name,
                             "MC_USD_Billion": market_cap_clean}
                data_list.append(data_dict)
                df = pd.DataFrame(data_list, columns=table_attribs)
    return df

def transform(df):
    exchange_rate_df = pd.read_csv('exchange_rate.csv')
    rate_dict = exchange_rate_df.set_index('Currency').to_dict()['Rate']
    gbp_rate = float(rate_dict['GBP'])
    eur_rate = float(rate_dict['EUR'])
    inr_rate = float(rate_dict['INR'])
    df['MC_GBP_Billion'] = np.round(df['MC_USD_Billion'] * gbp_rate, 2)
    df['MC_EUR_Billion'] = np.round(df['MC_USD_Billion'] * eur_rate, 2)
    df['MC_INR_Billion'] = np.round(df['MC_USD_Billion'] * inr_rate, 2)
    return df

def load_to_csv(df, csv_path):
    df.to_csv(csv_path)

def load_to_db(df, sql_connection, table_name):
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)

def run_queries():
    query_statement = f"SELECT * FROM {table_name}"
    query_output = pd.read_sql(query_statement, conn)
    print(query_statement)
    print(query_output)

    query_statement = f"SELECT AVG(MC_GBP_Billion) FROM {table_name}"
    query_output = pd.read_sql(query_statement, conn)
    print(query_statement)
    print(query_output)

    query_statement = f"SELECT Bank_name from {table_name} LIMIT 5"
    query_output = pd.read_sql(query_statement, conn)
    print(query_statement)
    print(query_output)

def log_progress(message):
    timestamp_format = '%Y-%h-%d-%H:%M:%S' # Year-Monthname-Day-Hour-Minute-Second 
    now = datetime.now() # get current timestamp 
    timestamp = now.strftime(timestamp_format) 
    with open("./code_log.txt","a") as f: 
        f.write(timestamp + ' : ' + message + '\n')


log_progress('Preliminaries complete. Initiating ETL process')

df = extract(url, table_attribs)
log_progress('Data extraction complete. Initiating Transformation process')

df = transform(df)
print(df['MC_EUR_Billion'][4])
log_progress('Data transformation complete. Initiating loading process')

load_to_csv(df, csv_path)
log_progress('Data saved to CSV file')

sql_connection = sqlite3.connect('Banks.db')
log_progress('SQL Connection initiated.')

load_to_db(df, sql_connection, table_name)
log_progress('Data loaded to Database as table. Running the query')

run_queries()
log_progress('Process Complete.')

sql_connection.close()
log_progress('Server Connection closed.')