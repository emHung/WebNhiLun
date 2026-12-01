async def apply_select_activities(executor, *params):
    return await executor.fetchrow(
        "select * from public.activities where id=$1 for update", *params
    )


async def apply_select_applications(executor, *params):
    return await executor.fetchval(
        "select 1 from public.applications where activity_id=$1 and user_id=$2 and status not in ('cancelled','rejected')",
        *params,
    )


async def apply_select_record(executor, *params):
    return await executor.fetchval(
        "select 'APP-' || to_char(current_date, 'YYYY') || '-' || lpad(nextval('public.application_id_seq')::text, 3, '0')",
        *params,
    )


async def apply_select_profiles(executor, *params):
    return await executor.fetchval(
        "select phone from public.profiles where id=$1", *params
    )


async def apply_insert_applications(executor, *params):
    return await executor.fetchrow(
        "insert into public.applications(id,activity_id,user_id,user_name,user_email,user_phone,event_date,shift,experience,skills,status,status_text) values($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,'pending','Chờ duyệt') returning *",
        *params,
    )


async def apply_insert_notifications(executor, *params):
    return await executor.execute(
        "insert into public.notifications(id,user_id,type,title,description,link,source_activity_id) values($1,$2,'info',$3,$4,$5,$6)",
        *params,
    )


async def my_applications_select_certificates(executor, *params):
    return await executor.fetch(
        "select ap.*, coalesce((select c.title from public.certificates c where c.application_id=ap.id and ap.is_historical),a.title) as activity_title, a.slug, coalesce(ap.historical_date,a.event_date) as event_date, a.event_time,a.city,a.location,a.organizer_name,a.banner_url,a.category,a.capacity,a.applied from public.applications ap join public.activities a on a.id=ap.activity_id where ap.user_id=$1 order by ap.applied_at desc",
        *params,
    )


async def cancel_application_select_applications(executor, *params):
    return await executor.fetchrow(
        "select ap.*, a.id as locked_activity_id from public.applications ap join public.activities a on a.id=ap.activity_id where ap.id=$1 and ap.user_id=$2 for update of a, ap",
        *params,
    )


async def cancel_application_delete_certificates(executor, *params):
    return await executor.execute(
        "delete from public.certificates where application_id=$1", *params
    )


async def cancel_application_update_applications(executor, *params):
    return await executor.execute(
        "update public.applications set status='cancelled', status_text='Đã hủy', checkin_status='not_yet', verified_hours=0, has_certificate=false where id=$1",
        *params,
    )


async def cancel_application_insert_notifications(executor, *params):
    return await executor.execute(
        "insert into public.notifications(id,user_id,type,title,description,link,source_activity_id) values($1,$2,'warning',$3,$4,$5,$6)",
        *params,
    )


async def organizer_applicants_select_record(executor, *params, source, where):
    return await executor.fetchval(f"select count(*) {source} {where}", *params)


async def organizer_applicants_select_record_2(executor, *params, source, where):
    return await executor.fetch(
        f"select ap.*,a.title as activity_title,coalesce(p.phone,ap.user_phone) as user_phone {source} {where} order by ap.applied_at desc,ap.id desc limit $5 offset $6",
        *params,
    )


async def organizer_applicants_select_record_3(executor, *params, source):
    return await executor.fetchrow(
        f"select count(*) as total,count(*) filter(where ap.status='approved') as approved,count(*) filter(where ap.checkin_status='checked_in') as checked_in {source} where o.owner_id=$1",
        *params,
    )


async def export_applicants_select_activities(executor, *params):
    return await executor.fetchval(
        "select 1 from public.activities a join public.organizations o on o.id=a.organization_id where a.id=$1 and o.owner_id=$2",
        *params,
    )


async def export_applicants_select_applications(executor, *params):
    return await executor.fetch(
        "select id,user_name,user_email,user_phone,status,status_text,shift,experience,skills,applied_at from public.applications where activity_id=$1 order by applied_at",
        *params,
    )


async def review_application_select_applications(executor, *params):
    return await executor.fetchrow(
        "select ap.*, a.title as activity_title, a.capacity, a.applied,a.status as activity_status,a.event_date as activity_date,a.deadline_date, a.id as locked_activity_id from public.applications ap join public.activities a on a.id=ap.activity_id join public.organizations o on o.id=a.organization_id where ap.id=$1 and o.owner_id=$2 for update of a, ap",
        *params,
    )


async def review_application_update_applications(executor, *params):
    return await executor.fetchrow(
        "update public.applications set status=$2,status_text=$3,reject_reason=$4,reviewed_at=now(),reviewed_by=$5 where id=$1 returning *",
        *params,
    )


async def review_application_insert_notifications(executor, *params):
    return await executor.execute(
        "insert into public.notifications(id,user_id,type,title,description,link,source_activity_id) values($1,$2,$3,$4,$5,$6,$7)",
        *params,
    )


async def checkin_application_select_applications(executor, *params):
    return await executor.fetchrow(
        "select ap.*, a.title as activity_title, a.verified_hours as activity_hours, a.organizer_name,a.event_date as activity_date from public.applications ap join public.activities a on a.id=ap.activity_id join public.organizations o on o.id=a.organization_id where ap.id=$1 and o.owner_id=$2 for update of ap",
        *params,
    )


async def checkin_application_select_record(executor, *params):
    return await executor.fetchval(
        "select nextval('public.certificate_code_seq')", *params
    )


async def checkin_application_insert_certificates(executor, *params):
    return await executor.execute(
        "insert into public.certificates(id,certificate_code,application_id,user_id,recipient_name,activity_id,title,issuer,hours) values($1,$2,$3,$4,$5,$6,$7,$8,$9)",
        *params,
    )


async def checkin_application_update_applications(executor, *params):
    return await executor.execute(
        "update public.applications set checkin_status='checked_in',verified_hours=$2,has_certificate=true where id=$1",
        *params,
    )


async def checkin_application_insert_notifications(executor, *params):
    return await executor.execute(
        "insert into public.notifications(id,user_id,type,title,description,link,source_activity_id) values($1,$2,'success',$3,$4,$5,$6)",
        *params,
    )


async def checkin_application_delete_certificates(executor, *params):
    return await executor.execute(
        "delete from public.certificates where application_id=$1", *params
    )


async def checkin_application_update_applications_2(executor, *params):
    return await executor.execute(
        "update public.applications set checkin_status='not_yet',verified_hours=0,has_certificate=false where id=$1",
        *params,
    )


async def lock_owned_application(conn, application_id, user_id):
    return await conn.fetchrow(
        "select ap.*,a.status as activity_status,a.event_date as activity_date,a.deadline_date from public.applications ap join public.activities a on a.id=ap.activity_id where ap.id=$1 and ap.user_id=$2 for update of a,ap",
        application_id,
        user_id,
    )


async def update_pending_application(conn, application_id, shift, experience, skills):
    return await conn.fetchrow(
        "update public.applications set shift=$2,experience=$3,skills=$4 where id=$1 returning *",
        application_id,
        shift,
        experience,
        skills,
    )


async def organization_status(conn, owner_id):
    return await conn.fetchval(
        "select status from public.organizations where owner_id=$1", owner_id
    )
