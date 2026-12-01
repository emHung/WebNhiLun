async def organizer_organization_select_organizations(executor, *params):
    return await executor.fetchrow(
        "select * from public.organizations where owner_id=$1", *params
    )


async def register_organization_select_profiles(executor, *params):
    return await executor.fetchrow(
        "select id from public.profiles where id=$1 for update", *params
    )


async def register_organization_select_organizations(executor, *params):
    return await executor.fetchrow(
        "select id,status from public.organizations where owner_id=$1", *params
    )


async def register_organization_insert_organizations(executor, *params):
    return await executor.fetchrow(
        "insert into public.organizations(id,owner_id,name,representative,category,status,verified,description) values($1,$2,$3,$4,$5,'pending',false,$6) returning *",
        *params
    )


async def register_organization_update_profiles(executor, *params):
    return await executor.execute(
        "update public.profiles set role='organizer',role_title='Ban tổ chức' where id=$1",
        *params
    )


async def upload_organization_document_select_organizations(executor, *params):
    return await executor.fetchrow(
        "select id from public.organizations where owner_id=$1", *params
    )


async def upload_organization_document_update_organizations(executor, *params):
    return await executor.execute(
        "update public.organizations set doc_url=$2,doc_name=$3 where id=$1", *params
    )


async def organization_document_url_select_organizations(executor, *params):
    return await executor.fetchrow(
        "select doc_url from public.organizations where id=$1", *params
    )


async def admin_organizations_select_organizations(executor, *params):
    return await executor.fetch(
        "select * from public.organizations where status=$1 order by registered_at desc",
        *params
    )


async def admin_organizations_select_organizations_2(executor, *params):
    return await executor.fetch(
        "select * from public.organizations order by registered_at desc", *params
    )


async def review_organization_update_organizations(executor, *params):
    return await executor.fetchrow(
        "update public.organizations set status=$2,verified=($2='approved') where id=$1 returning *",
        *params
    )


async def review_organization_update_profiles(executor, *params):
    return await executor.execute(
        "update public.profiles set role='organizer',role_title='Ban tổ chức' where id=$1",
        *params
    )


async def lock_owned_organization(conn, owner_id):
    return await conn.fetchrow(
        "select * from public.organizations where owner_id=$1 for update", owner_id
    )


async def replace_pending_organization(
    conn, organization_id, name, representative, category, description
):
    return await conn.fetchrow(
        "update public.organizations set name=$2,representative=$3,category=$4,description=$5,status='pending',verified=false,updated_at=now() where id=$1 returning *",
        organization_id,
        name,
        representative,
        category,
        description,
    )


async def has_activities(conn, organization_id):
    return await conn.fetchval(
        "select exists(select 1 from public.activities where organization_id=$1)",
        organization_id,
    )


async def delete_organization(conn, organization_id):
    await conn.execute("delete from public.organizations where id=$1", organization_id)


async def restore_volunteer_role(conn, owner_id):
    await conn.execute(
        "update public.profiles set role='volunteer',role_title='Tình nguyện viên' where id=$1 and role='organizer'",
        owner_id,
    )
