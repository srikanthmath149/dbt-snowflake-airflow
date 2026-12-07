SELECT
    RECORD:id::string                 AS transaction_id,
    RECORD:account_id::string         AS account_id,
    RECORD:amount::float              AS amount,
    RECORD:txn_type::string           AS transaction_type,
    RECORD:related_account_id::string AS related_account_id,
    RECORD:status::string             AS status,
    RECORD:created_at::timestamp      AS transaction_time,
    CURRENT_TIMESTAMP            AS load_timestamp
FROM {{ source('raw', 'transactions') }}