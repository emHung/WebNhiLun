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

[OpenAPI và Postman](api/README.md) là bộ contract kiểm thử hiện hành. Các path dưới đây bao gồm cả module full đang bị chặn ở simple.

| Phương thức | Endpoint | Handler | Nhóm |
|---|---|---|---|

74 thao tác hiện hành; 68 contract cũ có snapshot regression. Dependency router và service kiểm tra token, role/MFA và owner. Logout mới thu hồi phiên hiện tại, không xóa tài khoản.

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
