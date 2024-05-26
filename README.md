# duck db administratie


# install duckdb 

# activate venv



## windows

.\Scripts\Activate.ps1

## linux


# Getting started with your data

## steps

# determine working dir

- avoid python deps at 'C:\Users\howie\1.Documenten\MINT HC\' which is synced over multiple machines
- code and data can live in synced folder, np
- currently code lives on D:\workspace,




1. load/Ingest transaction data from your bank in DuckDB
    ./data
    C:\Users\howie\1.Documenten\MINT HC (r'C:\Users\howie\1.Documenten\MINT HC\database\ingestion')
    Use a folder outside duckdb app dir
    D:\workspace\duckdb_administratie\data

2. open notebook asn.pynb
    - check/activate venv
    
Open your python or notebook file

```
    code . 'C:\Users\howie\1.Documenten\MINT HC\database\asn.ipynb' 
    or in D:\workspace\duckdb_administratie\asn.ipynb
```

# always clone your conn if working with a on disk db

or export data/ write to parquet
