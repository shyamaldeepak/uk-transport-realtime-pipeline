-- Daily rollup per station/line: a rough delay proxy (average predicted wait)
-- and how many disruption reasons hit that line that day. The "so what"
-- table a dashboard or manager would actually look at.
with arrivals_daily as (
    select
        station_id,
        station_name,
        line_id,
        line_name,
        date_trunc('day', ingested_at) as day,
        avg(seconds_to_arrival) as avg_seconds_to_arrival,
        count(*) as arrivals_tracked
    from {{ ref('fct_arrivals') }}
    group by 1, 2, 3, 4, 5
),

disruptions_daily as (
    select
        line_id,
        date_trunc('day', ingested_at) as day,
        count(distinct reason) as disruption_count
    from {{ ref('fct_disruptions') }}
    group by 1, 2
)

select
    arrivals_daily.day,
    arrivals_daily.station_id,
    arrivals_daily.station_name,
    arrivals_daily.line_id,
    arrivals_daily.line_name,
    arrivals_daily.avg_seconds_to_arrival,
    arrivals_daily.arrivals_tracked,
    coalesce(disruptions_daily.disruption_count, 0) as disruption_count
from arrivals_daily
left join disruptions_daily
    on arrivals_daily.line_id = disruptions_daily.line_id
    and arrivals_daily.day = disruptions_daily.day
