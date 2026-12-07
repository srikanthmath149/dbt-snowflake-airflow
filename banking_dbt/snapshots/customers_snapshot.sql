{% snapshot customers_snapshot %}
{{
   config(
       
       target_database='BANKING_DB',
       target_schema='STAGING',
       unique_key='customer_id',
       strategy='check',
       check_cols=['first_name', 'last_name', 'email']
   )
}}
SELECT * FROM {{ ref('stg_customers') }}
{% endsnapshot %}