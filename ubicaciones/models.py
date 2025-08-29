from django.db import models
# from django.contrib.gis.geos import Point
from django.conf import settings


class Departamento(models.Model):
    """
    Departamentos de Colombia
    """
    codigo = models.CharField(max_length=2, unique=True)
    nombre = models.CharField(max_length=100)
    
    class Meta:
        verbose_name = 'Departamento'
        verbose_name_plural = 'Departamentos'
        db_table = 'departamentos'
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre


class Ciudad(models.Model):
    """
    Ciudades de Colombia
    """
    codigo = models.CharField(max_length=5, unique=True)
    nombre = models.CharField(max_length=100)
    departamento = models.ForeignKey(
        Departamento,
        on_delete=models.CASCADE,
        related_name='ciudades'
    )
    
    # Coordenadas del centro de la ciudad
    # ubicacion = models.PointField(blank=True, null=True)
    latitud = models.FloatField(null=True, blank=True)
    longitud = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name = 'Ciudad'
        verbose_name_plural = 'Ciudades'
        db_table = 'ciudades'
        ordering = ['nombre']
    
    def __str__(self):
        return f"{self.nombre}, {self.departamento.nombre}"


class Direccion(models.Model):
    """
    Direcciones específicas de usuarios y servicios
    """
    TIPO_DIRECCION_CHOICES = [
        ('casa', 'Casa'),
        ('trabajo', 'Trabajo'),
        ('taller', 'Taller'),
        ('otro', 'Otro'),
    ]
    
    # Propietario de la dirección
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='direcciones'
    )
    
    # Información básica
    nombre = models.CharField(
        max_length=100,
        help_text='Nombre descriptivo de la dirección (ej: Casa, Taller)'
    )
    
    tipo = models.CharField(
        max_length=10,
        choices=TIPO_DIRECCION_CHOICES,
        default='casa'
    )
    
    # Dirección detallada
    direccion_linea1 = models.CharField(
        max_length=255,
        help_text='Dirección principal (calle, carrera, número)'
    )
    
    direccion_linea2 = models.CharField(
        max_length=255,
        blank=True,
        help_text='Información adicional (apartamento, oficina, etc.)'
    )
    
    # Ubicación geográfica
    ciudad = models.ForeignKey(
        Ciudad,
        on_delete=models.PROTECT,
        related_name='direcciones'
    )
    
    codigo_postal = models.CharField(
        max_length=10,
        blank=True
    )
    
    # Coordenadas exactas usando PostGIS
    # ubicacion = models.PointField(
    #     help_text='Coordenadas GPS de la dirección'
    # )
    
    # Referencias adicionales
    referencias = models.TextField(
        blank=True,
        help_text='Referencias para encontrar la dirección'
    )
    
    # Configuración
    direccion_principal = models.BooleanField(
        default=False,
        help_text='Marcar como dirección principal'
    )
    
    activa = models.BooleanField(default=True)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Dirección'
        verbose_name_plural = 'Direcciones'
        db_table = 'direcciones'
        ordering = ['-direccion_principal', 'nombre']
    
    def __str__(self):
        return f"{self.nombre} - {self.usuario.get_full_name()}"
    
    def save(self, *args, **kwargs):
        # Si esta dirección se marca como principal, desmarcar las demás
        if self.direccion_principal:
            Direccion.objects.filter(
                usuario=self.usuario,
                direccion_principal=True
            ).exclude(pk=self.pk).update(direccion_principal=False)
        
        super().save(*args, **kwargs)
    
    @property
    def direccion_completa(self):
        """Devuelve la dirección completa en formato texto"""
        direccion = self.direccion_linea1
        if self.direccion_linea2:
            direccion += f", {self.direccion_linea2}"
        direccion += f", {self.ciudad.nombre}, {self.ciudad.departamento.nombre}"
        if self.codigo_postal:
            direccion += f" {self.codigo_postal}"
        return direccion
    
    def distancia_a(self, punto):
        """
        Calcula la distancia a otro punto en metros
        punto puede ser otra Direccion o un Point de PostGIS
        """
        if isinstance(punto, Direccion):
            punto = punto.ubicacion
        
        return self.ubicacion.distance(punto) * 111320  # Conversión a metros


class ZonaCobertura(models.Model):
    """
    Zonas de cobertura de los proveedores de servicios
    """
    proveedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='zonas_cobertura'
    )
    
    nombre = models.CharField(
        max_length=100,
        help_text='Nombre de la zona de cobertura'
    )
    
    # Área de cobertura (polígono)
    # area = models.PolygonField(
    #     help_text='Área geográfica de cobertura'
    # )

    coordenadas_area = models.TextField(
        null=True,
        blank=True,
        help_text="Coordenadas del área en formato JSON"
    )

    
    # O radio de cobertura (círculo desde un punto)
    # centro = models.PointField(
    #     blank=True,
    #     null=True,
    #     help_text='Centro del área de cobertura circular'
    # )
    
    radio_km = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text='Radio de cobertura en kilómetros'
    )
    
    # Configuración de servicio
    servicio_domicilio = models.BooleanField(default=True)
    costo_adicional = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00,
        help_text='Costo adicional por trabajar en esta zona'
    )
    
    activa = models.BooleanField(default=True)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Zona de Cobertura'
        verbose_name_plural = 'Zonas de Cobertura'
        db_table = 'zonas_cobertura'
    
    def __str__(self):
        return f"{self.nombre} - {self.proveedor.get_full_name()}"
    
    def cubre_direccion(self, direccion):
        """
        Verifica si esta zona cubre una dirección específica
        """
        if self.area:
            return self.area.contains(direccion.ubicacion)
        elif self.centro and self.radio_km:
            distancia_m = self.centro.distance(direccion.ubicacion) * 111320
            return distancia_m <= (self.radio_km * 1000)
        return False