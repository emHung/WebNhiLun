async def home_metrics_select_activities(executor, *params):
    return await executor.fetchrow(
        "select (select count(*) from public.activities where status not in ('draft','pending','rejected','Chờ Admin duyệt','Bản nháp')) as activities, (select count(*) from public.profiles where role='volunteer') as volunteers, (select count(distinct city) from public.activities where nullif(trim(city),'') is not null) as locations",
        *params
    )


async def site_content_select_site_content(executor, *params):
    return await executor.fetchrow(
        "select content_html from public.site_content where content_key=$1", *params
    )


async def activity_filters_select_activities(executor, *params):
    return await executor.fetch(
        "select distinct city from public.activities where city<>'' order by city",
        *params
    )


async def activity_filters_select_activities_2(executor, *params):
    return await executor.fetch(
        "select distinct category from public.activities where category<>'' order by category",
        *params
    )


async def activity_filters_select_activities_3(executor, *params):
    return await executor.fetch(
        "select distinct status from public.activities where status not in ('draft','pending','rejected','Chờ Admin duyệt','Bản nháp') order by status",
        *params
    )


async def active_theme_select_system_themes(executor, *params):
    return await executor.fetchrow(
        "select * from public.system_themes where is_active=true limit 1", *params
    )


async def ready_select_record(executor, *params):
    return await executor.fetchval("select 1", *params)
