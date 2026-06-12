"""API route declarations."""

from __future__ import annotations

from django.urls import path

from api.views import TripQuoteView

urlpatterns = [
    path("trips/quote/", TripQuoteView.as_view(), name="trip-quote"),
]
