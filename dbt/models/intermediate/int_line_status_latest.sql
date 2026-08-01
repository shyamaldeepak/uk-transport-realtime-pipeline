-- Keeps only each line's most recent status poll.
with latest_snapshot as (
    select
        line_id,
        max(ingested_at) as latest_ingested_at
    from {{ ref('stg_tfl__line_status') }}
    group by line_id
)

select stg.*
from {{ ref('stg_tfl__line_status') }} as stg
inner join latest_snapshot
    on stg.line_id = latest_snapshot.line_id
    and stg.ingested_at = latest_snapshot.latest_ingested_at
