async def my_favorites_select_favorites(executor, *params):
    return await executor.fetch(
        "select a.* from public.favorites f join public.activities a on a.id=f.activity_id where f.user_id=$1 order by f.created_at desc",
        *params,
    )


async def add_favorite_select_activities(executor, *params):
    return await executor.fetchval(
        "select 1 from public.activities where id=$1", *params
    )


async def add_favorite_insert_favorites(executor, *params):
    return await executor.execute(
        "insert into public.favorites(user_id,activity_id) values($1,$2) on conflict do nothing",
        *params,
    )


async def remove_favorite_delete_favorites(executor, *params):
    return await executor.execute(
        "delete from public.favorites where user_id=$1 and activity_id=$2", *params
    )


async def admin_stories_stats_select_stories(executor, *params):
    return await executor.fetchval("select count(*) from public.stories", *params)


async def admin_stories_stats_select_story_likes(executor, *params):
    return await executor.fetchval(
        "select coalesce(sum(s.legacy_likes), 0) + (select count(*) from public.story_likes) from public.stories s",
        *params,
    )


async def admin_stories_stats_select_stories_2(executor, *params):
    return await executor.fetch(
        "select category, count(*) as count from public.stories group by category order by count desc",
        *params,
    )


async def admin_stories_select_record(executor, *params, source, where):
    return await executor.fetchval(f"select count(*) {source} {where}", *params)


async def admin_stories_select_story_likes(executor, *params, source, where):
    return await executor.fetch(
        f"select s.*,\n                s.legacy_likes + (select count(*) from public.story_likes l where l.story_id=s.id) as likes,\n                coalesce(p.name, s.author_name, 'Tình nguyện viên') as author_name,\n                coalesce(p.email, '') as author_email,\n                coalesce(p.avatar_url, s.author_avatar, '/legacy/images/profile-avatar.jpg') as author_avatar,\n                s.thumbnail_url\n                {source} {where}\n                order by s.created_at desc, s.id desc\n                limit $3 offset $4",
        *params,
    )


async def admin_delete_story_select_stories(executor, *params):
    return await executor.fetchrow(
        "select s.id, s.title, s.user_id, p.name as author_name from public.stories s left join public.profiles p on p.id=s.user_id where s.id=$1",
        *params,
    )


async def admin_delete_story_delete_stories(executor, *params):
    return await executor.execute("delete from public.stories where id=$1", *params)


async def admin_themes_select_system_themes(executor, *params):
    return await executor.fetch(
        "select * from public.system_themes order by id", *params
    )


async def create_theme_insert_system_themes(executor, *params):
    return await executor.fetchrow(
        "insert into public.system_themes(name,primary_color,cta_color,cta_hover_color,surface_color,mode,meaning) values($1,$2,$3,$4,$5,$6,$7) returning *",
        *params,
    )


async def activate_theme_select_system_themes(executor, *params):
    return await executor.fetchrow(
        "select id from public.system_themes where id=$1 for update", *params
    )


async def activate_theme_update_system_themes(executor, *params):
    return await executor.execute(
        "update public.system_themes set is_active=false", *params
    )


async def activate_theme_update_system_themes_2(executor, *params):
    return await executor.fetchrow(
        "update public.system_themes set is_active=true where id=$1 returning *",
        *params,
    )


async def update_theme_update_system_themes(executor, *params):
    return await executor.fetchrow(
        "update public.system_themes set name=$2,primary_color=$3,cta_color=$4,cta_hover_color=$5,surface_color=$6,mode=$7,meaning=$8 where id=$1 returning *",
        *params,
    )


async def stories_select_record(executor, *params, source, where):
    return await executor.fetchval(f"select count(*) {source} {where}", *params)


async def stories_select_story_likes(executor, *params, source, where):
    return await executor.fetch(
        f"select s.*,\n                s.legacy_likes + (select count(*) from public.story_likes l where l.story_id=s.id) as likes,\n                coalesce(p.name, s.author_name, 'Tình nguyện viên') as author,\n                coalesce(p.name, s.author_name, 'Tình nguyện viên') as author_name,\n                coalesce(p.avatar_url, s.author_avatar, '/legacy/images/profile-avatar.jpg') as author_avatar,\n                s.thumbnail_url\n                {source} {where}\n                order by s.created_at desc, s.id desc\n                limit $3 offset $4",
        *params,
    )


async def share_story_insert_stories(executor, *params):
    return await executor.fetchrow(
        "insert into public.stories(user_id, title, body, category, author_name, author_avatar, thumbnail_url)\n           values($1, $2, $3, $4, $5, $6, $7) returning *",
        *params,
    )


async def like_story_select_stories(executor, *params):
    return await executor.fetchval("select 1 from public.stories where id=$1", *params)


async def like_story_insert_story_likes(executor, *params):
    return await executor.execute(
        "insert into public.story_likes(story_id,user_id) values($1,$2) on conflict do nothing",
        *params,
    )


async def like_story_delete_story_likes(executor, *params):
    return await executor.execute(
        "delete from public.story_likes where story_id=$1 and user_id=$2", *params
    )


async def my_story_likes_select_story_likes(executor, *params):
    return await executor.fetch(
        "select story_id from public.story_likes where user_id=$1", *params
    )


async def profile_documents_select_profile_documents(executor, *params):
    return await executor.fetch(
        "select id,name,created_at from public.profile_documents where user_id=$1 order by created_at desc",
        *params,
    )


async def add_profile_document_insert_profile_documents(executor, *params):
    return await executor.fetchrow(
        "insert into public.profile_documents(user_id,name,path) values($1,$2,$3) returning id,name,created_at",
        *params,
    )


async def profile_document_url_select_profile_documents(executor, *params):
    return await executor.fetchval(
        "select path from public.profile_documents where id=$1 and user_id=$2", *params
    )
