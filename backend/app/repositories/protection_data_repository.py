async def limit_select_take_security_limit(executor, *params):
    return await executor.fetchrow(
        "select * from private.take_security_limit($1,$2,$3,$4)", *params
    )
