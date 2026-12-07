{{ config(materialized='incremental', unique_key='transaction_id') }}

SELECT
    t.transaction_id,
    t.account_id,
    a.customer_id,
    t.amount,
    t.related_account_id,
    t.status,
    t.transaction_type,
    t.transaction_time,
    CURRENT_TIMESTAMP AS load_timestamp
FROM {{ ref('stg_transactions') }} t
LEFT JOIN {{ ref('dim_accounts') }} a
    ON t.account_id = a.account_id
    AND a.is_current = TRUE
INNER JOIN {{ ref( 'dim_customers') }} b
    ON a.customer_id = b.customer_id
    AND b.is_current = TRUE