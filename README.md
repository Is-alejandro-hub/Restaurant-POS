# RestaurantPOS v1.0

Sistema de pedidos para restaurante con arquitectura cliente-servidor.
- **Servidor:** PC con Windows 10 (aplicación de escritorio .exe con Tkinter + FastAPI)
- **Clientes:** Hasta 5 tablets Android (interfaz web responsive por WiFi local)
- **Impresión:** Soporte para comandera térmica ESC/POS (USB o Red)

## Estructura del Proyecto

```
RestaurantPOS/
├── src/
│   ├── main.py                 # Punto de entrada principal
│   ├── database.py             # Manejo de SQLite (CRUD completo)
│   ├── servidor_web.py         # FastAPI con endpoints REST
│   ├── impresora.py            # Controlador de impresora térmica
│   ├── config_manager.py       # Lector/escritor de config.ini
│   ├── ui/
│   │   ├── ventana_principal.py    # Ventana principal (3 paneles)
│   │   ├── ventana_productos.py    # CRUD de productos (4 pestañas)
│   │   ├── ventana_pedido.py       # Toma de pedido por mesa
│   │   ├── ventana_impresora.py    # Configuración de impresora
│   │   └── componentes.py         # Widgets reutilizables
│   └── web/
│       ├── index.html          # Login + selector de mesas (tablets)
│       ├── pedido.html         # Toma de pedido (tablets)
│       ├── style.css           # Estilos responsive para touch
│       └── script.js           # Lógica frontend
├── data/
│   ├── config.ini              # Configuración del sistema
│   └── restaurante.db          # Base de datos (se crea automáticamente)
├── assets/
│   └── icono.ico               # Ícono del programa (colocar aquí)
├── instalador/
│   └── setup.iss               # Script de Inno Setup
├── requirements.txt            # Dependencias Python
├── restaurantpos.spec          # Configuración de PyInstaller
└── README.md                   # Este archivo
```

---

## Instalación paso a paso (Desarrollo)

### 1. Requisitos previos

- **Python 3.10 o superior** → Descargar de https://www.python.org/downloads/
  - Durante la instalación, marcar **"Add Python to PATH"**
- **Git** (opcional, para clonar el repositorio)

### 2. Instalar dependencias

Abrir una terminal (CMD o PowerShell) en la carpeta del proyecto:

```bash
cd C:\Proyectos\RestaurantPOS
pip install -r requirements.txt
```

> **Nota:** Si `python-escpos` da errores de instalación y no tienes impresora térmica,
> puedes omitirla. El sistema funciona sin impresora (guarda los tickets en un log).

### 3. Ejecutar en modo desarrollo

```bash
cd src
python main.py
```

Esto abrirá:
- La ventana de escritorio (Tkinter) en la PC
- El servidor web en `http://[TU_IP]:8000`

### 4. Probar desde una tablet

1. Conectar la tablet a la **misma red WiFi** que la PC
2. Abrir el navegador de la tablet
3. Ir a `http://[IP_DE_LA_PC]:8000`
4. Ingresar código de mesero: `1111`, `2222` o `3333`
5. Seleccionar una mesa y tomar pedidos

---

## Crear el archivo .exe con PyInstaller

### 1. Instalar PyInstaller

```bash
pip install pyinstaller
```

### 2. Generar el ejecutable

Desde la raíz del proyecto:

```bash
pyinstaller restaurantpos.spec
```

El archivo `RestaurantPOS.exe` se generará en la carpeta `dist/`.

### 3. Probar el ejecutable

```bash
cd dist
.\RestaurantPOS.exe
```

---

## Crear el instalador con Inno Setup

### 1. Descargar Inno Setup

Descargar de https://jrsoftware.org/isdl.php e instalar.

### 2. Compilar el instalador

1. Abrir Inno Setup
2. Abrir el archivo `instalador/setup.iss`
3. Clic en **Build > Compile** (o presionar Ctrl+F9)
4. El instalador `RestaurantPOS_Setup_v1.0.exe` se generará en `dist/`

### 3. Distribuir

Copiar el instalador a cualquier PC y ejecutarlo. El programa se instalará en
`C:\Program Files\RestaurantPOS\` con accesos directos en escritorio y menú inicio.

---

## Configuración de la impresora térmica

### USB
1. Conectar la impresora al PC por USB
2. Anotar el puerto COM asignado (ver en Administrador de dispositivos)
3. En la app: **Configuración > Configurar Impresora**
4. Seleccionar "USB", elegir el puerto COM, y clic en "Probar impresión"

### Red (Ethernet/WiFi)
1. Conectar la impresora a la misma red
2. Obtener la IP de la impresora (generalmente se imprime en el ticket de prueba)
3. En la app: **Configuración > Configurar Impresora**
4. Seleccionar "Red", ingresar IP y puerto (normalmente 9100)

---

## Configuración de las tablets

1. Conectar la tablet a la misma red WiFi que la PC
2. Abrir Chrome, Firefox o cualquier navegador
3. Ir a `http://[IP_DEL_PC]:8000`
4. **Opcional:** Agregar a la pantalla de inicio para acceso rápido:
   - En Chrome: menú (⋮) → "Añadir a pantalla de inicio"

### Códigos de mesero precargados

| Código | Nombre    |
|--------|-----------|
| 1111   | Mesero 1  |
| 2222   | Mesero 2  |
| 3333   | Mesero 3  |

---

## Base de datos

La base de datos SQLite se crea automáticamente en `data/restaurante.db` con:

- **5 categorías:** Entradas, Platos fuertes, Postres, Bebidas calientes, Bebidas frías
- **4 platillos:** Tacos ($60), Enchiladas ($85), Quesadillas ($45), Sopes ($55)
- **4 bebidas:** Agua ($15), Refresco ($25), Cerveza ($40), Café ($20)
- **4 extras:** Queso extra ($10), Guacamole ($25), Crema ($8), Salsa extra ($5)
- **20 mesas** numeradas del 1 al 20
- **3 meseros** con códigos de 4 dígitos

---

## API REST (Endpoints)

| Método | Endpoint                   | Descripción                           |
|--------|----------------------------|---------------------------------------|
| GET    | /api/estado                | Verificar que el servidor está online |
| GET    | /api/productos             | Obtener todos los productos           |
| GET    | /api/mesas                 | Obtener estado de todas las mesas     |
| POST   | /api/verificar_mesero      | Verificar código de mesero            |
| POST   | /api/pedido                | Crear nuevo pedido                    |
| POST   | /api/mesa/{id}/liberar     | Liberar una mesa                      |
| GET    | /api/pedidos/dia           | Pedidos del día con resumen           |
| GET    | /api/pedidos/mesa/{id}     | Pedidos de una mesa específica        |

---

## Solución de problemas comunes

### Las tablets no ven el servidor
- Verificar que PC y tablets estén en la **misma red WiFi**
- Verificar que el **Firewall de Windows** permita el puerto 8000:
  ```
  netsh advfirewall firewall add rule name="RestaurantPOS" dir=in action=allow protocol=TCP localport=8000
  ```
- Probar accediendo desde la PC: `http://localhost:8000`

### La impresora no imprime
- Verificar que el controlador de la impresora esté instalado
- Verificar el puerto COM correcto en Administrador de dispositivos
- Si es por red, hacer ping a la IP de la impresora: `ping 192.168.1.50`
- Los tickets se guardan en `data/tickets_pendientes.log` como respaldo

### Error al instalar python-escpos
- Instalar las dependencias de sistema: `pip install pyusb pyserial`
- En caso de no necesitar impresora, el sistema funciona igual (guarda en log)

### La base de datos se corrompió
- Cerrar la aplicación
- Eliminar `data/restaurante.db`
- Al reiniciar, se creará una nueva con los datos iniciales

### El .exe no arranca
- Verificar que se incluyeron todas las dependencias en el .spec
- Ejecutar desde CMD para ver errores: `cd dist && RestaurantPOS.exe`
- Revisar el log en `data/errores.log`

---

## Notas técnicas

- El servidor FastAPI corre en un **hilo daemon** separado de Tkinter
- La base de datos usa `check_same_thread=False` para acceso desde múltiples hilos
- Los archivos estáticos (HTML/CSS/JS) se sirven directamente desde FastAPI
- El IVA es configurable en `data/config.ini` (por defecto 16%)
- Los logs se guardan en `data/errores.log`
