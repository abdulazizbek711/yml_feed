"""Wiring build_yml into a Django view (illustrative snippet, not a project)."""

from datetime import datetime

from django.http import HttpResponse

from feed_task import build_yml, CATEGORIES, PRODUCTS


def yml_feed(request):
    """Serve the YML product feed.

    Static demo data is used here for clarity. In a real app products and
    categories come from the ORM, e.g.::

        Product.objects.filter(
            is_active=True, category__is_active=True
        ).select_related("category")

    Yandex polls the feed on a schedule, so rebuilding it per request is
    wasteful — cache it. The simplest option is to decorate the view with
    ``@cache_page(60 * 60)`` from ``django.views.decorators.cache``.
    """
    xml = build_yml(
        products=PRODUCTS,
        categories=CATEGORIES,
        generated_at=datetime.now(),
    )
    # charset=utf-8 is where the document's byte encoding is actually pinned.
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")


# urls.py
#
#     from django.urls import path
#     from . import views
#
#     urlpatterns = [
#         path("feed/yml/", views.yml_feed, name="yml-feed"),
#     ]
