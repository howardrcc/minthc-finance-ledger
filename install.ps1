#create venv
#python -m venv venv

#activate venv
.\venv\Scripts\Activate.ps1

pip install duckdb==1.0.0
#pip install ipykernel
#pip install notebook
pip install jupyterlab
pip install jupysql matplotlib duckdb-engine
#pip install sqlalchemy<2.0.29
#pip install ipython-sql
pip install pandas numpy
# ImportError: cannot import name 'escape_string_literals_with_colon_prefix' from 'sql.parse'
# pip install sqlparse