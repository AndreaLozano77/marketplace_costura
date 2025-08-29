from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class Valoracion(models.Model):
    """
    Valoraciones y reseñas de los servicios
    """
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Relaciones
    pedido = models.OneToOneField(
        'pedidos.Pedido',
        on_delete=models.CASCADE,
        related_name='valoracion'
    )
    
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='valoraciones_realizadas'
    )
    
    proveedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='valoraciones_recibidas'
    )
    
    servicio = models.ForeignKey(
        'productos.ServiciosCostura',
        on_delete=models.CASCADE,
        related_name='valoraciones'
    )
    
    # Calificaciones (1-5 estrellas)
    calificacion_general = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Calificación general del 1 al 5'
    )
    
    calificacion_calidad = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Calificación de la calidad del trabajo'
    )
    
    calificacion_tiempo = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Calificación del cumplimiento de tiempos'
    )
    
    calificacion_comunicacion = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Calificación de la comunicación'
    )
    
    calificacion_precio = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Calificación de la relación calidad-precio'
    )
    
    # Reseña escrita
    titulo = models.CharField(
        max_length=200,
        blank=True,
        help_text='Título de la reseña'
    )
    
    comentario = models.TextField(
        help_text='Comentario detallado sobre el servicio'
    )
    
    # Recomendación
    recomendaria = models.BooleanField(
        default=True,
        help_text='¿Recomendaría este servicio?'
    )
    
    # Estado y moderación
    aprobada = models.BooleanField(default=True)
    reportada = models.BooleanField(default=False)
    motivo_reporte = models.TextField(blank=True)
    
    # Respuesta del proveedor
    respuesta_proveedor = models.TextField(
        blank=True,
        help_text='Respuesta del proveedor a la valoración'
    )
    
    fecha_respuesta = models.DateTimeField(blank=True, null=True)
    
    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Valoración'
        verbose_name_plural = 'Valoraciones'
        db_table = 'valoraciones'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Valoración de {self.cliente.get_full_name()} - {self.calificacion_general}★"
    
    @property
    def calificacion_promedio(self):
        """Calcula el promedio de todas las calificaciones"""
        return (
            self.calificacion_general +
            self.calificacion_calidad +
            self.calificacion_tiempo +
            self.calificacion_comunicacion +
            self.calificacion_precio
        ) / 5
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Actualizar las estadísticas del proveedor y el servicio
        self.actualizar_estadisticas()
    
    def actualizar_estadisticas(self):
            """Actualiza las estadísticas de calificación del proveedor y el servicio"""
            # Actualizar estadísticas del servicio
            valoraciones_servicio = Valoracion.objects.filter(
                servicio=self.servicio,
                aprobada=True
            )
            
            if valoraciones_servicio.exists():
                promedio_servicio = sum(v.calificacion_general for v in valoraciones_servicio) / valoraciones_servicio.count()
                self.servicio.calificacion_promedio = round(promedio_servicio, 2)
                self.servicio.save(update_fields=['calificacion_promedio'])
            
            # Actualizar estadísticas del perfil del proveedor
            if hasattr(self.proveedor, 'perfil_proveedor'):
                valoraciones_proveedor = Valoracion.objects.filter(
                    proveedor=self.proveedor,
                    aprobada=True
                )
                
                if valoraciones_proveedor.exists():
                    promedio_proveedor = sum(v.calificacion_general for v in valoraciones_proveedor) / valoraciones_proveedor.count()
                    self.proveedor.perfil_proveedor.save(update_fields=['calificacion_promedio'])

class ImagenValoracion(models.Model):
    """
    Imágenes adjuntas a las valoraciones
    """
    valoracion = models.ForeignKey(
        Valoracion,
        on_delete=models.CASCADE,
        related_name='imagenes'
    )
    
    imagen = models.ImageField(
        upload_to='valoraciones/',
        help_text='Imagen del resultado del trabajo'
    )
    
    descripcion = models.CharField(max_length=200, blank=True)
    
    fecha_subida = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Imagen de Valoración'
        verbose_name_plural = 'Imágenes de Valoraciones'
        db_table = 'imagenes_valoraciones'
        ordering = ['fecha_subida']
    
    def __str__(self):
        return f"Imagen de valoración {self.valoracion.id}"


class ReporteValoracion(models.Model):
    """
    Reportes de valoraciones inapropiadas
    """
    MOTIVO_CHOICES = [
        ('spam', 'Spam'),
        ('lenguaje_ofensivo', 'Lenguaje Ofensivo'),
        ('informacion_falsa', 'Información Falsa'),
        ('fuera_de_contexto', 'Fuera de Contexto'),
        ('otro', 'Otro'),
    ]
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('revisado', 'Revisado'),
        ('aceptado', 'Aceptado'),
        ('rechazado', 'Rechazado'),
    ]
    
    valoracion = models.ForeignKey(
        Valoracion,
        on_delete=models.CASCADE,
        related_name='reportes'
    )
    
    usuario_reporta = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reportes_realizados'
    )
    
    motivo = models.CharField(
        max_length=20,
        choices=MOTIVO_CHOICES
    )
    
    descripcion = models.TextField(
        help_text='Descripción detallada del reporte'
    )
    
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='pendiente'
    )
    
    # Moderación
    revisado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='reportes_revisados'
    )
    
    fecha_revision = models.DateTimeField(blank=True, null=True)
    notas_moderacion = models.TextField(blank=True)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Reporte de Valoración'
        verbose_name_plural = 'Reportes de Valoraciones'
        db_table = 'reportes_valoraciones'
        ordering = ['-fecha_creacion']
        unique_together = ['valoracion', 'usuario_reporta']
    
    def __str__(self):
        return f"Reporte: {self.motivo} - Valoración {self.valoracion.id}"


class EstadisticasProveedor(models.Model):
    """
    Estadísticas consolidadas del proveedor
    """
    proveedor = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='estadisticas'
    )
    
    # Estadísticas de valoraciones
    total_valoraciones = models.PositiveIntegerField(default=0)
    calificacion_promedio = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    promedio_calidad = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    promedio_tiempo = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    promedio_comunicacion = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    promedio_precio = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    # Distribución de calificaciones
    valoraciones_5_estrellas = models.PositiveIntegerField(default=0)
    valoraciones_4_estrellas = models.PositiveIntegerField(default=0)
    valoraciones_3_estrellas = models.PositiveIntegerField(default=0)
    valoraciones_2_estrellas = models.PositiveIntegerField(default=0)
    valoraciones_1_estrella = models.PositiveIntegerField(default=0)
    
    # Estadísticas de pedidos
    pedidos_completados = models.PositiveIntegerField(default=0)
    pedidos_cancelados = models.PositiveIntegerField(default=0)
    tasa_completitud = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text='Porcentaje de pedidos completados exitosamente'
    )
    
    # Recomendaciones
    total_recomendaciones = models.PositiveIntegerField(default=0)
    porcentaje_recomendacion = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00
    )
    
    # Fechas
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Estadísticas del Proveedor'
        verbose_name_plural = 'Estadísticas del Proveedor'
        db_table = 'estadisticas_proveedor'
    
    def __str__(self):
        return f"Estadísticas de {self.proveedor.get_full_name()}"
    
    def actualizar_estadisticas(self):
        """Actualiza todas las estadísticas del proveedor"""
        from django.db.models import Avg, Count, Q
        
        valoraciones = Valoracion.objects.filter(
            proveedor=self.proveedor,
            aprobada=True
        )
        
        if valoraciones.exists():
            # Estadísticas generales
            self.total_valoraciones = valoraciones.count()
            
            # Promedios
            promedios = valoraciones.aggregate(
                calificacion=Avg('calificacion_general'),
                calidad=Avg('calificacion_calidad'),
                tiempo=Avg('calificacion_tiempo'),
                comunicacion=Avg('calificacion_comunicacion'),
                precio=Avg('calificacion_precio'),
            )
            
            self.calificacion_promedio = round(promedios['calificacion'] or 0, 2)
            self.promedio_calidad = round(promedios['calidad'] or 0, 2)
            self.promedio_tiempo = round(promedios['tiempo'] or 0, 2)
            self.promedio_comunicacion = round(promedios['comunicacion'] or 0, 2)
            self.promedio_precio = round(promedios['precio'] or 0, 2)
            
            # Distribución de calificaciones
            self.valoraciones_5_estrellas = valoraciones.filter(calificacion_general=5).count()
            self.valoraciones_4_estrellas = valoraciones.filter(calificacion_general=4).count()
            self.valoraciones_3_estrellas = valoraciones.filter(calificacion_general=3).count()
            self.valoraciones_2_estrellas = valoraciones.filter(calificacion_general=2).count()
            self.valoraciones_1_estrella = valoraciones.filter(calificacion_general=1).count()
            
            # Recomendaciones
            self.total_recomendaciones = valoraciones.filter(recomendaria=True).count()
            self.porcentaje_recomendacion = round(
                (self.total_recomendaciones / self.total_valoraciones) * 100, 2
            )
        
        # Estadísticas de pedidos
        from apps.pedidos.models import Pedido
        pedidos = Pedido.objects.filter(proveedor=self.proveedor)
        
        self.pedidos_completados = pedidos.filter(estado='completado').count()
        self.pedidos_cancelados = pedidos.filter(estado='cancelado').count()
        
        total_pedidos = pedidos.count()
        if total_pedidos > 0:
            self.tasa_completitud = round(
                (self.pedidos_completados / total_pedidos) * 100, 2
            )
        
        self.save()    