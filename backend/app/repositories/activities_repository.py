async def activities_select_activities(executor, *params, where):
    return await executor.fetchval(
        f"select count(*) from public.activities where {' and '.join(where)}", *params
    )


async def activities_select_activities_2(executor, *params, args, where):
    return await executor.fetch(
        f"select * from public.activities where {' and '.join(where)} order by featured desc, event_date asc limit ${len(args) - 1} offset ${len(args)}",
        *params,
    )


async def activity_detail_select_activities(executor, *params):
    return await executor.fetchrow(
        "select * from public.activities where (id=$1 or slug=$1) and status not in ('draft','pending','rejected','Chờ Admin duyệt','Bản nháp')",
        *params,
    )


async def activity_detail_select_activity_schedules(executor, *params):
    return await executor.fetch(
        "select step_order, time_frame, content from public.activity_schedules where activity_id=$1 order by step_order",
        *params,
    )


async def organizer_activities_select_activities(executor, *params):
    return await executor.fetch(
        "select a.* from public.activities a join public.organizations o on o.id=a.organization_id where o.owner_id=$1 order by a.event_date",
        *params,
    )


async def store_activity_select_organizations(executor, *params):
    return await executor.fetchrow(
        "select id,name,verified,status from public.organizations where owner_id=$1 for share",
        *params,
    )


async def store_activity_select_activities(executor, *params):
    return await executor.fetchrow(
        "select * from public.activities where id=$1 and created_by=$2 for update",
        *params,
    )


async def store_activity_select_record(executor, *params):
    return await executor.execute(
        "select pg_advisory_xact_lock(hashtextextended($1,0))", *params
    )


async def store_activity_select_activities_2(executor, *params):
    return await executor.fetchrow(
        "select * from public.activities where created_by=$1 and idempotency_key=$2",
        *params,
    )


async def store_activity_update_activities(executor, *params, assignment):
    return await executor.fetchrow(
        f"update public.activities set {assignment} where id=$1 returning *", *params
    )


async def store_activity_delete_activity_schedules(executor, *params):
    return await executor.execute(
        "delete from public.activity_schedules where activity_id=$1", *params
    )


async def store_activity_insert_activities(executor, *params, binds, columns):
    return await executor.fetchrow(
        f"insert into public.activities({','.join(columns)}) values({binds}) returning *",
        *params,
    )


async def store_activity_insert_activity_schedules(executor, *params):
    return await executor.execute(
        "insert into public.activity_schedules(activity_id,step_order,time_frame,content) values($1,$2,$3,$4)",
        *params,
    )


async def get_activity_draft_select_activities(executor, *params):
    return await executor.fetchrow(
        "select * from public.activities where id=$1 and created_by=$2", *params
    )


async def get_activity_draft_select_activity_schedules(executor, *params):
    return await executor.fetch(
        "select time_frame,content from public.activity_schedules where activity_id=$1 order by step_order",
        *params,
    )


async def upload_activity_banner_select_activities(executor, *params):
    return await executor.fetchrow(
        "select a.id from public.activities a join public.organizations o on o.id=a.organization_id where a.id=$1 and o.owner_id=$2",
        *params,
    )


async def upload_activity_banner_update_activities(executor, *params):
    return await executor.execute(
        "update public.activities set banner_url=$2 where id=$1", *params
    )


async def lock_owned_activity(conn, activity_id, owner_id):
    return await conn.fetchrow(
        "select a.id,a.status from public.activities a join public.organizations o on o.id=a.organization_id where a.id=$1 and o.owner_id=$2 for update of a",
        activity_id,
        owner_id,
    )


async def has_activity_history(conn, activity_id):
    return await conn.fetchval(
        "select exists(select 1 from public.applications where activity_id=$1) or exists(select 1 from public.certificates where activity_id=$1)",
        activity_id,
    )


async def delete_owned_draft(conn, activity_id):
    await conn.execute("delete from public.activities where id=$1", activity_id)
