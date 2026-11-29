# Danh mục route và API

Trích từ mã nguồn ngày 30/11/2026. Danh mục bao gồm cả mã đang tắt trong mode simple; endpoint tồn tại không có nghĩa tài khoản nào cũng được gọi.

## Frontend

| Route | Phạm vi | Nguồn |
|---|---|---|
| `/[...legacy]` | simple + full (role checks where required) | [page.tsx](../frontend/app/[...legacy]/page.tsx) |
| `/about` | simple + full (role checks where required) | [page.tsx](../frontend/app/about/page.tsx) |
| `/activities/[identifier]` | simple + full (role checks where required) | [page.tsx](../frontend/app/activities/[identifier]/page.tsx) |
| `/activities` | simple + full (role checks where required) | [page.tsx](../frontend/app/activities/page.tsx) |
| `/admin/moderation` | simple + full (role checks where required) | [page.tsx](../frontend/app/admin/moderation/page.tsx) |
| `/admin/stories` | full | [page.tsx](../frontend/app/admin/stories/page.tsx) |
| `/admin/theme-settings` | full | [page.tsx](../frontend/app/admin/theme-settings/page.tsx) |
| `/auth/mfa` | simple + full (role checks where required) | [page.tsx](../frontend/app/auth/mfa/page.tsx) |
| `/auth` | simple + full (role checks where required) | [page.tsx](../frontend/app/auth/page.tsx) |
| `/auth/reset` | simple + full (role checks where required) | [page.tsx](../frontend/app/auth/reset/page.tsx) |
| `/certificates` | simple + full (role checks where required) | [page.tsx](../frontend/app/certificates/page.tsx) |
| `/certificates/verify` | simple + full (role checks where required) | [page.tsx](../frontend/app/certificates/verify/page.tsx) |
| `/dashboard` | simple + full (role checks where required) | [page.tsx](../frontend/app/dashboard/page.tsx) |
| `/favorites` | full | [page.tsx](../frontend/app/favorites/page.tsx) |
| `/forbidden` | simple + full (role checks where required) | [page.tsx](../frontend/app/forbidden/page.tsx) |
| `/notifications` | simple + full (role checks where required) | [page.tsx](../frontend/app/notifications/page.tsx) |
| `/organizer/create-event` | simple + full (role checks where required) | [page.tsx](../frontend/app/organizer/create-event/page.tsx) |
| `/organizer/manage` | simple + full (role checks where required) | [page.tsx](../frontend/app/organizer/manage/page.tsx) |
| `/` | simple + full (role checks where required) | [page.tsx](../frontend/app/page.tsx) |
| `/privacy` | simple + full (role checks where required) | [page.tsx](../frontend/app/privacy/page.tsx) |
| `/profile` | simple + full (role checks where required) | [page.tsx](../frontend/app/profile/page.tsx) |
| `/schedule` | redirect dashboard in simple | [page.tsx](../frontend/app/schedule/page.tsx) |
| `/stories` | full | [page.tsx](../frontend/app/stories/page.tsx) |
| `/terms` | simple + full (role checks where required) | [page.tsx](../frontend/app/terms/page.tsx) |
| `/volunteer/apply/[activityId]` | simple + full (role checks where required) | [page.tsx](../frontend/app/volunteer/apply/[activityId]/page.tsx) |
| `/volunteer/dashboard` | simple + full (role checks where required) | [page.tsx](../frontend/app/volunteer/dashboard/page.tsx) |

Total page.tsx: 26. `/auth/callback` uses route.ts; root layout and middleware are separate.

## Backend

| Method | Endpoint | Handler | Role dependency | Mode |
|---|---|---|---|---|
| GET | `/api/v1/health` | [health](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/home/metrics` | [home_metrics](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/site-content/{content_key}` | [site_content](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/activities/filters` | [activity_filters](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/themes` | [active_theme](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/auth/me` | [me](../backend/app/api.py) | authenticated | simple + full |
| GET | `/api/v1/me/profile` | [my_profile](../backend/app/api.py) | authenticated | simple + full |
| PATCH | `/api/v1/me/profile` | [update_profile](../backend/app/api.py) | authenticated | simple + full |
| POST | `/api/v1/me/avatar` | [upload_avatar](../backend/app/api.py) | authenticated | simple + full |
| GET | `/api/v1/me/favorites` | [my_favorites](../backend/app/api.py) | authenticated | full |
| POST | `/api/v1/me/favorites` | [add_favorite](../backend/app/api.py) | authenticated | full |
| DELETE | `/api/v1/me/favorites/{activity_id}` | [remove_favorite](../backend/app/api.py) | authenticated | full |
| POST | `/api/v1/auth/demo-login/{role}` | [demo_login](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/activities` | [activities](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/activities/{identifier}` | [activity_detail](../backend/app/api.py) | public / internal checks | simple + full |
| POST | `/api/v1/activities/{activity_id}/apply` | [apply](../backend/app/api.py) | 'volunteer' | simple + full |
| GET | `/api/v1/me/applications` | [my_applications](../backend/app/api.py) | authenticated | simple + full |
| POST | `/api/v1/me/applications/{application_id}/cancel` | [cancel_application](../backend/app/api.py) | 'volunteer' | simple + full |
| GET | `/api/v1/organizer/activities` | [organizer_activities](../backend/app/api.py) | 'organizer' | simple + full |
| GET | `/api/v1/organizer/organization` | [organizer_organization](../backend/app/api.py) | authenticated | simple + full |
| POST | `/api/v1/organizer/organization` | [register_organization](../backend/app/api.py) | authenticated | simple + full |
| GET | `/api/v1/organizer/applicants` | [organizer_applicants](../backend/app/api.py) | 'organizer' | simple + full |
| GET | `/api/v1/organizer/export-csv` | [export_applicants](../backend/app/api.py) | 'organizer' | simple + full |
| POST | `/api/v1/organizer/applications/{application_id}/review` | [review_application](../backend/app/api.py) | 'organizer' | simple + full |
| POST | `/api/v1/organizer/applications/{application_id}/checkin` | [checkin_application](../backend/app/api.py) | 'organizer' | simple + full |
| GET | `/api/v1/me/certificates` | [my_certificates](../backend/app/api.py) | 'volunteer' | simple + full |
| GET | `/api/v1/certificates/verify/{code}` | [verify_certificate](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/notifications/summary` | [notification_summary](../backend/app/api.py) | authenticated | simple + full |
| GET | `/api/v1/notifications` | [notifications](../backend/app/api.py) | authenticated | simple + full |
| POST | `/api/v1/notifications/read-all` | [mark_notifications_read](../backend/app/api.py) | authenticated | simple + full |
| PATCH | `/api/v1/notifications/{notification_id}` | [update_notification](../backend/app/api.py) | authenticated | simple + full |
| POST | `/api/v1/organizer/activities` | [create_activity](../backend/app/api.py) | 'organizer' | simple + full |
| PUT | `/api/v1/organizer/activities/{activity_id}` | [save_activity_draft](../backend/app/api.py) | 'organizer' | simple + full |
| GET | `/api/v1/organizer/activities/{activity_id}` | [get_activity_draft](../backend/app/api.py) | 'organizer' | simple + full |
| POST | `/api/v1/organizer/activities/{activity_id}/banner` | [upload_activity_banner](../backend/app/api.py) | 'organizer' | simple + full |
| POST | `/api/v1/organizer/organization/documents` | [upload_organization_document](../backend/app/api.py) | 'organizer' | simple + full |
| GET | `/api/v1/admin/organizations/{organization_id}/document-url` | [organization_document_url](../backend/app/api.py) | 'admin' | simple + full |
| GET | `/api/v1/admin/organizations` | [admin_organizations](../backend/app/api.py) | 'admin' | simple + full |
| POST | `/api/v1/admin/organizations/{organization_id}/review` | [review_organization](../backend/app/api.py) | 'admin' | simple + full |
| POST | `/api/v1/admin/activities/{activity_id}/review` | [review_activity](../backend/app/api.py) | 'admin' | simple + full |
| GET | `/api/v1/admin/activities/pending` | [admin_pending_activities](../backend/app/api.py) | 'admin' | simple + full |
| GET | `/api/v1/admin/audit-logs` | [admin_audit_logs](../backend/app/api.py) | 'admin' | simple + full |
| GET | `/api/v1/admin/stories/stats` | [admin_stories_stats](../backend/app/api.py) | 'admin' | full |
| GET | `/api/v1/admin/stories` | [admin_stories](../backend/app/api.py) | 'admin' | full |
| DELETE | `/api/v1/admin/stories/{story_id}` | [admin_delete_story](../backend/app/api.py) | 'admin' | full |
| GET | `/api/v1/admin/themes` | [admin_themes](../backend/app/api.py) | 'admin' | full |
| POST | `/api/v1/admin/themes` | [create_theme](../backend/app/api.py) | 'admin' | full |
| PUT | `/api/v1/admin/themes/{theme_id}/activate` | [activate_theme](../backend/app/api.py) | 'admin' | full |
| PUT | `/api/v1/admin/themes/{theme_id}` | [update_theme](../backend/app/api.py) | 'admin' | full |
| GET | `/api/v1/admin/metrics` | [admin_metrics](../backend/app/api.py) | 'admin' | simple + full |
| GET | `/api/v1/admin/audit-logs/export` | [export_audit_logs](../backend/app/api.py) | 'admin' | simple + full |
| GET | `/api/v1/me/notifications` | [my_notifications](../backend/app/api.py) | authenticated | simple + full |
| PATCH | `/api/v1/me/notifications/{notification_id}/read` | [mark_notification_read](../backend/app/api.py) | authenticated | simple + full |
| POST | `/api/v1/me/notifications/read-all` | [mark_all_notifications_read](../backend/app/api.py) | authenticated | simple + full |
| GET | `/api/v1/health/ready` | [ready](../backend/app/api.py) | public / internal checks | simple + full |
| GET | `/api/v1/certificates/{code}/pdf` | [download_certificate](../backend/app/api.py) | authenticated | simple + full |
| GET | `/api/v1/stories` | [stories](../backend/app/api.py) | public / internal checks | full |
| POST | `/api/v1/stories` | [share_story](../backend/app/api.py) | authenticated | full |
| POST | `/api/v1/stories/upload-image` | [upload_story_image](../backend/app/api.py) | authenticated | full |
| PUT | `/api/v1/stories/{story_id}/like` | [like_story](../backend/app/api.py) | authenticated | full |
| GET | `/api/v1/me/story-likes` | [my_story_likes](../backend/app/api.py) | authenticated | full |
| GET | `/api/v1/me/documents` | [profile_documents](../backend/app/api.py) | authenticated | full |
| POST | `/api/v1/me/documents` | [add_profile_document](../backend/app/api.py) | authenticated | full |
| GET | `/api/v1/me/documents/{document_id}/url` | [profile_document_url](../backend/app/api.py) | authenticated | full |
| POST | `/api/v1/auth/login` | [login](../backend/app/auth_routes.py) | public / internal checks | simple + full |
| POST | `/api/v1/auth/register` | [register](../backend/app/auth_routes.py) | public / internal checks | simple + full |
| POST | `/api/v1/auth/recover` | [recover](../backend/app/auth_routes.py) | public / internal checks | simple + full |
| POST | `/api/v1/auth/activity` | [activity](../backend/app/auth_routes.py) | authenticated | simple + full |

Total business/auth route decorators: 68. main.py also has probe handlers for /mcp and /.well-known. Live contracts: /openapi.json and /docs on FastAPI.

## SQL objects

Unique table names declared across migration source (not a live database inventory):

- `private.api_session_activity`
- `private.security_limits`
- `public.activities`
- `public.activity_schedules`
- `public.applications`
- `public.audit_logs`
- `public.categories`
- `public.certificates`
- `public.change_events`
- `public.favorites`
- `public.notifications`
- `public.organizations`
- `public.profile_documents`
- `public.profiles`
- `public.site_content`
- `public.stories`
- `public.story_likes`
- `public.system_themes`

Schema source includes tables that stay stored when simple disables their features. Supabase auth/storage system tables are managed by the provider, not listed exhaustively here.
