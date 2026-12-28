with daily as (
    select *
    from {{ ref('mart_daily_summary') }}
)

select

    observed_date_local,
    region_group,
    count(distinct location_id) as city_count,

    -- Weather 
    round(avg(avg_temperature_2m)::numeric, 2) as avg_temperature_2m,
    round(avg(avg_relative_humidity_2m)::numeric, 2) as avg_relative_humidity_2m,
    round(avg(avg_wind_speed_10m)::numeric, 2) as avg_wind_speed_10m,
    round(avg(total_precipitation)::numeric, 2) as avg_daily_precipitation,

    -- Air quality
    round(avg(avg_pm2_5)::numeric, 2) as avg_pm2_5,
    round(avg(avg_pm10)::numeric, 2) as avg_pm10,
    round(avg(avg_us_aqi)::numeric, 2) as avg_us_aqi,
    round(avg(avg_european_aqi)::numeric, 2) as avg_european_aqi

from daily
group by 1, 2
