from django.urls import path
from . import directory_views as dv, operations_views as ov, views as v
urlpatterns = [
    # verification, food review, manual orders
    path("admin/shelters/<slug:slug>/decision/", v.ShelterDecision.as_view()), path("admin/providers/<int:pk>/decision/", v.ProviderDecision.as_view()), path("admin/food/<int:pk>/review/", v.FoodReview.as_view()),
    path("admin/documents/<str:token>/", v.DocumentServe.as_view()), path("ops/orders/", v.OpsOrders.as_view()), path("ops/orders/<str:ref>/advance/", v.OpsAdvance.as_view()),
    # directory: lists and detail pages
    path("admin/shelters/", dv.AdminShelters.as_view()), path("admin/shelters/<slug:slug>/", dv.AdminShelterDetail.as_view()),
    path("admin/providers/", dv.AdminProviders.as_view()), path("admin/providers/<int:pk>/", dv.AdminProviderDetail.as_view()),
    path("admin/food/", dv.AdminFood.as_view()), path("admin/food/<int:pk>/", dv.AdminFoodDetail.as_view()),
    path("admin/media/", dv.AdminMedia.as_view()), path("admin/media/<uuid:pk>/approve/", dv.MediaApprove.as_view()), path("admin/media/<uuid:pk>/reject/", dv.MediaReject.as_view()), path("admin/media/<uuid:pk>/remove/", dv.MediaRemove.as_view()),
    path("admin/change-requests/", dv.ChangeRequests.as_view()), path("admin/change-requests/<str:kind>/<int:pk>/decision/", dv.ChangeRequestDecision.as_view()),
    path("admin/history/", dv.History.as_view()), path("admin/audit/", dv.AuditList.as_view()),
    path("admin/notification-deliveries/", dv.Deliveries.as_view()), path("admin/notification-deliveries/<int:pk>/retry/", dv.DeliveryRetry.as_view()),
    path("admin/jobs/", dv.Jobs.as_view()), path("admin/jobs/<str:name>/run/", dv.JobRunNow.as_view()),
    # operations
    path("admin/overview/", ov.Overview.as_view()), path("admin/staff/", ov.AdminStaff.as_view()), path("admin/orders/", ov.AdminOrders.as_view()), path("admin/orders/<str:ref>/", ov.AdminOrderDetail.as_view()),
    path("admin/orders/<str:ref>/start-refund/", ov.StartRefund.as_view()), path("admin/orders/<str:ref>/mark-refunded/", ov.MarkRefunded.as_view()), path("admin/orders/<str:ref>/open-dispute/", ov.StaffOpenDispute.as_view()),
    path("admin/disputes/", ov.AdminDisputes.as_view()), path("admin/disputes/<int:pk>/", ov.AdminDisputeDetail.as_view()), path("admin/disputes/<int:pk>/assign/", ov.AssignDispute.as_view()),
    path("admin/disputes/<int:pk>/status/", ov.DisputeStatus.as_view()), path("admin/disputes/<int:pk>/notes/", ov.DisputeNoteView.as_view()), path("admin/disputes/<int:pk>/resolve/", ov.ResolveDispute.as_view()),
    path("admin/payments/", ov.Payments.as_view()), path("admin/users/", ov.AdminUsers.as_view()), path("admin/users/<int:pk>/", ov.AdminUserDetail.as_view()), path("admin/users/<int:pk>/roles/", ov.UserRoles.as_view()),
    path("admin/users/<int:pk>/links/", ov.UserLinks.as_view()), path("admin/users/<int:pk>/active/", ov.UserActive.as_view()), path("admin/integrations/", ov.Integrations.as_view()), path("admin/config/", ov.PlatformConfig.as_view()),
    path("admin/food-criteria/", ov.FoodCriteria.as_view()), path("admin/food-criteria/revoke/", ov.FoodCriteriaRevoke.as_view()),
    path("admin/deletion-requests/", ov.DeletionRequests.as_view()), path("admin/deletion-requests/<int:pk>/process/", ov.ProcessDeletion.as_view()),
]
