SELECT
    DISTINCT type,
FROM
    read_json("https://data.gharchive.org/{{ archive_date() }}.json.gz")
