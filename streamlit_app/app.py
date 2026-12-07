import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import snowflake.connector
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

st.set_page_config(
    page_title="Banking Insights",
    page_icon="🏦",
    layout="wide",
)


def quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def get_snowflake_settings() -> dict[str, str]:
    required = ("SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

    return {
        "account": os.environ["SNOWFLAKE_ACCOUNT"],
        "user": os.environ["SNOWFLAKE_USER"],
        "password": os.environ["SNOWFLAKE_PASSWORD"],
        "role": os.getenv("SNOWFLAKE_ROLE", "TPCH_DEV_ROLE"),
        "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "BANKING_WH"),
        "database": os.getenv("SNOWFLAKE_DATABASE", os.getenv("SNOWFLAKE_DB", "BANKING_DB")),
        "schema": os.getenv("SNOWFLAKE_SCHEMA", "MARTS"),
    }


def table_name(table: str, settings: dict[str, str]) -> str:
    return ".".join(
        quote_identifier(part)
        for part in (settings["database"], settings["schema"], table)
    )


def query_frame(cursor, query: str) -> pd.DataFrame:
    cursor.execute(query)
    columns = [column[0].lower() for column in cursor.description]
    return pd.DataFrame.from_records(cursor.fetchall(), columns=columns)


@st.cache_data(ttl=60, show_spinner="Loading banking data from Snowflake...")
def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    settings = get_snowflake_settings()
    connection = snowflake.connector.connect(
        account=settings["account"],
        user=settings["user"],
        password=settings["password"],
        role=settings["role"],
        warehouse=settings["warehouse"],
        database=settings["database"],
        schema=settings["schema"],
        login_timeout=20,
        network_timeout=30,
    )

    try:
        with connection.cursor() as cursor:
            customers = query_frame(
                cursor,
                f"""
                SELECT
                    CUSTOMER_ID,
                    FIRST_NAME,
                    LAST_NAME,
                    EMAIL,
                    CREATED_AT,
                    EFFECTIVE_FROM,
                    EFFECTIVE_TO,
                    IS_CURRENT
                FROM {table_name("CUSTOMERS", settings)}
                ORDER BY CUSTOMER_ID, EFFECTIVE_FROM DESC
                """,
            )
            accounts = query_frame(
                cursor,
                f"""
                SELECT
                    ACCOUNT_ID,
                    CUSTOMER_ID,
                    ACCOUNT_TYPE,
                    BALANCE,
                    CURRENCY,
                    CREATED_AT,
                    EFFECTIVE_FROM,
                    EFFECTIVE_TO,
                    IS_CURRENT
                FROM {table_name("ACCOUNTS", settings)}
                ORDER BY ACCOUNT_ID, EFFECTIVE_FROM DESC
                """,
            )
            transactions = query_frame(
                cursor,
                f"""
                SELECT
                    TRANSACTION_ID,
                    ACCOUNT_ID,
                    CUSTOMER_ID,
                    AMOUNT,
                    RELATED_ACCOUNT_ID,
                    STATUS,
                    TRANSACTION_TYPE,
                    TRANSACTION_TIME,
                    LOAD_TIMESTAMP
                FROM {table_name("TRANSACTIONS", settings)}
                ORDER BY TRANSACTION_TIME DESC NULLS LAST
                """,
            )
    finally:
        connection.close()

    for frame, columns in (
        (customers, ("created_at", "effective_from", "effective_to")),
        (accounts, ("created_at", "effective_from", "effective_to")),
        (transactions, ("transaction_time", "load_timestamp")),
    ):
        for column in columns:
            frame[column] = pd.to_datetime(frame[column], errors="coerce")

    for frame, columns in (
        (accounts, ("balance",)),
        (transactions, ("amount",)),
    ):
        for column in columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")

    return customers, accounts, transactions


def show_download_button(frame: pd.DataFrame, filename: str) -> None:
    st.download_button(
        "Download CSV",
        data=frame.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
    )


st.title("Banking Insights")
st.caption("Customer, account, and transaction analytics from the dbt marts.")

try:
    settings = get_snowflake_settings()
except ValueError as exc:
    st.error(str(exc))
    st.stop()

with st.sidebar:
    st.subheader("Data source")
    st.caption(
        f"{settings['database']}.{settings['schema']} · "
        f"{settings['warehouse']} · {settings['role']}"
    )
    st.caption("Reading dbt models in the MARTS schema. Data refreshes every 60 seconds.")
    if st.button("Refresh now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

try:
    customers, accounts, transactions = load_dashboard_data()
except snowflake.connector.Error as exc:
    st.error(f"Snowflake mart query failed: {exc}")
    st.info(
        "Confirm that `dim_customers`, `dim_accounts`, and `fact_transactions` "
        "have been built in the configured database and MARTS schema, and that "
        "the Snowflake role has SELECT access."
    )
    st.stop()
except ValueError as exc:
    st.error(str(exc))
    st.stop()

overview_tab, customers_tab, accounts_tab, transactions_tab = st.tabs(
    ["Overview", "Customers", "Accounts", "Transactions"]
)

current_customers = customers[customers["is_current"].fillna(False).astype(bool)]
current_accounts = accounts[accounts["is_current"].fillna(False).astype(bool)]

with overview_tab:
    total_balance = current_accounts["balance"].fillna(0).sum()
    transaction_volume = transactions["amount"].fillna(0).sum()
    latest_transaction = transactions["transaction_time"].max()

    metric_columns = st.columns(4)
    metric_columns[0].metric(
        "Current customers", f"{current_customers['customer_id'].nunique():,}"
    )
    metric_columns[1].metric(
        "Current accounts", f"{current_accounts['account_id'].nunique():,}"
    )
    metric_columns[2].metric("Account balance", f"{total_balance:,.2f}")
    metric_columns[3].metric("Transactions", f"{len(transactions):,}")

    latest_transaction_label = (
        latest_transaction.strftime("%Y-%m-%d %H:%M")
        if pd.notna(latest_transaction)
        else "No transaction data"
    )
    st.caption(
        f"Transaction volume: {transaction_volume:,.2f} · "
        f"Latest transaction: {latest_transaction_label}"
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Balances by account type")
        balance_by_type = (
            current_accounts.groupby(
                "account_type", dropna=False, as_index=False
            )["balance"]
            .sum()
            .sort_values("balance", ascending=False)
        )
        if balance_by_type.empty:
            st.info("No account data is available.")
        else:
            st.plotly_chart(
                px.bar(
                    balance_by_type,
                    x="account_type",
                    y="balance",
                    color="account_type",
                    labels={"account_type": "Account type", "balance": "Balance"},
                ),
                use_container_width=True,
            )

    with right:
        st.subheader("Transaction volume over time")
        daily_volume = transactions.dropna(subset=["transaction_time"]).copy()
        if daily_volume.empty:
            st.info("No dated transactions are available.")
        else:
            daily_volume["date"] = daily_volume["transaction_time"].dt.date
            daily_volume = (
                daily_volume.groupby("date", as_index=False)["amount"]
                .sum()
                .sort_values("date")
            )
            st.plotly_chart(
                px.line(
                    daily_volume,
                    x="date",
                    y="amount",
                    markers=True,
                    labels={"date": "Date", "amount": "Transaction volume"},
                ),
                use_container_width=True,
            )

with customers_tab:
    st.subheader("Customers")
    search = st.text_input("Search by name, email, or customer ID")
    include_customer_history = st.checkbox(
        "Include historical customer versions", value=False
    )
    customer_view = customers if include_customer_history else current_customers
    if search:
        mask = customer_view.astype(str).apply(
            lambda column: column.str.contains(search, case=False, regex=False, na=False)
        ).any(axis=1)
        customer_view = customer_view[mask]
    st.caption(f"{len(customer_view):,} customer records")
    show_download_button(customer_view, "customers.csv")
    st.dataframe(customer_view, use_container_width=True, hide_index=True)

with accounts_tab:
    st.subheader("Accounts")
    include_account_history = st.checkbox(
        "Include historical account versions", value=False
    )
    account_data = accounts if include_account_history else current_accounts
    account_types = sorted(account_data["account_type"].dropna().unique().tolist())
    selected_types = st.multiselect("Account type", account_types, default=account_types)
    account_view = account_data[account_data["account_type"].isin(selected_types)]
    st.caption(f"{len(account_view):,} accounts")
    show_download_button(account_view, "accounts.csv")
    st.dataframe(account_view, use_container_width=True, hide_index=True)

with transactions_tab:
    st.subheader("Transactions")
    transaction_types = sorted(
        transactions["transaction_type"].dropna().unique().tolist()
    )
    statuses = sorted(transactions["status"].dropna().unique().tolist())
    filters = st.columns(2)
    selected_transaction_types = filters[0].multiselect(
        "Transaction type", transaction_types, default=transaction_types
    )
    selected_statuses = filters[1].multiselect(
        "Status", statuses, default=statuses
    )

    transaction_view = transactions[
        transactions["transaction_type"].isin(selected_transaction_types)
        & transactions["status"].isin(selected_statuses)
    ]
    st.caption(f"{len(transaction_view):,} transactions")
    show_download_button(transaction_view, "transactions.csv")
    st.dataframe(transaction_view, use_container_width=True, hide_index=True)
