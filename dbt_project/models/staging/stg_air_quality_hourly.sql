with ranking_query as (

    select
        trim(location_id)::text as location_id,
        observed_at_utc::timestamptz as observed_at_utc,
        pm2_5::double precision as pm2_5,
        pm10::double precision as pm10,
        us_aqi::int as us_aqi,
        european_aqi::int as european_aqi,
        carbon_monoxide::double precision as carbon_monoxide,
        nitrogen_dioxide::double precision as nitrogen_dioxide,
        sulphur_dioxide::double precision as sulphur_dioxide,
        ozone::double precision as ozone,
        ingested_at_utc::timestamptz as ingested_at_utc,

        row_number() over (
            partition by trim(location_id), observed_at_utc
            order by ingested_at_utc desc
        ) as ranking

    from {{ source('raw', 'air_quality_hourly') }}
)

select
    location_id,
    observed_at_utc,
    pm2_5,
    pm10,
    us_aqi,
    european_aqi,
    carbon_monoxide,
    nitrogen_dioxide,
    sulphur_dioxide,
    ozone,
    ingested_at_utc
from ranking_query
where ranking = 1
