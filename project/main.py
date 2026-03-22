from flask import Blueprint, render_template
from flask_login import login_required, current_user # Usamos flask_login directamente
from . import db

main = Blueprint('main', __name__)

@main.route('/')
def index():
    return render_template('index.html')

@main.route('/profile')
@login_required # Esto es más permisivo que el de flask_security
def profile():
    # El log de acceso exitoso al perfil
    from flask import current_app
    current_app.logger.info(f'PERFIL ACCEDIDO: Usuario {current_user.email} entró a su perfil.')
    
    return render_template('profile.html', name=current_user.name)