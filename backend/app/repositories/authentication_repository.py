async def activity_select_record(executor, *params):
    return await executor.fetchval(
        "select private.check_api_session($1,$2,$3,$4,true)", *params
    )
