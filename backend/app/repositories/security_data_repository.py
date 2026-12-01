async def get_current_user_select_record(executor, *params):
    return await executor.fetchval(
        "select private.check_api_session($1,$2,$3,$4,false)", *params
    )


async def get_current_user_select_profiles(executor, *params):
    return await executor.fetchrow(
        "select id, role, name, email, avatar_url from public.profiles where id=$1",
        *params
    )
