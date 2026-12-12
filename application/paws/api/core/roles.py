from rest_framework.permissions import BasePermission
def has_role(user, name):
    return bool(user and user.is_authenticated and (user.is_superuser or user.groups.filter(name=name).exists()))
class IsAdminRole(BasePermission):
    def has_permission(self, request, view): return has_role(request.user, "admin")
class IsOpsOrAdmin(BasePermission):
    def has_permission(self, request, view): return has_role(request.user, "admin") or has_role(request.user, "operations")
