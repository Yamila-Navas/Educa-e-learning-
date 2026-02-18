from rest_framework import generics
from django.shortcuts import get_object_or_404
from django.db.models import Count
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authentication import BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from courses.api.pagination import StandardPagination
from courses.api.serializers import SubjectSerializer, CourseSerializer, CourseWithContentsSerializer
from courses.api.permissions import IsEnrolled
from courses.models import Subject, Course


'''
class SubjectListView(generics.ListAPIView):
    Vista de lista de materias
    
    queryset = Subject.objects.annotate(total_courses=Count('courses'))
    serializer_class = SubjectSerializer
    pagination_class = StandardPagination


class SubjectDetailView(generics.RetrieveAPIView):
    Vista de detalle de una materia
    
    queryset = Subject.objects.annotate(total_courses=Count('courses'))
    serializer_class = SubjectSerializer
'''

class SubjectViewSet(viewsets.ReadOnlyModelViewSet):
    '''
    Conjunto de vistas de materias
    '''
    queryset = Subject.objects.annotate(total_courses=Count('courses'))
    serializer_class = SubjectSerializer
    pagination_class = StandardPagination



class CourseViewSet(viewsets.ReadOnlyModelViewSet):
    '''
    Conjunto de vistas de cursos
    '''
    queryset = Course.objects.prefetch_related('modules')
    serializer_class = CourseSerializer
    pagination_class = StandardPagination

    @action(
        detail=True,
        methods=['post'],
        authentication_classes=[BasicAuthentication],
        permission_classes=[IsAuthenticated]
    )
    def enroll(self, request, *args, **kwargs):
        '''
        Accion: Inscripción al curso
        '''
        course = self.get_object()
        course.students.add(request.user)
        return Response({'enrolled': True})
    

    @action(
        detail=True,
        methods=['get'],
        serializer_class=CourseWithContentsSerializer,
        authentication_classes=[BasicAuthentication],
        permission_classes=[IsAuthenticated, IsEnrolled]
    )
    def contents(self, request, *args, **kwargs):
        '''
        Accion: Ingrsar al contenido de los modulos de un curso
        '''
        return self.retrieve(request, *args, **kwargs)
    

'''
class CourseEnrollView(APIView):
    Accion: Inscripción al curso

    authentication_classes = [BasicAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk, format=None):
        course = get_object_or_404(Course, pk=pk)
        course.students.add(request.user)
        return Response({'enrolled': True})
'''