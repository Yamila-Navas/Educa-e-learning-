# Django core
from django.apps import apps
from django.core.cache import cache
from django.db.models import Count
from django.forms.models import modelform_factory
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy

# Django views
from django.views.generic.base import TemplateResponseMixin, View
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

# Django auth
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin

# Third-party
from braces.views import CsrfExemptMixin, JsonRequestResponseMixin

# Local apps
from .forms import ModuleFormSet
from .models import Content, Course, Module, Subject
from students.forms import CourseEnrollForm



# Mixins:

class OwnerMixin:
    '''
    Toma el queryset original de la vista (super)
    Lo filtra para que solo muestre objetos del usuario logueado
    👉 Resultado: nadie puede ver cursos de otro usuario.
    '''
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(owner=self.request.user)


class OwnerEditMixin:
    '''
    Antes de guardar el formulario
    Asigna automáticamente el usuario actual como owner
    👉 El usuario no puede elegir el owner manualmente.
    '''
    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class OwnerCourseMixin(OwnerMixin, LoginRequiredMixin, PermissionRequiredMixin):
    '''
    Mixin base para vistas de Course
    Define cosas comunes para todas las vistas de Course:
    Qué modelo usar
    Qué campos mostrar
    A dónde redirigir después de guardar
    '''
    model = Course
    fields = ['subject', 'title', 'slug', 'overview']
    success_url = reverse_lazy('manage_course_list')


class OwnerCourseEditMixin(OwnerCourseMixin, OwnerEditMixin):
    '''
    Mixin combina:
    Configuración del modelo
    Asignación automática del owner
    Se usa para Create y Update.
    '''
    template_name = 'courses/manage/course/form.html'



# Vistas:

class ManageCourseListView(OwnerCourseMixin, ListView):
    '''
    Lista cursos    
    Gracias a OwnerMixin, solo muestra los del usuario
    '''
    template_name = 'courses/manage/course/list.html'
    permission_required = 'courses.view_course'


class CourseCreateView(OwnerCourseEditMixin, CreateView):
    '''
    Crea cursos
    Asigna owner automático
    Usa template del mixin
    '''
    permission_required = 'courses.add_course'


class CourseUpdateView(OwnerCourseEditMixin, UpdateView):
    '''
    Edita cursos
    También mantiene seguridad de owner
    '''
    permission_required = 'courses.change_course'


class CourseDeleteView(OwnerCourseMixin, DeleteView):
    '''
    Borra cursos
    Solo permite borrar los propios
    '''
    template_name = 'courses/manage/course/delete.html'
    permission_required = 'courses.delete_course'




class CourseModuleUpdateView(TemplateResponseMixin, View):
    """
    Es una vista personalizada.
    View → vista base simple
    TemplateResponseMixin → para poder renderizar template

    Vista para gestionar (crear, actualizar y eliminar) los módulos
    asociados a un curso específico utilizando un inline formset.

    Permite editar múltiples objetos Module relacionados a un Course
    en una sola página, verificando que el curso pertenezca al usuario actual.
    """
    template_name = 'courses/manage/module/formset.html'
    course = None

    def get_formset(self, data=None):
        """
        Devuelve una instancia del ModuleFormSet asociada al curso actual.

        :param data: Datos enviados por POST (opcional).
        :return: Instancia de ModuleFormSet vinculada al curso.
        """
        return ModuleFormSet(instance=self.course, data=data)

    def dispatch(self, request, pk):
        """
        Se ejecuta antes que los métodos GET o POST.
        Obtiene el curso por su ID y verifica que pertenezca
        al usuario autenticado. Si no existe o no es suyo,
        lanza un error 404.

        :param request: Request HTTP.
        :param pk: ID del curso.
        """
        self.course = get_object_or_404(Course, id=pk, owner=request.user)
        return super().dispatch(request, pk=pk)

    def get(self, request, *args, **kwargs):
        """
        Maneja las solicitudes GET.

        Crea el formset con los módulos actuales del curso
        y lo envía al template para su visualización.
        """
        formset = self.get_formset()
        return self.render_to_response({'course': self.course,'formset': formset})

    def post(self, request, *args, **kwargs):
        """
        Maneja las solicitudes POST.

        Valida el formset enviado. Si es válido, guarda los cambios
        (creación, edición o eliminación de módulos) y redirige
        al listado de cursos. Si no es válido, vuelve a renderizar
        el formulario mostrando errores.
        """
        formset = self.get_formset(data=request.POST)

        if formset.is_valid():
            formset.save()
            return redirect('manage_course_list')

        return self.render_to_response({'course': self.course,'formset': formset})
    



class ContentCreateUpdateView(TemplateResponseMixin, View):
    """
    Vista genérica para crear o actualizar distintos tipos de contenido
    (Text, Video, Image, File) asociados a un Module.

    Esta vista determina dinámicamente qué modelo utilizar según el
    parámetro `model_name` recibido en la URL y genera automáticamente
    el formulario correspondiente.
    """

    module = None
    model = None
    obj = None
    template_name = 'courses/manage/content/form.html'

    def get_model(self, model_name):
        """
        Devuelve el modelo correspondiente al nombre recibido.

        Solo permite los modelos definidos explícitamente por seguridad.
        Utiliza apps.get_model para obtener el modelo dinámicamente.

        :param model_name: Nombre del modelo como string ('text', 'video', etc.)
        :return: Clase del modelo o None si no es válido.
        """
        if model_name in ['text', 'video', 'image', 'file']:
            return apps.get_model(app_label='courses', model_name=model_name)
        return None

    def get_form(self, model, *args, **kwargs):
        """
        Genera dinámicamente un ModelForm para el modelo indicado.

        Excluye campos que se asignan automáticamente
        (owner, order, created, updated).

        :param model: Modelo para el cual se generará el formulario.
        :return: Instancia del formulario generado.
        """
        Form = modelform_factory(model, exclude=['owner', 'order', 'created', 'updated'])
        return Form(*args, **kwargs)

    def dispatch(self, request, module_id, model_name, id=None):
        """
        Se ejecuta antes de los métodos GET o POST.

        - Obtiene el módulo verificando que pertenezca al usuario actual.
        - Determina el modelo dinámico según el nombre recibido.
        - Si se proporciona un ID, obtiene el objeto correspondiente
          para edición.

        :param request: Request HTTP.
        :param module_id: ID del módulo.
        :param model_name: Nombre del modelo dinámico.
        :param id: ID del objeto (opcional, para edición).
        """
        self.module = get_object_or_404(Module, id=module_id, course__owner=request.user)
        self.model = self.get_model(model_name)
        if id: 
            self.obj = get_object_or_404(self.model, id=id, owner=request.user)
        return super().dispatch(request, module_id=module_id, model_name=model_name, id=id)


    def get(self, request, module_id, model_name, id=None):
        """
        Maneja las peticiones GET.

        - Si `id` existe → se está editando un objeto existente.
        - Si `id` es None → se está creando uno nuevo.

        Genera el formulario dinámico usando el modelo determinado en `dispatch`
        y pasa el objeto (si existe) como `instance` para precargar datos.

        :param request: Request HTTP.
        :param module_id: ID del módulo.
        :param model_name: Nombre del modelo dinámico.
        :param id: ID del objeto (opcional).
        :return: Render del template con el formulario.
        """
        form = self.get_form(self.model, instance=self.obj)
        return self.render_to_response({'form': form, 'object': self.obj})


    def post(self, request, module_id, model_name, id=None):
        """
        Maneja las peticiones POST (envío del formulario).

        - Valida los datos enviados.
        - Si es válido:
            * Guarda el objeto sin commit para asignar el owner.
            * Lo guarda en la base de datos.
            * Si es nuevo (no hay id), crea la relación en Content.
        - Si no es válido, vuelve a renderizar el formulario con errores.

        :param request: Request HTTP.
        :param module_id: ID del módulo.
        :param model_name: Nombre del modelo dinámico.
        :param id: ID del objeto (opcional).
        :return: Redirect si es válido, o render con errores.
        """
        form = self.get_form(
            self.model,
            instance=self.obj,
            data=request.POST,
            files=request.FILES
        )

        if form.is_valid():
            obj = form.save(commit=False)  
            obj.owner = request.user     
            obj.save()

            if not id:  
                Content.objects.create(module=self.module, item=obj)

            return redirect('module_content_list', self.module.id)

        return self.render_to_response({'form': form, 'object': self.obj})
    


class ContentDeleteView(View):
    """
    Elimina un Content y su objeto asociado si pertenece al usuario.
    """
    def post(self, request, id):
        """
        Valida propiedad, elimina item relacionado y redirige al módulo.
        """
        content = get_object_or_404(Content, id=id, module__course__owner=request.user)
        module = content.module
        content.item.delete(); content.delete()
        return redirect('module_content_list', module.id)
    


class ModuleContentListView(TemplateResponseMixin, View):
    """
    Muestra la lista de contenidos de un módulo del usuario.
    """
    template_name = 'courses/manage/module/content_list.html'

    def get(self, request, module_id):
        """
        Obtiene el módulo si pertenece al usuario y lo envía al template.
        """
        module = get_object_or_404(Module, id=module_id, course__owner=request.user)
        return self.render_to_response({'module': module})
    



class ModuleOrderView(CsrfExemptMixin, JsonRequestResponseMixin, View):
    '''
    CsrfExemptMixin: desactiva CSRF en la vista, permitiendo recibir requests sin el token de seguridad.
    JsonRequestResponseMixin: recibir JSON en request_json y devolver respuestas JSON desde la vista.

    Esta vista guarda el nuevo orden de los módulos 
    cuando los reordenás desde el frontend (por ejemplo con drag & drop).
    '''
    def post(self, request):
        for id, order in self.request_json.items():
            Module.objects.filter(
                id=id, course__owner=request.user
            ).update(order=order)
        return self.render_json_response({'saved': 'OK'})
    


class ContentOrderView(CsrfExemptMixin, JsonRequestResponseMixin, View):
    '''
    Esta vista guarda el nuevo orden de el contenido de cada módulos 
    '''
    def post(self, request):
        for id, order in self.request_json.items():
            Content.objects.filter(
                id=id, module__course__owner=request.user
            ).update(order=order)
        return self.render_json_response({'saved': 'OK'})
    


class CourseListView(TemplateResponseMixin, View):
    '''
    Muestra una lista de cursos, con filtro por subject 
    y estadísticas de cantidad de cursos y módulos.
    '''
    model = Course
    template_name = 'courses/course/list.html'
    
    def get(self, request, subject=None):
        subjects = cache.get('all_subjects')
        if not subjects:
            subjects = Subject.objects.annotate(total_courses=Count('courses'))
            cache.set('all_subjects', subjects)

        # crea una queryset : Lazy peresosas => esto no consulta la db 
        all_courses = Course.objects.annotate(total_modules=Count('modules'))
        
        if subject:
            subject = get_object_or_404(Subject, slug=subject)
            key = f'subject_{subject.id}_courses'
            courses = cache.get(key)
            if not courses:
                courses = all_courses.filter(subject=subject)
                cache.set(key, courses)
        else:
            courses = cache.get('all_courses')
            if not courses:
                courses = all_courses
                cache.set('all_courses', courses)
        
        return self.render_to_response({'subjects': subjects, 'subject': subject, 'courses': courses})
    


class CourseDetailView(DetailView):
    model = Course
    template_name = 'courses/course/detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['enroll_form'] = CourseEnrollForm(
            initial={'course':self.object}
        )
        return context