from rest_framework.permissions import BasePermission


class IsEnrolled(BasePermission):
    '''
    Permitir acceso solo si el usuario está inscrito en este curso
    '''
    def has_object_permission(self, request, view, obj):
        return obj.students.filter(id=request.user.id).exists()