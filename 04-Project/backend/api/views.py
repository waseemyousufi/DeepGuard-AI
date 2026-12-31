"""GET reads packaged files. POST performs a transient computation only."""

from django.conf import settings
from django.core.exceptions import RequestDataTooBig, TooManyFieldsSent, TooManyFilesSent
from django.http import FileResponse, JsonResponse
from django.views import View
from rest_framework.exceptions import ParseError
from rest_framework.response import Response
from rest_framework.views import APIView

import engine
from . import scoring
from .serializers import BundledSelection, DecisionQuery, Upload


DOWNLOADS = {
    "sample-flows.csv": scoring.SOURCES["sample"],
    "features-only.csv": engine.ROOT / "data" / "features-only.csv",
    "test-metrics.csv": engine.ROOT / "reports" / "test-metrics.csv",
    "validation.csv": engine.ROOT / "reports" / "validation.csv",
    "unmatched-test.csv": engine.ROOT / "reports" / "unmatched-test.csv",
}


def _validated(serializer):
    if not serializer.is_valid():
        field, messages = next(iter(serializer.errors.items()))
        raise ParseError(f"{field}: {messages[0]}")
    return serializer.validated_data


class Models(APIView):
    def get(self, request):
        return Response(scoring.model_catalog())


class Analysis(APIView):
    def get(self, request):
        options = _validated(BundledSelection(data=request.query_params))
        return Response({**options, **scoring.bundled_analysis(options["source"])})

    def post(self, request):
        # Reject oversized requests before Django parses the multipart body.
        try:
            length = int(request.META.get("CONTENT_LENGTH", ""))
        except (TypeError, ValueError):
            raise ParseError("A valid Content-Length header is required.") from None
        if not 0 < length <= settings.FILE_UPLOAD_MAX_MEMORY_SIZE:
            raise ParseError("Choose a non-empty CSV of at most 36 MiB.")
        try:
            options = _validated(Upload(data=request.data))
        except (RequestDataTooBig, TooManyFieldsSent, TooManyFilesSent):
            raise ParseError("Submit one CSV file and an optional model name.") from None
        try:
            result = scoring.analyze(options["file"].read())
        except engine.InputError as exc:
            raise ParseError(str(exc)) from exc
        return Response({"source": "upload", "model": options["model"], **result})

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response


class Decisions(APIView):
    def get(self, request):
        options = _validated(DecisionQuery(data=request.query_params))
        data = scoring.bundled_analysis(options["source"])
        model = options["model"]
        result = data["results"][model]
        ids = data["flows"]["id"]
        indices = range(len(ids))
        if "action" in options:
            indices = [
                i for i in indices if result["actions"][i] == options["action"]
            ]
        size = options["page_size"]
        start = (options["page"] - 1) * size
        rows = [
            {"id": ids[i], "score": result["scores"][i], "action": result["actions"][i]}
            for i in indices[start : start + size]
        ]
        return Response({"model": model, "count": len(indices), "results": rows})


class Evaluation(APIView):
    def get(self, request):
        options = _validated(BundledSelection(data=request.query_params))
        model = options["model"]
        result = scoring.bundled_analysis(options["source"])["results"][model]
        return Response({
            "model": model,
            "metrics": result["metrics"],
            "categories": result["categories"],
        })


class Download(View):
    """Stream the original CSV bytes without DRF's JSON-only negotiation."""

    def get(self, request, filename):
        path = DOWNLOADS.get(filename)
        if path is None:
            return JsonResponse({"detail": "Unknown download."}, status=404)
        return FileResponse(
            path.open("rb"), as_attachment=True, filename=filename, content_type="text/csv"
        )
