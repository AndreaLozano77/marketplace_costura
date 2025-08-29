import django
django.setup()
from django.apps import apps

print('=== TODAS LAS APPS REGISTRADAS ===')
for app in apps.get_app_configs():
    print(f'{app.name} -> {app.path}')

print('=== BUSCANDO USUARIOS ===')
usuario_apps = [a for a in apps.get_app_configs() if 'usuario' in a.name.lower()]

if usuario_apps:
    for app in usuario_apps:
        print(f'ENCONTRADA: {app.name}')
else:
    print('NO se encontraron apps de usuario')