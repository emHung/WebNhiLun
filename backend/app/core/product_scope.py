DEFERRED_API_PREFIXES = (
    "/api/v1/stories",
    "/api/v1/admin/stories",
    "/api/v1/admin/themes",
    "/api/v1/me/favorites",
    "/api/v1/me/story-likes",
    "/api/v1/me/documents",
)


def is_enabled_api(path: str, mode: str) -> bool:
    return mode == "full" or not any(
        path == prefix or path.startswith(prefix + "/")
        for prefix in DEFERRED_API_PREFIXES
    )
