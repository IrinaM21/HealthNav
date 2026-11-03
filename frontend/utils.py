import hashlib
from datetime import datetime
from decimal import Decimal

import pandas as pd

MINUTES_PER_VISIT = 15
METERS_PER_MILE = 1609.344
FACILITY_TYPES = ["Hospital", "HealthcareCenter"]
INSURANCE_OPTIONS = ["Active", "Inactive"]

def to_df(rows):
    df = pd.DataFrame(rows)
    # pymysql returns DECIMAL columns as Decimal; convert so pandas/maps work
    for col in df.columns:
        if df[col].map(lambda v: isinstance(v, Decimal)).any():
            df[col] = df[col].astype(float)
    return df

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def fmt_ts(ts):
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M") if ts else ""