# Data preparation — builds baskets.csv from raw SO data
# One row per user, pipe-separated list of languages they've used

import duckdb
import os

RAW = "../raw_data"
OUT = "../output"
os.makedirs(OUT, exist_ok=True)

con = duckdb.connect()

print("Running Phase 1 SQL pipeline...")

con.execute(f"""
CREATE VIEW posts      AS SELECT * FROM read_csv_auto('{RAW}/posts.csv');
CREATE VIEW poststags  AS SELECT * FROM read_csv_auto('{RAW}/poststags.csv');
CREATE VIEW languages  AS SELECT * FROM read_csv_auto('{RAW}/languages.csv');
""")

# Union questions and answers, join tags, filter down to programming languages only.
# For answers we map to the parent question's postid since that's where the tags live.
con.execute("""
CREATE TABLE user_lang AS
WITH unified AS (
    -- Questions: userid is the asker
    SELECT postid, userid
    FROM posts
    WHERE posttypeid = 1

    UNION ALL

    -- Answers: map to parent question's postid, userid is the answerer
    SELECT TRY_CAST(parentid AS BIGINT) AS postid, userid
    FROM posts
    WHERE posttypeid = 2
      AND TRY_CAST(parentid AS BIGINT) IS NOT NULL
),
tagged AS (
    SELECT u.userid, pt.tag
    FROM unified u
    JOIN poststags pt ON pt.postid = u.postid
    JOIN languages l  ON l.language = pt.tag
)
SELECT userid, tag AS language, COUNT(*) AS usage_count
FROM tagged
GROUP BY userid, tag
""")

print("  user_lang built.")

# Drop languages used only once per user, then drop users left with < 2 languages
con.execute("""
CREATE TABLE baskets_raw AS
WITH filtered AS (
    SELECT userid, language
    FROM user_lang
    WHERE usage_count > 1
),
user_counts AS (
    SELECT userid, COUNT(*) AS lang_count
    FROM filtered
    GROUP BY userid
)
SELECT f.userid, f.language
FROM filtered f
JOIN user_counts uc ON uc.userid = f.userid
WHERE uc.lang_count >= 2
""")

print("  Filters applied.")

con.execute(f"""
COPY (
    SELECT userid, string_agg(language, '|' ORDER BY language) AS languages
    FROM baskets_raw
    GROUP BY userid
    ORDER BY userid
) TO '{OUT}/baskets.csv' (HEADER, DELIMITER ',')
""")

stats = con.execute("""
SELECT
    (SELECT COUNT(DISTINCT userid) FROM user_lang)   AS total_users,
    (SELECT COUNT(DISTINCT userid) FROM baskets_raw) AS filtered_users,
    (SELECT COUNT(DISTINCT language) FROM baskets_raw) AS unique_languages
""").fetchone()

print(f"\nDone.")
print(f"  Total users (raw):      {stats[0]:,}")
print(f"  Users in baskets:       {stats[1]:,}")
print(f"  Unique languages:       {stats[2]}")
print(f"  Output: {OUT}/baskets.csv")
