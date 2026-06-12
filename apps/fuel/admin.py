from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from apps.fuel.models import FuelStation


@admin.register(FuelStation)
class FuelStationAdmin(GISModelAdmin):
    list_display = ("name", "city", "state", "retail_price", "geocode_quality")
    list_filter = ("state", "geocode_quality")
    search_fields = ("name", "address", "city", "state")
