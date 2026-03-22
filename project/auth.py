from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from flask_security import login_required
from flask_security.utils import login_user, logout_user
from .models import User
from . import db, user_datastore

# Creamos el blueprint con un prefijo /security
auth = Blueprint('auth', __name__, url_prefix='/security')

@auth.route('/login')
def login():
    return render_template('/security/login.html')

@auth.route('/login', methods=['POST'])
def login_post():
    email = request.form.get('email')
    password = request.form.get('password')
    remember = True if request.form.get('remember') else False
    
    user = User.query.filter_by(email=email).first()
    
    # Verificamos datos y si el usuario existe
    if not user or not check_password_hash(user.password, password):
        # LOG: Intento de acceso fallido
        current_app.logger.warning(f'LOGIN FALLIDO: Email: {email} | IP: {request.remote_addr}')
        
        flash('El usuario y/o contraseña son incorrectos')
        return redirect(url_for('auth.login'))
    
    # Creamos una sesion y logueamos al usuario
    login_user(user, remember=remember)
    
    # LOG: Acceso de usuario exitoso
    current_app.logger.info(f'LOGIN EXITOSO: Usuario ID: {user.id} | Email: {user.email}')
    
    return redirect(url_for('main.profile'))

@auth.route('/register')
def register():
    return render_template('/security/register.html')

@auth.route('/register', methods=['POST'])
def register_post():
    email = request.form.get('email')
    name = request.form.get('name')
    password = request.form.get('password')
    
    # Verificamos si existe un usuario con ese email
    user = User.query.filter_by(email=email).first()
    
    if user:
        flash("El correo electronico ya existe")
        return redirect(url_for('auth.register'))
    
    # Creamos un nuevo usuario
    # IMPORTANTE: active=True es necesario para evitar el error 403 Forbidden
    nuevo_usuario = user_datastore.create_user(
        name=name, 
        email=email,
        password=generate_password_hash(password, method='pbkdf2:sha256'),
        active=True
    )
    
    # Asignamos el rol 'end-user' por defecto para que no se quede sin roles
    user_datastore.add_role_to_user(nuevo_usuario, 'end-user')
    
    db.session.commit()
    
    # LOG: Registro de nuevo usuario
    current_app.logger.info(f'REGISTRO EXITOSO: Nuevo usuario: {email} | Nombre: {name}')
    
    return redirect(url_for('auth.login'))

@auth.route('/logout')
def logout():
    # LOG: Cierre de sesión (opcional pero útil para rastrear actividad)
    if hasattr(current_app, 'logger'):
        current_app.logger.info(f'LOGOUT: Usuario finalizó sesión.')
        
    # Cerramos la sesion
    logout_user()
    return redirect(url_for('main.index'))