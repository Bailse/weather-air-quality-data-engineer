with ranking_query as (

    select
        trim(location_id)::text as location_id,
        observed_at_utc::timestamptz as observed_at_utc,
        temperature_2m::double precision as temperature_2m,
        precipitation::double precision as precipitation,
        wind_speed_10m::double precision as wind_speed_10m,
        relative_humidity_2m::double precision as relative_humidity_2m,
        rain::double precision as rain,
        snowfall::double precision as snowfall,
        showers::double precision as showers,
        weather_code::int as weather_code,
        dew_point_2m::double precision as dew_point_2m,
        pressure_msl::double precision as pressure_msl,
        cloud_cover::double precision as cloud_cover,
        ingested_at_utc::timestamptz as ingested_at_utc,

        row_number() over (
            partition by trim(location_id), observed_at_utc
            order by ingested_at_utc desc
        ) as ranking

    from {{ source('raw', 'weather_hourly') }}
)

select
    location_id,
    observed_at_utc,
    temperature_2m,
    precipitation,
    wind_speed_10m,
    relative_humidity_2m,
    rain,
    snowfall,
    showers,
    weather_code,
    dew_point_2m,
    pressure_msl,
    cloud_cover,
    ingested_at_utc
from ranking_query
where ranking = 1


