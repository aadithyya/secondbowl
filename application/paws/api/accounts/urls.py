from django.urls import path
from . import views
urlpatterns = [path("auth/register/", views.Register.as_view()), path("auth/login/", views.Login.as_view()),
               path("auth/logout/", views.Logout.as_view()), path("auth/me/", views.Me.as_view()), path("auth/csrf/", views.Csrf.as_view()), path("auth/change-password/", views.ChangePassword.as_view()),
               path("me/settings/", views.MySettings.as_view()), path("me/export/", views.Export.as_view()), path("me/delete-request/", views.DeleteRequest.as_view()),
               path("auth/password-reset/", views.ResetRequest.as_view()), path("auth/password-reset/confirm/", views.ResetConfirm.as_view())]
