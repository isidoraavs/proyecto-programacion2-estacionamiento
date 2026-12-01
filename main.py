"""Punto de entrada. Ejecutar: py main.py --demo

Integrante confirmada: Isidora Valverde Santibáñez / isidoraavs.
Las operaciones de la aplicación están disponibles desde Tkinter.
"""

import argparse
import tkinter as tk
from tkinter import messagebox

from estacionamiento.servicios import ServicioEstacionamiento
from estacionamiento.interfaz import AplicacionEstacionamiento


def main():
    parser = argparse.ArgumentParser(description="EstacionaClaro - gestión de estacionamiento")
    parser.add_argument("--db", help="Ruta de una base SQLite distinta de la predeterminada")
    parser.add_argument("--demo", action="store_true", help="Agregar datos ficticios, sin borrar los existentes")
    args = parser.parse_args()
    root = tk.Tk()
    try:
        servicio = ServicioEstacionamiento(args.db)
        if args.demo:
            servicio.cargar_datos_ejemplo()
        AplicacionEstacionamiento(root, servicio)
    except Exception as error:
        messagebox.showerror("No se pudo iniciar", str(error), parent=root)
        root.destroy()
        return

    def cerrar():
        servicio.cerrar()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", cerrar)
    root.mainloop()


if __name__ == "__main__":
    main()
