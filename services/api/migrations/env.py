from alembic import context

from app.core import Settings, database

settings = Settings.load("migration")
with database(settings).begin() as conn:
    context.configure(connection=conn)
    with context.begin_transaction():
        context.run_migrations()
    conn.exec_driver_sql(
        "insert into workspace(mode) values (%s) on conflict do nothing", (settings.mode,)
    )
    if conn.exec_driver_sql("select mode from workspace").scalar() != settings.mode:
        raise RuntimeError("Workspace mode mismatch")
