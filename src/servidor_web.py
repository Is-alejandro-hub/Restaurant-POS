"""
servidor_web.py - Servidor FastAPI para comunicación con tablets
Provee la API REST y sirve los archivos estáticos (HTML/CSS/JS) para las tablets.
Se ejecuta en un hilo separado para no bloquear la interfaz Tkinter.
"""

import logging
import os
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)


def crear_app(database, impresora, config_manager):
    """
    Crea y configura la aplicación FastAPI con todos los endpoints.
    Recibe las instancias compartidas de database, impresora y config.
    """
    app = FastAPI(title="RestaurantPOS API", version="1.0")

    # Middleware CORS para compatibilidad con navegadores de tablets
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Directorio de archivos web (HTML/CSS/JS para tablets)
    web_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')

    # Montar archivos estáticos (CSS, JS)
    if os.path.exists(web_dir):
        app.mount("/static", StaticFiles(directory=web_dir), name="static")

    # =========================================================
    # PÁGINAS HTML (para navegadores de tablets)
    # =========================================================

    @app.get("/", response_class=HTMLResponse)
    async def pagina_principal():
        """Sirve la página principal (selector de mesas + login)"""
        index_path = os.path.join(web_dir, 'index.html')
        try:
            with open(index_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            return HTMLResponse("<h1>Error: index.html no encontrado</h1>", status_code=500)

    @app.get("/pedido.html", response_class=HTMLResponse)
    async def pagina_pedido():
        """Sirve la página de toma de pedido"""
        pedido_path = os.path.join(web_dir, 'pedido.html')
        try:
            with open(pedido_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            return HTMLResponse("<h1>Error: pedido.html no encontrado</h1>", status_code=500)

    # =========================================================
    # API REST - Endpoints
    # =========================================================

    @app.get("/api/estado")
    async def estado():
        """Verifica que el servidor esté en línea"""
        return {"estado": "online", "timestamp": datetime.now().isoformat()}

    @app.get("/api/productos")
    async def obtener_productos():
        """Devuelve todos los productos disponibles (platillos, bebidas, extras)"""
        try:
            platillos = database.obtener_platillos()
            bebidas = database.obtener_bebidas()
            extras = database.obtener_extras()
            categorias = database.obtener_categorias()

            return {
                "platillos": [p for p in platillos if p.get('disponible', 1)],
                "bebidas": [b for b in bebidas if b.get('disponible', 1)],
                "extras": [e for e in extras if e.get('disponible', 1)],
                "categorias": categorias
            }
        except Exception as e:
            logger.error(f"Error al obtener productos: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/api/mesas")
    async def obtener_mesas():
        """Devuelve el estado de todas las mesas"""
        try:
            mesas = database.obtener_mesas()
            return {"mesas": mesas}
        except Exception as e:
            logger.error(f"Error al obtener mesas: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.post("/api/verificar_mesero")
    async def verificar_mesero(request: Request):
        """Verifica el código de 4 dígitos de un mesero"""
        try:
            data = await request.json()
            codigo = str(data.get('codigo', ''))

            # Validar formato del código
            if len(codigo) != 4 or not codigo.isdigit():
                return JSONResponse(
                    status_code=400,
                    content={"error": "El código debe ser de 4 dígitos"}
                )

            mesero = database.verificar_mesero(codigo)
            if mesero:
                return {"valido": True, "nombre": mesero['nombre']}
            else:
                return {"valido": False, "error": "Código no reconocido"}
        except Exception as e:
            logger.error(f"Error al verificar mesero: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.post("/api/pedido")
    async def crear_pedido(request: Request):
        """
        Recibe un pedido desde la tablet, lo guarda en DB y lo imprime.
        Espera JSON con: mesa, mesero, items[{nombre, precio_unitario, cantidad}], notas
        """
        try:
            data = await request.json()

            mesa = data.get('mesa')
            mesero = data.get('mesero', 'N/A')
            items = data.get('items', [])
            notas = data.get('notas', '')

            # Validaciones
            if not mesa or not items:
                return JSONResponse(
                    status_code=400,
                    content={"error": "Datos incompletos: se requiere mesa e items"}
                )

            if not isinstance(mesa, int) or mesa < 1 or mesa > 20:
                return JSONResponse(
                    status_code=400,
                    content={"error": "Número de mesa inválido (1-20)"}
                )

            for item in items:
                if not isinstance(item.get('cantidad', 0), (int, float)) or item.get('cantidad', 0) <= 0:
                    return JSONResponse(
                        status_code=400,
                        content={"error": "Cantidad inválida en items"}
                    )
                if not isinstance(item.get('precio_unitario', 0), (int, float)) or item.get('precio_unitario', 0) < 0:
                    return JSONResponse(
                        status_code=400,
                        content={"error": "Precio inválido en items"}
                    )

            # Calcular totales
            iva_pct = float(config_manager.obtener('Restaurante', 'iva', '16'))
            subtotal = sum(item['cantidad'] * item['precio_unitario'] for item in items)
            iva = subtotal * (iva_pct / 100)
            total = subtotal + iva

            fecha_hora = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # Guardar pedido en base de datos
            pedido_id = database.crear_pedido(fecha_hora, mesa, mesero, total)

            # Guardar detalle de cada producto
            for item in items:
                item_subtotal = item['cantidad'] * item['precio_unitario']
                database.agregar_detalle_pedido(
                    pedido_id,
                    item['nombre'],
                    item['cantidad'],
                    item['precio_unitario'],
                    item_subtotal,
                    item.get('notas', '')
                )

            # Actualizar estado de mesa a ocupada
            database.actualizar_mesa(mesa, 'ocupada')

            # Generar ID legible para el ticket
            pedido_codigo = f"P-{pedido_id:03d}"

            # Preparar datos para impresión
            pedido_impresion = {
                'fecha_hora': datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
                'mesa': mesa,
                'pedido_id': pedido_codigo,
                'mesero': mesero,
                'items': items,
                'notas': notas,
                'subtotal': subtotal,
                'iva': iva,
                'total': total
            }

            # Imprimir ticket en comandera
            impreso, mensaje_impresion = impresora.imprimir_pedido(pedido_impresion)

            return {
                "exito": True,
                "pedido_id": pedido_codigo,
                "total": total,
                "impreso": impreso,
                "mensaje_impresion": mensaje_impresion
            }

        except ValueError as e:
            return JSONResponse(status_code=400, content={"error": f"Datos inválidos: {e}"})
        except Exception as e:
            logger.error(f"Error al crear pedido: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.post("/api/mesa/{mesa_id}/liberar")
    async def liberar_mesa(mesa_id: int):
        """Libera una mesa (cambia estado a 'libre')"""
        try:
            if mesa_id < 1 or mesa_id > 20:
                return JSONResponse(
                    status_code=400,
                    content={"error": "Número de mesa inválido"}
                )
            database.actualizar_mesa(mesa_id, 'libre')
            return {"exito": True, "mensaje": f"Mesa {mesa_id} liberada"}
        except Exception as e:
            logger.error(f"Error al liberar mesa: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/api/pedidos/dia")
    async def pedidos_del_dia():
        """Devuelve todos los pedidos del día con resumen"""
        try:
            pedidos = database.obtener_pedidos_del_dia()
            resumen = database.obtener_resumen_dia()
            return {"pedidos": pedidos, "resumen": resumen}
        except Exception as e:
            logger.error(f"Error al obtener pedidos del día: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/api/pedidos/mesa/{mesa_id}")
    async def pedidos_mesa(mesa_id: int):
        """Devuelve los pedidos de una mesa específica con detalle"""
        try:
            pedidos = database.obtener_pedidos_mesa(mesa_id)
            detalles = []
            for pedido in pedidos:
                detalle = database.obtener_detalle_pedido(pedido['id'])
                detalles.append({**pedido, 'detalle': detalle})
            return {"pedidos": detalles}
        except Exception as e:
            logger.error(f"Error al obtener pedidos de mesa: {e}")
            return JSONResponse(status_code=500, content={"error": str(e)})

    return app
