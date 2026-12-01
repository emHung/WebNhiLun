async def write_audit_insert_audit_logs(executor, *params):
    return await executor.execute(
        "insert into public.audit_logs(id,actor_id,actor,action,target,details,ip) values($1,$2,$3,$4,$5,$6,$7::inet)",
        *params
    )
