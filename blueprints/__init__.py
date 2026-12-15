# -*- coding: utf-8 -*-
from blueprints.core_bp import core_bp
from blueprints.auth_bp import auth_bp
from blueprints.orders_bp import orders_bp
from blueprints.catalog_bp import catalog_bp
from blueprints.admin_bp import admin_bp
from blueprints.desk_bp import desk_bp


def register_all_blueprints(app):
    app.register_blueprint(core_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(desk_bp)
