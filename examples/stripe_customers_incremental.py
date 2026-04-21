import json
import os
import sqlite3

from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.pipelines.stateful_pipeline import StatefulPipeline
from nexus.sources.stripe.stripe_config import StripeSourceConfig
from nexus.sources.stripe.stripe_source import StripeSource
from nexus.steps.select_columns import SelectColumns
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

STATE_FILE = "stripe_incremental_state.json"
STATE_KEY = "stripe_customers_since"
DB_PATH = "stripe_customers_incremental.db"

def get_state():

    if not os.path.exists(STATE_FILE):
        return None

    with open(STATE_FILE) as f:
        return json.load(f).get(STATE_KEY)

def save_state(value):

    state = {}

    if os.path.exists(STATE_FILE):

        with open(STATE_FILE) as f:
            state = json.load(f)

    state[STATE_KEY] = value

    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent = 2)

def advance_state():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(created) FROM customers")
    result = cursor.fetchone()[0]
    conn.close()

    return result

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = DB_PATH,
    table_name = "customers",
    schema = {
        "id": "TEXT", 
        "email": "TEXT", 
        "name": "TEXT", 
        "created": "INTEGER"
    },
))

StatefulPipeline(
    build_pipeline = lambda since: Pipeline(
        source = StripeSource(
            StripeSourceConfig(
                api_key = os.environ["STRIPE_API_KEY"],
                resource = "Customer",
                params = {"created[gt]": since} if since else {},
        )),
        steps = [SelectColumns(["id", "email", "name", "created"])],
        sink = sink,
    ),
    get_state = get_state,
    save_state = save_state,
    advance_state = advance_state,
).run()
