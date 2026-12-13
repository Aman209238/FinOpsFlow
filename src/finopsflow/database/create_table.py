import duckdb

con = duckdb.connect("finopsflow.duckdb")

with open("FinOpsFlow/src/finopsflow/database/schema.sql", "r") as file:
    schema = file.read()

con.execute(schema)

tables = con.execute("SHOW TABLES").fetchall()

print("Available tables:")
for table in tables:
    print(table[0])

print("Database tables created successfully!")

con.close()
