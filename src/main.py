"""
main.py - Punto de entrada del sistema RestaurantPOS
Inicializa todos los componentes: configuración, base de datos, impresora,
servidor web (en hilo separado) e interfaz gráfica Tkinter (hilo principal).
"""

import sys
import os
import threading
import logging
import socket
import tkinter as tk
from datetime import datetime

# Asegurar que el directorio src/ esté en el path de Python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), 'data')
sys.path.insert(0, BASE_DIR)

# Crear directorio de datos si no existe
os.makedirs(DATA_DIR, exist_ok=True)

# Configurar logging (archivo + consola)
log_path = os.path.join(DATA_DIR, 'errores.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(log_path, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Importar módulos del sistema
from database import Database
from config_manager import ConfigManager
from impresora import Impresora
from servidor_web import crear_app
from ui.ventana_principal import VentanaPrincipal


def obtener_ip_local():
    """Detecta automáticamente la IP local de la PC en la red WiFi"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Conectar a DNS público para determinar la interfaz de red activa
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def iniciar_servidor(app, host, port):
    """Inicia el servidor FastAPI con uvicorn en un hilo separado"""
    import uvicorn
    try:
        config = uvicorn.Config(app, host=host, port=port, log_level="warning")
        server = uvicorn.Server(config)
        server.run()
    except Exception as e:
        logger.error(f"Error al iniciar servidor web: {e}")


def main():
    """Función principal: inicializa todos los componentes y arranca la aplicación"""
    logger.info("=" * 50)
    logger.info("Iniciando RestaurantPOS v1.0")
    logger.info(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 50)

    # 1. Cargar configuración
    config_path = os.path.join(DATA_DIR, 'config.ini')
    config = ConfigManager(config_path)
    logger.info("Configuración cargada")

    # 2. Inicializar base de datos
    db_filename = config.obtener('BaseDatos', 'archivo', 'restaurante.db')
    db_path = os.path.join(DATA_DIR, db_filename)
    db = Database(db_path)
    logger.info("Base de datos inicializada")

    # 3. Inicializar impresora
    impresora_ctrl = Impresora(config)
    impresora_ctrl.conectar()

    # 4. Crear aplicación FastAPI
    app = crear_app(db, impresora_ctrl, config)

    # 5. Iniciar servidor web en hilo separado (daemon para que se cierre con la app)
    host = config.obtener('Servidor', 'ip', '0.0.0.0')
    port = int(config.obtener('Servidor', 'puerto', '8000'))

    servidor_thread = threading.Thread(
        target=iniciar_servidor,
        args=(app, host, port),
        daemon=True
    )
    servidor_thread.start()

    ip_local = obtener_ip_local()
    logger.info(f"Servidor web iniciado en http://{ip_local}:{port}")

    # 6. Crear y mostrar interfaz gráfica Tkinter
    root = tk.Tk()

    # Intentar cargar ícono personalizado
    icono_path = os.path.join(os.path.dirname(BASE_DIR), 'assets', 'icono.ico')
    if os.path.exists(icono_path):
        try:
            root.iconbitmap(icono_path)
        except Exception:
            pass

    ventana = VentanaPrincipal(root, db, config, impresora_ctrl)

    # Manejar cierre limpio de la aplicación
    def al_cerrar():
        logger.info("Cerrando aplicación...")
        try:
            impresora_ctrl.desconectar()
            db.cerrar()
        except Exception as e:
            logger.error(f"Error durante el cierre: {e}")
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", al_cerrar)

    logger.info("Interfaz gráfica iniciada - Sistema listo")
    root.mainloop()

    logger.info("RestaurantPOS cerrado correctamente")


if __name__ == "__main__":
    main()
