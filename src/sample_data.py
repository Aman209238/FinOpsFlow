import duckdb

con = duckdb.connect("finopsflow.duckdb")

con.execute("""
INSERT INTO cloud_costs VALUES
('2026-12-01', 'AWS', 'EC2', 'User1', 1000, 50),
('2026-12-02', 'AWS', 'S3', 'User2', 2000, 30),
('2026-12-03', 'Azure', 'VM', 'User1', 1500, 75),
('2026-12-04', 'Azure', 'Storage', 'User3', 2500, 45)
""")

con.close()

print("Sample data inserted successfully!")