"""REST API views."""

from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.serializers import TripQuoteRequestSerializer, TripQuoteResponseSerializer
from services.fuel_optimizer import FuelOptimizationError
from services.routing_service import RoutingProviderError
from services.trip_service import TripQuoteService


class TripQuoteView(APIView):
    """Create a route-aware fuel quote."""

    service_class = TripQuoteService

    def post(self, request, *args, **kwargs) -> Response:  # type: ignore[no-untyped-def]
        serializer = TripQuoteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        origin, destination = serializer.locations()

        try:
            payload = self.service_class().quote(origin, destination)
        except RoutingProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except FuelOptimizationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

        response_serializer = TripQuoteResponseSerializer(payload)
        return Response(response_serializer.data, status=status.HTTP_200_OK)
