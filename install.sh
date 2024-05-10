#!/bin/bash
#. venv/bin/activate 
source venv/bin/activate
pip install duckdb==1.0.0
pip install pandas numpy
pip install ipykernel
pip install jupyterlab
pip install jupysql pandas matplotlib duckdb-engine
pip install sqlalchemy==1.3.9
#!pip install ibm_db_sa
pip install ipython-sql