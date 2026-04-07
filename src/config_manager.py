"""
config_manager.py - Gestor de configuración del sistema RestaurantPOS
Lee y escribe el archivo config.ini con todos los parámetros del sistema.
"""

import configparser
import os
import logging

logger = logging.getLogger(__name__)


class ConfigManager:
    """Administra la configuración del sistema usando archivos .ini"""

    def __init__(self, config_path):
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        self.cargar()

    def cargar(self):
        """Carga la configuración desde archivo, o crea una por defecto"""
        if os.path.exists(self.config_path):
            self.config.read(self.config_path, encoding='utf-8')
            logger.info(f"Configuración cargada desde {self.config_path}")
        else:
            logger.info("Archivo de configuración no encontrado, creando valores por defecto")
            self.crear_default()

    def crear_default(self):
        """Crea un archivo de configuración con valores por defecto"""
        self.config['Servidor'] = {
            'ip': '0.0.0.0',
            'puerto': '8000'
        }
        self.config['Impresora'] = {
            'tipo': 'usb',
            'puerto_com': 'COM3',
            'ip_red': '192.168.1.50',
            'puerto_red': '9100',
            'corte_papel': 'true',
            'abrir_cajon': 'false'
        }
        self.config['Restaurante'] = {
            'nombre': 'Mi Restaurante',
            'telefono': '555-1234',
            'iva': '16'
        }
        self.config['BaseDatos'] = {
            'archivo': 'restaurante.db'
        }
        self.guardar()

    def guardar(self):
        """Guarda la configuración actual en el archivo .ini"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                self.config.write(f)
            logger.info("Configuración guardada correctamente")
        except Exception as e:
            logger.error(f"Error al guardar configuración: {e}")

    def obtener(self, seccion, clave, fallback=''):
        """Obtiene un valor de configuración"""
        return self.config.get(seccion, clave, fallback=fallback)

    def establecer(self, seccion, clave, valor):
        """Establece un valor de configuración y guarda el archivo"""
        if seccion not in self.config:
            self.config[seccion] = {}
        self.config[seccion][clave] = str(valor)
        self.guardar()
