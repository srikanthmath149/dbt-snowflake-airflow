with ranked as (
    SELECT 
        RECORD:id::string            as customer_id,
        RECORD:first_name::string    as first_name,
        RECORD:last_name::string     as last_name,
        RECORD:email::string         as email,
        RECORD:created_at::timestamp as created_at,
        current_timestamp       as load_timestamp,
        row_number() over (
            partition by RECORD:id::string
            order by RECORD:created_at desc
        ) as rn 
    FROM {{ source('raw', 'customers') }} AS customers
)
SELECT
    customer_id,
    first_name,
    last_name,
    email,
    created_at,
    load_timestamp
FROM ranked
WHERE rn=1