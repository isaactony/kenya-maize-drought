-- Where a price series switches from one WFP source series to another, how the two compare in the
-- months both were quoted. A ratio near 1 means the switch doesn't move the series.
with segments as (
    select series_id, series_name, market, commodity, unit, pricetype, priceflag, valid_from,
           dense_rank() over (partition by series_id order by valid_from) as segment
    from {{ ref('price_series') }}
    -- Series that combine several markets over the same dates (the camps) have no switch.
    where series_id in (select series_id from {{ ref('price_series') }} group by 1 having count(distinct valid_from) > 1)
),
pairs as (
    select o.series_id, o.series_name, o.market as old_market, o.unit as old_unit, n.market as new_market,
           n.unit as new_unit, n.valid_from as switch_month,
           o.commodity as old_commodity, o.pricetype, o.priceflag, n.commodity as new_commodity
    from segments o join segments n on n.series_id = o.series_id and n.segment = o.segment + 1
),
overlap as (
    select pr.series_id, po.month, pn.price_per_kg / po.price_per_kg as ratio
    from pairs pr
    join {{ ref('stg_wfp__prices') }} po on po.market = pr.old_market and po.unit = pr.old_unit
        and po.commodity = pr.old_commodity and po.pricetype = pr.pricetype and po.priceflag = pr.priceflag
    join {{ ref('stg_wfp__prices') }} pn on pn.market = pr.new_market and pn.unit = pr.new_unit
        and pn.commodity = pr.new_commodity and pn.pricetype = pr.pricetype and pn.priceflag = pr.priceflag
        and pn.month = po.month
)
select
    pr.series_id,
    pr.series_name,
    pr.old_market || ', per ' || lower(pr.old_unit) as old_source,
    pr.new_market || ', per ' || lower(pr.new_unit) as new_source,
    pr.switch_month,
    count(o.month) as overlap_months,
    round(avg(o.ratio)::numeric, 3) as mean_ratio,
    round(min(o.ratio)::numeric, 3) as min_ratio,
    round(max(o.ratio)::numeric, 3) as max_ratio
from pairs pr
left join overlap o using (series_id)
group by 1, 2, 3, 4, 5
