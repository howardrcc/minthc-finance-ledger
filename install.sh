#!/bin/bash
#python -m venv venv
#. venv/bin/activate 
source venv/bin/activate
pip install duckdb==1.0.0
pip install pandas numpy
pip install ipykernel
pip install jupyterlab
pip install jupysql matplotlib duckdb-engine
pip install sqlalchemy 
pip install ipython-sql