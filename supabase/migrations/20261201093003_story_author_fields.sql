-- Preserve author/image snapshots when a profile changes or is removed.
alter table public.stories add column if not exists author_name text;
alter table public.stories add column if not exists author_avatar text;
alter table public.stories add column if not exists thumbnail_url text;
