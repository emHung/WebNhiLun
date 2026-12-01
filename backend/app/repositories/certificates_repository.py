async def my_certificates_select_certificates(executor, *params):
    return await executor.fetch(
        "select * from public.certificates where user_id=$1 order by issue_date desc",
        *params
    )


async def verify_certificate_select_certificates(executor, *params):
    return await executor.fetchrow(
        "select c.certificate_code,c.recipient_name,c.title as activity_title,c.issuer,c.hours,c.issue_date,c.qr_verified as valid,c.activity_id from public.certificates c where c.certificate_code=$1",
        *params
    )
