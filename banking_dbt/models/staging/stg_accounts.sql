with ranked as (
    SELECT 
        RECORD:id::string               as account_id,
        RECORD:customer_id::string      as customer_id,
        RECORD:account_type::string     as account_type,
        RECORD:balance::float           as balance,
        RECORD:currency::string         as currency,
        RECORD:created_at::timestamp    as created_at,
        current_timestamp               as load_timestamp,
        row_number() over (
            partition by RECORD:id::string
            order by RECORD:created_at desc
        ) as rn 
    FROM {{ source('raw', 'accounts') }} AS accounts
)
select
    account_id,
    customer_id,
    account_type,
    balance,
    currency,
    created_at,
    load_timestamp
from ranked
where rn = 1