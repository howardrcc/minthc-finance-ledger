import duckdb
import pandas as pd
import sys
#cursor = duckdb.connect()

#print(cursor.execute('SELECT 42').fetchall())
x = duckdb.connect('minthc_db')
#duckdb.close()

query = 'select * from vw_asn_transactie'
df = x.query(query).df()

#https://stackoverflow.com/questions/11707586/how-do-i-expand-the-output-display-to-see-more-columns-of-a-pandas-dataframe
pd.options.display.width = 0
pd.set_option('display.max_rows', 500)
pd.set_option('display.max_columns', 500)
pd.set_option('display.width', 1000)
pd.options.display.width = 1000
pd.set_option('display.expand_frame_repr', False)
pd.set_option('display.max_columns', None)

pd.set_option('display.expand_frame_repr', False)

pd.set_option('max_colwidth', 800)
df['omschrijving']
with pd.option_context('display.max_rows', None, 'display.max_columns', None):
    print (df['omschrijving']
           )


df