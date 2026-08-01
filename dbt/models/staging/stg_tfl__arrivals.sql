-- One row per predicted arrival. `raw.tfl_arrivals.payload` is a JSON array
-- of TfL Prediction entities for one station snapshot; this unnests it and
-- casts fields to real types. No business logic here (that's intermediate/marts).
with source as (
    select
        id as raw_id,
        stop_point_id,
        payload,
        ingested_at
    from {{ source('raw', 'tfl_arrivals') }}
),

flattened as (
    select
        source.raw_id,
        source.stop_point_id,
        source.ingested_at,
        prediction.value ->> 'id' as prediction_id,
        prediction.value ->> 'naptanId' as naptan_id,
        prediction.value ->> 'stationName' as station_name,
        prediction.value ->> 'lineId' as line_id,
        prediction.value ->> 'lineName' as line_name,
        prediction.value ->> 'platformName' as platform_name,
        prediction.value ->> 'direction' as direction,
        prediction.value ->> 'destinationName' as destination_name,
        prediction.value ->> 'towards' as towards,
        prediction.value ->> 'currentLocation' as current_location,
        nullif(prediction.value ->> 'timeToStation', '')::int as seconds_to_arrival,
        nullif(prediction.value ->> 'expectedArrival', '')::timestamptz as expected_arrival_at
    from source
    cross join lateral jsonb_array_elements(source.payload) as prediction(value)
)

select * from flattened
