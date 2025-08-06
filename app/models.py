from sqlalchemy import Table, Column, String, Boolean, MetaData

metadata = MetaData()

todos = Table(
    "todos",
    metadata,
    Column("id", String, primary_key=True),
    Column("title", String),
    Column("completed", Boolean),
)
