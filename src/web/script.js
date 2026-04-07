/**
 * script.js - Lógica frontend para las tablets de meseros
 * Maneja: login, selección de mesas, toma de pedidos y envío a cocina.
 * Comunicación con el servidor vía fetch API (HTTP/JSON).
 */

// URL base del servidor (se detecta automáticamente)
var API_BASE = window.location.origin;

// Estado global
var meseroActual = '';
var mesaActual = null;
var pinActual = '';
var carrito = [];
var productos = { platillos: [], bebidas: [], extras: [] };
var tabActual = 'platillos';

// ==========================================
// LOGIN - Autenticación de mesero (4 dígitos)
// ==========================================

function agregarDigito(d) {
    if (pinActual.length >= 4) return;
    pinActual += d;
    actualizarPinDisplay();
}

function limpiarPin() {
    pinActual = pinActual.slice(0, -1);
    actualizarPinDisplay();
}

function actualizarPinDisplay() {
    var display = document.getElementById('pin-display');
    if (!display) return;
    var texto = '';
    for (var i = 0; i < 4; i++) {
        texto += i < pinActual.length ? '\u25CF' : '_';
    }
    display.textContent = texto;
}

function verificarPin() {
    if (pinActual.length !== 4) return;

    var errorEl = document.getElementById('login-error');

    fetch(API_BASE + '/api/verificar_mesero', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ codigo: pinActual })
    })
    .then(function(resp) { return resp.json(); })
    .then(function(data) {
        if (data.valido) {
            meseroActual = data.nombre;
            // Guardar en sessionStorage para persistir entre páginas
            sessionStorage.setItem('mesero', meseroActual);

            var nombreEl = document.getElementById('nombre-mesero');
            if (nombreEl) {
                nombreEl.textContent = 'Mesero: ' + meseroActual;
            }
            mostrarPantalla('pantalla-mesas');
            cargarMesas();
        } else {
            if (errorEl) errorEl.textContent = 'Código incorrecto';
            pinActual = '';
            actualizarPinDisplay();
        }
    })
    .catch(function(e) {
        if (errorEl) errorEl.textContent = 'Error de conexión con servidor';
        console.error('Error verificando PIN:', e);
    });
}

function cerrarSesion() {
    meseroActual = '';
    pinActual = '';
    sessionStorage.removeItem('mesero');
    actualizarPinDisplay();
    var errorEl = document.getElementById('login-error');
    if (errorEl) errorEl.textContent = '';
    mostrarPantalla('pantalla-login');
}

// ==========================================
// MESAS - Grid de 20 mesas
// ==========================================

function cargarMesas() {
    fetch(API_BASE + '/api/mesas')
    .then(function(resp) { return resp.json(); })
    .then(function(data) {
        var grid = document.getElementById('grid-mesas');
        if (!grid) return;
        grid.innerHTML = '';

        data.mesas.forEach(function(mesa) {
            var btn = document.createElement('button');
            btn.className = 'mesa-btn ' + (mesa.estado === 'libre' ? 'mesa-libre' : 'mesa-ocupada');
            btn.innerHTML =
                '<span class="mesa-num">' + mesa.id + '</span>' +
                '<span class="mesa-estado">' + mesa.estado + '</span>';
            btn.onclick = function() { seleccionarMesa(mesa.id); };
            grid.appendChild(btn);
        });
    })
    .catch(function(e) {
        console.error('Error al cargar mesas:', e);
    });
}

function seleccionarMesa(mesaId) {
    mesaActual = mesaId;
    // Navegar a la página de pedido con parámetros en la URL
    window.location.href = '/pedido.html?mesa=' + mesaId + '&mesero=' + encodeURIComponent(meseroActual);
}

// ==========================================
// PEDIDO - Toma de pedido
// ==========================================

function inicializarPedido() {
    var params = new URLSearchParams(window.location.search);
    mesaActual = parseInt(params.get('mesa'));
    meseroActual = params.get('mesero') || sessionStorage.getItem('mesero') || 'Mesero';

    if (!mesaActual) {
        window.location.href = '/';
        return;
    }

    var titulo = document.getElementById('pedido-titulo');
    if (titulo) {
        titulo.textContent = 'Mesa #' + mesaActual + ' - Mesero: ' + meseroActual;
    }

    carrito = [];
    cargarProductos();
}

function cargarProductos() {
    fetch(API_BASE + '/api/productos')
    .then(function(resp) { return resp.json(); })
    .then(function(data) {
        productos = data;
        mostrarProductos('platillos');
    })
    .catch(function(e) {
        console.error('Error al cargar productos:', e);
    });
}

function cambiarTab(tab, btn) {
    tabActual = tab;
    // Actualizar botones activos
    var botones = document.querySelectorAll('.tab-btn');
    for (var i = 0; i < botones.length; i++) {
        botones[i].classList.remove('activa');
    }
    btn.classList.add('activa');
    mostrarProductos(tab);
}

function mostrarProductos(tipo) {
    var lista = document.getElementById('productos-lista');
    if (!lista) return;
    lista.innerHTML = '';

    var items = [];
    if (tipo === 'platillos') {
        items = productos.platillos || [];
    } else if (tipo === 'bebidas') {
        items = productos.bebidas || [];
    } else if (tipo === 'extras') {
        items = productos.extras || [];
    }

    items.forEach(function(item) {
        var precio = tipo === 'extras' ? item.precio_extra : item.precio;
        var card = document.createElement('div');
        card.className = 'producto-card';

        // Ícono según tipo
        var icono = '🍽️';
        if (tipo === 'bebidas') icono = '🥤';
        if (tipo === 'extras') icono = '🧀';

        card.innerHTML =
            '<div class="producto-img">' + icono + '</div>' +
            '<div class="producto-info">' +
                '<h4>' + escapeHtml(item.nombre) + '</h4>' +
                '<p class="producto-precio">$' + precio.toFixed(2) + '</p>' +
            '</div>' +
            '<button class="btn-agregar" data-nombre="' + escapeAttr(item.nombre) + '" data-precio="' + precio + '" data-tipo="' + tipo + '">+</button>';

        // Event listener para el botón agregar
        var btnAgregar = card.querySelector('.btn-agregar');
        btnAgregar.addEventListener('click', function() {
            var nombre = this.getAttribute('data-nombre');
            var precioVal = parseFloat(this.getAttribute('data-precio'));
            var tipoVal = this.getAttribute('data-tipo');
            agregarAlCarrito(nombre, precioVal, tipoVal);
        });

        lista.appendChild(card);
    });
}

// ==========================================
// CARRITO - Gestión del pedido
// ==========================================

function agregarAlCarrito(nombre, precio, tipo) {
    // Si ya existe, incrementar cantidad
    for (var i = 0; i < carrito.length; i++) {
        if (carrito[i].nombre === nombre) {
            carrito[i].cantidad++;
            actualizarCarrito();
            return;
        }
    }

    carrito.push({
        nombre: nombre,
        precio_unitario: precio,
        cantidad: 1,
        tipo: tipo
    });
    actualizarCarrito();
}

function modificarCantidad(index, delta) {
    carrito[index].cantidad += delta;
    if (carrito[index].cantidad <= 0) {
        carrito.splice(index, 1);
    }
    actualizarCarrito();
}

function eliminarDelCarrito(index) {
    carrito.splice(index, 1);
    actualizarCarrito();
}

function actualizarCarrito() {
    var container = document.getElementById('carrito-items');
    if (!container) return;

    if (carrito.length === 0) {
        container.innerHTML = '<p class="carrito-vacio">El carrito está vacío</p>';
    } else {
        container.innerHTML = '';
        carrito.forEach(function(item, idx) {
            var div = document.createElement('div');
            div.className = 'carrito-item';
            div.innerHTML =
                '<div class="carrito-item-info">' +
                    '<span class="carrito-item-nombre">' + escapeHtml(item.nombre) + '</span>' +
                    '<span class="carrito-item-precio">$' + (item.cantidad * item.precio_unitario).toFixed(2) + '</span>' +
                '</div>' +
                '<div class="carrito-item-controles">' +
                    '<button class="btn-cant btn-menos" data-idx="' + idx + '">&minus;</button>' +
                    '<span class="carrito-item-cant">' + item.cantidad + '</span>' +
                    '<button class="btn-cant btn-mas" data-idx="' + idx + '">+</button>' +
                    '<button class="btn-eliminar btn-del" data-idx="' + idx + '">&#128465;</button>' +
                '</div>';

            // Event listeners
            div.querySelector('.btn-menos').addEventListener('click', function() {
                modificarCantidad(parseInt(this.getAttribute('data-idx')), -1);
            });
            div.querySelector('.btn-mas').addEventListener('click', function() {
                modificarCantidad(parseInt(this.getAttribute('data-idx')), 1);
            });
            div.querySelector('.btn-del').addEventListener('click', function() {
                eliminarDelCarrito(parseInt(this.getAttribute('data-idx')));
            });

            container.appendChild(div);
        });
    }

    // Calcular y mostrar totales
    var subtotal = 0;
    for (var i = 0; i < carrito.length; i++) {
        subtotal += carrito[i].cantidad * carrito[i].precio_unitario;
    }
    var iva = subtotal * 0.16;
    var total = subtotal + iva;

    var subtotalEl = document.getElementById('subtotal');
    var ivaEl = document.getElementById('iva');
    var totalEl = document.getElementById('total');

    if (subtotalEl) subtotalEl.textContent = '$' + subtotal.toFixed(2);
    if (ivaEl) ivaEl.textContent = '$' + iva.toFixed(2);
    if (totalEl) totalEl.textContent = '$' + total.toFixed(2);
}

// ==========================================
// ENVÍO DE PEDIDO AL SERVIDOR
// ==========================================

function enviarPedido() {
    if (carrito.length === 0) {
        alert('El carrito está vacío');
        return;
    }

    var notasEl = document.getElementById('notas');
    var notas = notasEl ? notasEl.value.trim() : '';

    var pedido = {
        mesa: mesaActual,
        mesero: meseroActual,
        items: carrito.map(function(item) {
            return {
                nombre: item.nombre,
                precio_unitario: item.precio_unitario,
                cantidad: item.cantidad
            };
        }),
        notas: notas
    };

    fetch(API_BASE + '/api/pedido', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(pedido)
    })
    .then(function(resp) { return resp.json(); })
    .then(function(data) {
        if (data.exito) {
            // Reproducir sonido de confirmación
            reproducirBeep();

            // Mostrar modal de confirmación
            var modalId = document.getElementById('modal-pedido-id');
            if (modalId) {
                modalId.textContent = 'Pedido ' + data.pedido_id + ' - Total: $' + data.total.toFixed(2);
            }
            var modal = document.getElementById('modal-confirmacion');
            if (modal) modal.style.display = 'flex';

            // Limpiar carrito
            carrito = [];
            actualizarCarrito();
            if (notasEl) notasEl.value = '';
        } else {
            alert('Error al enviar pedido: ' + (data.error || 'Error desconocido'));
        }
    })
    .catch(function(e) {
        alert('Error de conexión con el servidor');
        console.error('Error al enviar pedido:', e);
    });
}

function volverAMesas() {
    if (carrito.length > 0) {
        if (!confirm('Tiene productos en el carrito. ¿Desea volver sin enviar?')) return;
    }
    window.location.href = '/';
}

function cerrarModal() {
    var modal = document.getElementById('modal-confirmacion');
    if (modal) modal.style.display = 'none';
    window.location.href = '/';
}

// ==========================================
// UTILIDADES
// ==========================================

function mostrarPantalla(id) {
    var pantallas = document.querySelectorAll('.pantalla');
    for (var i = 0; i < pantallas.length; i++) {
        pantallas[i].classList.remove('activa');
    }
    var target = document.getElementById(id);
    if (target) target.classList.add('activa');
}

function reproducirBeep() {
    // Generar sonido de confirmación usando Web Audio API
    try {
        var AudioContext = window.AudioContext || window.webkitAudioContext;
        var ctx = new AudioContext();
        var oscillator = ctx.createOscillator();
        var gain = ctx.createGain();

        oscillator.connect(gain);
        gain.connect(ctx.destination);

        oscillator.frequency.value = 800;
        oscillator.type = 'sine';
        gain.gain.value = 0.3;

        oscillator.start();
        oscillator.stop(ctx.currentTime + 0.2);
    } catch (e) {
        // Audio no soportado, ignorar silenciosamente
    }
}

function escapeHtml(text) {
    var div = document.createElement('div');
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}

function escapeAttr(text) {
    return text.replace(/&/g, '&amp;')
               .replace(/"/g, '&quot;')
               .replace(/'/g, '&#39;')
               .replace(/</g, '&lt;')
               .replace(/>/g, '&gt;');
}

// ==========================================
// AUTO-REFRESH DE MESAS (cada 15 segundos)
// ==========================================

if (document.getElementById('grid-mesas')) {
    // Verificar si hay sesión activa
    var meseroGuardado = sessionStorage.getItem('mesero');
    if (meseroGuardado) {
        meseroActual = meseroGuardado;
        var nombreEl = document.getElementById('nombre-mesero');
        if (nombreEl) nombreEl.textContent = 'Mesero: ' + meseroActual;
        mostrarPantalla('pantalla-mesas');
        cargarMesas();
    }

    setInterval(function() {
        if (meseroActual) {
            cargarMesas();
        }
    }, 15000);
}
