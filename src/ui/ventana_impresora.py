"""
ventana_impresora.py - Configuración de impresora térmica
Permite seleccionar modelo, tipo de conexión (USB Serial/USB Directo/Red/Windows),
configurar parámetros y realizar impresión de prueba.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging

logger = logging.getLogger(__name__)


class VentanaImpresora:
    """Ventana de configuración de la impresora térmica"""

    def __init__(self, parent, config_manager, impresora):
        self.config = config_manager
        self.impresora = impresora

        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Configuración de Impresora")
        self.ventana.geometry("500x580")
        self.ventana.transient(parent)
        self.ventana.grab_set()
        self.ventana.resizable(False, False)

        self._crear_interfaz()
        self._cargar_config()

    def _crear_interfaz(self):
        """Crea los controles de configuración"""
        # Canvas con scrollbar para contenido largo
        frame = tk.Frame(self.ventana, padx=20, pady=15)
        frame.pack(fill='both', expand=True)

        tk.Label(
            frame, text="Configuración de Impresora Térmica",
            font=('Arial', 14, 'bold')
        ).pack(pady=(0, 10))

        # Modelo de impresora
        frame_modelo = tk.LabelFrame(frame, text="Modelo de Impresora", padx=10, pady=8)
        frame_modelo.pack(fill='x', pady=3)

        from impresora import MODELOS_IMPRESORA
        self._modelos = MODELOS_IMPRESORA
        self.combo_modelo = ttk.Combobox(frame_modelo, width=35, state='readonly')
        self.combo_modelo['values'] = [
            f"{k} - {v['nombre']}" for k, v in MODELOS_IMPRESORA.items()
        ]
        self.combo_modelo.pack(anchor='w', pady=2)
        self.combo_modelo.bind('<<ComboboxSelected>>', self._on_modelo_change)

        self.lbl_info_modelo = tk.Label(
            frame_modelo, text="", fg='#2c3e50', font=('Arial', 9)
        )
        self.lbl_info_modelo.pack(anchor='w')

        # Tipo de conexión
        frame_tipo = tk.LabelFrame(frame, text="Tipo de Conexión", padx=10, pady=8)
        frame_tipo.pack(fill='x', pady=3)

        self.var_tipo = tk.StringVar(value='usb')
        tipos = [
            ("USB Serial (Puerto COM)", 'usb'),
            ("USB Directo (VID/PID)", 'usb_directo'),
            ("Red (IP)", 'red'),
            ("Impresora Windows", 'windows'),
        ]
        for texto, valor in tipos:
            tk.Radiobutton(
                frame_tipo, text=texto,
                variable=self.var_tipo, value=valor,
                command=self._toggle_tipo
            ).pack(anchor='w')

        # Configuración USB Serial
        self.frame_usb = tk.LabelFrame(frame, text="Configuración USB Serial", padx=10, pady=8)
        self.frame_usb.pack(fill='x', pady=3)

        tk.Label(self.frame_usb, text="Puerto COM:").pack(side='left')
        self.combo_puertos = ttk.Combobox(self.frame_usb, width=20, state='readonly')
        self.combo_puertos.pack(side='left', padx=10)

        tk.Button(
            self.frame_usb, text="Detectar",
            bg='#3498db', fg='white', relief='flat', padx=5,
            command=self._detectar_puertos
        ).pack(side='left')

        # Configuración USB Directo
        self.frame_usb_directo = tk.LabelFrame(frame, text="Configuración USB Directo", padx=10, pady=8)
        self.frame_usb_directo.pack(fill='x', pady=3)

        tk.Label(self.frame_usb_directo, text="Vendor ID (hex):").grid(row=0, column=0, sticky='w')
        self.entry_vid = tk.Entry(self.frame_usb_directo, width=10)
        self.entry_vid.grid(row=0, column=1, padx=5, pady=2, sticky='w')

        tk.Label(self.frame_usb_directo, text="Product ID (hex):").grid(row=1, column=0, sticky='w')
        self.entry_pid = tk.Entry(self.frame_usb_directo, width=10)
        self.entry_pid.grid(row=1, column=1, padx=5, pady=2, sticky='w')

        tk.Label(
            self.frame_usb_directo, text="POS 5890A-L: VID=0416, PID=5011",
            fg='gray', font=('Arial', 8)
        ).grid(row=2, column=0, columnspan=2, sticky='w', pady=(2, 0))

        # Configuración Red
        self.frame_red = tk.LabelFrame(frame, text="Configuración de Red", padx=10, pady=8)
        self.frame_red.pack(fill='x', pady=3)

        tk.Label(self.frame_red, text="IP:").grid(row=0, column=0, sticky='w')
        self.entry_ip = tk.Entry(self.frame_red, width=20)
        self.entry_ip.grid(row=0, column=1, padx=5, pady=2)

        tk.Label(self.frame_red, text="Puerto:").grid(row=1, column=0, sticky='w')
        self.entry_puerto = tk.Entry(self.frame_red, width=10)
        self.entry_puerto.grid(row=1, column=1, padx=5, pady=2, sticky='w')

        # Configuración Windows
        self.frame_windows = tk.LabelFrame(frame, text="Impresora Windows", padx=10, pady=8)
        self.frame_windows.pack(fill='x', pady=3)

        tk.Label(self.frame_windows, text="Impresora:").pack(side='left')
        self.combo_windows = ttk.Combobox(self.frame_windows, width=25, state='readonly')
        self.combo_windows.pack(side='left', padx=10)

        tk.Button(
            self.frame_windows, text="Detectar",
            bg='#3498db', fg='white', relief='flat', padx=5,
            command=self._detectar_impresoras_windows
        ).pack(side='left')

        # Opciones adicionales
        frame_opciones = tk.LabelFrame(frame, text="Opciones", padx=10, pady=8)
        frame_opciones.pack(fill='x', pady=3)

        self.var_corte = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame_opciones, text="Corte de papel automático",
            variable=self.var_corte
        ).pack(anchor='w')

        self.var_cajon = tk.BooleanVar(value=False)
        tk.Checkbutton(
            frame_opciones, text="Abrir cajón de efectivo",
            variable=self.var_cajon
        ).pack(anchor='w')

        # Botones de acción
        frame_btns = tk.Frame(frame)
        frame_btns.pack(fill='x', pady=10)

        tk.Button(
            frame_btns, text="Probar Impresión",
            bg='#e67e22', fg='white',
            font=('Arial', 10, 'bold'), relief='flat', padx=15, pady=5,
            command=self._probar_impresion
        ).pack(side='left', padx=5)

        tk.Button(
            frame_btns, text="Guardar",
            bg='#27ae60', fg='white',
            font=('Arial', 10, 'bold'), relief='flat', padx=15, pady=5,
            command=self._guardar
        ).pack(side='right', padx=5)

        tk.Button(
            frame_btns, text="Cancelar",
            bg='#7f8c8d', fg='white',
            font=('Arial', 10), relief='flat', padx=15, pady=5,
            command=self.ventana.destroy
        ).pack(side='right', padx=5)

    def _toggle_tipo(self):
        """Muestra/oculta paneles según el tipo de conexión seleccionado"""
        tipo = self.var_tipo.get()
        # Ocultar todos
        self.frame_usb.pack_forget()
        self.frame_usb_directo.pack_forget()
        self.frame_red.pack_forget()
        self.frame_windows.pack_forget()
        # Mostrar el seleccionado
        if tipo == 'usb':
            self.frame_usb.pack(fill='x', pady=3)
        elif tipo == 'usb_directo':
            self.frame_usb_directo.pack(fill='x', pady=3)
        elif tipo == 'red':
            self.frame_red.pack(fill='x', pady=3)
        elif tipo == 'windows':
            self.frame_windows.pack(fill='x', pady=3)

    def _on_modelo_change(self, event=None):
        """Actualiza la info y valores por defecto al cambiar modelo"""
        seleccion = self.combo_modelo.get()
        clave = seleccion.split(' - ')[0] if seleccion else 'generic_80mm'
        info = self._modelos.get(clave, self._modelos['generic_80mm'])
        self.lbl_info_modelo.config(
            text=f"Papel: {info['ancho_papel']}mm | "
                 f"Chars/línea: {info['chars_linea']} | "
                 f"Corte auto: {'Sí' if info['soporta_corte'] else 'No'}"
        )
        # Auto-rellenar VID/PID si el modelo los tiene
        if info.get('vid') and info.get('pid'):
            self.entry_vid.delete(0, 'end')
            self.entry_vid.insert(0, info['vid'])
            self.entry_pid.delete(0, 'end')
            self.entry_pid.insert(0, info['pid'])

    def _cargar_config(self):
        """Carga la configuración actual en los controles"""
        # Modelo
        modelo = self.config.obtener('Impresora', 'modelo', 'generic_80mm')
        for v in self.combo_modelo['values']:
            if v.startswith(modelo):
                self.combo_modelo.set(v)
                break
        self._on_modelo_change()

        # Tipo de conexión
        tipo = self.config.obtener('Impresora', 'tipo', 'usb')
        self.var_tipo.set(tipo)

        # Red
        self.entry_ip.delete(0, 'end')
        self.entry_ip.insert(0, self.config.obtener('Impresora', 'ip_red', '192.168.1.50'))
        self.entry_puerto.delete(0, 'end')
        self.entry_puerto.insert(0, self.config.obtener('Impresora', 'puerto_red', '9100'))

        # USB Directo VID/PID
        self.entry_vid.delete(0, 'end')
        self.entry_vid.insert(0, self.config.obtener('Impresora', 'usb_vid', ''))
        self.entry_pid.delete(0, 'end')
        self.entry_pid.insert(0, self.config.obtener('Impresora', 'usb_pid', ''))

        # Opciones
        self.var_corte.set(
            self.config.obtener('Impresora', 'corte_papel', 'true').lower() == 'true'
        )
        self.var_cajon.set(
            self.config.obtener('Impresora', 'abrir_cajon', 'false').lower() == 'true'
        )

        # Detectar puertos COM y seleccionar el configurado
        self._detectar_puertos()
        puerto_com = self.config.obtener('Impresora', 'puerto_com', 'COM3')
        valores = self.combo_puertos['values']
        for v in valores:
            if v.startswith(puerto_com):
                self.combo_puertos.set(v)
                break

        # Detectar impresoras Windows y seleccionar la configurada
        self._detectar_impresoras_windows()
        nombre_win = self.config.obtener('Impresora', 'nombre_windows', '')
        valores_win = self.combo_windows['values']
        for v in valores_win:
            if v == nombre_win:
                self.combo_windows.set(v)
                break

        self._toggle_tipo()

    def _detectar_puertos(self):
        """Detecta automáticamente los puertos COM disponibles"""
        puertos = self.impresora.listar_puertos_com()
        if puertos:
            valores = [f"{p[0]} - {p[1]}" for p in puertos]
        else:
            valores = ['No se detectaron puertos']
        self.combo_puertos['values'] = valores
        if valores:
            self.combo_puertos.set(valores[0])

    def _detectar_impresoras_windows(self):
        """Detecta las impresoras instaladas en Windows"""
        impresoras = self.impresora.listar_impresoras_windows()
        if impresoras:
            self.combo_windows['values'] = impresoras
            self.combo_windows.set(impresoras[0])
        else:
            self.combo_windows['values'] = ['No se detectaron impresoras']
            self.combo_windows.set('No se detectaron impresoras')

    def _guardar(self):
        """Guarda la configuración y reconecta la impresora"""
        # Modelo
        seleccion_modelo = self.combo_modelo.get()
        clave_modelo = seleccion_modelo.split(' - ')[0] if seleccion_modelo else 'generic_80mm'
        self.config.establecer('Impresora', 'modelo', clave_modelo)

        # Tipo de conexión
        self.config.establecer('Impresora', 'tipo', self.var_tipo.get())

        if self.var_tipo.get() == 'usb':
            puerto = self.combo_puertos.get().split(' - ')[0] if self.combo_puertos.get() else 'COM3'
            self.config.establecer('Impresora', 'puerto_com', puerto)
        elif self.var_tipo.get() == 'usb_directo':
            vid = self.entry_vid.get().strip()
            pid = self.entry_pid.get().strip()
            if not vid or not pid:
                messagebox.showwarning("Aviso", "Ingrese VID y PID del dispositivo USB")
                return
            self.config.establecer('Impresora', 'usb_vid', vid)
            self.config.establecer('Impresora', 'usb_pid', pid)
        elif self.var_tipo.get() == 'red':
            ip = self.entry_ip.get().strip()
            puerto_red = self.entry_puerto.get().strip()
            if not ip:
                messagebox.showwarning("Aviso", "Ingrese la dirección IP")
                return
            self.config.establecer('Impresora', 'ip_red', ip)
            self.config.establecer('Impresora', 'puerto_red', puerto_red or '9100')
        elif self.var_tipo.get() == 'windows':
            nombre_win = self.combo_windows.get()
            if not nombre_win or nombre_win.startswith('No se'):
                messagebox.showwarning("Aviso", "Seleccione una impresora de Windows")
                return
            self.config.establecer('Impresora', 'nombre_windows', nombre_win)

        self.config.establecer('Impresora', 'corte_papel', str(self.var_corte.get()).lower())
        self.config.establecer('Impresora', 'abrir_cajon', str(self.var_cajon.get()).lower())

        # Reconectar con la nueva configuración
        self.impresora.conectar()

        messagebox.showinfo("Éxito", "Configuración de impresora guardada")
        self.ventana.destroy()

    def _probar_impresion(self):
        """Realiza una impresión de prueba"""
        self.impresora.conectar()
        exito, mensaje = self.impresora.imprimir_prueba()
        if exito:
            messagebox.showinfo("Prueba", "Impresión de prueba enviada correctamente")
        else:
            messagebox.showwarning("Prueba", f"Resultado:\n{mensaje}")
