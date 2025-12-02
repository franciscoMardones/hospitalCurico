class CoreIARouter:
    """
    Envía:
      - app 'core'  -> DB 'simulada' (hospital_curico)
      - app 'ia' y apps de Django -> DB 'default' (hospital_ia)
    Controla migraciones: solo 'ia' migra en 'default'; 'core' no migra.
    """

    core_app_label = 'core'
    ia_app_label = 'ia'

    def db_for_read(self, model, **hints):
        if model._meta.app_label == self.core_app_label:
            return 'simulada'
        return 'default'

    def db_for_write(self, model, **hints):
        if model._meta.app_label == self.core_app_label:
            return 'simulada'
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        # permitir relaciones dentro de la misma DB
        db_list = ('default', 'simulada')
        if obj1._state.db in db_list and obj2._state.db in db_list:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        # 'ia' migra en default; 'core' nunca migra
        if app_label == self.core_app_label:
            return False  # core: managed=False, sin migraciones
        if app_label == self.ia_app_label:
            return db == 'default'
        # apps de Django migran solo en default
        django_apps = {
            'admin', 'auth', 'contenttypes', 'sessions', 'messages', 'staticfiles'
        }
        if app_label in django_apps:
            return db == 'default'
        # por defecto, todo a default
        return db == 'default'
