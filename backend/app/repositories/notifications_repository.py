async def notification_summary_select_notifications(executor, *params):
    return await executor.fetch(
        "select * from public.notifications where user_id=$1 order by created_at desc,id desc limit 5",
        *params,
    )


async def notification_summary_select_notifications_2(executor, *params):
    return await executor.fetchval(
        "select count(*) from public.notifications where user_id=$1 and unread", *params
    )


async def notifications_select_notifications(executor, *params, where):
    return await executor.fetchval(
        f"select count(*) from public.notifications {where}", *params
    )


async def notifications_select_notifications_2(executor, *params, where):
    return await executor.fetch(
        f"select * from public.notifications {where} order by created_at desc,id desc limit $4 offset $5",
        *params,
    )


async def notifications_select_notifications_3(executor, *params):
    return await executor.fetchval(
        "select count(*) from public.notifications where user_id=$1 and unread", *params
    )


async def mark_notifications_read_update_notifications(executor, *params):
    return await executor.execute(
        "update public.notifications set unread=false where user_id=$1 and unread=true",
        *params,
    )


async def update_notification_update_notifications(executor, *params):
    return await executor.fetchrow(
        "update public.notifications set unread=$3 where id=$1 and user_id=$2 returning *",
        *params,
    )


async def my_notifications_select_notifications(executor, *params):
    return await executor.fetch(
        "select * from public.notifications where user_id=$1 order by created_at desc limit $2",
        *params,
    )


async def mark_notification_read_update_notifications(executor, *params):
    return await executor.execute(
        "update public.notifications set unread=false where id=$1 and user_id=$2",
        *params,
    )


async def mark_all_notifications_read_update_notifications(executor, *params):
    return await executor.execute(
        "update public.notifications set unread=false where user_id=$1", *params
    )
