The dbt profile is in this project folder at `profiles.yml`. The workspace settings configure the dbt Labs VS Code extension to use it.

From the repository root, pass the profile directory explicitly when running dbt in a terminal:

```powershell
dbt parse --project-dir .\banking_dbt --profiles-dir .\banking_dbt
dbt run --project-dir .\banking_dbt --profiles-dir .\banking_dbt
```

The profile reads `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, and `SNOWFLAKE_PASSWORD` from the environment. Keep those credentials out of tracked files.
