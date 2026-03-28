from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.views import View


class FrontendAppView(View):
    """Serve the React SPA entry for all non-API routes."""

    def get(self, request, *args, **kwargs):
        index_path: Path = settings.BASE_DIR / "frontend" / "dist" / "index.html"
        if not index_path.exists():
            return HttpResponse(
                "Frontend build not found. Run `npm run build` in frontend directory.",
                status=503,
            )
        return FileResponse(index_path.open("rb"), content_type="text/html; charset=utf-8")
