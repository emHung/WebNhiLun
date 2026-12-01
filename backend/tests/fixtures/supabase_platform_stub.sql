-- Local PostgreSQL tests only: provider tables/functions, not a Supabase Auth emulator.
create role anon nologin;
create role authenticated nologin;
create role service_role nologin;
create role supabase_auth_admin nologin;
create schema auth;
create schema storage;
create table auth.users (
    id uuid primary key,
    email text not null,
    raw_user_meta_data jsonb not null default '{}'
);
create table auth.sessions (
    id uuid primary key,
    user_id uuid references auth.users(id),
    created_at timestamptz not null default now(),
    not_after timestamptz
);
create function auth.uid() returns uuid language sql stable as
    $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
create table storage.buckets (
    id text primary key,
    name text not null,
    public boolean not null default false,
    file_size_limit bigint,
    allowed_mime_types text[]
);
create table storage.objects (
    id uuid primary key,
    bucket_id text references storage.buckets(id),
    name text
);
alter table storage.objects enable row level security;
create function storage.foldername(text) returns text[] language sql immutable as
    $$ select string_to_array($1, '/') $$;
