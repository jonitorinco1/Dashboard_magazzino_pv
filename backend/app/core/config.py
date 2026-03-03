from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database — cambia solo questa variabile per passare da PostgreSQL a SQL Server
    # PostgreSQL:  postgresql+psycopg2://user:password@host:5432/dbname
    # SQL Server:  mssql+pyodbc://user:password@host:1433/dbname?driver=ODBC+Driver+17+for+SQL+Server
    DATABASE_URL: str = "postgresql+psycopg2://dash_user:dash_pass@db:5432/dash_db"

    APP_ENV: str = "development"
    SECRET_KEY: str = "changeme-in-production"
    TIMEZONE: str = "Europe/Rome"

    # Oracle (ORDCL) — lasciare vuoti per usare lo stub in sviluppo
    ORCL_DSN:      str = ""
    ORCL_USER:     str = ""
    ORCL_PASSWORD: str = ""

    # Badge — impostare True quando il connettore è implementato
    BADGE_ENABLED: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
