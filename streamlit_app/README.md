# Banking Insights Dashboard

The Streamlit dashboard reads the dbt mart models `DIM_CUSTOMERS`,
`DIM_ACCOUNTS`, and `FACT_TRANSACTIONS` from the configured Snowflake database
and schema. The dimensions include SCD history; the app defaults to current
records and allows historical versions to be included.

## Run with Docker Compose

Set `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, and `SNOWFLAKE_PASSWORD` in the
repository `.env` file, then start the app:

```powershell
docker compose up --build streamlit
```

Open [http://localhost:8501](http://localhost:8501). The default connection
uses `BANKING_WH`, `BANKING_DB.MARTS`, and the `TPCH_DEV_ROLE` role. Build the
dbt snapshots and marts before opening the dashboard:

```powershell
dbt snapshot --project-dir .\banking_dbt --profiles-dir .\banking_dbt
dbt run --select marts --project-dir .\banking_dbt --profiles-dir .\banking_dbt
```

Override the defaults with `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`,
`SNOWFLAKE_SCHEMA`, and `SNOWFLAKE_ROLE` as needed.
