async def me_select_profiles(executor, *params):
    return await executor.fetchrow(
        "select id,role,role_title,name,email,avatar_url from public.profiles where id=$1",
        *params,
    )


async def my_profile_select_profiles(executor, *params):
    return await executor.fetchrow(
        "select id,legacy_id,name,email,phone,dob,city,role,role_title,avatar_url,cover_url,bio,skills,interests,verified_hours from public.profiles where id=$1",
        *params,
    )


async def update_profile_update_profiles(executor, *params, assignments):
    return await executor.fetchrow(
        f"update public.profiles set {assignments} where id=$1 returning id,legacy_id,name,email,phone,dob,city,role,role_title,avatar_url,cover_url,bio,skills,interests,verified_hours",
        *params,
    )
