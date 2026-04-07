"""
ventana_pedido.py - Ventana de toma de pedido (versión escritorio)
Se abre al hacer clic en una mesa desde la ventana principal.
Permite seleccionar productos, manejar carrito y enviar a comandera.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class VentanaPedido:
    """Ventana para tomar pedidos en una mesa específica"""

    def __init__(self, parent, database, config_manager, impresora, mesa_id, callback=None):
        self.db = database
        self.config = config_manager
        self.impresora = impresora
        self.mesa_id = mesa_id
        self.callback = callback
        self.carrito = []  # Lista de {'nombre', 'precio_unitario', 'cantidad', 'tipo', 'nota'}

        self.ventana = tk.Toplevel(parent)
        self.ventana.title(f"Mesa #{mesa_id} - Pedido actual")
        self.ventana.geometry("900x600")
        self.ventana.transient(parent)
        self.ventana.grab_set()

        self._crear_interfaz()
        self._cargar_productos()

    def _crear_interfaz(self):
        """Crea el layout de la ventana de pedido"""
        # Header
        frame_header = tk.Frame(self.ventana, bg='#2c3e50', height=40)
        frame_header.pack(fill='x')
        frame_header.pack_propagate(False)

        tk.Label(
            frame_header, text=f"Mesa #{self.mesa_id} - Nuevo Pedido",
            font=('Arial', 14, 'bold'), bg='#2c3e50', fg='white'
        ).pack(side='left', padx=15)

        # Contenido principal
        frame_contenido = tk.Frame(self.ventana)
        frame_contenido.pack(fill='both', expand=True, padx=10, pady=10)

        # Panel izquierdo: Productos con pestañas
        frame_productos = tk.LabelFrame(
            frame_contenido, text=" Productos ",
            font=('Arial', 11, 'bold'), padx=5, pady=5
        )
        frame_productos.pack(side='left', fill='both', expand=True, padx=(0, 5))

        self.notebook = ttk.Notebook(frame_productos)
        self.notebook.pack(fill='both', expand=True)

        self.frame_tab_plat = tk.Frame(self.notebook)
        self.notebook.add(self.frame_tab_plat, text=" Platillos ")

        self.frame_tab_beb = tk.Frame(self.notebook)
        self.notebook.add(self.frame_tab_beb, text=" Bebidas ")

        self.frame_tab_ext = tk.Frame(self.notebook)
        self.notebook.add(self.frame_tab_ext, text=" Extras ")

        # Crear listas de productos con botón agregar
        self.lista_platillos = self._crear_lista_productos(self.frame_tab_plat)
        self.lista_bebidas = self._crear_lista_productos(self.frame_tab_beb)
        self.lista_extras = self._crear_lista_productos(self.frame_tab_ext)

        # Panel derecho: Carrito
        frame_carrito = tk.LabelFrame(
            frame_contenido, text=" Pedido Actual ",
            font=('Arial', 11, 'bold'), padx=5, pady=5
        )
        frame_carrito.pack(side='right', fill='both', expand=True, padx=(5, 0))
        frame_carrito.config(width=380)

        # Tabla del carrito
        cols = ('Producto', 'Cant', 'P.Unit', 'Subtotal')
        self.tree_carrito = ttk.Treeview(frame_carrito, columns=cols, show='headings', height=10)
        for col in cols:
            self.tree_carrito.heading(col, text=col)
        self.tree_carrito.column('Producto', width=140)
        self.tree_carrito.column('Cant', width=50, anchor='center')
        self.tree_carrito.column('P.Unit', width=70, anchor='center')
        self.tree_carrito.column('Subtotal', width=70, anchor='center')
        self.tree_carrito.pack(fill='both', expand=True)

        # Controles de cantidad
        frame_cant = tk.Frame(frame_carrito)
        frame_cant.pack(fill='x', pady=5)

        tk.Label(frame_cant, text="Cantidad:").pack(side='left', padx=5)
        self.spin_cantidad = tk.Spinbox(frame_cant, from_=1, to=50, width=5)
        self.spin_cantidad.pack(side='left', padx=5)

        tk.Button(
            frame_cant, text="Modificar", bg='#3498db', fg='white',
            relief='flat', padx=10, command=self._modificar_cantidad
        ).pack(side='left', padx=5)
        tk.Button(
            frame_cant, text="Eliminar", bg='#e74c3c', fg='white',
            relief='flat', padx=10, command=self._eliminar_del_carrito
        ).pack(side='left', padx=5)
        tk.Button(
            frame_cant, text="Nota", bg='#8e44ad', fg='white',
            relief='flat', padx=10, command=self._agregar_nota
        ).pack(side='left', padx=5)

        # Totales
        frame_totales = tk.Frame(frame_carrito, bg='#ecf0f1', padx=10, pady=5)
        frame_totales.pack(fill='x', pady=5)

        self.lbl_subtotal = tk.Label(
            frame_totales, text="Subtotal: $0.00",
            font=('Arial', 11), bg='#ecf0f1', anchor='e'
        )
        self.lbl_subtotal.pack(fill='x')

        iva_pct = self.config.obtener('Restaurante', 'iva', '16')
        self.lbl_iva = tk.Label(
            frame_totales, text=f"IVA ({iva_pct}%): $0.00",
            font=('Arial', 11), bg='#ecf0f1', anchor='e'
        )
        self.lbl_iva.pack(fill='x')

        self.lbl_total = tk.Label(
            frame_totales, text="TOTAL: $0.00",
            font=('Arial', 14, 'bold'), bg='#ecf0f1', anchor='e'
        )
        self.lbl_total.pack(fill='x')

        # Botones de acción
        frame_acciones = tk.Frame(frame_carrito)
        frame_acciones.pack(fill='x', pady=5)

        tk.Button(
            frame_acciones, text="Enviar a Comandera",
            bg='#e67e22', fg='white', font=('Arial', 12, 'bold'),
            relief='flat', padx=15, pady=8,
            command=self._enviar_pedido
        ).pack(fill='x', pady=2)

        tk.Button(
            frame_acciones, text="Cancelar Pedido",
            bg='#e74c3c', fg='white', font=('Arial', 10),
            relief='flat', padx=10, pady=5,
            command=self._cancelar_pedido
        ).pack(fill='x', pady=2)

    def _crear_lista_productos(self, parent):
        """Crea un treeview con lista de productos y botón para agregar"""
        frame = tk.Frame(parent)
        frame.pack(fill='both', expand=True)

        cols = ('Nombre', 'Precio')
        tree = ttk.Treeview(frame, columns=cols, show='headings', height=15)
        tree.heading('Nombre', text='Nombre')
        tree.heading('Precio', text='Precio')
        tree.column('Nombre', width=200)
        tree.column('Precio', width=80, anchor='center')

        scrollbar = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        btn = tk.Button(
            parent, text="+ Agregar al pedido",
            bg='#27ae60', fg='white',
            font=('Arial', 10, 'bold'), relief='flat', pady=5,
            command=lambda t=tree: self._agregar_producto(t)
        )
        btn.pack(fill='x', pady=5)

        return tree

    def _cargar_productos(self):
        """Carga todos los productos disponibles en sus listas"""
        for p in self.db.obtener_platillos():
            if p.get('disponible', 1):
                self.lista_platillos.insert(
                    '', 'end',
                    values=(p['nombre'], f"${p['precio']:.2f}"),
                    tags=(str(p['precio']), 'platillo')
                )

        for b in self.db.obtener_bebidas():
            if b.get('disponible', 1):
                self.lista_bebidas.insert(
                    '', 'end',
                    values=(b['nombre'], f"${b['precio']:.2f}"),
                    tags=(str(b['precio']), 'bebida')
                )

        for e in self.db.obtener_extras():
            if e.get('disponible', 1):
                self.lista_extras.insert(
                    '', 'end',
                    values=(e['nombre'], f"${e['precio_extra']:.2f}"),
                    tags=(str(e['precio_extra']), 'extra')
                )

    def _agregar_producto(self, tree):
        """Agrega el producto seleccionado al carrito"""
        seleccion = tree.selection()
        if not seleccion:
            messagebox.showwarning("Aviso", "Seleccione un producto")
            return

        item = tree.item(seleccion[0])
        nombre = item['values'][0]
        precio = float(item['tags'][0])
        tipo = item['tags'][1]

        # Si ya existe en el carrito, incrementar cantidad
        for prod in self.carrito:
            if prod['nombre'] == nombre:
                prod['cantidad'] += 1
                self._actualizar_carrito()
                return

        self.carrito.append({
            'nombre': nombre,
            'precio_unitario': precio,
            'cantidad': 1,
            'tipo': tipo,
            'nota': ''
        })
        self._actualizar_carrito()

    def _actualizar_carrito(self):
        """Refresca la vista del carrito y recalcula totales"""
        for item in self.tree_carrito.get_children():
            self.tree_carrito.delete(item)

        subtotal = 0
        for prod in self.carrito:
            sub = prod['cantidad'] * prod['precio_unitario']
            subtotal += sub
            nombre_display = prod['nombre']
            if prod.get('nota'):
                nombre_display += ' *'
            self.tree_carrito.insert('', 'end', values=(
                nombre_display, prod['cantidad'],
                f"${prod['precio_unitario']:.2f}", f"${sub:.2f}"
            ))

        iva_pct = float(self.config.obtener('Restaurante', 'iva', '16'))
        iva = subtotal * (iva_pct / 100)
        total = subtotal + iva

        self.lbl_subtotal.config(text=f"Subtotal: ${subtotal:.2f}")
        self.lbl_iva.config(text=f"IVA ({iva_pct:.0f}%): ${iva:.2f}")
        self.lbl_total.config(text=f"TOTAL: ${total:.2f}")

    def _modificar_cantidad(self):
        """Modifica la cantidad de un producto seleccionado en el carrito"""
        seleccion = self.tree_carrito.selection()
        if not seleccion:
            messagebox.showwarning("Aviso", "Seleccione un producto del carrito")
            return

        idx = self.tree_carrito.index(seleccion[0])
        try:
            nueva_cant = int(self.spin_cantidad.get())
            if nueva_cant < 1:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Aviso", "Cantidad inválida")
            return

        self.carrito[idx]['cantidad'] = nueva_cant
        self._actualizar_carrito()

    def _eliminar_del_carrito(self):
        """Elimina un producto del carrito"""
        seleccion = self.tree_carrito.selection()
        if not seleccion:
            messagebox.showwarning("Aviso", "Seleccione un producto del carrito")
            return

        idx = self.tree_carrito.index(seleccion[0])
        del self.carrito[idx]
        self._actualizar_carrito()

    def _agregar_nota(self):
        """Abre un diálogo para agregar/editar nota al producto seleccionado"""
        seleccion = self.tree_carrito.selection()
        if not seleccion:
            messagebox.showwarning("Aviso", "Seleccione un producto del carrito")
            return

        idx = self.tree_carrito.index(seleccion[0])
        prod = self.carrito[idx]

        dialogo = tk.Toplevel(self.ventana)
        dialogo.title(f"Nota - {prod['nombre']}")
        dialogo.geometry("350x150")
        dialogo.transient(self.ventana)
        dialogo.grab_set()

        tk.Label(
            dialogo, text=f"Nota para: {prod['nombre']}",
            font=('Arial', 11, 'bold')
        ).pack(pady=(10, 5))

        txt_nota = tk.Text(dialogo, height=3, width=40)
        txt_nota.pack(padx=10, fill='x')
        txt_nota.insert('1.0', prod.get('nota', ''))
        txt_nota.focus_set()

        def guardar():
            prod['nota'] = txt_nota.get('1.0', 'end').strip()
            self._actualizar_carrito()
            dialogo.destroy()

        tk.Button(
            dialogo, text="Guardar", bg='#27ae60', fg='white',
            font=('Arial', 10, 'bold'), relief='flat', padx=15, pady=5,
            command=guardar
        ).pack(pady=10)

    def _enviar_pedido(self):
        """Guarda el pedido en BD e imprime el ticket en la comandera"""
        if not self.carrito:
            messagebox.showwarning("Aviso", "El carrito está vacío")
            return

        iva_pct = float(self.config.obtener('Restaurante', 'iva', '16'))
        subtotal = sum(p['cantidad'] * p['precio_unitario'] for p in self.carrito)
        iva = subtotal * (iva_pct / 100)
        total = subtotal + iva

        fecha_hora = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Guardar en base de datos
        pedido_id = self.db.crear_pedido(fecha_hora, self.mesa_id, 'Escritorio', total)

        for prod in self.carrito:
            sub = prod['cantidad'] * prod['precio_unitario']
            self.db.agregar_detalle_pedido(
                pedido_id, prod['nombre'], prod['cantidad'],
                prod['precio_unitario'], sub, prod.get('nota', '')
            )

        # Actualizar estado de mesa
        self.db.actualizar_mesa(self.mesa_id, 'ocupada')

        # Imprimir ticket
        pedido_impresion = {
            'fecha_hora': datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
            'mesa': self.mesa_id,
            'pedido_id': f'P-{pedido_id:03d}',
            'mesero': 'Escritorio',
            'items': self.carrito,
            'subtotal': subtotal,
            'iva': iva,
            'total': total
        }

        impreso, mensaje = self.impresora.imprimir_pedido(pedido_impresion)

        if impreso:
            messagebox.showinfo("Éxito", f"Pedido P-{pedido_id:03d} enviado a comandera")
        else:
            messagebox.showwarning("Aviso", f"Pedido guardado.\n{mensaje}")

        if self.callback:
            self.callback()
        self.ventana.destroy()

    def _cancelar_pedido(self):
        """Cancela el pedido actual y cierra la ventana"""
        if self.carrito:
            if not messagebox.askyesno("Confirmar", "¿Cancelar el pedido?"):
                return
        self.ventana.destroy()
