-- Grain: one row per predicted arrival, from each station's latest poll.
select
    naptan_id as station_id,
    line_id,
    station_name,
    line_name,
    platform_name,
    direction,
    destination_name,
    seconds_to_arrival,
    expected_arrival_at,
    ingested_at
from {{ ref('int_arrivals_latest') }}
