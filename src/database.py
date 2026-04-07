"""
database.py - Módulo de manejo de base de datos SQLite
Contiene todas las operaciones CRUD para el sistema RestaurantPOS.
Utiliza check_same_thread=False para acceso desde múltiples hilos (Tkinter + FastAPI).
"""

import sqlite3
import os
import logging
from datetime import date

logger = logging.getLogger(__name__)


class Database:
    """Clase principal para todas las operaciones de base de datos"""

    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.conectar()
        self.crear_tablas()
        self.insertar_datos_iniciales()

    def conectar(self):
        """Establece conexión con la base de datos SQLite"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
            logger.info(f"Conectado a base de datos: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Error al conectar a la base de datos: {e}")
            raise

    def crear_tablas(self):
        """Crea todas las tablas del sistema si no existen"""
        cursor = self.conn.cursor()
        cursor.executescript('''
            -- Tabla de categorías
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE NOT NULL
            );

            -- Tabla de platillos
            CREATE TABLE IF NOT EXISTS platillos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL,
                categoria_id INTEGER,
                disponible BOOLEAN DEFAULT 1,
                FOREIGN KEY (categoria_id) REFERENCES categorias(id)
            );

            -- Tabla de bebidas
            CREATE TABLE IF NOT EXISTS bebidas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL,
                tamanio TEXT,
                disponible BOOLEAN DEFAULT 1
            );

            -- Tabla de extras
            CREATE TABLE IF NOT EXISTS extras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio_extra REAL NOT NULL,
                disponible BOOLEAN DEFAULT 1
            );

            -- Tabla de pedidos (historial)
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha_hora TEXT NOT NULL,
                mesa INTEGER NOT NULL,
                mesero TEXT,
                total REAL NOT NULL,
                estado TEXT DEFAULT 'completado'
            );

            -- Tabla de detalle de pedido
            CREATE TABLE IF NOT EXISTS detalle_pedido (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pedido_id INTEGER,
                producto_nombre TEXT,
                cantidad INTEGER,
                precio_unitario REAL,
                subtotal REAL,
                notas TEXT,
                FOREIGN KEY (pedido_id) REFERENCES pedidos(id)
            );

            -- Tabla de meseros (autenticación simple)
            CREATE TABLE IF NOT EXISTS meseros (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                codigo TEXT UNIQUE NOT NULL
            );

            -- Tabla de mesas
            CREATE TABLE IF NOT EXISTS mesas (
                id INTEGER PRIMARY KEY,
                estado TEXT DEFAULT 'libre'
            );
        ''')
        self.conn.commit()
        logger.info("Tablas creadas/verificadas correctamente")

    def insertar_datos_iniciales(self):
        """Inserta datos de ejemplo al primer inicio del sistema"""
        cursor = self.conn.cursor()

        # Verificar si ya hay datos
        cursor.execute("SELECT COUNT(*) FROM categorias")
        if cursor.fetchone()[0] > 0:
            return

        logger.info("Insertando datos iniciales...")

        # Categorías
        categorias = [
            'Entradas', 'Platos fuertes', 'Postres',
            'Bebidas calientes', 'Bebidas frías'
        ]
        for cat in categorias:
            cursor.execute("INSERT INTO categorias (nombre) VALUES (?)", (cat,))

        # Platillos (asociados a categorías)
        platillos = [
            ('Tacos de pastor', 60.0, 2),
            ('Enchiladas', 85.0, 2),
            ('Quesadillas', 45.0, 1),
            ('Sopes', 55.0, 1),
        ]
        for nombre, precio, cat_id in platillos:
            cursor.execute(
                "INSERT INTO platillos (nombre, precio, categoria_id) VALUES (?, ?, ?)",
                (nombre, precio, cat_id)
            )

        # Bebidas
        bebidas = [
            ('Agua', 15.0, 'mediano'),
            ('Refresco', 25.0, 'mediano'),
            ('Cerveza', 40.0, 'mediano'),
            ('Café', 20.0, 'chico'),
        ]
        for nombre, precio, tamanio in bebidas:
            cursor.execute(
                "INSERT INTO bebidas (nombre, precio, tamanio) VALUES (?, ?, ?)",
                (nombre, precio, tamanio)
            )

        # Extras
        extras_data = [
            ('Queso extra', 10.0),
            ('Guacamole', 25.0),
            ('Crema', 8.0),
            ('Salsa extra', 5.0),
        ]
        for nombre, precio in extras_data:
            cursor.execute(
                "INSERT INTO extras (nombre, precio_extra) VALUES (?, ?)",
                (nombre, precio)
            )

        # Meseros con códigos de 4 dígitos
        meseros = [
            ('Mesero 1', '1111'),
            ('Mesero 2', '2222'),
            ('Mesero 3', '3333'),
        ]
        for nombre, codigo in meseros:
            cursor.execute(
                "INSERT INTO meseros (nombre, codigo) VALUES (?, ?)",
                (nombre, codigo)
            )

        # Mesas del 1 al 20
        for i in range(1, 21):
            cursor.execute("INSERT INTO mesas (id, estado) VALUES (?, 'libre')", (i,))

        self.conn.commit()
        logger.info("Datos iniciales insertados correctamente")

    # =========================================================
    # CRUD CATEGORÍAS
    # =========================================================

    def obtener_categorias(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM categorias ORDER BY nombre")
        return [dict(row) for row in cursor.fetchall()]

    def agregar_categoria(self, nombre):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO categorias (nombre) VALUES (?)", (nombre,))
        self.conn.commit()
        return cursor.lastrowid

    def actualizar_categoria(self, id, nombre):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE categorias SET nombre=? WHERE id=?", (nombre, id))
        self.conn.commit()

    def eliminar_categoria(self, id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM categorias WHERE id=?", (id,))
        self.conn.commit()

    # =========================================================
    # CRUD PLATILLOS
    # =========================================================

    def obtener_platillos(self, categoria_id=None):
        cursor = self.conn.cursor()
        if categoria_id:
            cursor.execute(
                "SELECT p.*, c.nombre as categoria_nombre "
                "FROM platillos p LEFT JOIN categorias c ON p.categoria_id=c.id "
                "WHERE p.categoria_id=? ORDER BY p.nombre",
                (categoria_id,)
            )
        else:
            cursor.execute(
                "SELECT p.*, c.nombre as categoria_nombre "
                "FROM platillos p LEFT JOIN categorias c ON p.categoria_id=c.id "
                "ORDER BY p.nombre"
            )
        return [dict(row) for row in cursor.fetchall()]

    def agregar_platillo(self, nombre, precio, categoria_id, disponible=1):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO platillos (nombre, precio, categoria_id, disponible) VALUES (?, ?, ?, ?)",
            (nombre, precio, categoria_id, disponible)
        )
        self.conn.commit()
        return cursor.lastrowid

    def actualizar_platillo(self, id, nombre, precio, categoria_id, disponible):
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE platillos SET nombre=?, precio=?, categoria_id=?, disponible=? WHERE id=?",
            (nombre, precio, categoria_id, disponible, id)
        )
        self.conn.commit()

    def eliminar_platillo(self, id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM platillos WHERE id=?", (id,))
        self.conn.commit()

    # =========================================================
    # CRUD BEBIDAS
    # =========================================================

    def obtener_bebidas(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM bebidas ORDER BY nombre")
        return [dict(row) for row in cursor.fetchall()]

    def agregar_bebida(self, nombre, precio, tamanio, disponible=1):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO bebidas (nombre, precio, tamanio, disponible) VALUES (?, ?, ?, ?)",
            (nombre, precio, tamanio, disponible)
        )
        self.conn.commit()
        return cursor.lastrowid

    def actualizar_bebida(self, id, nombre, precio, tamanio, disponible):
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE bebidas SET nombre=?, precio=?, tamanio=?, disponible=? WHERE id=?",
            (nombre, precio, tamanio, disponible, id)
        )
        self.conn.commit()

    def eliminar_bebida(self, id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM bebidas WHERE id=?", (id,))
        self.conn.commit()

    # =========================================================
    # CRUD EXTRAS
    # =========================================================

    def obtener_extras(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM extras ORDER BY nombre")
        return [dict(row) for row in cursor.fetchall()]

    def agregar_extra(self, nombre, precio_extra, disponible=1):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO extras (nombre, precio_extra, disponible) VALUES (?, ?, ?)",
            (nombre, precio_extra, disponible)
        )
        self.conn.commit()
        return cursor.lastrowid

    def actualizar_extra(self, id, nombre, precio_extra, disponible):
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE extras SET nombre=?, precio_extra=?, disponible=? WHERE id=?",
            (nombre, precio_extra, disponible, id)
        )
        self.conn.commit()

    def eliminar_extra(self, id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM extras WHERE id=?", (id,))
        self.conn.commit()

    # =========================================================
    # MESAS
    # =========================================================

    def obtener_mesas(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM mesas ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    def actualizar_mesa(self, id, estado):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE mesas SET estado=? WHERE id=?", (estado, id))
        self.conn.commit()

    # =========================================================
    # MESEROS
    # =========================================================

    def verificar_mesero(self, codigo):
        """Verifica un código de mesero y retorna sus datos o None"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM meseros WHERE codigo=?", (codigo,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def obtener_meseros(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM meseros ORDER BY nombre")
        return [dict(row) for row in cursor.fetchall()]

    # =========================================================
    # PEDIDOS
    # =========================================================

    def crear_pedido(self, fecha_hora, mesa, mesero, total, estado='completado'):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO pedidos (fecha_hora, mesa, mesero, total, estado) VALUES (?, ?, ?, ?, ?)",
            (fecha_hora, mesa, mesero, total, estado)
        )
        self.conn.commit()
        return cursor.lastrowid

    def agregar_detalle_pedido(self, pedido_id, producto_nombre, cantidad, precio_unitario, subtotal, notas=''):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO detalle_pedido (pedido_id, producto_nombre, cantidad, precio_unitario, subtotal, notas) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (pedido_id, producto_nombre, cantidad, precio_unitario, subtotal, notas)
        )
        self.conn.commit()

    def obtener_pedidos_del_dia(self):
        """Retorna todos los pedidos del día actual"""
        cursor = self.conn.cursor()
        hoy = date.today().strftime('%Y-%m-%d')
        cursor.execute(
            "SELECT * FROM pedidos WHERE fecha_hora LIKE ? ORDER BY id DESC",
            (f"{hoy}%",)
        )
        return [dict(row) for row in cursor.fetchall()]

    def obtener_detalle_pedido(self, pedido_id):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM detalle_pedido WHERE pedido_id=?", (pedido_id,))
        return [dict(row) for row in cursor.fetchall()]

    def obtener_resumen_dia(self):
        """Retorna total de pedidos y ventas del día"""
        cursor = self.conn.cursor()
        hoy = date.today().strftime('%Y-%m-%d')
        cursor.execute(
            "SELECT COUNT(*) as total_pedidos, COALESCE(SUM(total), 0) as total_ventas "
            "FROM pedidos WHERE fecha_hora LIKE ? AND estado='completado'",
            (f"{hoy}%",)
        )
        row = cursor.fetchone()
        return dict(row)

    def obtener_pedidos_mesa(self, mesa):
        """Retorna los últimos pedidos de una mesa"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM pedidos WHERE mesa=? AND estado='completado' ORDER BY id DESC LIMIT 10",
            (mesa,)
        )
        return [dict(row) for row in cursor.fetchall()]

    def obtener_cuenta_mesa(self, mesa):
        """Retorna todos los pedidos activos de una mesa ocupada con su detalle"""
        cursor = self.conn.cursor()
        hoy = date.today().strftime('%Y-%m-%d')
        cursor.execute(
            "SELECT * FROM pedidos WHERE mesa=? AND estado='completado' "
            "AND fecha_hora LIKE ? ORDER BY id ASC",
            (mesa, f"{hoy}%")
        )
        pedidos = [dict(row) for row in cursor.fetchall()]

        items = []
        for pedido in pedidos:
            detalle = self.obtener_detalle_pedido(pedido['id'])
            for d in detalle:
                items.append(d)

        total_general = sum(p['total'] for p in pedidos)
        return {'pedidos': pedidos, 'items': items, 'total': total_general}

    def eliminar_pedidos_cuenta(self, pedido_ids):
        """Elimina los pedidos y su detalle para limpiar la mesa después de cobrar"""
        cursor = self.conn.cursor()
        for pid in pedido_ids:
            cursor.execute("DELETE FROM detalle_pedido WHERE pedido_id=?", (pid,))
            cursor.execute("DELETE FROM pedidos WHERE id=?", (pid,))
        self.conn.commit()
        logger.info(f"Pedidos eliminados tras cobro: {pedido_ids}")

    def cancelar_pedidos_mesa(self, mesa):
        """Cancela todos los pedidos activos de una mesa y retorna los items cancelados"""
        cursor = self.conn.cursor()
        hoy = date.today().strftime('%Y-%m-%d')
        cursor.execute(
            "SELECT * FROM pedidos WHERE mesa=? AND estado='completado' "
            "AND fecha_hora LIKE ? ORDER BY id ASC",
            (mesa, f"{hoy}%")
        )
        pedidos = [dict(row) for row in cursor.fetchall()]

        items_cancelados = []
        pedido_ids = []
        for pedido in pedidos:
            detalle = self.obtener_detalle_pedido(pedido['id'])
            items_cancelados.extend(detalle)
            pedido_ids.append(pedido['id'])

        for pid in pedido_ids:
            cursor.execute("DELETE FROM detalle_pedido WHERE pedido_id=?", (pid,))
            cursor.execute("DELETE FROM pedidos WHERE id=?", (pid,))
        self.conn.commit()
        logger.info(f"Mesa {mesa} cancelada, pedidos eliminados: {pedido_ids}")
        return items_cancelados

    def cancelar_detalle_item(self, detalle_id):
        """Cancela un platillo individual de un pedido. Retorna el item cancelado.
        Si el pedido queda sin items, elimina el pedido también."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM detalle_pedido WHERE id=?", (detalle_id,))
        row = cursor.fetchone()
        if not row:
            return None
        item = dict(row)
        pedido_id = item['pedido_id']

        # Eliminar el detalle
        cursor.execute("DELETE FROM detalle_pedido WHERE id=?", (detalle_id,))

        # Actualizar total del pedido
        cursor.execute(
            "SELECT COALESCE(SUM(subtotal), 0) as nuevo_total FROM detalle_pedido WHERE pedido_id=?",
            (pedido_id,)
        )
        nuevo_total = cursor.fetchone()['nuevo_total']

        if nuevo_total == 0:
            cursor.execute("DELETE FROM pedidos WHERE id=?", (pedido_id,))
        else:
            iva_pct = 16.0
            total_con_iva = nuevo_total * (1 + iva_pct / 100)
            cursor.execute("UPDATE pedidos SET total=? WHERE id=?", (total_con_iva, pedido_id))

        self.conn.commit()
        logger.info(f"Item cancelado: {item['producto_nombre']} (detalle_id={detalle_id})")
        return item

    def cerrar(self):
        """Cierra la conexión a la base de datos"""
        if self.conn:
            self.conn.close()
            logger.info("Conexión a base de datos cerrada")
