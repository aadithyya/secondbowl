from django.urls import path
from . import views
from . import portal
urlpatterns = [path("shelter/mine/", portal.MyShelters.as_view()), path("shelter/<slug:slug>/profile/", portal.ShelterProfile.as_view()),
               path("shelter/<slug:slug>/photo/", portal.ShelterPhoto.as_view()), path("shelter/<slug:slug>/members/", portal.ShelterMembers.as_view()),
               path("shelter/<slug:slug>/members/<int:user_id>/", portal.ShelterMemberRemove.as_view()),
               path("shelters/", views.ShelterList.as_view()), path("shelters/<slug:slug>/", views.ShelterDetail.as_view()),
               path("shelters/<slug:slug>/food/", views.ShelterFood.as_view()),
               path("shelters/<slug:slug>/food/<int:pk>/", views.ShelterFoodDetail.as_view()),
               path("me/saved-shelters/", views.SavedList.as_view()), path("me/saved-shelters/<slug:slug>/", views.SavedToggle.as_view())]
