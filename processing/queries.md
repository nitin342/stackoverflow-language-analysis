# Phase 1 SQL Queries

All queries run in DuckDB via `phase1_prepare.py`. DuckDB reads CSVs directly as virtual tables without importing them into a database file.

---

## Step 1 — Load CSVs as views

```sql
CREATE VIEW posts      AS SELECT * FROM read_csv_auto('../raw_data/posts.csv');
CREATE VIEW poststags  AS SELECT * FROM read_csv_auto('../raw_data/poststags.csv');
CREATE VIEW languages  AS SELECT * FROM read_csv_auto('../raw_data/languages.csv');
```

`read_csv_auto` infers column types from the file. Creating views (not tables) means DuckDB reads the CSV on demand rather than loading 36M rows into memory upfront. This keeps memory usage low while letting us write SQL against the files.

---

## Step 2 — Union questions and answers

```sql
WITH unified AS (
    SELECT postid, userid
    FROM posts
    WHERE posttypeid = 1

    UNION ALL

    SELECT TRY_CAST(parentid AS BIGINT) AS postid, userid
    FROM posts
    WHERE posttypeid = 2
      AND TRY_CAST(parentid AS BIGINT) IS NOT NULL
)
```

`posts` contains both questions (`posttypeid = 1`) and answers (`posttypeid = 2`) in the same table. We want language signal from both: a user who asks a Python question uses Python; a user who answers a C++ question knows C++.

For questions, `postid` is used directly. For answers, `parentid` holds the ID of the question being answered — we remap it to `postid` so both rows join cleanly against `poststags` in the next step.

`TRY_CAST` is needed because `parentid` is stored as a string in the CSV and contains empty strings for questions. `TRY_CAST` returns `NULL` instead of erroring, and the `IS NOT NULL` filter drops those rows.

---

## Step 3 — Join tags and filter to programming languages

```sql
tagged AS (
    SELECT u.userid, pt.tag
    FROM unified u
    JOIN poststags pt ON pt.postid = u.postid
    JOIN languages l  ON l.language = pt.tag
)
```

`poststags` has one row per tag per post. After joining on `postid` we get `(userid, tag)` pairs, but tags include things like `windows`, `regex`, `visual-studio` — not programming languages.

The second join against `languages` acts as a filter: only rows where the tag exactly matches a known programming language name pass through. This is a semi-join in effect — we only use `languages` for filtering, not for any of its columns.

---

## Step 4 — Count per-user language usage

```sql
SELECT userid, tag AS language, COUNT(*) AS usage_count
FROM tagged
GROUP BY userid, tag
```

We count how many times each user used each language across all their posts. A user who asked five Python questions and answered three more has `usage_count = 8` for Python.

This count is used in the next step to filter out accidental encounters — a single post tagged with an unfamiliar language does not mean the user knows it.

The full query up to this point creates the intermediate table `user_lang`:

```sql
CREATE TABLE user_lang AS
WITH unified AS (
    SELECT postid, userid
    FROM posts
    WHERE posttypeid = 1

    UNION ALL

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
GROUP BY userid, tag;
```

---

## Step 5 — Apply filters

```sql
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
WHERE uc.lang_count >= 2;
```

Two filters are applied in sequence:

**Filter 1** (`usage_count > 1`): drop any language a user touched only once. A single post is too weak a signal — the user may have been helping with an unfamiliar language or wandered into the wrong tag.

**Filter 2** (`lang_count >= 2`): after Filter 1, drop any user left with fewer than two languages. Single-language users carry no co-usage signal and would pollute the FP-Growth and LDA inputs.

The `user_counts` CTE computes how many qualifying languages each user has after Filter 1, and the outer `JOIN` + `WHERE` applies Filter 2.

Result: 2,378,706 raw users reduced to 435,803.

---

## Step 6 — Export baskets

```sql
COPY (
    SELECT userid, string_agg(language, '|' ORDER BY language) AS languages
    FROM baskets_raw
    GROUP BY userid
    ORDER BY userid
) TO '../output/baskets.csv' (HEADER, DELIMITER ',');
```

`string_agg` collapses each user's language list into a single pipe-separated string, sorted alphabetically so the order is deterministic. The result is one row per user, e.g.:

```
userid,languages
42,bash|c|c++|python|sql
```

This format is read directly by the FP-Growth and LDA scripts: split on `|` to recover the basket.
