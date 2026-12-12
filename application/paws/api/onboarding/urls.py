from django.urls import path
from . import views
urlpatterns = [path("shelter-applications/", views.ShelterApply.as_view()), path("shelter-applications/mine/", views.MyShelterApplications.as_view()),
    path("provider-applications/", views.ProviderApply.as_view()), path("provider/listings/", views.Listings.as_view()),
    path("provider/listings/<int:pk>/", views.ListingEdit.as_view()),
    path("provider/listings/<int:pk>/photo/", views.ListingPhoto.as_view()), path("provider/mine/", views.MyProviders.as_view()), path("provider/<int:pk>/photo/", views.ProviderPhoto.as_view()), path("provider/listings/<int:pk>/resubmit/", views.ListingResubmit.as_view()), path("shelter-applications/<slug:slug>/resubmit/", views.ShelterResubmit.as_view()),
    path("provider-applications/<int:pk>/resubmit/", views.ProviderResubmit.as_view()), path("provider/<int:pk>/profile/", views.ProviderProfile.as_view())]
