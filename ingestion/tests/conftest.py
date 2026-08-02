import pathlib
import sys

# The ingestion scripts use flat imports (`from db import ...`) because
# that's how they're imported in production - PYTHONPATH is set to
# /opt/airflow/ingestion in the Airflow image. Mirror that here so the
# same modules import the same way under pytest.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
