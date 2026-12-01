"""Interfaz de escritorio. Los cobros y las reglas pertenecen al servicio."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from .servicios import ServicioEstacionamiento


class AplicacionEstacionamiento:
    """Construye la ventana sobre una raíz y un servicio ya creados."""

    MODALIDADES = {
        "Por minuto": "minuto",
        "Diaria": "diaria",
        "Mensual": "mensual",
    }
    NOMBRES_MODALIDAD = {codigo: nombre for nombre, codigo in MODALIDADES.items()}

    def __init__(self, root: tk.Tk, servicio: ServicioEstacionamiento) -> None:
        self.root = root
        self.servicio = servicio
        self._combos_patente: list[ttk.Combobox] = []
        self._consulta_vehiculos = ""
        self._filtro_suscripciones: dict = {}
        self._filtro_historial: dict = {}
        self._filtro_recaudacion: dict = {}

        root.title("Estacionamiento · Isidora Valverde")
        root.geometry("1200x780")
        root.minsize(960, 680)
        root.configure(background="#edf2f7")
        self._configurar_estilo()
        self._construir_ventana()
        root.bind("<Control-r>", self._actualizar_con_teclado)
        root.bind("<Control-R>", self._actualizar_con_teclado)
        root.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.actualizar()

    def _configurar_estilo(self) -> None:
        estilo = ttk.Style(self.root)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        self.root.option_add("*Font", ("Segoe UI", 10))
        estilo.configure("TFrame", background="#edf2f7")
        estilo.configure("Card.TFrame", background="#ffffff")
        estilo.configure("TLabel", background="#edf2f7", foreground="#182c43")
        estilo.configure("Muted.TLabel", foreground="#43556b")
        estilo.configure("Card.TLabel", background="#ffffff", foreground="#182c43")
        estilo.configure("Value.TLabel", background="#ffffff", foreground="#0b5965", font=("Segoe UI", 18, "bold"))
        estilo.configure("TLabelframe", background="#edf2f7", bordercolor="#c5d1df")
        estilo.configure("TLabelframe.Label", background="#edf2f7", foreground="#182c43", font=("Segoe UI", 11, "bold"))
        estilo.configure("TButton", padding=(12, 8), foreground="#182c43")
        estilo.configure("Accent.TButton", background="#0b5965", foreground="#ffffff")
        estilo.map("Accent.TButton", background=[("active", "#084550"), ("disabled", "#ccd6de")], foreground=[("disabled", "#526474")])
        estilo.configure("TEntry", padding=6)
        estilo.configure("TCombobox", padding=5)
        estilo.configure("TNotebook", background="#edf2f7", borderwidth=0)
        estilo.configure("TNotebook.Tab", padding=(16, 10))
        estilo.map("TNotebook.Tab", background=[("selected", "#ffffff")], foreground=[("selected", "#0b5965")])
        estilo.configure("Treeview", rowheight=30, background="#ffffff", fieldbackground="#ffffff", foreground="#182c43", borderwidth=0)
        estilo.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=7, background="#dfe8f0", foreground="#182c43")
        estilo.map("Treeview", background=[("selected", "#0b5965")], foreground=[("selected", "#ffffff")])

    def _variable(self, valor: str = "") -> tk.StringVar:
        return tk.StringVar(master=self.root, value=valor)

    def _construir_ventana(self) -> None:
        cabecera = tk.Frame(self.root, background="#182c43", padx=24, pady=18)
        cabecera.pack(fill="x")
        cabecera.columnconfigure(0, weight=1)
        tk.Label(cabecera, text="Gestión de estacionamiento", background="#182c43", foreground="#ffffff", font=("Segoe UI", 22, "bold"), anchor="w").grid(row=0, column=0, sticky="w")
        tk.Label(cabecera, text="Vehículos, estadías y pagos en un solo lugar", background="#182c43", foreground="#d4e3f0", anchor="w").grid(row=1, column=0, sticky="w", pady=(3, 0))
        acciones = tk.Frame(cabecera, background="#182c43")
        acciones.grid(row=0, column=1, rowspan=2, sticky="e")
        ttk.Button(acciones, text="Cargar ejemplo", command=self._cargar_ejemplo).pack(side="left", padx=(0, 8))
        ttk.Button(acciones, text="Actualizar · Ctrl+R", command=self.actualizar).pack(side="left")

        cuerpo = ttk.Frame(self.root, padding=(20, 12, 20, 8))
        cuerpo.pack(fill="both", expand=True)
        self.tarifas_texto = self._variable()
        ttk.Label(cuerpo, textvariable=self.tarifas_texto, style="Muted.TLabel", padding=(2, 0, 2, 12)).pack(anchor="w")
        self.notebook = ttk.Notebook(cuerpo)
        self.notebook.pack(fill="both", expand=True)
        self.notebook.enable_traversal()
        self._crear_vehiculos()
        self._crear_movimientos()
        self._crear_suscripciones()
        self._crear_historial()
        self._crear_recaudacion()

        self.estado_texto = self._variable("Listo.")
        self.estado = tk.Label(self.root, textvariable=self.estado_texto, background="#e3edf4", foreground="#182c43", anchor="w", justify="left", padx=24, pady=10, wraplength=1120, takefocus=True)
        self.estado.pack(fill="x", side="bottom")
        self.root.bind("<Configure>", self._ajustar_estado, add="+")

    def _pestana(self, titulo: str) -> ttk.Frame:
        panel = ttk.Frame(self.notebook, padding=16)
        panel.columnconfigure(0, weight=1)
        self.notebook.add(panel, text=titulo)
        return panel

    def _campo(self, panel: ttk.Frame, fila: int, texto: str, variable: tk.StringVar, *, patente: bool = False, opciones: tuple[str, ...] | None = None) -> ttk.Entry | ttk.Combobox:
        ttk.Label(panel, text=texto).grid(row=fila, column=0, sticky="w", pady=(8, 3))
        if patente or opciones is not None:
            entrada = ttk.Combobox(panel, textvariable=variable, values=opciones or (), state="normal" if patente else "readonly", width=25)
            if patente:
                self._combos_patente.append(entrada)
        else:
            entrada = ttk.Entry(panel, textvariable=variable, width=28)
        entrada.grid(row=fila + 1, column=0, sticky="ew")
        return entrada

    @staticmethod
    def _al_pulsar_enter(entradas: list, accion: Callable[[], None]) -> None:
        for entrada in entradas:
            entrada.bind("<Return>", lambda evento, ejecutar=accion: ejecutar())

    def _tabla(self, panel: ttk.Frame, columnas: list[tuple[str, str, int]], *, fila: int = 0, columna: int = 0) -> ttk.Treeview:
        contenedor = ttk.Frame(panel)
        contenedor.grid(row=fila, column=columna, sticky="nsew")
        contenedor.columnconfigure(0, weight=1)
        contenedor.rowconfigure(0, weight=1)
        tabla = ttk.Treeview(contenedor, columns=[c[0] for c in columnas], show="headings", selectmode="browse", height=9)
        for clave, titulo, ancho in columnas:
            tabla.heading(clave, text=titulo)
            tabla.column(clave, width=ancho, minwidth=ancho, stretch=True, anchor="w")
        vertical = ttk.Scrollbar(contenedor, orient="vertical", command=tabla.yview)
        horizontal = ttk.Scrollbar(contenedor, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tabla.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        tabla.tag_configure("alternada", background="#f2f6fa")
        return tabla

    @staticmethod
    def _llenar_tabla(tabla: ttk.Treeview, filas: list[tuple]) -> None:
        tabla.delete(*tabla.get_children())
        for indice, valores in enumerate(filas):
            tabla.insert("", "end", values=valores, tags=("alternada",) if indice % 2 else ())

    def _crear_vehiculos(self) -> None:
        panel = self._pestana("Vehículos")
        panel.columnconfigure(0, weight=0)
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(0, weight=1)
        formulario = ttk.LabelFrame(panel, text="Registrar vehículo", padding=14)
        formulario.grid(row=0, column=0, sticky="nsw", padx=(0, 20))
        formulario.columnconfigure(0, weight=1)
        self.vehiculo = {campo: self._variable() for campo in ("patente", "responsable", "telefono", "correo")}
        entradas = []
        for fila, (campo, etiqueta) in enumerate((("patente", "Patente *"), ("responsable", "Persona responsable *"), ("telefono", "Teléfono *"), ("correo", "Correo electrónico (opcional)"))):
            entradas.append(self._campo(formulario, fila * 2, etiqueta, self.vehiculo[campo]))
        ttk.Label(formulario, text="* Campos obligatorios", style="Muted.TLabel").grid(row=8, column=0, sticky="w", pady=(10, 0))
        ttk.Button(formulario, text="Registrar vehículo", style="Accent.TButton", command=self._registrar_vehiculo).grid(row=9, column=0, sticky="ew", pady=(12, 0))
        self._al_pulsar_enter(entradas, self._registrar_vehiculo)

        lista = ttk.Frame(panel)
        lista.grid(row=0, column=1, sticky="nsew")
        lista.columnconfigure(0, weight=1)
        lista.rowconfigure(2, weight=1)
        ttk.Label(lista, text="Vehículos registrados", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 10))
        busqueda = ttk.Frame(lista)
        busqueda.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        busqueda.columnconfigure(1, weight=1)
        ttk.Label(busqueda, text="Patente:").grid(row=0, column=0, padx=(0, 8))
        self.buscar_vehiculo = self._variable()
        entrada = ttk.Entry(busqueda, textvariable=self.buscar_vehiculo)
        entrada.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(busqueda, text="Buscar", command=self._buscar_vehiculos).grid(row=0, column=2)
        ttk.Button(busqueda, text="Ver todos", command=self._limpiar_busqueda_vehiculos).grid(row=0, column=3, padx=(8, 0))
        self._al_pulsar_enter([entrada], self._buscar_vehiculos)
        self.tabla_vehiculos = self._tabla(lista, [("patente", "Patente", 100), ("responsable", "Responsable", 190), ("telefono", "Teléfono", 130), ("correo", "Correo", 210)], fila=2)
        self.cantidad_vehiculos = self._variable()
        ttk.Label(lista, textvariable=self.cantidad_vehiculos, style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _crear_movimientos(self) -> None:
        panel = self._pestana("Ingresos / Salidas / Presentes")
        panel.rowconfigure(3, weight=1)
        formularios = ttk.Frame(panel)
        formularios.grid(row=0, column=0, sticky="ew")
        formularios.columnconfigure((0, 1), weight=1)
        ingreso = ttk.LabelFrame(formularios, text="Registrar ingreso", padding=12)
        ingreso.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        salida = ttk.LabelFrame(formularios, text="Registrar salida", padding=12)
        salida.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        for formulario in (ingreso, salida):
            formulario.columnconfigure(0, weight=1)
        self.ingreso = {"patente": self._variable(), "modalidad": self._variable("Por minuto"), "fecha": self._variable()}
        self.salida = {"patente": self._variable(), "fecha": self._variable()}
        entradas_ingreso = [self._campo(ingreso, 0, "Patente *", self.ingreso["patente"], patente=True), self._campo(ingreso, 2, "Cobro si no tiene suscripción", self.ingreso["modalidad"], opciones=("Por minuto", "Diaria")), self._campo(ingreso, 4, "Fecha y hora (vacío = ahora)", self.ingreso["fecha"])]
        entradas_salida = [self._campo(salida, 0, "Patente *", self.salida["patente"], patente=True), self._campo(salida, 2, "Fecha y hora (vacío = ahora)", self.salida["fecha"])]
        ttk.Label(salida, text="El servicio calcula el cobro al registrar la salida.", style="Muted.TLabel", wraplength=360).grid(row=4, column=0, sticky="w", pady=(10, 0))
        ttk.Button(ingreso, text="Registrar ingreso", style="Accent.TButton", command=self._registrar_ingreso).grid(row=6, column=0, sticky="ew", pady=(12, 0))
        ttk.Button(salida, text="Registrar salida", style="Accent.TButton", command=self._registrar_salida).grid(row=6, column=0, sticky="ew", pady=(12, 0))
        self._al_pulsar_enter(entradas_ingreso, self._registrar_ingreso)
        self._al_pulsar_enter(entradas_salida, self._registrar_salida)
        ttk.Label(panel, text="Fecha y hora: YYYY-MM-DD HH:MM o YYYY-MM-DD HH:MM:SS. La suscripción vigente se aplica automáticamente al ingresar; esa estadía no genera otro pago al salir.", style="Muted.TLabel", wraplength=1050).grid(row=1, column=0, sticky="w", pady=(10, 10))
        self.cantidad_presentes = self._variable("Vehículos presentes")
        ttk.Label(panel, textvariable=self.cantidad_presentes, font=("Segoe UI", 12, "bold")).grid(row=2, column=0, sticky="w", pady=(0, 8))
        self.tabla_presentes = self._tabla(panel, [("patente", "Patente", 100), ("ingreso", "Ingreso", 180), ("modalidad", "Modalidad", 130), ("tarifa", "Tarifa contratada", 150), ("cobertura", "Cobertura mensual", 170)], fila=3)

    def _crear_suscripciones(self) -> None:
        panel = self._pestana("Suscripciones")
        panel.columnconfigure(0, weight=0)
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(0, weight=1)
        formulario = ttk.LabelFrame(panel, text="Contratar 30 días", padding=14)
        formulario.grid(row=0, column=0, sticky="nsw", padx=(0, 20))
        formulario.columnconfigure(0, weight=1)
        self.suscripcion = {"patente": self._variable(), "inicio": self._variable()}
        entradas = [self._campo(formulario, 0, "Patente *", self.suscripcion["patente"], patente=True), self._campo(formulario, 2, "Inicio (vacío = ahora)", self.suscripcion["inicio"])]
        ttk.Label(formulario, text="YYYY-MM-DD HH:MM[:SS]\nSe registra un pago al contratar.\nLa vigencia termina a la misma hora\n30 días después del inicio.", style="Muted.TLabel", justify="left").grid(row=4, column=0, sticky="w", pady=12)
        ttk.Button(formulario, text="Contratar suscripción", style="Accent.TButton", command=self._contratar_suscripcion).grid(row=5, column=0, sticky="ew")
        self._al_pulsar_enter(entradas, self._contratar_suscripcion)
        lista = ttk.Frame(panel)
        lista.grid(row=0, column=1, sticky="nsew")
        lista.columnconfigure(0, weight=1)
        lista.rowconfigure(2, weight=1)
        filtros = ttk.LabelFrame(lista, text="Consultar vigencia", padding=12)
        filtros.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        filtros.columnconfigure(0, weight=1)
        self.consulta_suscripcion = {"patente": self._variable(), "referencia": self._variable()}
        entradas = [self._campo(filtros, 0, "Patente (vacío = todas)", self.consulta_suscripcion["patente"], patente=True), self._campo(filtros, 2, "Fecha de referencia (vacío = ahora)", self.consulta_suscripcion["referencia"])]
        botones = ttk.Frame(filtros)
        botones.grid(row=4, column=0, sticky="w", pady=(10, 0))
        ttk.Button(botones, text="Consultar", command=self._consultar_suscripciones).pack(side="left")
        ttk.Button(botones, text="Limpiar", command=self._limpiar_suscripciones).pack(side="left", padx=(8, 0))
        self._al_pulsar_enter(entradas, self._consultar_suscripciones)
        self.cantidad_suscripciones = self._variable()
        ttk.Label(lista, textvariable=self.cantidad_suscripciones, style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 8))
        self.tabla_suscripciones = self._tabla(lista, [("patente", "Patente", 100), ("inicio", "Inicio", 175), ("fin", "Fin (hora excluida)", 175), ("monto", "Pago", 110), ("vigente", "Vigencia en la fecha consultada", 210)], fila=2)

    def _crear_filtros(self, panel: ttk.Frame, aplicar: Callable[[], None], limpiar: Callable[[], None]) -> dict[str, tk.StringVar]:
        variables = {"patente": self._variable(), "desde": self._variable(), "hasta": self._variable(), "modalidad": self._variable("Todas")}
        caja = ttk.LabelFrame(panel, text="Filtrar registros", padding=12)
        caja.grid(row=0, column=0, sticky="ew")
        entradas = []
        for columna, (clave, titulo) in enumerate((("patente", "Patente (opcional)"), ("desde", "Desde · YYYY-MM-DD"), ("hasta", "Hasta · día incluido"), ("modalidad", "Modalidad"))):
            caja.columnconfigure(columna, weight=1)
            ttk.Label(caja, text=titulo).grid(row=0, column=columna, sticky="w", padx=(0, 10), pady=(0, 4))
            if clave == "modalidad":
                entrada = ttk.Combobox(caja, textvariable=variables[clave], values=("Todas", *self.MODALIDADES), state="readonly", width=15)
            elif clave == "patente":
                entrada = ttk.Combobox(caja, textvariable=variables[clave], width=15)
                self._combos_patente.append(entrada)
            else:
                entrada = ttk.Entry(caja, textvariable=variables[clave], width=16)
            entrada.grid(row=1, column=columna, sticky="ew", padx=(0, 10))
            entradas.append(entrada)
        ttk.Button(caja, text="Aplicar", command=aplicar).grid(row=1, column=4, padx=(0, 8))
        ttk.Button(caja, text="Limpiar", command=limpiar).grid(row=1, column=5)
        ttk.Label(caja, text="Hasta incluye el día completo. Las fechas vacías no limitan el período.", style="Muted.TLabel").grid(row=2, column=0, columnspan=6, sticky="w", pady=(8, 0))
        self._al_pulsar_enter(entradas, aplicar)
        return variables

    def _crear_historial(self) -> None:
        panel = self._pestana("Historial")
        panel.rowconfigure(2, weight=1)
        self.filtros_historial = self._crear_filtros(panel, self._aplicar_historial, self._limpiar_historial)
        ttk.Label(panel, text="Estadías: se filtra por fecha de ingreso. Pagos: por la fecha del pago. Una estadía presente todavía no tiene cobro de salida.", style="Muted.TLabel", wraplength=1060).grid(row=1, column=0, sticky="w", pady=10)
        secciones = ttk.Notebook(panel)
        secciones.grid(row=2, column=0, sticky="nsew")
        estadias = ttk.Frame(secciones, padding=8)
        pagos = ttk.Frame(secciones, padding=8)
        for seccion in (estadias, pagos):
            seccion.columnconfigure(0, weight=1)
            seccion.rowconfigure(0, weight=1)
        secciones.add(estadias, text="Estadías")
        secciones.add(pagos, text="Pagos")
        self.tabla_estadias = self._tabla(estadias, [("patente", "Patente", 95), ("ingreso", "Ingreso", 170), ("salida", "Salida", 170), ("modalidad", "Modalidad", 110), ("tarifa", "Tarifa", 100), ("duracion", "Duración", 140), ("monto", "Cobro de salida", 130)])
        self.tabla_pagos = self._tabla(pagos, [("patente", "Patente", 110), ("fecha", "Fecha del pago", 185), ("modalidad", "Modalidad", 140), ("origen", "Concepto", 230), ("monto", "Monto pagado", 140)])
        self.cantidad_historial = self._variable()
        ttk.Label(panel, textvariable=self.cantidad_historial, style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _crear_recaudacion(self) -> None:
        panel = self._pestana("Recaudación")
        panel.rowconfigure(3, weight=1)
        self.filtros_recaudacion = self._crear_filtros(panel, self._aplicar_recaudacion, self._limpiar_recaudacion)
        resumen = ttk.Frame(panel)
        resumen.grid(row=1, column=0, sticky="ew", pady=16)
        self.resumen = {clave: self._variable() for clave in ("total", "cantidad_pagos", "minuto", "diaria", "mensual")}
        titulos = (("total", "Total recaudado"), ("cantidad_pagos", "Pagos registrados"), ("minuto", "Por minuto"), ("diaria", "Diaria"), ("mensual", "Mensual"))
        for columna, (clave, titulo) in enumerate(titulos):
            resumen.columnconfigure(columna, weight=1, uniform="resumen")
            tarjeta = ttk.Frame(resumen, style="Card.TFrame", padding=12)
            tarjeta.grid(row=0, column=columna, sticky="nsew", padx=(0, 8 if columna < 4 else 0))
            ttk.Label(tarjeta, text=titulo, style="Card.TLabel").pack(anchor="w")
            ttk.Label(tarjeta, textvariable=self.resumen[clave], style="Value.TLabel").pack(anchor="w", pady=(6, 0))
        ttk.Label(panel, text="Solo se suman pagos registrados. La suscripción se contabiliza al contratar y su salida mensual no se cobra nuevamente.", style="Muted.TLabel", wraplength=1060).grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.tabla_recaudacion = self._tabla(panel, [("patente", "Patente", 110), ("fecha", "Fecha del pago", 185), ("modalidad", "Modalidad", 140), ("origen", "Concepto", 230), ("monto", "Monto pagado", 140)], fila=3)

    @staticmethod
    def _monto(valor: int | None) -> str:
        return "Pendiente" if valor is None else "$" + f"{valor:,}".replace(",", ".")

    @staticmethod
    def _fecha(valor: datetime | None) -> str:
        return valor.strftime("%Y-%m-%d %H:%M:%S") if valor is not None else "Presente"

    @staticmethod
    def _duracion(segundos: int | None) -> str:
        if segundos is None:
            return "En curso"
        dias, resto = divmod(int(segundos), 86400)
        horas, resto = divmod(resto, 3600)
        minutos, segundos_restantes = divmod(resto, 60)
        return (f"{dias} d " if dias else "") + f"{horas:02}:{minutos:02}:{segundos_restantes:02}"

    @staticmethod
    def _obligatorio(variable: tk.StringVar, nombre: str) -> str:
        valor = variable.get().strip()
        if not valor:
            raise ValueError(f"Completa el campo {nombre}.")
        return valor

    @staticmethod
    def _fecha_opcional(texto: str, nombre: str) -> datetime | None:
        texto = texto.strip()
        if not texto:
            return None
        for formato in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                return datetime.strptime(texto, formato)
            except ValueError:
                continue
        raise ValueError(f"{nombre}: escribe una fecha válida como 2026-12-01 09:30 o deja el campo vacío para usar ahora.")

    @staticmethod
    def _dia_opcional(texto: str, nombre: str, *, incluir_dia: bool = False) -> datetime | None:
        if not texto.strip():
            return None
        try:
            fecha = datetime.strptime(texto.strip(), "%Y-%m-%d")
            return fecha + timedelta(days=1) if incluir_dia else fecha
        except (ValueError, OverflowError) as error:
            raise ValueError(f"{nombre}: escribe una fecha válida con formato YYYY-MM-DD, por ejemplo 2026-12-01.") from error

    def _leer_filtros(self, variables: dict[str, tk.StringVar]) -> dict:
        desde = self._dia_opcional(variables["desde"].get(), "Desde")
        hasta = self._dia_opcional(variables["hasta"].get(), "Hasta", incluir_dia=True)
        if desde is not None and hasta is not None and desde >= hasta:
            raise ValueError("La fecha Desde debe ser anterior o igual al día Hasta.")
        etiqueta = variables["modalidad"].get()
        return {"patente": variables["patente"].get().strip(), "desde": desde, "hasta": hasta, "modalidad": None if etiqueta == "Todas" else self.MODALIDADES[etiqueta]}

    def _mostrar_estado(self, mensaje: str, *, error: bool = False) -> None:
        self.estado_texto.set(("Revisa los datos: " if error else "Listo: ") + mensaje)
        self.estado.configure(foreground="#8c2020" if error else "#154c35", background="#fcebec" if error else "#e4f2ea")

    def _ejecutar(self, accion: Callable[[], str | None], *, actualizar: bool = True) -> None:
        try:
            mensaje = accion()
        except ValueError as error:
            self._mostrar_estado(str(error), error=True)
            messagebox.showerror("Revisa los datos", str(error), parent=self.root)
            return
        except Exception:
            mensaje = "No se pudo completar la operación. Intenta nuevamente; si continúa, cierra y vuelve a abrir la aplicación."
            self._mostrar_estado(mensaje, error=True)
            messagebox.showerror("No se pudo completar", mensaje, parent=self.root)
            return
        if mensaje is None:
            return
        if actualizar:
            try:
                self._actualizar_todo()
            except Exception:
                self._mostrar_estado("La operación se guardó, pero no se pudieron actualizar todas las tablas. Presiona Actualizar antes de repetirla.", error=True)
                return
        self._mostrar_estado(mensaje)

    def _registrar_vehiculo(self) -> None:
        def accion() -> str:
            datos = {campo: self._obligatorio(self.vehiculo[campo], etiqueta) for campo, etiqueta in (("patente", "patente"), ("responsable", "persona responsable"), ("telefono", "teléfono"))}
            registro = self.servicio.registrar_vehiculo(**datos, correo=self.vehiculo["correo"].get().strip())
            for variable in self.vehiculo.values():
                variable.set("")
            return f"Vehículo {registro['patente']} registrado. Ya puedes registrar su ingreso."
        self._ejecutar(accion)

    def _registrar_ingreso(self) -> None:
        def accion() -> str:
            patente = self._obligatorio(self.ingreso["patente"], "patente de ingreso")
            modalidad = self.MODALIDADES[self.ingreso["modalidad"].get()]
            fecha = self._fecha_opcional(self.ingreso["fecha"].get(), "Ingreso")
            registro = self.servicio.registrar_ingreso(patente, modalidad=modalidad, fecha=fecha)
            self.ingreso["fecha"].set("")
            return f"Ingreso de {registro['patente']} registrado a las {self._fecha(registro['ingreso'])}."
        self._ejecutar(accion)

    def _registrar_salida(self) -> None:
        def accion() -> str:
            patente = self._obligatorio(self.salida["patente"], "patente de salida")
            fecha = self._fecha_opcional(self.salida["fecha"].get(), "Salida")
            registro = self.servicio.registrar_salida(patente, fecha=fecha)
            self.salida["fecha"].set("")
            detalle = "Cubierta por su suscripción; no se generó otro pago." if registro["modalidad"] == "mensual" else f"Pago registrado: {self._monto(registro['monto'])}."
            return f"Salida de {registro['patente']} registrada. Duración: {self._duracion(registro['duracion_segundos'])}. {detalle}"
        self._ejecutar(accion)

    def _contratar_suscripcion(self) -> None:
        def accion() -> str | None:
            patente = self._obligatorio(self.suscripcion["patente"], "patente de suscripción")
            inicio = self._fecha_opcional(self.suscripcion["inicio"].get(), "Inicio de suscripción")
            costo = self._monto(self.servicio.tarifas["mensual"])
            if not messagebox.askyesno("Confirmar contratación", f"¿Contratar 30 días para {patente}?\n\nSe registrará un pago de {costo}.\nInicio: {self._fecha(inicio) if inicio else 'ahora'}.", parent=self.root):
                self._mostrar_estado("Contratación cancelada. No se realizaron cambios.")
                return None
            registro = self.servicio.contratar_suscripcion(patente, inicio=inicio)
            self.suscripcion["inicio"].set("")
            return f"Suscripción de {registro['patente']} contratada hasta {self._fecha(registro['fin'])}. Pago registrado: {self._monto(registro['monto'])}."
        self._ejecutar(accion)

    def _cargar_ejemplo(self) -> None:
        def accion() -> str | None:
            if not messagebox.askyesno("Cargar datos de ejemplo", "Se agregarán vehículos y movimientos de demostración.\n\nTus datos existentes se conservarán y repetir esta acción no duplicará los ejemplos. ¿Continuar?", parent=self.root):
                self._mostrar_estado("Carga de ejemplo cancelada.")
                return None
            self.servicio.cargar_datos_ejemplo()
            return "Datos de ejemplo listos. Puedes revisarlos en las cinco pestañas; los datos existentes se conservaron."
        self._ejecutar(accion)

    def _buscar_vehiculos(self) -> None:
        def accion() -> str:
            self._consulta_vehiculos = self.buscar_vehiculo.get().strip()
            self._actualizar_vehiculos()
            return "Consulta de vehículos actualizada."
        self._ejecutar(accion, actualizar=False)

    def _limpiar_busqueda_vehiculos(self) -> None:
        self.buscar_vehiculo.set("")
        self._buscar_vehiculos()

    def _consultar_suscripciones(self) -> None:
        def accion() -> str:
            referencia = self._fecha_opcional(self.consulta_suscripcion["referencia"].get(), "Fecha de referencia")
            self._filtro_suscripciones = {"patente": self.consulta_suscripcion["patente"].get().strip(), "referencia": referencia}
            self._actualizar_suscripciones()
            return "Suscripciones consultadas. La vigencia corresponde a la fecha de referencia indicada."
        self._ejecutar(accion, actualizar=False)

    def _limpiar_suscripciones(self) -> None:
        for variable in self.consulta_suscripcion.values():
            variable.set("")
        self._consultar_suscripciones()

    def _aplicar_historial(self) -> None:
        def accion() -> str:
            self._filtro_historial = self._leer_filtros(self.filtros_historial)
            self._actualizar_historial()
            return "Historial actualizado con los filtros indicados."
        self._ejecutar(accion, actualizar=False)

    def _aplicar_recaudacion(self) -> None:
        def accion() -> str:
            self._filtro_recaudacion = self._leer_filtros(self.filtros_recaudacion)
            self._actualizar_recaudacion()
            return "Recaudación actualizada con los filtros indicados."
        self._ejecutar(accion, actualizar=False)

    @staticmethod
    def _vaciar_filtros(variables: dict[str, tk.StringVar]) -> None:
        for campo, variable in variables.items():
            variable.set("Todas" if campo == "modalidad" else "")

    def _limpiar_historial(self) -> None:
        self._vaciar_filtros(self.filtros_historial)
        self._aplicar_historial()

    def _limpiar_recaudacion(self) -> None:
        self._vaciar_filtros(self.filtros_recaudacion)
        self._aplicar_recaudacion()

    def _actualizar_vehiculos(self) -> None:
        vehiculos = self.servicio.listar_vehiculos(patente=self._consulta_vehiculos)
        self._llenar_tabla(self.tabla_vehiculos, [(v["patente"], v["responsable"], v["telefono"], v["correo"] or "—") for v in vehiculos])
        self.cantidad_vehiculos.set(f"{len(vehiculos)} vehículo(s)." if vehiculos else "No hay vehículos para esta consulta. Registra uno o carga el ejemplo.")

    def _actualizar_presentes(self) -> None:
        presentes = self.servicio.listar_presentes()
        self._llenar_tabla(self.tabla_presentes, [(e["patente"], self._fecha(e["ingreso"]), self.NOMBRES_MODALIDAD[e["modalidad"]], self._monto(e["tarifa"]), "Incluida" if e["suscripcion_id"] is not None else "No corresponde") for e in presentes])
        self.cantidad_presentes.set(f"Vehículos presentes · {len(presentes)}" + (" — No hay vehículos dentro." if not presentes else ""))

    def _actualizar_suscripciones(self) -> None:
        suscripciones = self.servicio.listar_suscripciones(**self._filtro_suscripciones)
        self._llenar_tabla(self.tabla_suscripciones, [(s["patente"], self._fecha(s["inicio"]), self._fecha(s["fin"]), self._monto(s["monto"]), "Vigente" if s["vigente"] else "No vigente") for s in suscripciones])
        self.cantidad_suscripciones.set(f"{len(suscripciones)} suscripción(es). El fin marca la primera hora sin cobertura." if suscripciones else "No hay suscripciones para esta consulta.")

    def _filas_pagos(self, pagos: list[dict]) -> list[tuple]:
        return [(p["patente"], self._fecha(p["fecha_pago"]), self.NOMBRES_MODALIDAD[p["modalidad"]], "Contratación de 30 días" if p["suscripcion_id"] is not None else "Salida de estacionamiento", self._monto(p["monto"])) for p in pagos]

    def _actualizar_historial(self) -> None:
        estadias = self.servicio.historial_estadias(**self._filtro_historial)
        pagos = self.servicio.historial_pagos(**self._filtro_historial)
        self._llenar_tabla(self.tabla_estadias, [(e["patente"], self._fecha(e["ingreso"]), self._fecha(e["salida"]), self.NOMBRES_MODALIDAD[e["modalidad"]], self._monto(e["tarifa"]), self._duracion(e["duracion_segundos"]), self._monto(e["monto"])) for e in estadias])
        self._llenar_tabla(self.tabla_pagos, self._filas_pagos(pagos))
        self.cantidad_historial.set(f"{len(estadias)} estadía(s) · {len(pagos)} pago(s)." + (" Sin resultados para los filtros indicados." if not estadias and not pagos else ""))

    def _actualizar_recaudacion(self) -> None:
        reporte = self.servicio.reporte_recaudacion(**self._filtro_recaudacion)
        self.resumen["total"].set(self._monto(reporte["total"]))
        self.resumen["cantidad_pagos"].set(str(reporte["cantidad_pagos"]))
        for modalidad in self.MODALIDADES.values():
            self.resumen[modalidad].set(self._monto(reporte["por_modalidad"][modalidad]))
        self._llenar_tabla(self.tabla_recaudacion, self._filas_pagos(reporte["pagos"]))

    def _actualizar_todo(self) -> None:
        tarifas = self.servicio.tarifas
        self.tarifas_texto.set(f"TARIFAS EN PESOS CHILENOS   ·   Minuto: {self._monto(tarifas['minuto'])}   ·   Día: {self._monto(tarifas['diaria'])}   ·   30 días: {self._monto(tarifas['mensual'])}")
        patentes = sorted(v["patente"] for v in self.servicio.listar_vehiculos())
        for combo in self._combos_patente:
            combo.configure(values=patentes)
        self._actualizar_vehiculos()
        self._actualizar_presentes()
        self._actualizar_suscripciones()
        self._actualizar_historial()
        self._actualizar_recaudacion()

    def actualizar(self) -> None:
        def accion() -> str:
            self._actualizar_todo()
            return "Datos actualizados. Usa Tab para recorrer los campos y Enter para ejecutar el formulario."
        self._ejecutar(accion, actualizar=False)

    def _actualizar_con_teclado(self, evento: tk.Event) -> str:
        self.actualizar()
        return "break"

    def _ajustar_estado(self, evento: tk.Event) -> None:
        if evento.widget is self.root:
            self.estado.configure(wraplength=max(300, evento.width - 48))

    def _cerrar(self) -> None:
        try:
            self.servicio.cerrar()
        except Exception:
            self._mostrar_estado("No se pudo cerrar la conexión. Intenta cerrar nuevamente.", error=True)
            return
        self.root.destroy()
