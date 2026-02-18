from django.contrib.auth import authenticate, login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic.edit import CreateView, FormView
from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.urls import reverse_lazy
from courses.models import Course
from .forms import CourseEnrollForm



class StudentRegistrationView(CreateView):
    '''
    Esta vista crea un usuario y lo loguea automáticamente después del registro.
    CreateView sirve para:
    - Mostrar un formulario
    - Guardar un objeto en la base de datos
    - Redirigir después de guardar
    '''
    template_name = 'students/student/registration.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('student_course_list')

    def form_valid(self, form):
        result = super().form_valid(form)
        cd = form.cleaned_data
        user = authenticate(username=cd['username'], password=cd['password1'])
        login(self.request, user)
        return result
    


class StudentEnrollCourseView(LoginRequiredMixin, FormView):
    '''
    Vista del curso de inscripción de estudiantes
    - requiere usuario logueado
    - recibe un form con un curso
    - agrega el usuario al curso
    - lo redirige al curso
    '''
    course = None
    form_class = CourseEnrollForm
    
    def form_valid(self, form):
        self.course = form.cleaned_data['course']
        self.course.students.add(self.request.user)
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('student_course_detail', args=[self.course.id])
    


class StudentCourseListView(LoginRequiredMixin, ListView):
    '''
    Vista de lista de cursos de estudiantes
    '''
    model = Course
    template_name = 'students/course/list.html'
    
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(students__in=[self.request.user])
    


class StudentCourseDetailView(LoginRequiredMixin, DetailView):
    '''
    Vista detallada del curso del estudiante
    Esta vista muestra el detalle de un curso, 
    pero solo si el estudiante está inscripto en ese curso, 
    y además decide qué módulo mostrar.
    '''
    model = Course
    template_name = 'students/course/detail.html'
    
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(students__in=[self.request.user])
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # obtener objeto del curso
        course = self.get_object()
        if 'module_id' in self.kwargs:
            # obtener el módulo actual
            context['module'] = course.modules.get(id=self.kwargs['module_id'])
        else:
            # get first module
            context['module'] = course.modules.all()[0]
        return context