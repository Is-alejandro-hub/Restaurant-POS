"""
componentes.py - Componentes reutilizables para la interfaz Tkinter
Botones estilizados, tablas y paneles reutilizables en todo el sistema.
"""

import tkinter as tk
from tkinter import ttk


class BotonEstilizado(tk.Button):
    """Botón con estilo personalizado y colores consistentes"""

    def __init__(self, parent, texto, color_fondo, color_texto='white', **kwargs):
        super().__init__(
            parent,
            text=texto,
            bg=color_fondo,
            fg=color_texto,
            font=('Arial', 11, 'bold'),
            relief='flat',
            padx=15,
            pady=8,
            cursor='hand2',
            activebackground=self._oscurecer(color_fondo),
            activeforeground=color_texto,
            **kwargs
        )

    @staticmethod
    def _oscurecer(color_hex):
        """Oscurece un color hex para el efecto hover/active"""
        try:
            r = max(0, int(color_hex[1:3], 16) - 30)
            g = max(0, int(color_hex[3:5], 16) - 30)
            b = max(0, int(color_hex[5:7], 16) - 30)
            return f'#{r:02x}{g:02x}{b:02x}'
        except (ValueError, IndexError):
            return color_hex


class TablaProductos(ttk.Treeview):
    """Tabla reutilizable con scrollbar integrado para mostrar productos"""

    def __init__(self, parent, columnas, anchos=None, **kwargs):
        super().__init__(parent, columns=columnas, show='headings', **kwargs)

        for i, col in enumerate(columnas):
            self.heading(col, text=col.replace('_', ' ').title())
            ancho = anchos[i] if anchos and i < len(anchos) else 100
            self.column(col, width=ancho, anchor='center')

        # Scrollbar integrado
        scrollbar = ttk.Scrollbar(parent, orient='vertical', command=self.yview)
        self.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.pack(fill='both', expand=True)


class PanelResumen(tk.Frame):
    """Panel que muestra el resumen de ventas del día"""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg='#f0f0f0', **kwargs)

        self.lbl_titulo = tk.Label(
            self, text="Resumen del Día",
            font=('Arial', 14, 'bold'), bg='#f0f0f0'
        )
        self.lbl_titulo.pack(pady=10)

        self.lbl_total_pedidos = tk.Label(
            self, text="Pedidos: 0",
            font=('Arial', 12), bg='#f0f0f0'
        )
        self.lbl_total_pedidos.pack(pady=5)

        self.lbl_total_ventas = tk.Label(
            self, text="Ventas: $0.00",
            font=('Arial', 12), bg='#f0f0f0'
        )
        self.lbl_total_ventas.pack(pady=5)

    def actualizar(self, total_pedidos, total_ventas):
        """Actualiza los valores mostrados en el panel"""
        self.lbl_total_pedidos.config(text=f"Pedidos: {total_pedidos}")
        self.lbl_total_ventas.config(text=f"Ventas: ${total_ventas:.2f}")
