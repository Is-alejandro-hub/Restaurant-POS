"""
ventana_productos.py - Ventana de administración de productos
CRUD completo para Platillos, Bebidas, Extras y Categorías.
Ventana independiente que se abre desde el menú Configuración.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging

logger = logging.getLogger(__name__)


class VentanaProductos:
    """Ventana con pestañas para administrar todos los tipos de productos"""

    def __init__(self, parent, database):
        self.db = database

        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Administración de Productos")
        self.ventana.geometry("900x600")
        self.ventana.transient(parent)
        self.ventana.grab_set()

        # IDs de productos seleccionados para edición
        self.platillo_seleccionado_id = None
        self.bebida_seleccionada_id = None
        self.extra_seleccionado_id = None
        self.categoria_seleccionada_id = None

        # Mapeo de categorías
        self.categorias_map = {}
        self.categorias_map_inv = {}

        self._crear_interfaz()
        self._cargar_datos()

    # =========================================================
    # INTERFAZ CON PESTAÑAS
    # =========================================================

    def _crear_interfaz(self):
        """Crea las 4 pestañas: Platillos, Bebidas, Extras, Categorías"""
        self.notebook = ttk.Notebook(self.ventana)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        self.frame_platillos = tk.Frame(self.notebook)
        self.notebook.add(self.frame_platillos, text=" Platillos ")
        self._crear_tab_platillos()

        self.frame_bebidas = tk.Frame(self.notebook)
        self.notebook.add(self.frame_bebidas, text=" Bebidas ")
        self._crear_tab_bebidas()

        self.frame_extras = tk.Frame(self.notebook)
        self.notebook.add(self.frame_extras, text=" Extras ")
        self._crear_tab_extras()

        self.frame_categorias = tk.Frame(self.notebook)
        self.notebook.add(self.frame_categorias, text=" Categorías ")
        self._crear_tab_categorias()

    # =========================================================
    # PESTAÑA PLATILLOS
    # =========================================================

    def _crear_tab_platillos(self):
        frame_form = tk.LabelFrame(self.frame_platillos, text="Datos del Platillo", padx=10, pady=10)
        frame_form.pack(fill='x', padx=10, pady=5)

        tk.Label(frame_form, text="Nombre:").grid(row=0, column=0, sticky='w', pady=2)
        self.entry_plat_nombre = tk.Entry(frame_form, width=30)
        self.entry_plat_nombre.grid(row=0, column=1, padx=5, pady=2)

        tk.Label(frame_form, text="Precio:").grid(row=0, column=2, sticky='w', pady=2)
        self.entry_plat_precio = tk.Entry(frame_form, width=15)
        self.entry_plat_precio.grid(row=0, column=3, padx=5, pady=2)

        tk.Label(frame_form, text="Categoría:").grid(row=1, column=0, sticky='w', pady=2)
        self.combo_plat_cat = ttk.Combobox(frame_form, width=27, state='readonly')
        self.combo_plat_cat.grid(row=1, column=1, padx=5, pady=2)

        tk.Label(frame_form, text="Disponible:").grid(row=1, column=2, sticky='w', pady=2)
        self.var_plat_disp = tk.BooleanVar(value=True)
        tk.Checkbutton(frame_form, variable=self.var_plat_disp).grid(row=1, column=3, sticky='w', padx=5)

        frame_btns = tk.Frame(frame_form)
        frame_btns.grid(row=2, column=0, columnspan=4, pady=10)

        tk.Button(frame_btns, text="Guardar", bg='#27ae60', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._guardar_platillo).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Actualizar", bg='#3498db', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._actualizar_platillo).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Eliminar", bg='#e74c3c', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._eliminar_platillo).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Limpiar", bg='#7f8c8d', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._limpiar_form_platillo).pack(side='left', padx=5)

        # Tabla
        frame_tabla = tk.Frame(self.frame_platillos)
        frame_tabla.pack(fill='both', expand=True, padx=10, pady=5)

        cols = ('ID', 'Nombre', 'Precio', 'Categoría', 'Disponible')
        self.tree_platillos = ttk.Treeview(frame_tabla, columns=cols, show='headings', height=12)
        for col in cols:
            self.tree_platillos.heading(col, text=col)
            self.tree_platillos.column(col, width=120, anchor='center')
        self.tree_platillos.column('ID', width=50)
        self.tree_platillos.column('Nombre', width=200)

        scrollbar = ttk.Scrollbar(frame_tabla, orient='vertical', command=self.tree_platillos.yview)
        self.tree_platillos.configure(yscrollcommand=scrollbar.set)
        self.tree_platillos.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.tree_platillos.bind('<<TreeviewSelect>>', self._seleccionar_platillo)

    # =========================================================
    # PESTAÑA BEBIDAS
    # =========================================================

    def _crear_tab_bebidas(self):
        frame_form = tk.LabelFrame(self.frame_bebidas, text="Datos de la Bebida", padx=10, pady=10)
        frame_form.pack(fill='x', padx=10, pady=5)

        tk.Label(frame_form, text="Nombre:").grid(row=0, column=0, sticky='w', pady=2)
        self.entry_beb_nombre = tk.Entry(frame_form, width=30)
        self.entry_beb_nombre.grid(row=0, column=1, padx=5, pady=2)

        tk.Label(frame_form, text="Precio:").grid(row=0, column=2, sticky='w', pady=2)
        self.entry_beb_precio = tk.Entry(frame_form, width=15)
        self.entry_beb_precio.grid(row=0, column=3, padx=5, pady=2)

        tk.Label(frame_form, text="Tamaño:").grid(row=1, column=0, sticky='w', pady=2)
        self.combo_beb_tam = ttk.Combobox(frame_form, width=27, state='readonly',
                                           values=['chico', 'mediano', 'grande'])
        self.combo_beb_tam.grid(row=1, column=1, padx=5, pady=2)
        self.combo_beb_tam.set('mediano')

        tk.Label(frame_form, text="Disponible:").grid(row=1, column=2, sticky='w', pady=2)
        self.var_beb_disp = tk.BooleanVar(value=True)
        tk.Checkbutton(frame_form, variable=self.var_beb_disp).grid(row=1, column=3, sticky='w', padx=5)

        frame_btns = tk.Frame(frame_form)
        frame_btns.grid(row=2, column=0, columnspan=4, pady=10)

        tk.Button(frame_btns, text="Guardar", bg='#27ae60', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._guardar_bebida).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Actualizar", bg='#3498db', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._actualizar_bebida).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Eliminar", bg='#e74c3c', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._eliminar_bebida).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Limpiar", bg='#7f8c8d', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._limpiar_form_bebida).pack(side='left', padx=5)

        frame_tabla = tk.Frame(self.frame_bebidas)
        frame_tabla.pack(fill='both', expand=True, padx=10, pady=5)

        cols = ('ID', 'Nombre', 'Precio', 'Tamaño', 'Disponible')
        self.tree_bebidas = ttk.Treeview(frame_tabla, columns=cols, show='headings', height=12)
        for col in cols:
            self.tree_bebidas.heading(col, text=col)
            self.tree_bebidas.column(col, width=120, anchor='center')
        self.tree_bebidas.column('ID', width=50)
        self.tree_bebidas.column('Nombre', width=200)

        scrollbar = ttk.Scrollbar(frame_tabla, orient='vertical', command=self.tree_bebidas.yview)
        self.tree_bebidas.configure(yscrollcommand=scrollbar.set)
        self.tree_bebidas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.tree_bebidas.bind('<<TreeviewSelect>>', self._seleccionar_bebida)

    # =========================================================
    # PESTAÑA EXTRAS
    # =========================================================

    def _crear_tab_extras(self):
        frame_form = tk.LabelFrame(self.frame_extras, text="Datos del Extra", padx=10, pady=10)
        frame_form.pack(fill='x', padx=10, pady=5)

        tk.Label(frame_form, text="Nombre:").grid(row=0, column=0, sticky='w', pady=2)
        self.entry_ext_nombre = tk.Entry(frame_form, width=30)
        self.entry_ext_nombre.grid(row=0, column=1, padx=5, pady=2)

        tk.Label(frame_form, text="Precio Extra:").grid(row=0, column=2, sticky='w', pady=2)
        self.entry_ext_precio = tk.Entry(frame_form, width=15)
        self.entry_ext_precio.grid(row=0, column=3, padx=5, pady=2)

        tk.Label(frame_form, text="Disponible:").grid(row=1, column=0, sticky='w', pady=2)
        self.var_ext_disp = tk.BooleanVar(value=True)
        tk.Checkbutton(frame_form, variable=self.var_ext_disp).grid(row=1, column=1, sticky='w', padx=5)

        frame_btns = tk.Frame(frame_form)
        frame_btns.grid(row=2, column=0, columnspan=4, pady=10)

        tk.Button(frame_btns, text="Guardar", bg='#27ae60', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._guardar_extra).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Actualizar", bg='#3498db', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._actualizar_extra).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Eliminar", bg='#e74c3c', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._eliminar_extra).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Limpiar", bg='#7f8c8d', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._limpiar_form_extra).pack(side='left', padx=5)

        frame_tabla = tk.Frame(self.frame_extras)
        frame_tabla.pack(fill='both', expand=True, padx=10, pady=5)

        cols = ('ID', 'Nombre', 'Precio Extra', 'Disponible')
        self.tree_extras = ttk.Treeview(frame_tabla, columns=cols, show='headings', height=12)
        for col in cols:
            self.tree_extras.heading(col, text=col)
            self.tree_extras.column(col, width=120, anchor='center')
        self.tree_extras.column('ID', width=50)
        self.tree_extras.column('Nombre', width=200)

        scrollbar = ttk.Scrollbar(frame_tabla, orient='vertical', command=self.tree_extras.yview)
        self.tree_extras.configure(yscrollcommand=scrollbar.set)
        self.tree_extras.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.tree_extras.bind('<<TreeviewSelect>>', self._seleccionar_extra)

    # =========================================================
    # PESTAÑA CATEGORÍAS
    # =========================================================

    def _crear_tab_categorias(self):
        frame_form = tk.LabelFrame(self.frame_categorias, text="Datos de la Categoría", padx=10, pady=10)
        frame_form.pack(fill='x', padx=10, pady=5)

        tk.Label(frame_form, text="Nombre:").grid(row=0, column=0, sticky='w', pady=2)
        self.entry_cat_nombre = tk.Entry(frame_form, width=30)
        self.entry_cat_nombre.grid(row=0, column=1, padx=5, pady=2)

        frame_btns = tk.Frame(frame_form)
        frame_btns.grid(row=1, column=0, columnspan=2, pady=10)

        tk.Button(frame_btns, text="Guardar", bg='#27ae60', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._guardar_categoria).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Actualizar", bg='#3498db', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._actualizar_categoria).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Eliminar", bg='#e74c3c', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._eliminar_categoria).pack(side='left', padx=5)
        tk.Button(frame_btns, text="Limpiar", bg='#7f8c8d', fg='white',
                  font=('Arial', 10), relief='flat', padx=15, pady=3,
                  command=self._limpiar_form_categoria).pack(side='left', padx=5)

        frame_tabla = tk.Frame(self.frame_categorias)
        frame_tabla.pack(fill='both', expand=True, padx=10, pady=5)

        cols = ('ID', 'Nombre')
        self.tree_categorias = ttk.Treeview(frame_tabla, columns=cols, show='headings', height=12)
        self.tree_categorias.heading('ID', text='ID')
        self.tree_categorias.heading('Nombre', text='Nombre')
        self.tree_categorias.column('ID', width=50, anchor='center')
        self.tree_categorias.column('Nombre', width=300)

        scrollbar = ttk.Scrollbar(frame_tabla, orient='vertical', command=self.tree_categorias.yview)
        self.tree_categorias.configure(yscrollcommand=scrollbar.set)
        self.tree_categorias.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.tree_categorias.bind('<<TreeviewSelect>>', self._seleccionar_categoria)

    # =========================================================
    # CARGA DE DATOS
    # =========================================================

    def _cargar_datos(self):
        """Carga todos los datos en las tablas"""
        self._cargar_platillos()
        self._cargar_bebidas()
        self._cargar_extras()
        self._cargar_categorias()
        self._actualizar_combo_categorias()

    def _actualizar_combo_categorias(self):
        """Actualiza el combobox de categorías para el formulario de platillos"""
        categorias = self.db.obtener_categorias()
        self.categorias_map = {c['nombre']: c['id'] for c in categorias}
        self.categorias_map_inv = {c['id']: c['nombre'] for c in categorias}
        self.combo_plat_cat['values'] = list(self.categorias_map.keys())

    # =========================================================
    # CRUD PLATILLOS
    # =========================================================

    def _cargar_platillos(self):
        for item in self.tree_platillos.get_children():
            self.tree_platillos.delete(item)
        for p in self.db.obtener_platillos():
            self.tree_platillos.insert('', 'end', values=(
                p['id'], p['nombre'], f"${p['precio']:.2f}",
                p.get('categoria_nombre', 'N/A'),
                'Sí' if p['disponible'] else 'No'
            ))

    def _seleccionar_platillo(self, event):
        seleccion = self.tree_platillos.selection()
        if not seleccion:
            return
        valores = self.tree_platillos.item(seleccion[0], 'values')
        self.platillo_seleccionado_id = int(valores[0])
        self.entry_plat_nombre.delete(0, 'end')
        self.entry_plat_nombre.insert(0, valores[1])
        self.entry_plat_precio.delete(0, 'end')
        self.entry_plat_precio.insert(0, valores[2].replace('$', ''))
        cat_nombre = valores[3]
        if cat_nombre in self.categorias_map:
            self.combo_plat_cat.set(cat_nombre)
        self.var_plat_disp.set(valores[4] == 'Sí')

    def _guardar_platillo(self):
        nombre = self.entry_plat_nombre.get().strip()
        precio_str = self.entry_plat_precio.get().strip()
        cat_nombre = self.combo_plat_cat.get()

        if not nombre or not precio_str:
            messagebox.showwarning("Aviso", "Nombre y precio son obligatorios")
            return
        try:
            precio = float(precio_str)
        except ValueError:
            messagebox.showwarning("Aviso", "El precio debe ser un número válido")
            return

        cat_id = self.categorias_map.get(cat_nombre)
        self.db.agregar_platillo(nombre, precio, cat_id, int(self.var_plat_disp.get()))
        self._cargar_platillos()
        self._limpiar_form_platillo()
        messagebox.showinfo("Éxito", "Platillo guardado correctamente")

    def _actualizar_platillo(self):
        if not self.platillo_seleccionado_id:
            messagebox.showwarning("Aviso", "Seleccione un platillo de la tabla")
            return
        nombre = self.entry_plat_nombre.get().strip()
        precio_str = self.entry_plat_precio.get().strip()
        cat_nombre = self.combo_plat_cat.get()

        if not nombre or not precio_str:
            messagebox.showwarning("Aviso", "Nombre y precio son obligatorios")
            return
        try:
            precio = float(precio_str)
        except ValueError:
            messagebox.showwarning("Aviso", "El precio debe ser un número válido")
            return

        cat_id = self.categorias_map.get(cat_nombre)
        self.db.actualizar_platillo(
            self.platillo_seleccionado_id, nombre, precio, cat_id,
            int(self.var_plat_disp.get())
        )
        self._cargar_platillos()
        self._limpiar_form_platillo()
        messagebox.showinfo("Éxito", "Platillo actualizado correctamente")

    def _eliminar_platillo(self):
        if not self.platillo_seleccionado_id:
            messagebox.showwarning("Aviso", "Seleccione un platillo de la tabla")
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar este platillo?"):
            self.db.eliminar_platillo(self.platillo_seleccionado_id)
            self._cargar_platillos()
            self._limpiar_form_platillo()

    def _limpiar_form_platillo(self):
        self.platillo_seleccionado_id = None
        self.entry_plat_nombre.delete(0, 'end')
        self.entry_plat_precio.delete(0, 'end')
        self.combo_plat_cat.set('')
        self.var_plat_disp.set(True)

    # =========================================================
    # CRUD BEBIDAS
    # =========================================================

    def _cargar_bebidas(self):
        for item in self.tree_bebidas.get_children():
            self.tree_bebidas.delete(item)
        for b in self.db.obtener_bebidas():
            self.tree_bebidas.insert('', 'end', values=(
                b['id'], b['nombre'], f"${b['precio']:.2f}",
                b.get('tamanio', 'N/A'),
                'Sí' if b['disponible'] else 'No'
            ))

    def _seleccionar_bebida(self, event):
        seleccion = self.tree_bebidas.selection()
        if not seleccion:
            return
        valores = self.tree_bebidas.item(seleccion[0], 'values')
        self.bebida_seleccionada_id = int(valores[0])
        self.entry_beb_nombre.delete(0, 'end')
        self.entry_beb_nombre.insert(0, valores[1])
        self.entry_beb_precio.delete(0, 'end')
        self.entry_beb_precio.insert(0, valores[2].replace('$', ''))
        self.combo_beb_tam.set(valores[3])
        self.var_beb_disp.set(valores[4] == 'Sí')

    def _guardar_bebida(self):
        nombre = self.entry_beb_nombre.get().strip()
        precio_str = self.entry_beb_precio.get().strip()
        tamanio = self.combo_beb_tam.get()

        if not nombre or not precio_str:
            messagebox.showwarning("Aviso", "Nombre y precio son obligatorios")
            return
        try:
            precio = float(precio_str)
        except ValueError:
            messagebox.showwarning("Aviso", "El precio debe ser un número válido")
            return

        self.db.agregar_bebida(nombre, precio, tamanio, int(self.var_beb_disp.get()))
        self._cargar_bebidas()
        self._limpiar_form_bebida()
        messagebox.showinfo("Éxito", "Bebida guardada correctamente")

    def _actualizar_bebida(self):
        if not self.bebida_seleccionada_id:
            messagebox.showwarning("Aviso", "Seleccione una bebida de la tabla")
            return
        nombre = self.entry_beb_nombre.get().strip()
        precio_str = self.entry_beb_precio.get().strip()
        tamanio = self.combo_beb_tam.get()

        if not nombre or not precio_str:
            messagebox.showwarning("Aviso", "Nombre y precio son obligatorios")
            return
        try:
            precio = float(precio_str)
        except ValueError:
            messagebox.showwarning("Aviso", "El precio debe ser un número válido")
            return

        self.db.actualizar_bebida(
            self.bebida_seleccionada_id, nombre, precio, tamanio,
            int(self.var_beb_disp.get())
        )
        self._cargar_bebidas()
        self._limpiar_form_bebida()
        messagebox.showinfo("Éxito", "Bebida actualizada correctamente")

    def _eliminar_bebida(self):
        if not self.bebida_seleccionada_id:
            messagebox.showwarning("Aviso", "Seleccione una bebida de la tabla")
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar esta bebida?"):
            self.db.eliminar_bebida(self.bebida_seleccionada_id)
            self._cargar_bebidas()
            self._limpiar_form_bebida()

    def _limpiar_form_bebida(self):
        self.bebida_seleccionada_id = None
        self.entry_beb_nombre.delete(0, 'end')
        self.entry_beb_precio.delete(0, 'end')
        self.combo_beb_tam.set('mediano')
        self.var_beb_disp.set(True)

    # =========================================================
    # CRUD EXTRAS
    # =========================================================

    def _cargar_extras(self):
        for item in self.tree_extras.get_children():
            self.tree_extras.delete(item)
        for e in self.db.obtener_extras():
            self.tree_extras.insert('', 'end', values=(
                e['id'], e['nombre'], f"${e['precio_extra']:.2f}",
                'Sí' if e['disponible'] else 'No'
            ))

    def _seleccionar_extra(self, event):
        seleccion = self.tree_extras.selection()
        if not seleccion:
            return
        valores = self.tree_extras.item(seleccion[0], 'values')
        self.extra_seleccionado_id = int(valores[0])
        self.entry_ext_nombre.delete(0, 'end')
        self.entry_ext_nombre.insert(0, valores[1])
        self.entry_ext_precio.delete(0, 'end')
        self.entry_ext_precio.insert(0, valores[2].replace('$', ''))
        self.var_ext_disp.set(valores[3] == 'Sí')

    def _guardar_extra(self):
        nombre = self.entry_ext_nombre.get().strip()
        precio_str = self.entry_ext_precio.get().strip()

        if not nombre or not precio_str:
            messagebox.showwarning("Aviso", "Nombre y precio son obligatorios")
            return
        try:
            precio = float(precio_str)
        except ValueError:
            messagebox.showwarning("Aviso", "El precio debe ser un número válido")
            return

        self.db.agregar_extra(nombre, precio, int(self.var_ext_disp.get()))
        self._cargar_extras()
        self._limpiar_form_extra()
        messagebox.showinfo("Éxito", "Extra guardado correctamente")

    def _actualizar_extra(self):
        if not self.extra_seleccionado_id:
            messagebox.showwarning("Aviso", "Seleccione un extra de la tabla")
            return
        nombre = self.entry_ext_nombre.get().strip()
        precio_str = self.entry_ext_precio.get().strip()

        if not nombre or not precio_str:
            messagebox.showwarning("Aviso", "Nombre y precio son obligatorios")
            return
        try:
            precio = float(precio_str)
        except ValueError:
            messagebox.showwarning("Aviso", "El precio debe ser un número válido")
            return

        self.db.actualizar_extra(
            self.extra_seleccionado_id, nombre, precio,
            int(self.var_ext_disp.get())
        )
        self._cargar_extras()
        self._limpiar_form_extra()
        messagebox.showinfo("Éxito", "Extra actualizado correctamente")

    def _eliminar_extra(self):
        if not self.extra_seleccionado_id:
            messagebox.showwarning("Aviso", "Seleccione un extra de la tabla")
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar este extra?"):
            self.db.eliminar_extra(self.extra_seleccionado_id)
            self._cargar_extras()
            self._limpiar_form_extra()

    def _limpiar_form_extra(self):
        self.extra_seleccionado_id = None
        self.entry_ext_nombre.delete(0, 'end')
        self.entry_ext_precio.delete(0, 'end')
        self.var_ext_disp.set(True)

    # =========================================================
    # CRUD CATEGORÍAS
    # =========================================================

    def _cargar_categorias(self):
        for item in self.tree_categorias.get_children():
            self.tree_categorias.delete(item)
        for c in self.db.obtener_categorias():
            self.tree_categorias.insert('', 'end', values=(c['id'], c['nombre']))

    def _seleccionar_categoria(self, event):
        seleccion = self.tree_categorias.selection()
        if not seleccion:
            return
        valores = self.tree_categorias.item(seleccion[0], 'values')
        self.categoria_seleccionada_id = int(valores[0])
        self.entry_cat_nombre.delete(0, 'end')
        self.entry_cat_nombre.insert(0, valores[1])

    def _guardar_categoria(self):
        nombre = self.entry_cat_nombre.get().strip()
        if not nombre:
            messagebox.showwarning("Aviso", "El nombre es obligatorio")
            return
        try:
            self.db.agregar_categoria(nombre)
            self._cargar_categorias()
            self._actualizar_combo_categorias()
            self._limpiar_form_categoria()
            messagebox.showinfo("Éxito", "Categoría guardada correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar: {e}")

    def _actualizar_categoria(self):
        if not self.categoria_seleccionada_id:
            messagebox.showwarning("Aviso", "Seleccione una categoría de la tabla")
            return
        nombre = self.entry_cat_nombre.get().strip()
        if not nombre:
            messagebox.showwarning("Aviso", "El nombre es obligatorio")
            return
        self.db.actualizar_categoria(self.categoria_seleccionada_id, nombre)
        self._cargar_categorias()
        self._actualizar_combo_categorias()
        self._limpiar_form_categoria()
        messagebox.showinfo("Éxito", "Categoría actualizada correctamente")

    def _eliminar_categoria(self):
        if not self.categoria_seleccionada_id:
            messagebox.showwarning("Aviso", "Seleccione una categoría de la tabla")
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar esta categoría?"):
            self.db.eliminar_categoria(self.categoria_seleccionada_id)
            self._cargar_categorias()
            self._actualizar_combo_categorias()
            self._limpiar_form_categoria()

    def _limpiar_form_categoria(self):
        self.categoria_seleccionada_id = None
        self.entry_cat_nombre.delete(0, 'end')
