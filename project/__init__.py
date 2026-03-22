# Archivo de configuración para crear la app, iniciar la BD y configurar logs
import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, request
from flask_security import Security, SQLAlchemyUserDatastore, current_user
from flask_admin import Admin
from flask_admin.contrib import sqla
from werkzeug.security import generate_password_hash
from flask_sqlalchemy import SQLAlchemy

# Creamos una instancia de SQLAlchemy
db = SQLAlchemy()

# Importamos modelos y preparamos el Datastore
from .models import User, Role
user_datastore = SQLAlchemyUserDatastore(db, User, Role)

def create_app():
    app = Flask(__name__)

    # --- CONFIGURACIÓN DE LOGS ---
    # Se genera el archivo 'app_events.log' en la raíz del proyecto
    file_handler = RotatingFileHandler('app_events.log', maxBytes=1024 * 1024, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)

    # Log: Inicio de la aplicación
    app.logger.info('>>> LA APLICACIÓN HA INICIADO CORRECTAMENTE <<<')

    # Configuración de Flask y SQLAlchemy
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.urandom(24)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:1234@localhost/flasksecurity'
    
    # Configuración de Seguridad
    app.config['SECURITY_PASSWORD_HASH'] = 'pbkdf2_sha512'
    app.config['SECURITY_PASSWORD_SALT'] = 'thisissecretsalt'
    app.config['SECURITY_LOGIN_WITHOUT_CONFIRMATION'] = True

    # Inicialización de Flask-Security
    security = Security(app, user_datastore)

    # Inicializamos la BD
    db.init_app(app)

    with app.app_context():
        @app.before_request
        def create_all():
            app.before_request_funcs[None].remove(create_all)
            db.create_all()

            # Crear Roles si no existen
            user_datastore.find_or_create_role(name='admin', description='Administrator')
            user_datastore.find_or_create_role(name='end-user', description='End user')

            # Usuarios de prueba con active=True para evitar Error 403
            encrypted_password = generate_password_hash('password', method='pbkdf2:sha256')

            if not user_datastore.find_user(email='juan@example.com'):
                user_datastore.create_user(name='Juan', email='juan@example.com', password=encrypted_password, active=True)
            if not user_datastore.find_user(email='admin@example.com'):
                user_datastore.create_user(name='Ismael', email='admin@example.com', password=encrypted_password, active=True)

            db.session.commit()

            # Asignación de roles iniciales
            user_datastore.add_role_to_user(user_datastore.find_user(email='juan@example.com'), 'end-user')
            user_datastore.add_role_to_user(user_datastore.find_user(email='admin@example.com'), 'admin')
            db.session.commit()

    # --- REGISTRO DE EVENTOS DE ACCESO (REEMPLAZO DE SIGNALS) ---
    @app.before_request
    def log_unauthorized_access():
        # Registra si alguien no logueado intenta entrar a perfil o si un 403 ocurre
        if request.endpoint == 'main.profile' and not current_user.is_authenticated:
            app.logger.warning(f'ACCESO DENEGADO: Intento de entrada a /profile sin sesión desde IP: {request.remote_addr}')

    # --- MANEJO DE ERRORES GLOBALES ---
    @app.errorhandler(404)
    def page_not_found(e):
        app.logger.error(f'ERROR 404: Ruta no encontrada: {request.url} | IP: {request.remote_addr}')
        return "Página no encontrada", 404

    @app.errorhandler(500)
    def server_error(e):
        app.logger.error(f'ERROR 500: Error interno en: {request.url} | Error: {str(e)}')
        return "Error interno del servidor", 500

    # Registro de Blueprints
    from .auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint)

    from .main import main as main_blueprint
    app.register_blueprint(main_blueprint)

    return app