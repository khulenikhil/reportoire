{{
    config(
        materialized = 'table',
        catalog_name = 'reportoire-dev',

    )
}}

SELECT
    id,
    type,
    actor.id AS actor_id,
    actor.login AS actor_login,
    actor.display_login AS actor_display_login,
    concat('https://api.github.com/user/', actor.id) AS actor_api_url,
    repo.id AS repo_id,
    repo.name AS repo_name,
    concat('https://api.github.com/repositories/',repo.id) AS repo_api_url,
    created_at
FROM
    read_json('https://data.gharchive.org/{{ archive_date() }}.json.gz')
