-- Sourced from both staging models, not just stg_tfl__line_status: arrivals
-- can legitimately reference a line_id that was never polled for status
-- (e.g. a station serving a line missing from ingestion's polling list, or
-- a connecting service surfaced at a National Rail interchange). A
-- dimension narrower than the facts that reference it will always break
-- the fct_arrivals relationship test sooner or later - union both sources
-- so dim_lines is guaranteed to be a superset.
with from_status as (
    select line_id, line_name, mode_name, ingested_at
    from {{ ref('stg_tfl__line_status') }}
),

from_arrivals as (
    select line_id, line_name, cast(null as text) as mode_name, ingested_at
    from {{ ref('stg_tfl__arrivals') }}
),

combined as (
    select * from from_status
    union all
    select * from from_arrivals
)

select distinct on (line_id)
    line_id,
    line_name,
    mode_name
from combined
order by line_id, mode_name nulls last, ingested_at desc
