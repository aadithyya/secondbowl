from django.urls import path
from . import views
urlpatterns = [path("shelter/orders/", views.ShelterOrders.as_view()),
    path("shelter/orders/<str:ref>/receipt/", views.ReceiptView.as_view()),
    path("shelter/orders/<str:ref>/feeding-report/", views.FeedingReportView.as_view()),
    path("evidence/<str:token>/", views.EvidenceServe.as_view()), path("me/impact/", views.Impact.as_view())]
