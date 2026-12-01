async def review_activity_update_activities(executor, *params):
    return await executor.fetchrow(
        "update public.activities set status=$2 where id=$1 and status in ('pending','Chờ Admin duyệt') returning *",
        *params
    )


async def admin_pending_activities_select_activities(executor, *params):
    return await executor.fetch(
        "select * from public.activities where status in ('pending','Chờ Admin duyệt') order by created_at",
        *params
    )


async def admin_audit_logs_select_audit_logs(executor, *params):
    return await executor.fetch(
        "select * from public.audit_logs order by created_at desc limit $1", *params
    )


async def admin_metrics_select_activities(executor, *params):
    return await executor.fetchrow(
        "select (select count(*) from public.activities), (select count(*) from public.applications), (select count(*) from public.organizations), (select count(*) from public.activities where status in ('pending','Chờ Admin duyệt'))",
        *params
    )


async def export_audit_logs_select_audit_logs(executor, *params):
    return await executor.fetch(
        "select created_at,actor,action,target,details,ip from public.audit_logs order by created_at desc",
        *params
    )
