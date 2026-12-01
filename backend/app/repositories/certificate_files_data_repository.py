async def certificate_file_select_certificates(executor, *params):
    return await executor.fetchrow(
        "select * from public.certificates where certificate_code=$1 and (user_id=$2 or $3='admin')",
        *params
    )


async def certificate_file_select_certificates_2(executor, *params):
    return await executor.fetchrow(
        "select * from public.certificates where certificate_code=$1 and (user_id=$2 or $3='admin')",
        *params
    )


async def certificate_file_select_record(executor, *params):
    return await executor.execute(
        "select pg_advisory_xact_lock(hashtextextended($1,0))", *params
    )


async def certificate_file_select_certificates_3(executor, *params):
    return await executor.fetchrow(
        "select * from public.certificates where certificate_code=$1 and (user_id=$2 or $3='admin') for update",
        *params
    )


async def certificate_file_update_certificates(executor, *params):
    return await executor.execute(
        "update public.certificates set pdf_url=$2 where id=$1 and pdf_url is distinct from $2",
        *params
    )
