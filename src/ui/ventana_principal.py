"""
ventana_principal.py - Ventana principal del sistema RestaurantPOS
Contiene el layout principal con: panel de mesas, pedidos activos,
resumen del día, barra de menú y estado del servidor.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import socket
import logging
from datetime import date, datetime

logger = logging.getLogger(__name__)

# Constantes de colores
COLOR_FONDO = '#2c3e50'
COLOR_PANEL = '#ecf0f1'
COLOR_ACENTO = '#3498db'
COLOR_VERDE = '#27ae60'
COLOR_NARANJA = '#e67e22'
COLOR_ROJO = '#e74c3c'
COLOR_GRIS = '#7f8c8d'


class VentanaPrincipal:
    """Ventana principal de la aplicación de escritorio"""

    def __init__(self, root, database, config_manager, impresora):
        self.root = root
        self.db = database
        self.config = config_manager
        self.impresora = impresora
        self.mesa_seleccionada = None

        self.root.title("RestaurantPOS - Sistema de Pedidos")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)

        self._crear_menu()
        self._crear_interfaz()
        self._actualizar_estado_servidor()
        self._actualizar_resumen()

        # Auto-actualización cada 10 segundos
        self._auto_actualizar()

    # =========================================================
    # BARRA DE MENÚ
    # =========================================================

    def _crear_menu(self):
        """Crea la barra de menú principal"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # Menú Archivo
        menu_archivo = tk.Menu(menubar, tearoff=0)
        menu_archivo.add_command(label="Exportar ventas del día", command=self._exportar_ventas)
        menu_archivo.add_separator()
        menu_archivo.add_command(label="Salir", command=self._cerrar_aplicacion)
        menubar.add_cascade(label="Archivo", menu=menu_archivo)

        # Menú Configuración
        menu_config = tk.Menu(menubar, tearoff=0)
        menu_config.add_command(label="Administrar Productos", command=self._abrir_productos)
        menu_config.add_command(label="Configurar Impresora", command=self._abrir_config_impresora)
        menubar.add_cascade(label="Configuración", menu=menu_config)

        # Menú Ayuda
        menu_ayuda = tk.Menu(menubar, tearoff=0)
        menu_ayuda.add_command(label="Acerca de", command=self._mostrar_acerca_de)
        menubar.add_cascade(label="Ayuda", menu=menu_ayuda)

    # =========================================================
    # INTERFAZ PRINCIPAL
    # =========================================================

    def _crear_interfaz(self):
        """Crea el layout principal con tres paneles"""
        # Frame contenedor
        self.frame_principal = tk.Frame(self.root, bg=COLOR_FONDO)
        self.frame_principal.pack(fill='both', expand=True)

        # Barra superior con logo, botones y estado del servidor
        self._crear_barra_superior()

        # Tres paneles principales
        frame_contenido = tk.Frame(self.frame_principal, bg=COLOR_FONDO)
        frame_contenido.pack(fill='both', expand=True, padx=10, pady=(0, 10))

        self._crear_panel_mesas(frame_contenido)
        self._crear_panel_pedidos(frame_contenido)
        self._crear_panel_resumen(frame_contenido)

    def _crear_barra_superior(self):
        """Crea la barra superior con título, botones y estado"""
        frame_superior = tk.Frame(self.frame_principal, bg=COLOR_FONDO, height=50)
        frame_superior.pack(fill='x', padx=10, pady=5)
        frame_superior.pack_propagate(False)

        tk.Label(
            frame_superior, text="RestaurantPOS",
            font=('Arial', 18, 'bold'), bg=COLOR_FONDO, fg='white'
        ).pack(side='left', padx=10)

        # Estado del servidor
        self.lbl_estado = tk.Label(
            frame_superior, text="Servidor: Iniciando...",
            font=('Arial', 10), bg=COLOR_FONDO, fg='#2ecc71'
        )
        self.lbl_estado.pack(side='right', padx=10)

        # Botones de acceso rápido
        btn_frame = tk.Frame(frame_superior, bg=COLOR_FONDO)
        btn_frame.pack(side='right', padx=10)

        tk.Button(
            btn_frame, text="Impresora", bg=COLOR_GRIS, fg='white',
            font=('Arial', 9), relief='flat', padx=10, pady=3,
            command=self._abrir_config_impresora
        ).pack(side='right', padx=5)

        tk.Button(
            btn_frame, text="Productos", bg=COLOR_GRIS, fg='white',
            font=('Arial', 9), relief='flat', padx=10, pady=3,
            command=self._abrir_productos
        ).pack(side='right', padx=5)

    # =========================================================
    # PANEL IZQUIERDO - MESAS
    # =========================================================

    def _crear_panel_mesas(self, parent):
        """Panel con grid de 20 mesas y botón de nuevo pedido"""
        frame_mesas = tk.LabelFrame(
            parent, text=" Mesas ", font=('Arial', 12, 'bold'),
            bg=COLOR_PANEL, fg='#2c3e50', padx=10, pady=10
        )
        frame_mesas.pack(side='left', fill='both', padx=(0, 5), expand=False)
        frame_mesas.config(width=270)

        # Grid de botones de mesas
        self.frame_grid_mesas = tk.Frame(frame_mesas, bg=COLOR_PANEL)
        self.frame_grid_mesas.pack(fill='both', expand=True)

        self.botones_mesas = {}
        self._actualizar_mesas()

        # Botón grande de nuevo pedido
        btn_nuevo = tk.Button(
            frame_mesas, text="+ Nuevo Pedido",
            bg=COLOR_VERDE, fg='white',
            font=('Arial', 12, 'bold'), relief='flat',
            padx=10, pady=10,
            command=self._nuevo_pedido
        )
        btn_nuevo.pack(fill='x', pady=(10, 0))

    def _actualizar_mesas(self):
        """Actualiza visualmente el grid de mesas con sus estados"""
        for widget in self.frame_grid_mesas.winfo_children():
            widget.destroy()

        mesas = self.db.obtener_mesas()
        self.botones_mesas = {}

        for i, mesa in enumerate(mesas):
            row = i // 4
            col = i % 4

            color = COLOR_VERDE if mesa['estado'] == 'libre' else COLOR_NARANJA
            texto = f"Mesa\n{mesa['id']}"

            btn = tk.Button(
                self.frame_grid_mesas, text=texto,
                bg=color, fg='white',
                font=('Arial', 9, 'bold'),
                width=6, height=2, relief='flat',
                command=lambda m=mesa['id']: self._seleccionar_mesa(m)
            )
            btn.grid(row=row, column=col, padx=3, pady=3, sticky='nsew')
            self.botones_mesas[mesa['id']] = btn

        # Configurar pesos del grid para distribución uniforme
        for i in range(4):
            self.frame_grid_mesas.columnconfigure(i, weight=1)
        for i in range(5):
            self.frame_grid_mesas.rowconfigure(i, weight=1)

    # =========================================================
    # PANEL CENTRAL - PEDIDOS ACTIVOS
    # =========================================================

    def _crear_panel_pedidos(self, parent):
        """Panel central que muestra los pedidos de la mesa seleccionada"""
        frame_pedidos = tk.LabelFrame(
            parent, text=" Pedidos de Mesa ",
            font=('Arial', 12, 'bold'),
            bg=COLOR_PANEL, fg='#2c3e50', padx=10, pady=10
        )
        frame_pedidos.pack(side='left', fill='both', padx=5, expand=True)

        self.lbl_mesa_seleccionada = tk.Label(
            frame_pedidos, text="Seleccione una mesa",
            font=('Arial', 14), bg=COLOR_PANEL
        )
        self.lbl_mesa_seleccionada.pack(pady=5)

        # Tabla de pedidos
        frame_tabla = tk.Frame(frame_pedidos, bg=COLOR_PANEL)
        frame_tabla.pack(fill='both', expand=True)

        columns = ('ID', 'Hora', 'Mesero', 'Total', 'Estado')
        self.tree_pedidos = ttk.Treeview(
            frame_tabla, columns=columns, show='headings', height=10
        )

        self.tree_pedidos.heading('ID', text='ID')
        self.tree_pedidos.heading('Hora', text='Hora')
        self.tree_pedidos.heading('Mesero', text='Mesero')
        self.tree_pedidos.heading('Total', text='Total')
        self.tree_pedidos.heading('Estado', text='Estado')

        self.tree_pedidos.column('ID', width=70, anchor='center')
        self.tree_pedidos.column('Hora', width=140, anchor='center')
        self.tree_pedidos.column('Mesero', width=100, anchor='center')
        self.tree_pedidos.column('Total', width=90, anchor='center')
        self.tree_pedidos.column('Estado', width=90, anchor='center')

        scrollbar = ttk.Scrollbar(frame_tabla, orient='vertical', command=self.tree_pedidos.yview)
        self.tree_pedidos.configure(yscrollcommand=scrollbar.set)
        self.tree_pedidos.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # Botones de acción
        frame_acciones = tk.Frame(frame_pedidos, bg=COLOR_PANEL)
        frame_acciones.pack(fill='x', pady=(10, 0))

        tk.Button(
            frame_acciones, text="Ver Detalle",
            bg=COLOR_ACENTO, fg='white', font=('Arial', 10),
            relief='flat', padx=10, pady=5,
            command=self._ver_detalle_pedido
        ).pack(side='left', padx=5)

        tk.Button(
            frame_acciones, text="Imprimir Cuenta",
            bg='#8e44ad', fg='white', font=('Arial', 10, 'bold'),
            relief='flat', padx=10, pady=5,
            command=self._imprimir_cuenta
        ).pack(side='left', padx=5)

        tk.Button(
            frame_acciones, text="Cancelar Platillo",
            bg=COLOR_NARANJA, fg='white', font=('Arial', 10),
            relief='flat', padx=10, pady=5,
            command=self._cancelar_platillo
        ).pack(side='left', padx=5)

        tk.Button(
            frame_acciones, text="Cancelar Mesa",
            bg=COLOR_ROJO, fg='white', font=('Arial', 10),
            relief='flat', padx=10, pady=5,
            command=self._cancelar_mesa
        ).pack(side='left', padx=5)

    # =========================================================
    # PANEL DERECHO - RESUMEN DEL DÍA
    # =========================================================

    def _crear_panel_resumen(self, parent):
        """Panel derecho con estadísticas de ventas del día"""
        frame_resumen = tk.LabelFrame(
            parent, text=" Resumen del Día ",
            font=('Arial', 12, 'bold'),
            bg=COLOR_PANEL, fg='#2c3e50', padx=10, pady=10
        )
        frame_resumen.pack(side='right', fill='both', padx=(5, 0), expand=False)
        frame_resumen.config(width=220)

        self.lbl_total_pedidos = tk.Label(
            frame_resumen, text="Pedidos: 0",
            font=('Arial', 16, 'bold'), bg=COLOR_PANEL
        )
        self.lbl_total_pedidos.pack(pady=15)

        self.lbl_total_ventas = tk.Label(
            frame_resumen, text="Ventas:\n$0.00",
            font=('Arial', 20, 'bold'), bg=COLOR_PANEL, fg=COLOR_VERDE
        )
        self.lbl_total_ventas.pack(pady=15)

        ttk.Separator(frame_resumen, orient='horizontal').pack(fill='x', pady=10)

        tk.Label(
            frame_resumen, text="Últimos Pedidos:",
            font=('Arial', 11, 'bold'), bg=COLOR_PANEL
        ).pack(anchor='w')

        self.lista_ultimos = tk.Listbox(
            frame_resumen, font=('Arial', 9), height=8, bg='white'
        )
        self.lista_ultimos.pack(fill='both', expand=True, pady=5)

    # =========================================================
    # ACCIONES Y ACTUALIZACIONES
    # =========================================================

    def _seleccionar_mesa(self, mesa_id):
        """Selecciona una mesa y carga sus pedidos"""
        self.mesa_seleccionada = mesa_id
        self.lbl_mesa_seleccionada.config(text=f"Mesa #{mesa_id}")
        self._actualizar_pedidos_mesa()

    def _actualizar_pedidos_mesa(self):
        """Carga los pedidos de la mesa seleccionada en la tabla"""
        if not self.mesa_seleccionada:
            return

        for item in self.tree_pedidos.get_children():
            self.tree_pedidos.delete(item)

        pedidos = self.db.obtener_pedidos_mesa(self.mesa_seleccionada)
        for pedido in pedidos:
            self.tree_pedidos.insert('', 'end', values=(
                f"P-{pedido['id']:03d}",
                pedido['fecha_hora'],
                pedido.get('mesero', 'N/A'),
                f"${pedido['total']:.2f}",
                pedido['estado']
            ))

    def _actualizar_resumen(self):
        """Actualiza el panel de resumen con datos del día"""
        try:
            resumen = self.db.obtener_resumen_dia()
            self.lbl_total_pedidos.config(
                text=f"Pedidos: {resumen['total_pedidos']}"
            )
            self.lbl_total_ventas.config(
                text=f"Ventas:\n${resumen['total_ventas']:.2f}"
            )

            # Últimos pedidos del día
            self.lista_ultimos.delete(0, 'end')
            pedidos = self.db.obtener_pedidos_del_dia()
            for pedido in pedidos[:8]:
                self.lista_ultimos.insert(
                    'end',
                    f"P-{pedido['id']:03d}  Mesa {pedido['mesa']}  ${pedido['total']:.2f}"
                )
        except Exception as e:
            logger.error(f"Error al actualizar resumen: {e}")

    def _actualizar_estado_servidor(self):
        """Muestra la IP y puerto del servidor en la barra superior"""
        ip = self._obtener_ip_local()
        puerto = self.config.obtener('Servidor', 'puerto', '8000')
        self.lbl_estado.config(
            text=f"Servidor activo en http://{ip}:{puerto}"
        )

    def _obtener_ip_local(self):
        """Obtiene la IP local de la PC"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _auto_actualizar(self):
        """Auto-actualiza todos los paneles cada 10 segundos"""
        self._actualizar_mesas()
        self._actualizar_resumen()
        if self.mesa_seleccionada:
            self._actualizar_pedidos_mesa()
        self.root.after(10000, self._auto_actualizar)

    # =========================================================
    # VENTANAS SECUNDARIAS
    # =========================================================

    def _nuevo_pedido(self):
        """Abre la ventana de nuevo pedido para la mesa seleccionada"""
        if not self.mesa_seleccionada:
            messagebox.showwarning("Aviso", "Seleccione una mesa primero")
            return

        from ui.ventana_pedido import VentanaPedido
        VentanaPedido(
            self.root, self.db, self.config, self.impresora,
            self.mesa_seleccionada, callback=self._auto_actualizar
        )

    def _ver_detalle_pedido(self):
        """Muestra el detalle del pedido seleccionado en la tabla"""
        seleccion = self.tree_pedidos.selection()
        if not seleccion:
            messagebox.showwarning("Aviso", "Seleccione un pedido")
            return

        valores = self.tree_pedidos.item(seleccion[0], 'values')
        pedido_id = int(valores[0].replace('P-', ''))
        detalle = self.db.obtener_detalle_pedido(pedido_id)

        # Crear ventana de detalle
        ventana = tk.Toplevel(self.root)
        ventana.title(f"Detalle del Pedido {valores[0]}")
        ventana.geometry("450x400")
        ventana.transient(self.root)
        ventana.grab_set()

        tk.Label(
            ventana, text=f"Pedido {valores[0]}",
            font=('Arial', 14, 'bold')
        ).pack(pady=10)

        frame_detalle = tk.Frame(ventana)
        frame_detalle.pack(fill='both', expand=True, padx=10)

        cols = ('Producto', 'Cant', 'P.Unit', 'Subtotal')
        tree = ttk.Treeview(frame_detalle, columns=cols, show='headings', height=10)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=100, anchor='center')
        tree.column('Producto', width=160)
        tree.pack(fill='both', expand=True)

        for item in detalle:
            tree.insert('', 'end', values=(
                item['producto_nombre'],
                item['cantidad'],
                f"${item['precio_unitario']:.2f}",
                f"${item['subtotal']:.2f}"
            ))

        # Mostrar notas si existen
        if detalle and detalle[0].get('notas'):
            tk.Label(
                ventana, text=f"Notas: {detalle[0]['notas']}",
                font=('Arial', 10, 'italic'), fg='gray'
            ).pack(pady=5)

        tk.Label(
            ventana, text=f"Total: {valores[3]}",
            font=('Arial', 14, 'bold')
        ).pack(pady=5)

        tk.Button(
            ventana, text="Cerrar", command=ventana.destroy,
            bg=COLOR_GRIS, fg='white', font=('Arial', 10),
            relief='flat', padx=20, pady=5
        ).pack(pady=10)

    def _imprimir_cuenta(self):
        """Imprime la cuenta total de la mesa y la libera"""
        if not self.mesa_seleccionada:
            messagebox.showwarning("Aviso", "Seleccione una mesa primero")
            return

        # Verificar que la mesa esté ocupada
        mesas = self.db.obtener_mesas()
        mesa_info = next((m for m in mesas if m['id'] == self.mesa_seleccionada), None)
        if not mesa_info or mesa_info['estado'] == 'libre':
            messagebox.showwarning("Aviso", f"La Mesa #{self.mesa_seleccionada} está libre")
            return

        # Obtener cuenta completa de la mesa
        cuenta = self.db.obtener_cuenta_mesa(self.mesa_seleccionada)
        if not cuenta['items']:
            messagebox.showwarning("Aviso", f"No hay pedidos en la Mesa #{self.mesa_seleccionada}")
            return

        # Confirmar impresión
        total = cuenta['total']
        num_pedidos = len(cuenta['pedidos'])
        if not messagebox.askyesno(
            "Imprimir Cuenta",
            f"Mesa #{self.mesa_seleccionada}\n"
            f"Pedidos: {num_pedidos}\n"
            f"Total: ${total:.2f}\n\n"
            f"¿Imprimir cuenta y liberar mesa?"
        ):
            return

        # Imprimir cuenta
        cuenta_data = {
            'mesa': self.mesa_seleccionada,
            'items': cuenta['items'],
            'pedidos': cuenta['pedidos'],
            'total': total,
            'fecha_hora': datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
        }

        self.impresora.conectar()
        impreso, mensaje = self.impresora.imprimir_cuenta(cuenta_data)

        # Eliminar pedidos incluidos en la cuenta
        pedido_ids = [p['id'] for p in cuenta['pedidos']]
        self.db.eliminar_pedidos_cuenta(pedido_ids)

        # Liberar mesa sin importar si imprimió o no
        self.db.actualizar_mesa(self.mesa_seleccionada, 'libre')
        self._actualizar_mesas()
        self._actualizar_pedidos_mesa()
        self._actualizar_resumen()

        if impreso:
            messagebox.showinfo("Éxito",
                f"Cuenta de Mesa #{self.mesa_seleccionada} impresa.\n"
                f"Total: ${total:.2f}\n"
                f"Mesa liberada.")
        else:
            messagebox.showwarning("Aviso",
                f"Mesa #{self.mesa_seleccionada} liberada.\n"
                f"Total: ${total:.2f}\n{mensaje}")

    def _cancelar_platillo(self):
        """Abre ventana para seleccionar y cancelar un platillo individual"""
        if not self.mesa_seleccionada:
            messagebox.showwarning("Aviso", "Seleccione una mesa primero")
            return

        mesas = self.db.obtener_mesas()
        mesa_info = next((m for m in mesas if m['id'] == self.mesa_seleccionada), None)
        if not mesa_info or mesa_info['estado'] == 'libre':
            messagebox.showwarning("Aviso", f"La Mesa #{self.mesa_seleccionada} está libre")
            return

        cuenta = self.db.obtener_cuenta_mesa(self.mesa_seleccionada)
        if not cuenta['items']:
            messagebox.showwarning("Aviso", f"No hay platillos en la Mesa #{self.mesa_seleccionada}")
            return

        ventana = tk.Toplevel(self.root)
        ventana.title(f"Cancelar Platillo - Mesa #{self.mesa_seleccionada}")
        ventana.geometry("500x400")
        ventana.transient(self.root)
        ventana.grab_set()

        tk.Label(
            ventana, text=f"Mesa #{self.mesa_seleccionada} - Seleccione platillo a cancelar",
            font=('Arial', 12, 'bold')
        ).pack(pady=10)

        frame_lista = tk.Frame(ventana)
        frame_lista.pack(fill='both', expand=True, padx=10)

        cols = ('Producto', 'Cant', 'Subtotal')
        tree = ttk.Treeview(frame_lista, columns=cols, show='headings', height=12)
        tree.heading('Producto', text='Producto')
        tree.heading('Cant', text='Cant')
        tree.heading('Subtotal', text='Subtotal')
        tree.column('Producto', width=220)
        tree.column('Cant', width=60, anchor='center')
        tree.column('Subtotal', width=100, anchor='center')
        tree.pack(fill='both', expand=True)

        detalle_ids = []
        for item in cuenta['items']:
            tree.insert('', 'end', values=(
                item['producto_nombre'],
                item['cantidad'],
                f"${item['subtotal']:.2f}"
            ))
            detalle_ids.append(item['id'])

        def confirmar_cancelacion():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Aviso", "Seleccione un platillo")
                return
            idx = tree.index(sel[0])
            did = detalle_ids[idx]
            nombre = tree.item(sel[0], 'values')[0]

            if not messagebox.askyesno("Confirmar", f"¿Cancelar '{nombre}' de Mesa #{self.mesa_seleccionada}?"):
                return

            item_cancelado = self.db.cancelar_detalle_item(did)
            if not item_cancelado:
                messagebox.showerror("Error", "No se pudo cancelar el platillo")
                return

            # Imprimir ticket de cancelación
            cancel_data = {
                'mesa': self.mesa_seleccionada,
                'items': [item_cancelado],
                'tipo': 'platillo',
                'fecha_hora': datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
            }
            self.impresora.conectar()
            self.impresora.imprimir_cancelacion(cancel_data)

            # Verificar si la mesa quedó sin pedidos
            cuenta_nueva = self.db.obtener_cuenta_mesa(self.mesa_seleccionada)
            if not cuenta_nueva['items']:
                self.db.actualizar_mesa(self.mesa_seleccionada, 'libre')

            self._actualizar_mesas()
            self._actualizar_pedidos_mesa()
            self._actualizar_resumen()
            ventana.destroy()
            messagebox.showinfo("Éxito", f"Platillo '{nombre}' cancelado")

        tk.Button(
            ventana, text="Cancelar Platillo", bg=COLOR_NARANJA, fg='white',
            font=('Arial', 11, 'bold'), relief='flat', padx=15, pady=8,
            command=confirmar_cancelacion
        ).pack(pady=10)

    def _cancelar_mesa(self):
        """Cancela todos los pedidos de la mesa, imprime cancelación y libera la mesa"""
        if not self.mesa_seleccionada:
            messagebox.showwarning("Aviso", "Seleccione una mesa primero")
            return

        mesas = self.db.obtener_mesas()
        mesa_info = next((m for m in mesas if m['id'] == self.mesa_seleccionada), None)
        if not mesa_info or mesa_info['estado'] == 'libre':
            messagebox.showwarning("Aviso", f"La Mesa #{self.mesa_seleccionada} está libre")
            return

        cuenta = self.db.obtener_cuenta_mesa(self.mesa_seleccionada)
        if not cuenta['items']:
            messagebox.showwarning("Aviso", f"No hay pedidos en la Mesa #{self.mesa_seleccionada}")
            return

        total = cuenta['total']
        if not messagebox.askyesno(
            "Cancelar Mesa",
            f"¿Cancelar TODOS los pedidos de Mesa #{self.mesa_seleccionada}?\n"
            f"Total a cancelar: ${total:.2f}\n\n"
            f"Esta acción no se puede deshacer."
        ):
            return

        items_cancelados = self.db.cancelar_pedidos_mesa(self.mesa_seleccionada)

        # Imprimir ticket de cancelación
        cancel_data = {
            'mesa': self.mesa_seleccionada,
            'items': items_cancelados,
            'tipo': 'mesa',
            'fecha_hora': datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
        }
        self.impresora.conectar()
        impreso, mensaje = self.impresora.imprimir_cancelacion(cancel_data)

        # Liberar mesa
        self.db.actualizar_mesa(self.mesa_seleccionada, 'libre')
        self._actualizar_mesas()
        self._actualizar_pedidos_mesa()
        self._actualizar_resumen()

        if impreso:
            messagebox.showinfo("Éxito",
                f"Mesa #{self.mesa_seleccionada} cancelada.\n"
                f"Total cancelado: ${total:.2f}\n"
                f"Ticket de cancelación impreso.")
        else:
            messagebox.showwarning("Aviso",
                f"Mesa #{self.mesa_seleccionada} cancelada.\n"
                f"Total cancelado: ${total:.2f}\n{mensaje}")

    def _abrir_productos(self):
        """Abre la ventana de administración de productos"""
        from ui.ventana_productos import VentanaProductos
        VentanaProductos(self.root, self.db)

    def _abrir_config_impresora(self):
        """Abre la ventana de configuración de impresora"""
        from ui.ventana_impresora import VentanaImpresora
        VentanaImpresora(self.root, self.config, self.impresora)

    def _exportar_ventas(self):
        """Exporta las ventas del día a un archivo de texto"""
        ruta = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Archivo de texto", "*.txt")],
            initialfile=f"ventas_{date.today().strftime('%Y%m%d')}.txt"
        )

        if not ruta:
            return

        try:
            resumen = self.db.obtener_resumen_dia()
            pedidos = self.db.obtener_pedidos_del_dia()

            with open(ruta, 'w', encoding='utf-8') as f:
                f.write(f"REPORTE DE VENTAS - {date.today().strftime('%d/%m/%Y')}\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Total de pedidos: {resumen['total_pedidos']}\n")
                f.write(f"Total de ventas: ${resumen['total_ventas']:.2f}\n\n")
                f.write("-" * 50 + "\n")

                for pedido in pedidos:
                    f.write(
                        f"Pedido P-{pedido['id']:03d} | Mesa {pedido['mesa']} | "
                        f"${pedido['total']:.2f} | {pedido['estado']}\n"
                    )

            messagebox.showinfo("Éxito", f"Ventas exportadas a:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {e}")

    def _mostrar_acerca_de(self):
        """Muestra información del programa"""
        messagebox.showinfo(
            "Acerca de",
            "RestaurantPOS v1.0\n\n"
            "Sistema de pedidos para restaurante\n"
            "con soporte para comandera térmica\n"
            "y tablets Android.\n\n"
            "Arquitectura cliente-servidor por WiFi local."
        )

    def _cerrar_aplicacion(self):
        """Cierre limpio de la aplicación con confirmación"""
        if messagebox.askyesno("Cerrar", "¿Desea cerrar RestaurantPOS?"):
            self.root.destroy()
