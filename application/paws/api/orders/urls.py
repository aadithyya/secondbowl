from django.urls import path
from . import dispute_views, views
urlpatterns = [path("orders/", views.OrderCreate.as_view()), path("orders/<str:ref>/", views.OrderDetail.as_view()),
               path("orders/<str:ref>/test-pay/", views.TestPay.as_view()),
               path("payments/webhook/", views.PaymentWebhook.as_view()), path("config/", views.PublicConfig.as_view()),
               path("orders/<str:ref>/cancel/", views.OrderCancel.as_view()), path("orders/<str:ref>/retry-payment/", views.OrderRetryPayment.as_view()),
               path("orders/<str:ref>/disputes/", dispute_views.OrderDisputes.as_view()), path("disputes/", dispute_views.MyDisputes.as_view()),
               path("disputes/<int:pk>/", dispute_views.DisputeDetail.as_view()), path("disputes/<int:pk>/messages/", dispute_views.DisputeMessages.as_view())]
from . import provider_views
urlpatterns += [path("provider/orders/", provider_views.ProviderOrders.as_view()),
                path("provider/orders/<str:ref>/advance/", provider_views.ProviderAdvance.as_view())]
