from databases import Database

DATABASE_URL = "postgresql+asyncpg://user:pass@postgres:5432/tododb"
database = Database(DATABASE_URL)
