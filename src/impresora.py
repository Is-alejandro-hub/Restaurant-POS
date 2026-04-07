"""
impresora.py - Controlador de impresora térmica ESC/POS
Soporta conexión por USB (puerto COM), USB directo (VID/PID),
Red (IP:Puerto) y Windows (nombre de impresora).
Si no hay impresora conectada, guarda los tickets en un archivo de log.
"""

import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)

# Modelos de impresora con sus configuraciones predeterminadas
MODELOS_IMPRESORA = {
    'generic_80mm': {
        'nombre': 'Genérica 80mm',
        'ancho_papel': 80,
        'chars_linea': 42,
        'soporta_corte': True,
        'vid': '',
        'pid': '',
    },
    'pos5890a': {
        'nombre': 'POS 5890A-L (58mm)',
        'ancho_papel': 58,
        'chars_linea': 32,
        'soporta_corte': False,
        'vid': '0416',
        'pid': '5011',
    },
    'generic_58mm': {
        'nombre': 'Genérica 58mm',
        'ancho_papel': 58,
        'chars_linea': 32,
        'soporta_corte': False,
        'vid': '',
        'pid': '',
    },
}


class _Win32UsbRawPrinter:
    """
    Impresora USB que envía datos ESC/POS crudos directamente al dispositivo
    usando la API CreateFile de Windows. Funciona con el driver nativo
    'Compatibilidad con impresoras USB' sin necesidad de libusb ni WinUSB.
    """

    # GUID de interfaz USB (GUID_DEVINTERFACE_USB_DEVICE)
    USB_GUID = "{a5dcbf10-6530-11d2-901f-00c04fb951ed}"

    def __init__(self, vid, pid):
        self.vid = vid.lower().strip()
        self.pid = pid.lower().strip()
        self._path = None

    def conectar(self):
        """Construye la ruta del dispositivo USB y verifica que se pueda abrir"""
        import ctypes
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        GENERIC_WRITE = 0x40000000
        OPEN_EXISTING = 3
        INVALID_HANDLE = ctypes.c_void_p(-1).value

        # Rutas comunes para dispositivos USB de impresora en Windows
        paths = [
            f"\\\\?\\USB#VID_{self.vid}&PID_{self.pid}#Printer#{self.USB_GUID}",
            f"\\\\?\\USB#VID_{self.vid.upper()}&PID_{self.pid.upper()}#Printer#{self.USB_GUID}",
        ]

        for path in paths:
            handle = kernel32.CreateFileW(
                path, GENERIC_WRITE, 2, None, OPEN_EXISTING, 0, None
            )
            if handle != INVALID_HANDLE:
                kernel32.CloseHandle(handle)
                self._path = path
                logger.info(f"Impresora USB encontrada: VID={self.vid} PID={self.pid}")
                return True

        # Fallback: buscar en registro USBPRINT
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Enum\USBPRINT"
            )
            for i in range(100):
                try:
                    printer_name = winreg.EnumKey(key, i)
                    printer_key = winreg.OpenKey(key, printer_name)
                    for j in range(20):
                        try:
                            instance = winreg.EnumKey(printer_key, j)
                            path = f"\\\\?\\USBPRINT\\{printer_name}\\{instance}"
                            handle = kernel32.CreateFileW(
                                path, GENERIC_WRITE, 2, None, OPEN_EXISTING, 0, None
                            )
                            if handle != INVALID_HANDLE:
                                kernel32.CloseHandle(handle)
                                self._path = path
                                logger.info(f"Impresora USB encontrada via USBPRINT: {path}")
                                winreg.CloseKey(printer_key)
                                winreg.CloseKey(key)
                                return True
                        except OSError:
                            break
                    winreg.CloseKey(printer_key)
                except OSError:
                    break
            winreg.CloseKey(key)
        except Exception as e:
            logger.debug(f"Búsqueda USBPRINT falló: {e}")

        logger.error(f"No se encontró impresora USB VID={self.vid} PID={self.pid}")
        return False

    def _write_raw(self, data):
        """Escribe bytes crudos al dispositivo USB"""
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

        GENERIC_WRITE = 0x40000000
        OPEN_EXISTING = 3
        INVALID_HANDLE = ctypes.c_void_p(-1).value

        handle = kernel32.CreateFileW(
            self._path, GENERIC_WRITE, 2, None, OPEN_EXISTING, 0, None
        )
        if handle == INVALID_HANDLE:
            err = ctypes.get_last_error()
            raise Exception(f"No se pudo abrir impresora USB: error Windows {err}")

        try:
            written = wintypes.DWORD(0)
            success = kernel32.WriteFile(
                handle, data, len(data), ctypes.byref(written), None
            )
            if not success:
                err = ctypes.get_last_error()
                raise Exception(f"Error al escribir: error Windows {err}")
            logger.debug(f"USB: {written.value} bytes enviados")
        finally:
            kernel32.CloseHandle(handle)

    def text(self, texto):
        """Envía texto a la impresora con comandos ESC/POS"""
        data = texto.encode('cp437', errors='replace')
        self._write_raw(data)

    def cut(self):
        """Envía comando ESC/POS de corte de papel"""
        self._write_raw(b'\x1d\x56\x00')

    def cashdraw(self, pin=2):
        """Envía comando ESC/POS para abrir cajón de efectivo"""
        if pin == 2:
            self._write_raw(b'\x1b\x70\x00\x19\xff')
        else:
            self._write_raw(b'\x1b\x70\x01\x19\xff')

    def close(self):
        """No se requiere cerrar (cada operación abre y cierra el handle)"""
        pass


class Impresora:
    """Controlador para impresoras térmicas con comandos ESC/POS"""

    def __init__(self, config_manager):
        self.config = config_manager
        self.printer = None
        self.conectada = False

    @property
    def chars_linea(self):
        """Retorna el ancho de caracteres por línea según el modelo configurado"""
        modelo = self.config.obtener('Impresora', 'modelo', 'generic_80mm')
        info = MODELOS_IMPRESORA.get(modelo, MODELOS_IMPRESORA['generic_80mm'])
        return info['chars_linea']

    @property
    def soporta_corte(self):
        """Retorna si el modelo soporta corte automático de papel"""
        modelo = self.config.obtener('Impresora', 'modelo', 'generic_80mm')
        info = MODELOS_IMPRESORA.get(modelo, MODELOS_IMPRESORA['generic_80mm'])
        return info['soporta_corte']

    def conectar(self):
        """Intenta conectar con la impresora según la configuración actual"""
        tipo = self.config.obtener('Impresora', 'tipo', 'usb')

        try:
            if tipo == 'usb':
                self._conectar_usb()
            elif tipo == 'usb_directo':
                self._conectar_usb_directo()
            elif tipo == 'red':
                self._conectar_red()
            elif tipo == 'windows':
                self._conectar_windows()
            self.conectada = self.printer is not None
            if self.conectada:
                logger.info(f"Impresora conectada por {tipo}")
            else:
                logger.warning("Impresora no disponible, modo de simulación activado")
        except Exception as e:
            self.conectada = False
            logger.warning(f"No se pudo conectar la impresora: {e}")

    def _conectar_usb(self):
        """Conecta vía USB/Serial (puerto COM)"""
        try:
            from escpos.printer import Serial as SerialPrinter
            puerto = self.config.obtener('Impresora', 'puerto_com', 'COM3')
            baudrate = int(self.config.obtener('Impresora', 'baudrate', '9600'))
            self.printer = SerialPrinter(devfile=puerto, baudrate=baudrate)
        except ImportError:
            logger.warning("python-escpos no disponible, usando modo de simulación")
            self.printer = None
        except Exception as e:
            logger.error(f"Error al conectar impresora USB Serial: {e}")
            self.printer = None

    def _conectar_usb_directo(self):
        """Conecta vía USB directo usando win32file para escribir al dispositivo"""
        try:
            vid_str = self.config.obtener('Impresora', 'usb_vid', '')
            pid_str = self.config.obtener('Impresora', 'usb_pid', '')
            modelo = self.config.obtener('Impresora', 'modelo', 'generic_80mm')
            info = MODELOS_IMPRESORA.get(modelo, {})
            if not vid_str:
                vid_str = info.get('vid', '')
            if not pid_str:
                pid_str = info.get('pid', '')
            if not vid_str or not pid_str:
                logger.error("VID/PID no configurados para conexión USB directa")
                self.printer = None
                return
            self.printer = _Win32UsbRawPrinter(vid_str, pid_str)
            if not self.printer.conectar():
                self.printer = None
        except Exception as e:
            logger.error(f"Error al conectar impresora USB directa: {e}")
            self.printer = None

    def _conectar_red(self):
        """Conecta vía red TCP/IP"""
        try:
            from escpos.printer import Network as NetworkPrinter
            ip = self.config.obtener('Impresora', 'ip_red', '192.168.1.50')
            puerto = int(self.config.obtener('Impresora', 'puerto_red', '9100'))
            self.printer = NetworkPrinter(ip, puerto)
        except ImportError:
            logger.warning("python-escpos no disponible, usando modo de simulación")
            self.printer = None
        except Exception as e:
            logger.error(f"Error al conectar impresora de red: {e}")
            self.printer = None

    def _conectar_windows(self):
        """Conecta vía nombre de impresora de Windows (Win32Raw)"""
        try:
            from escpos.printer import Win32Raw
            nombre = self.config.obtener('Impresora', 'nombre_windows', 'POS-58')
            self.printer = Win32Raw(nombre)
        except ImportError:
            logger.warning("python-escpos Win32Raw no disponible, usando modo de simulación")
            self.printer = None
        except Exception as e:
            logger.error(f"Error al conectar impresora Windows: {e}")
            self.printer = None

    def _linea(self, char='='):
        """Genera una línea divisora del ancho del papel"""
        return char * self.chars_linea + "\n"

    def imprimir_prueba(self):
        """Imprime un ticket de prueba para verificar la conexión"""
        nombre_rest = self.config.obtener('Restaurante', 'nombre', 'Mi Restaurante')
        w = self.chars_linea
        texto = self._linea('=')
        texto += f"{'Prueba de comandera':^{w}}\n"
        texto += f"{nombre_rest:^{w}}\n"
        texto += f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S'):^{w}}\n"
        texto += self._linea('=')
        return self._enviar_impresion(texto)

    def imprimir_pedido(self, pedido_data):
        """
        Imprime un ticket de pedido completo con el formato de comandera.
        pedido_data debe contener: fecha_hora, mesa, pedido_id, mesero,
        items (lista), notas, subtotal, iva, total
        """
        nombre_rest = self.config.obtener('Restaurante', 'nombre', 'Mi Restaurante')
        iva_pct = float(self.config.obtener('Restaurante', 'iva', '16'))
        w = self.chars_linea

        fecha = pedido_data.get('fecha_hora', datetime.now().strftime('%d/%m/%Y %H:%M:%S'))
        mesa = pedido_data.get('mesa', '?')
        pedido_id = pedido_data.get('pedido_id', 'P-000')
        mesero = pedido_data.get('mesero', 'N/A')
        items = pedido_data.get('items', [])
        subtotal = pedido_data.get('subtotal', 0)
        iva = pedido_data.get('iva', 0)
        total = pedido_data.get('total', 0)

        # Ajustar formato según ancho de papel
        if w <= 32:
            # Formato 58mm (32 chars)
            nombre_max = 10
            ticket = ""
            ticket += self._linea('=')
            ticket += f"{nombre_rest:^{w}}\n"
            ticket += f" Fecha: {fecha}\n"
            ticket += f" Mesa: #{mesa}\n"
            ticket += f" Pedido: {pedido_id}\n"
            ticket += f" Mesero: {mesero}\n"
            ticket += self._linea('-')
            ticket += f" {'CANT':<4} {'PRODUCTO':<{nombre_max}} {'PRECIO':>8}\n"

            for item in items:
                cant = item.get('cantidad', 1)
                nombre = item.get('nombre', '')[:nombre_max]
                precio = cant * item.get('precio_unitario', 0)
                ticket += f" {cant:<4} {nombre:<{nombre_max}} ${precio:>6.2f}\n"
                nota = item.get('nota', '')
                if nota:
                    ticket += f"  > {nota[:w-4]}\n"

            ticket += self._linea('-')
            ticket += f" {'Subtotal:':<14}${subtotal:>7.2f}\n"
            ticket += f" {'IVA(' + f'{iva_pct:.0f}' + '%):':<14}${iva:>7.2f}\n"
            ticket += f" {'TOTAL:':<14}${total:>7.2f}\n"
            ticket += self._linea('=')
            ticket += f"{'GRACIAS POR SU VISITA!':^{w}}\n"
            ticket += self._linea('=')
        else:
            # Formato 80mm (42 chars)
            nombre_max = 15
            ticket = ""
            ticket += self._linea('=')
            ticket += f"{nombre_rest:^{w}}\n"
            ticket += f"    Fecha: {fecha}\n"
            ticket += f"    Mesa: #{mesa}\n"
            ticket += f"    Pedido #: {pedido_id}\n"
            ticket += f"    Mesero: {mesero}\n"
            ticket += self._linea('-')
            ticket += f"    {'CANT':<5} {'PRODUCTO':<{nombre_max}} {'PRECIO':>8}\n"

            for item in items:
                cant = item.get('cantidad', 1)
                nombre = item.get('nombre', '')[:nombre_max]
                precio = cant * item.get('precio_unitario', 0)
                ticket += f"    {cant:<5} {nombre:<{nombre_max}} ${precio:>7.2f}\n"
                nota = item.get('nota', '')
                if nota:
                    ticket += f"      > {nota[:w-8]}\n"

            ticket += self._linea('-')
            ticket += f"    {'Subtotal:':<16}${subtotal:>8.2f}\n"
            ticket += f"    {'IVA(' + f'{iva_pct:.0f}' + '%):':<16}${iva:>8.2f}\n"
            ticket += f"    {'TOTAL:':<16}${total:>8.2f}\n"
            ticket += self._linea('=')
            ticket += f"{'GRACIAS POR SU VISITA!':^{w}}\n"
            ticket += self._linea('=')

        return self._enviar_impresion(ticket)

    def imprimir_cuenta(self, cuenta_data):
        """
        Imprime la cuenta/ticket de cobro de una mesa.
        cuenta_data debe contener: mesa, items (lista con detalle),
        pedidos (lista de pedidos), total, fecha_hora
        """
        nombre_rest = self.config.obtener('Restaurante', 'nombre', 'Mi Restaurante')
        telefono = self.config.obtener('Restaurante', 'telefono', '')
        iva_pct = float(self.config.obtener('Restaurante', 'iva', '16'))
        w = self.chars_linea

        mesa = cuenta_data.get('mesa', '?')
        items = cuenta_data.get('items', [])
        total = cuenta_data.get('total', 0)
        fecha = cuenta_data.get('fecha_hora', datetime.now().strftime('%d/%m/%Y %H:%M:%S'))

        subtotal = total / (1 + iva_pct / 100)
        iva = total - subtotal

        if w <= 32:
            nombre_max = 10
            ticket = self._linea('=')
            ticket += f"{nombre_rest:^{w}}\n"
            if telefono:
                ticket += f"{'Tel: ' + telefono:^{w}}\n"
            ticket += self._linea('-')
            ticket += f"{'CUENTA':^{w}}\n"
            ticket += self._linea('-')
            ticket += f" Fecha: {fecha}\n"
            ticket += f" Mesa: #{mesa}\n"
            ticket += self._linea('-')
            ticket += f" {'CANT':<4} {'PRODUCTO':<{nombre_max}} {'PRECIO':>8}\n"

            for item in items:
                cant = item.get('cantidad', 1)
                nombre = item.get('producto_nombre', '')[:nombre_max]
                sub = item.get('subtotal', 0)
                ticket += f" {cant:<4} {nombre:<{nombre_max}} ${sub:>6.2f}\n"

            ticket += self._linea('-')
            ticket += f" {'Subtotal:':<14}${subtotal:>7.2f}\n"
            ticket += f" {'IVA(' + f'{iva_pct:.0f}' + '%):':<14}${iva:>7.2f}\n"
            ticket += self._linea('=')
            ticket += f" {'TOTAL:':<14}${total:>7.2f}\n"
            ticket += self._linea('=')
            ticket += f"{'GRACIAS POR SU VISITA!':^{w}}\n"
            ticket += self._linea('=')
        else:
            nombre_max = 15
            ticket = self._linea('=')
            ticket += f"{nombre_rest:^{w}}\n"
            if telefono:
                ticket += f"{'Tel: ' + telefono:^{w}}\n"
            ticket += self._linea('-')
            ticket += f"{'CUENTA':^{w}}\n"
            ticket += self._linea('-')
            ticket += f"    Fecha: {fecha}\n"
            ticket += f"    Mesa: #{mesa}\n"
            ticket += self._linea('-')
            ticket += f"    {'CANT':<5} {'PRODUCTO':<{nombre_max}} {'PRECIO':>8}\n"

            for item in items:
                cant = item.get('cantidad', 1)
                nombre = item.get('producto_nombre', '')[:nombre_max]
                sub = item.get('subtotal', 0)
                ticket += f"    {cant:<5} {nombre:<{nombre_max}} ${sub:>7.2f}\n"

            ticket += self._linea('-')
            ticket += f"    {'Subtotal:':<16}${subtotal:>8.2f}\n"
            ticket += f"    {'IVA(' + f'{iva_pct:.0f}' + '%):':<16}${iva:>8.2f}\n"
            ticket += self._linea('=')
            ticket += f"    {'TOTAL:':<16}${total:>8.2f}\n"
            ticket += self._linea('=')
            ticket += f"{'GRACIAS POR SU VISITA!':^{w}}\n"
            ticket += self._linea('=')

        return self._enviar_impresion(ticket)

    def imprimir_cancelacion(self, cancel_data):
        """
        Imprime un ticket de cancelación.
        cancel_data: mesa, items (lista), tipo ('mesa' o 'platillo'), fecha_hora
        """
        nombre_rest = self.config.obtener('Restaurante', 'nombre', 'Mi Restaurante')
        w = self.chars_linea

        mesa = cancel_data.get('mesa', '?')
        items = cancel_data.get('items', [])
        tipo = cancel_data.get('tipo', 'platillo')
        fecha = cancel_data.get('fecha_hora', datetime.now().strftime('%d/%m/%Y %H:%M:%S'))

        titulo = 'CANCELACION DE MESA' if tipo == 'mesa' else 'CANCELACION DE PLATILLO'

        if w <= 32:
            nombre_max = 10
            ticket = self._linea('=')
            ticket += f"{nombre_rest:^{w}}\n"
            ticket += self._linea('-')
            ticket += f"{'** ' + titulo + ' **':^{w}}\n"
            ticket += self._linea('-')
            ticket += f" Fecha: {fecha}\n"
            ticket += f" Mesa: #{mesa}\n"
            ticket += self._linea('-')
            ticket += f" {'CANT':<4} {'PRODUCTO':<{nombre_max}} {'PRECIO':>8}\n"

            for item in items:
                cant = item.get('cantidad', 1)
                nombre = item.get('producto_nombre', item.get('nombre', ''))[:nombre_max]
                sub = item.get('subtotal', cant * item.get('precio_unitario', 0))
                ticket += f" {cant:<4} {nombre:<{nombre_max}} ${sub:>6.2f}\n"

            ticket += self._linea('=')
            ticket += f"{'CANCELADO':^{w}}\n"
            ticket += self._linea('=')
        else:
            nombre_max = 15
            ticket = self._linea('=')
            ticket += f"{nombre_rest:^{w}}\n"
            ticket += self._linea('-')
            ticket += f"{'** ' + titulo + ' **':^{w}}\n"
            ticket += self._linea('-')
            ticket += f"    Fecha: {fecha}\n"
            ticket += f"    Mesa: #{mesa}\n"
            ticket += self._linea('-')
            ticket += f"    {'CANT':<5} {'PRODUCTO':<{nombre_max}} {'PRECIO':>8}\n"

            for item in items:
                cant = item.get('cantidad', 1)
                nombre = item.get('producto_nombre', item.get('nombre', ''))[:nombre_max]
                sub = item.get('subtotal', cant * item.get('precio_unitario', 0))
                ticket += f"    {cant:<5} {nombre:<{nombre_max}} ${sub:>7.2f}\n"

            ticket += self._linea('=')
            ticket += f"{'CANCELADO':^{w}}\n"
            ticket += self._linea('=')

        return self._enviar_impresion(ticket)

    def _enviar_impresion(self, texto):
        """
        Envía texto a la impresora térmica.
        Si no hay impresora, guarda en log y retorna error.
        Retorna: (bool exito, str mensaje)
        """
        if self.printer:
            try:
                self.printer.text(texto)

                # Corte de papel si está habilitado y el modelo lo soporta
                corte = self.config.obtener('Impresora', 'corte_papel', 'true')
                if corte.lower() == 'true' and self.soporta_corte:
                    self.printer.cut()
                elif not self.soporta_corte:
                    # Avanzar papel para facilitar corte manual
                    self.printer.text("\n\n\n\n")

                # Abrir cajón de efectivo si está habilitado
                abrir_cajon = self.config.obtener('Impresora', 'abrir_cajon', 'false')
                if abrir_cajon.lower() == 'true':
                    self.printer.cashdraw(2)

                logger.info("Ticket impreso correctamente")
                return True, "Ticket impreso correctamente"
            except Exception as e:
                error_msg = f"Error al imprimir: {e}"
                logger.error(error_msg)
                self._guardar_en_log(texto)
                return False, error_msg
        else:
            self._guardar_en_log(texto)
            return False, "Impresora no conectada. Ticket guardado en log."

    def _guardar_en_log(self, texto):
        """Guarda el ticket en un archivo de respaldo cuando no hay impresora"""
        try:
            log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
            os.makedirs(log_dir, exist_ok=True)
            log_path = os.path.join(log_dir, 'tickets_pendientes.log')
            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(f"\n--- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n")
                f.write(texto)
                f.write("\n")
            logger.info(f"Ticket guardado en {log_path}")
        except Exception as e:
            logger.error(f"Error al guardar ticket en log: {e}")

    def listar_puertos_com(self):
        """Lista los puertos COM disponibles en el sistema"""
        try:
            import serial.tools.list_ports
            puertos = serial.tools.list_ports.comports()
            return [(p.device, p.description) for p in puertos]
        except ImportError:
            logger.warning("pyserial no disponible para detectar puertos COM")
            return []
        except Exception as e:
            logger.error(f"Error al listar puertos COM: {e}")
            return []

    def listar_impresoras_windows(self):
        """Lista las impresoras instaladas en Windows"""
        try:
            import subprocess
            result = subprocess.run(
                ['powershell', '-Command',
                 'Get-Printer | Select-Object -ExpandProperty Name'],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                nombres = [n.strip() for n in result.stdout.strip().split('\n') if n.strip()]
                return nombres
            return []
        except Exception as e:
            logger.error(f"Error al listar impresoras Windows: {e}")
            return []

    def desconectar(self):
        """Desconecta la impresora de forma segura"""
        if self.printer:
            try:
                self.printer.close()
            except Exception:
                pass
            self.printer = None
            self.conectada = False
            logger.info("Impresora desconectada")
