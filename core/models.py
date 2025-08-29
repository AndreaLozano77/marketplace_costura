from django.db import models
from django.conf import settings
import uuid


class ConfiguracionSitio(models.Model):
    """
    Configuraciones generales del sitio
    """
    clave = models.CharField(max_length=100, unique=True)
    valor = models.TextField()
    descripcion = models.TextField(blank=True)
    
    # Configuración
    tipo_dato = models.CharField(
        max_length=20,
        choices=[
            ('texto', 'Texto'),
            ('numero', 'Número'),
            ('booleano', 'Booleano'),
            ('json', 'JSON'),
            ('url', 'URL'),
            ('email', 'Email'),
        ],
        default='texto'
    )
    
    activa = models.BooleanField(default=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Configuración del Sitio'
        verbose_name_plural = 'Configuraciones del Sitio'
        db_table = 'configuracion_sitio'
        ordering = ['clave']
    
    def __str__(self):
        return f"{self.clave}: {self.valor[:50]}"


class Mensaje(models.Model):
    """
    Sistema de mensajería entre usuarios
    """
    ESTADO_CHOICES = [
        ('enviado', 'Enviado'),
        ('entregado', 'Entregado'),
        ('leido', 'Leído'),
    ]
    
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Participantes
    remitente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mensajes_enviados'
    )
    
    destinatario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mensajes_recibidos'
    )
    
    # Contenido
    asunto = models.CharField(max_length=200, blank=True)
    mensaje = models.TextField()
    
    # Relaciones opcionales
    pedido_relacionado = models.ForeignKey(
        'pedidos.Pedido',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='mensajes'
    )
    
    # Estado
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='enviado'
    )
    
    # Archivos adjuntos
    archivo_adjunto = models.FileField(
        upload_to='mensajes/',
        blank=True,
        null=True
    )
    
    # Control de mensajes
    mensaje_padre = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='respuestas'
    )
    
    # Fechas
    fecha_envio = models.DateTimeField(auto_now_add=True)
    fecha_lectura = models.DateTimeField(blank=True, null=True)
    
    # Flags de control
    eliminado_remitente = models.BooleanField(default=False)
    eliminado_destinatario = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'Mensaje'
        verbose_name_plural = 'Mensajes'
        db_table = 'mensajes'
        ordering = ['-fecha_envio']
    
    def __str__(self):
        return f"De {self.remitente.get_full_name()} para {self.destinatario.get_full_name()}"
    
    def marcar_como_leido(self):
        """Marca el mensaje como leído"""
        from django.utils import timezone
        
        if self.estado != 'leido':
            self.estado = 'leido'
            self.fecha_lectura = timezone.now()
            self.save(update_fields=['estado', 'fecha_lectura'])
    
    @property
    def esta_leido(self):
        return self.estado == 'leido'


class Conversacion(models.Model):
    """
    Conversaciones entre usuarios
    """
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Participantes
    participante1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversaciones_como_p1'
    )
    
    participante2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversaciones_como_p2'
    )
    
    # Información de la conversación
    ultimo_mensaje = models.ForeignKey(
        Mensaje,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='conversacion_activa'
    )
    
    # Control de estado para cada participante
    archivada_p1 = models.BooleanField(default=False)
    archivada_p2 = models.BooleanField(default=False)
    
    bloqueada_p1 = models.BooleanField(default=False)
    bloqueada_p2 = models.BooleanField(default=False)
    
    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_ultimo_mensaje = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name = 'Conversación'
        verbose_name_plural = 'Conversaciones'
        db_table = 'conversaciones'
        ordering = ['-fecha_ultimo_mensaje']
        unique_together = ['participante1', 'participante2']
    
    def __str__(self):
        return f"Conversación: {self.participante1.get_full_name()} - {self.participante2.get_full_name()}"
    
    def obtener_mensajes(self):
        """Obtiene todos los mensajes de la conversación"""
        return Mensaje.objects.filter(
            models.Q(
                remitente=self.participante1,
                destinatario=self.participante2
            ) | models.Q(
                remitente=self.participante2,
                destinatario=self.participante1
            )
        ).order_by('fecha_envio')
    
    def contar_no_leidos(self, usuario):
        """Cuenta los mensajes no leídos para un usuario específico"""
        return self.obtener_mensajes().filter(
            destinatario=usuario,
            estado__in=['enviado', 'entregado']
        ).count()


class LogActividad(models.Model):
    """
    Log de actividades importantes del sistema
    """
    TIPO_ACTIVIDAD_CHOICES = [
        ('login', 'Inicio de Sesión'),
        ('logout', 'Cierre de Sesión'),
        ('registro', 'Registro de Usuario'),
        ('pedido_creado', 'Pedido Creado'),
        ('pedido_completado', 'Pedido Completado'),
        ('pago_procesado', 'Pago Procesado'),
        ('valoracion_creada', 'Valoración Creada'),
        ('perfil_actualizado', 'Perfil Actualizado'),
        ('servicio_creado', 'Servicio Creado'),
        ('error_sistema', 'Error del Sistema'),
    ]
    
    # Usuario relacionado (puede ser null para eventos del sistema)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='actividades'
    )
    
    # Información de la actividad
    tipo = models.CharField(
        max_length=20,
        choices=TIPO_ACTIVIDAD_CHOICES
    )
    
    descripcion = models.TextField()
    
    # Información técnica
    direccion_ip = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    
    # Datos adicionales
    datos_extra = models.JSONField(
        default=dict,
        blank=True,
        help_text='Datos adicionales sobre la actividad'
    )
    
    # Relaciones opcionales
    pedido_relacionado = models.ForeignKey(
        'pedidos.Pedido',
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    
    transaccion_relacionada = models.ForeignKey(
        'pagos.Transaccion',
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    
    fecha_actividad = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Log de Actividad'
        verbose_name_plural = 'Logs de Actividad'
        db_table = 'log_actividades'
        ordering = ['-fecha_actividad']
    
    def __str__(self):
        usuario_str = self.usuario.get_full_name() if self.usuario else 'Sistema'
        return f"{usuario_str} - {self.get_tipo_display()}"
    
class FAQ(models.Model):
    """
    Preguntas frecuentes
    """
    CATEGORIA_CHOICES = [
        ('general', 'General'),
        ('pedidos', 'Pedidos'),
        ('pagos', 'Pagos'),
        ('proveedor', 'Para Proveedores'),
        ('clientes', 'Para Clientes'),
        ('tecnico', 'Técnico'),
    ]
    
    categoria = models.CharField(
        max_length=15,
        choices=CATEGORIA_CHOICES,
        default='general'
    )
    
    pregunta = models.CharField(max_length=300)
    respuesta = models.TextField()
    
    # Configuración
    activa = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0)
    
    # Estadísticas
    veces_vista = models.PositiveIntegerField(default=0)
    util_si = models.PositiveIntegerField(default=0)
    util_no = models.PositiveIntegerField(default=0)
    
    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'
        db_table = 'faqs'
        ordering = ['categoria', 'orden', 'pregunta']
    
    def __str__(self):
        return f"{self.get_categoria_display()}: {self.pregunta[:50]}"
    
    def incrementar_vistas(self):
        """Incrementa el contador de vistas"""
        self.veces_vista += 1
        self.save(update_fields=['veces_vista'])
    
    @property
    def porcentaje_utilidad(self):
        """Calcula el porcentaje de utilidad de la FAQ"""
        total = self.util_si + self.util_no
        if total == 0:
            return 0
        return round((self.util_si / total) * 100, 2)


class ReporteBug(models.Model):
    """
    Reportes de errores y problemas técnicos
    """
    PRIORIDAD_CHOICES = [
        ('baja', 'Baja'),
        ('media', 'Media'),
        ('alta', 'Alta'),
        ('critica', 'Crítica'),
    ]
    
    ESTADO_CHOICES = [
        ('abierto', 'Abierto'),
        ('en_progreso', 'En Progreso'),
        ('resuelto', 'Resuelto'),
        ('cerrado', 'Cerrado'),
        ('duplicado', 'Duplicado'),
    ]
    
    TIPO_CHOICES = [
        ('bug', 'Error/Bug'),
        ('mejora', 'Mejora'),
        ('feature', 'Nueva Funcionalidad'),
        ('performance', 'Rendimiento'),
        ('seguridad', 'Seguridad'),
    ]
    
    # Usuario que reporta
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reportes_bugs'
    )
    
    # Información del reporte
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    pasos_reproducir = models.TextField(
        blank=True,
        help_text='Pasos para reproducir el problema'
    )
    
    # Clasificación
    tipo = models.CharField(
        max_length=12,
        choices=TIPO_CHOICES,
        default='bug'
    )
    
    prioridad = models.CharField(
        max_length=8,
        choices=PRIORIDAD_CHOICES,
        default='media'
    )
    
    estado = models.CharField(
        max_length=12,
        choices=ESTADO_CHOICES,
        default='abierto'
    )
    
    # Información técnica
    url_problema = models.URLField(blank=True)
    navegador = models.CharField(max_length=100, blank=True)
    dispositivo = models.CharField(max_length=100, blank=True)
    sistema_operativo = models.CharField(max_length=100, blank=True)
    
    # Archivos adjuntos
    captura_pantalla = models.ImageField(
        upload_to='reportes/',
        blank=True,
        null=True
    )
    
    archivo_log = models.FileField(
        upload_to='reportes/',
        blank=True,
        null=True
    )
    
    # Asignación
    asignado_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='bugs_asignados'
    )
    
    # Fechas
    fecha_reporte = models.DateTimeField(auto_now_add=True)
    fecha_asignacion = models.DateTimeField(blank=True, null=True)
    fecha_resolucion = models.DateTimeField(blank=True, null=True)
    
    # Resolución
    solucion = models.TextField(blank=True)
    version_solucion = models.CharField(max_length=20, blank=True)
    
    class Meta:
        verbose_name = 'Reporte de Bug'
        verbose_name_plural = 'Reportes de Bugs'
        db_table = 'reportes_bugs'
        ordering = ['-fecha_reporte']
    
    def __str__(self):
        return f"{self.titulo} - {self.get_estado_display()}"


class Banner(models.Model):
    """
    Banners y anuncios del sitio
    """
    TIPO_CHOICES = [
        ('informativo', 'Informativo'),
        ('promocional', 'Promocional'),
        ('urgente', 'Urgente'),
        ('mantenimiento', 'Mantenimiento'),
    ]
    
    UBICACION_CHOICES = [
        ('header', 'Header'),
        ('sidebar', 'Sidebar'),
        ('footer', 'Footer'),
        ('modal', 'Modal'),
        ('pagina_inicio', 'Página de Inicio'),
    ]
    
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField()
    tipo = models.CharField(
        max_length=15,
        choices=TIPO_CHOICES,
        default='informativo'
    )
    
    # Ubicación y diseño
    ubicacion = models.CharField(
        max_length=15,
        choices=UBICACION_CHOICES,
        default='header'
    )
    
    color_fondo = models.CharField(
        max_length=7,
        default='#007bff',
        help_text='Color de fondo en hexadecimal'
    )
    
    color_texto = models.CharField(
        max_length=7,
        default='#ffffff',
        help_text='Color del texto en hexadecimal'
    )
    
    # Configuración
    activo = models.BooleanField(default=True)
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField(blank=True, null=True)
    
    # Target de usuarios
    solo_usuarios_logueados = models.BooleanField(default=False)
    solo_proveedores = models.BooleanField(default=False)
    solo_clientes = models.BooleanField(default=False)
    
    # Enlaces
    url_accion = models.URLField(blank=True)
    texto_boton = models.CharField(max_length=50, blank=True)
    
    # Control
    dismissible = models.BooleanField(
        default=True,
        help_text='¿Se puede cerrar el banner?'
    )
    
    orden = models.PositiveIntegerField(default=0)
    
    # Estadísticas
    veces_mostrado = models.PositiveIntegerField(default=0)
    veces_clickeado = models.PositiveIntegerField(default=0)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Banner'
        verbose_name_plural = 'Banners'
        db_table = 'banners'
        ordering = ['orden', '-fecha_creacion']
    
    def __str__(self):
        return f"{self.titulo} - {self.get_ubicacion_display()}"
    
    @property
    def esta_activo(self):
        """Verifica si el banner está activo según las fechas"""
        from django.utils import timezone
        now = timezone.now()
        
        if not self.activo:
            return False
        
        if self.fecha_inicio > now:
            return False
        
        if self.fecha_fin and self.fecha_fin < now:
            return False
        
        return True