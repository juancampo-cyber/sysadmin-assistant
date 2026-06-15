"""
SYSADMIN ASSISTANT
Sistema Inteligente de Automatización y Monitoreo del Sistema Operativo con Python
Autor: Juan Felipe Campo Vásquez
Asignatura: Sistemas Operativos
Corporación Universitaria Americana
"""

import os
import sys
import shutil
import psutil
import platform
import socket
import datetime
import schedule
import time
import threading
import csv
import pathlib
import json
from tkinter import *
from tkinter import ttk, filedialog, messagebox
import tkinter.font as tkFont

# ========================
# MÓDULO 1: INFORMACIÓN DEL SISTEMA
# ========================

def obtener_info_sistema():
    """Retorna un diccionario con la información del equipo y hardware."""
    info = {}

    # Información del equipo
    info['nombre_equipo'] = platform.node()
    info['usuario'] = os.getlogin()
    info['sistema_operativo'] = platform.system()
    info['version_so'] = platform.version()
    info['arquitectura'] = platform.architecture()[0]

    try:
        info['ip'] = socket.gethostbyname(socket.gethostname())
    except Exception:
        info['ip'] = "No disponible"

    # Información de hardware
    mem = psutil.virtual_memory()
    info['ram_total'] = round(mem.total / (1024 ** 3), 2)
    info['ram_usada'] = round(mem.used / (1024 ** 3), 2)
    info['ram_libre'] = round(mem.available / (1024 ** 3), 2)
    info['ram_porcentaje'] = mem.percent

    info['cpu_uso'] = psutil.cpu_percent(interval=1)
    info['cpu_nucleos'] = psutil.cpu_count(logical=True)

    disco = psutil.disk_usage('/')
    info['disco_total'] = round(disco.total / (1024 ** 3), 2)
    info['disco_usado'] = round(disco.used / (1024 ** 3), 2)
    info['disco_libre'] = round(disco.free / (1024 ** 3), 2)
    info['disco_porcentaje'] = disco.percent

    return info


# ========================
# MÓDULO 2: MONITOR DE PROCESOS
# ========================

def obtener_procesos():
    """Retorna una lista de procesos activos con su PID, nombre, memoria y CPU."""
    procesos = []
    for proc in psutil.process_iter(['pid', 'name', 'memory_percent', 'cpu_percent']):
        try:
            p = proc.info
            procesos.append({
                'pid': p['pid'],
                'nombre': p['name'],
                'memoria': round(p['memory_percent'], 2),
                'cpu': round(p['cpu_percent'], 2)
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return procesos


def finalizar_proceso(pid):
    """Finaliza un proceso dado su PID, evitando procesos críticos."""
    PROCESOS_CRITICOS = ['systemd', 'kernel', 'init', 'svchost.exe',
                         'lsass.exe', 'csrss.exe', 'explorer.exe', 'wininit.exe']
    try:
        proc = psutil.Process(pid)
        nombre = proc.name()
        if nombre.lower() in [p.lower() for p in PROCESOS_CRITICOS]:
            return False, f"No se puede finalizar '{nombre}': proceso crítico del sistema."
        proc.terminate()
        return True, f"Proceso '{nombre}' (PID {pid}) finalizado correctamente."
    except psutil.NoSuchProcess:
        return False, f"El proceso con PID {pid} no existe."
    except psutil.AccessDenied:
        return False, f"Acceso denegado para finalizar el proceso PID {pid}."
    except Exception as e:
        return False, str(e)


# ========================
# MÓDULO 3: ORGANIZADOR AUTOMÁTICO DE ARCHIVOS
# ========================

CATEGORIAS = {
    'Documentos': {
        'PDF': ['.pdf'],
        'WORD': ['.doc', '.docx'],
        'EXCEL': ['.xls', '.xlsx'],
        'TEXTO': ['.txt', '.md'],
        'PRESENTACIONES': ['.ppt', '.pptx']
    },
    'Imagenes': {
        'JPG': ['.jpg', '.jpeg'],
        'PNG': ['.png'],
        'GIF': ['.gif'],
        'SVG': ['.svg'],
        'BMP': ['.bmp']
    },
    'Videos': {
        'MP4': ['.mp4'],
        'AVI': ['.avi'],
        'MKV': ['.mkv'],
        'MOV': ['.mov']
    },
    'Audio': {
        'MP3': ['.mp3'],
        'WAV': ['.wav'],
        'FLAC': ['.flac']
    },
    'Comprimidos': {
        'ZIP': ['.zip'],
        'RAR': ['.rar'],
        '7Z': ['.7z']
    },
    'Codigo': {
        'PYTHON': ['.py'],
        'JAVASCRIPT': ['.js'],
        'HTML': ['.html', '.htm'],
        'CSS': ['.css'],
        'JAVA': ['.java'],
        'CPP': ['.cpp', '.c', '.h']
    },
    'Otros': {}
}


def organizar_archivos(carpeta_origen, callback_log=None):
    """Organiza los archivos de una carpeta por categorías y subcategorías."""
    carpeta = pathlib.Path(carpeta_origen)
    if not carpeta.exists():
        return 0, "La carpeta no existe."

    archivos_movidos = 0
    errores = []

    for archivo in carpeta.iterdir():
        if archivo.is_file():
            extension = archivo.suffix.lower()
            categoria_destino = None
            subcategoria_destino = None

            for categoria, subcategorias in CATEGORIAS.items():
                if categoria == 'Otros':
                    continue
                for subcategoria, extensiones in subcategorias.items():
                    if extension in extensiones:
                        categoria_destino = categoria
                        subcategoria_destino = subcategoria
                        break
                if categoria_destino:
                    break

            if not categoria_destino:
                categoria_destino = 'Otros'
                subcategoria_destino = None

            if subcategoria_destino:
                destino = carpeta / categoria_destino / subcategoria_destino
            else:
                destino = carpeta / categoria_destino

            destino.mkdir(parents=True, exist_ok=True)

            try:
                shutil.move(str(archivo), str(destino / archivo.name))
                archivos_movidos += 1
                if callback_log:
                    callback_log(f"  Movido: {archivo.name} → {categoria_destino}/{subcategoria_destino or ''}")
            except Exception as e:
                errores.append(str(e))

    mensaje = f"Organización completada. {archivos_movidos} archivos movidos."
    if errores:
        mensaje += f" {len(errores)} errores encontrados."
    return archivos_movidos, mensaje


# ========================
# MÓDULO 4: SISTEMA DE COPIAS DE SEGURIDAD
# ========================

LOG_BACKUPS = []


def realizar_backup(origen, destino, callback_log=None):
    """Realiza una copia de seguridad de la carpeta origen a la carpeta destino."""
    origen_path = pathlib.Path(origen)
    if not origen_path.exists():
        return 0, "Carpeta de origen no encontrada."

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    carpeta_backup = pathlib.Path(destino) / f"Backup_{timestamp}"

    try:
        carpeta_backup.mkdir(parents=True, exist_ok=True)
        archivos_copiados = 0

        for archivo in origen_path.rglob('*'):
            if archivo.is_file():
                ruta_relativa = archivo.relative_to(origen_path)
                destino_archivo = carpeta_backup / ruta_relativa
                destino_archivo.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(archivo), str(destino_archivo))
                archivos_copiados += 1
                if callback_log:
                    callback_log(f"  Copiado: {archivo.name}")

        registro = {
            'fecha': datetime.datetime.now().strftime("%Y-%m-%d"),
            'hora': datetime.datetime.now().strftime("%H:%M:%S"),
            'origen': str(origen),
            'destino': str(carpeta_backup),
            'archivos': archivos_copiados
        }
        LOG_BACKUPS.append(registro)

        return archivos_copiados, f"Backup exitoso. {archivos_copiados} archivos copiados en {carpeta_backup}"
    except Exception as e:
        return 0, f"Error durante el backup: {str(e)}"


# ========================
# MÓDULO 5: GENERACIÓN DE REPORTES
# ========================

def generar_reporte_txt(ruta_destino):
    """Genera un reporte del sistema en formato TXT."""
    info = obtener_info_sistema()
    procesos = obtener_procesos()[:20]  # Top 20 procesos
    fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lineas = [
        "=" * 60,
        "       REPORTE DEL SISTEMA - SYSADMIN ASSISTANT",
        "=" * 60,
        f"Fecha de generación: {fecha}",
        "",
        "--- INFORMACIÓN DEL EQUIPO ---",
        f"Nombre del equipo  : {info['nombre_equipo']}",
        f"Usuario actual     : {info['usuario']}",
        f"Sistema operativo  : {info['sistema_operativo']}",
        f"Versión SO         : {info['version_so']}",
        f"Arquitectura       : {info['arquitectura']}",
        f"Dirección IP       : {info['ip']}",
        "",
        "--- RECURSOS DEL HARDWARE ---",
        f"RAM Total          : {info['ram_total']} GB",
        f"RAM Usada          : {info['ram_usada']} GB ({info['ram_porcentaje']}%)",
        f"RAM Libre          : {info['ram_libre']} GB",
        f"Uso CPU            : {info['cpu_uso']}% ({info['cpu_nucleos']} núcleos)",
        f"Disco Total        : {info['disco_total']} GB",
        f"Disco Usado        : {info['disco_usado']} GB ({info['disco_porcentaje']}%)",
        f"Disco Libre        : {info['disco_libre']} GB",
        "",
        "--- PROCESOS ACTIVOS (TOP 20) ---",
        f"{'PID':<8} {'NOMBRE':<30} {'MEM%':<8} {'CPU%':<8}",
        "-" * 56,
    ]

    for p in procesos:
        lineas.append(f"{p['pid']:<8} {p['nombre']:<30} {p['memoria']:<8} {p['cpu']:<8}")

    lineas += ["", "=" * 60, "Fin del reporte", "=" * 60]

    with open(ruta_destino, 'w', encoding='utf-8') as f:
        f.write("\n".join(lineas))

    return ruta_destino


def generar_reporte_csv(ruta_destino):
    """Genera un reporte del sistema en formato CSV."""
    info = obtener_info_sistema()
    procesos = obtener_procesos()[:20]
    fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(ruta_destino, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["REPORTE DEL SISTEMA", fecha])
        writer.writerow([])
        writer.writerow(["INFORMACIÓN DEL SISTEMA"])
        writer.writerow(["Campo", "Valor"])
        for k, v in info.items():
            writer.writerow([k, v])
        writer.writerow([])
        writer.writerow(["PROCESOS ACTIVOS"])
        writer.writerow(["PID", "Nombre", "Memoria (%)", "CPU (%)"])
        for p in procesos:
            writer.writerow([p['pid'], p['nombre'], p['memoria'], p['cpu']])

    return ruta_destino


# ========================
# MÓDULO 6: AUTOMATIZACIÓN PROGRAMADA
# ========================

TAREAS_PROGRAMADAS = []
hilo_schedule = None
schedule_activo = False


def iniciar_scheduler():
    """Inicia el hilo del scheduler en segundo plano."""
    global hilo_schedule, schedule_activo
    schedule_activo = True

    def run():
        while schedule_activo:
            schedule.run_pending()
            time.sleep(1)

    hilo_schedule = threading.Thread(target=run, daemon=True)
    hilo_schedule.start()


def detener_scheduler():
    """Detiene el scheduler."""
    global schedule_activo
    schedule_activo = False
    schedule.clear()


def programar_backup(origen, destino, intervalo_minutos):
    """Programa un backup automático cada N minutos."""
    def tarea():
        realizar_backup(origen, destino)

    schedule.every(intervalo_minutos).minutes.do(tarea)
    TAREAS_PROGRAMADAS.append({
        'tipo': 'Backup',
        'intervalo': f"Cada {intervalo_minutos} minutos",
        'origen': origen,
        'destino': destino
    })


def programar_reporte(ruta, intervalo_minutos):
    """Programa la generación automática de un reporte cada N minutos."""
    def tarea():
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        ruta_archivo = os.path.join(ruta, f"reporte_{timestamp}.txt")
        generar_reporte_txt(ruta_archivo)

    schedule.every(intervalo_minutos).minutes.do(tarea)
    TAREAS_PROGRAMADAS.append({
        'tipo': 'Reporte TXT',
        'intervalo': f"Cada {intervalo_minutos} minutos",
        'destino': ruta
    })


# ========================
# HISTORIAL DE ACTIVIDADES (PUNTO EXTRA)
# ========================

HISTORIAL = []


def registrar_actividad(accion, detalle=""):
    """Registra una actividad en el historial."""
    HISTORIAL.append({
        'hora': datetime.datetime.now().strftime("%H:%M:%S"),
        'fecha': datetime.datetime.now().strftime("%Y-%m-%d"),
        'accion': accion,
        'detalle': detalle
    })


# ========================
# INTERFAZ GRÁFICA CON TKINTER
# ========================

class SysAdminApp:
    """Clase principal de la interfaz gráfica del SYSADMIN ASSISTANT."""

    def __init__(self, root):
        self.root = root
        self.root.title("SYSADMIN ASSISTANT - Juan Felipe Campo Vásquez")
        self.root.geometry("1000x680")
        self.root.configure(bg="#1e1e2e")
        self.root.resizable(True, True)

        self._configurar_estilos()
        self._crear_encabezado()
        self._crear_navegacion()
        self._crear_area_contenido()
        self._crear_barra_estado()

        # Mostrar módulo inicial
        self.mostrar_modulo_sistema()

        # Iniciar scheduler en segundo plano
        iniciar_scheduler()

    def _configurar_estilos(self):
        """Configura los estilos visuales de la app (tema oscuro)."""
        self.colores = {
            'fondo': '#1e1e2e',
            'panel': '#2a2a3e',
            'acento': '#7c3aed',
            'acento2': '#a78bfa',
            'texto': '#e2e8f0',
            'texto_sec': '#94a3b8',
            'exito': '#22c55e',
            'error': '#ef4444',
            'advertencia': '#f59e0b',
            'borde': '#3f3f5e'
        }

        estilo = ttk.Style()
        estilo.theme_use('clam')

        estilo.configure('TNotebook', background=self.colores['fondo'])
        estilo.configure('TFrame', background=self.colores['panel'])

        estilo.configure('Treeview',
                         background=self.colores['panel'],
                         foreground=self.colores['texto'],
                         fieldbackground=self.colores['panel'],
                         rowheight=24)
        estilo.configure('Treeview.Heading',
                         background=self.colores['acento'],
                         foreground='white',
                         font=('Segoe UI', 9, 'bold'))
        estilo.map('Treeview', background=[('selected', self.colores['acento'])])

        estilo.configure('TProgressbar',
                         troughcolor=self.colores['borde'],
                         background=self.colores['acento'],
                         thickness=14)

    def _crear_encabezado(self):
        """Crea el encabezado superior de la aplicación."""
        encabezado = Frame(self.root, bg=self.colores['acento'], height=55)
        encabezado.pack(fill=X)
        encabezado.pack_propagate(False)

        Label(encabezado,
              text="⚙  SYSADMIN ASSISTANT",
              font=('Segoe UI', 16, 'bold'),
              bg=self.colores['acento'],
              fg='white').pack(side=LEFT, padx=20, pady=12)

        self.lbl_hora = Label(encabezado,
                              text="",
                              font=('Segoe UI', 10),
                              bg=self.colores['acento'],
                              fg='white')
        self.lbl_hora.pack(side=RIGHT, padx=20)
        self._actualizar_hora()

    def _actualizar_hora(self):
        """Actualiza el reloj en el encabezado."""
        ahora = datetime.datetime.now().strftime("%d/%m/%Y  %H:%M:%S")
        self.lbl_hora.config(text=ahora)
        self.root.after(1000, self._actualizar_hora)

    def _crear_navegacion(self):
        """Crea el panel de navegación lateral."""
        nav = Frame(self.root, bg=self.colores['panel'], width=190)
        nav.pack(side=LEFT, fill=Y, padx=0, pady=0)
        nav.pack_propagate(False)

        Label(nav, text="MÓDULOS",
              font=('Segoe UI', 9, 'bold'),
              bg=self.colores['panel'],
              fg=self.colores['texto_sec']).pack(pady=(20, 5), padx=15, anchor='w')

        botones = [
            ("🖥  Sistema", self.mostrar_modulo_sistema),
            ("📊  Procesos", self.mostrar_modulo_procesos),
            ("📁  Organizador", self.mostrar_modulo_organizador),
            ("💾  Backups", self.mostrar_modulo_backup),
            ("📄  Reportes", self.mostrar_modulo_reportes),
            ("⏰  Automatización", self.mostrar_modulo_automatizacion),
            ("📋  Historial", self.mostrar_historial),
        ]

        self.botones_nav = []
        for texto, comando in botones:
            btn = Button(nav, text=texto,
                         font=('Segoe UI', 10),
                         bg=self.colores['panel'],
                         fg=self.colores['texto'],
                         relief='flat',
                         anchor='w',
                         padx=15, pady=8,
                         cursor='hand2',
                         activebackground=self.colores['acento'],
                         activeforeground='white',
                         command=comando)
            btn.pack(fill=X, pady=1)
            self.botones_nav.append(btn)

    def _crear_area_contenido(self):
        """Crea el área principal de contenido."""
        self.frame_contenido = Frame(self.root, bg=self.colores['fondo'])
        self.frame_contenido.pack(side=LEFT, fill=BOTH, expand=True, padx=10, pady=10)

    def _crear_barra_estado(self):
        """Crea la barra de estado inferior."""
        self.barra_estado = Label(self.root,
                                  text="Listo.",
                                  font=('Segoe UI', 9),
                                  bg=self.colores['borde'],
                                  fg=self.colores['texto'],
                                  anchor='w',
                                  padx=10)
        self.barra_estado.pack(side=BOTTOM, fill=X)

    def _limpiar_contenido(self):
        """Limpia el área de contenido."""
        for widget in self.frame_contenido.winfo_children():
            widget.destroy()

    def _titulo_seccion(self, texto):
        """Agrega un título de sección al contenido."""
        Label(self.frame_contenido,
              text=texto,
              font=('Segoe UI', 13, 'bold'),
              bg=self.colores['fondo'],
              fg=self.colores['acento2']).pack(anchor='w', pady=(0, 10))

    def _boton(self, parent, texto, comando, color=None):
        """Crea un botón estilizado."""
        color = color or self.colores['acento']
        btn = Button(parent, text=texto,
                     font=('Segoe UI', 9, 'bold'),
                     bg=color, fg='white',
                     relief='flat',
                     padx=12, pady=6,
                     cursor='hand2',
                     activebackground=self.colores['acento2'],
                     activeforeground='white',
                     command=comando)
        return btn

    # ---- MÓDULO 1: SISTEMA ----

    def mostrar_modulo_sistema(self):
        self._limpiar_contenido()
        self._titulo_seccion("🖥  Información del Sistema")
        self.barra_estado.config(text="Módulo: Información del Sistema")

        info = obtener_info_sistema()
        registrar_actividad("Vista", "Información del sistema consultada")

        # Frame equipo
        fr_equipo = LabelFrame(self.frame_contenido,
                               text="Información del Equipo",
                               font=('Segoe UI', 10, 'bold'),
                               bg=self.colores['panel'],
                               fg=self.colores['acento2'],
                               padx=10, pady=8)
        fr_equipo.pack(fill=X, pady=(0, 8))

        datos_equipo = [
            ("Nombre del equipo", info['nombre_equipo']),
            ("Usuario actual", info['usuario']),
            ("Sistema operativo", info['sistema_operativo']),
            ("Versión SO", info['version_so'][:60]),
            ("Arquitectura", info['arquitectura']),
            ("Dirección IP", info['ip']),
        ]
        for i, (campo, valor) in enumerate(datos_equipo):
            Label(fr_equipo, text=f"{campo}:", font=('Segoe UI', 9, 'bold'),
                  bg=self.colores['panel'], fg=self.colores['texto_sec']).grid(
                row=i, column=0, sticky='w', padx=5, pady=2)
            Label(fr_equipo, text=valor, font=('Segoe UI', 9),
                  bg=self.colores['panel'], fg=self.colores['texto']).grid(
                row=i, column=1, sticky='w', padx=10, pady=2)

        # Frame hardware con barras de progreso
        fr_hw = LabelFrame(self.frame_contenido,
                           text="Recursos del Hardware",
                           font=('Segoe UI', 10, 'bold'),
                           bg=self.colores['panel'],
                           fg=self.colores['acento2'],
                           padx=10, pady=8)
        fr_hw.pack(fill=X, pady=(0, 8))

        recursos = [
            ("RAM", f"{info['ram_usada']} GB / {info['ram_total']} GB", info['ram_porcentaje']),
            ("CPU", f"{info['cpu_uso']}% ({info['cpu_nucleos']} núcleos)", info['cpu_uso']),
            ("Disco", f"{info['disco_usado']} GB / {info['disco_total']} GB", info['disco_porcentaje']),
        ]

        for i, (nombre, detalle, porcentaje) in enumerate(recursos):
            Label(fr_hw, text=f"{nombre}:", font=('Segoe UI', 9, 'bold'),
                  bg=self.colores['panel'], fg=self.colores['texto_sec'],
                  width=8, anchor='w').grid(row=i, column=0, padx=5, pady=4, sticky='w')

            barra = ttk.Progressbar(fr_hw, length=300, value=porcentaje, maximum=100)
            barra.grid(row=i, column=1, padx=5, pady=4)

            color_texto = self.colores['exito'] if porcentaje < 70 else (
                self.colores['advertencia'] if porcentaje < 90 else self.colores['error'])
            Label(fr_hw, text=f"{porcentaje}%  ({detalle})",
                  font=('Segoe UI', 9), bg=self.colores['panel'],
                  fg=color_texto).grid(row=i, column=2, padx=5, pady=4, sticky='w')

        self._boton(self.frame_contenido, "🔄 Actualizar", self.mostrar_modulo_sistema).pack(pady=8, anchor='w')

    # ---- MÓDULO 2: PROCESOS ----

    def mostrar_modulo_procesos(self):
        self._limpiar_contenido()
        self._titulo_seccion("📊  Monitor de Procesos")
        self.barra_estado.config(text="Módulo: Monitor de Procesos")
        registrar_actividad("Vista", "Monitor de procesos abierto")

        # Buscador
        fr_buscar = Frame(self.frame_contenido, bg=self.colores['fondo'])
        fr_buscar.pack(fill=X, pady=(0, 8))

        Label(fr_buscar, text="Buscar proceso:", font=('Segoe UI', 9),
              bg=self.colores['fondo'], fg=self.colores['texto']).pack(side=LEFT, padx=(0, 5))

        self.entrada_buscar = Entry(fr_buscar, font=('Segoe UI', 9),
                                    bg=self.colores['panel'], fg=self.colores['texto'],
                                    insertbackground='white', width=25,
                                    relief='flat')
        self.entrada_buscar.pack(side=LEFT, padx=5, ipady=4)

        self._boton(fr_buscar, "🔍 Buscar", self._filtrar_procesos).pack(side=LEFT, padx=5)
        self._boton(fr_buscar, "🔄 Actualizar", self.mostrar_modulo_procesos).pack(side=LEFT, padx=5)
        self._boton(fr_buscar, "⛔ Finalizar Proceso",
                    self._finalizar_proceso_seleccionado,
                    color=self.colores['error']).pack(side=LEFT, padx=5)

        # Tabla de procesos
        cols = ('PID', 'Nombre', 'Memoria (%)', 'CPU (%)')
        fr_tabla = Frame(self.frame_contenido, bg=self.colores['fondo'])
        fr_tabla.pack(fill=BOTH, expand=True)

        scroll_y = ttk.Scrollbar(fr_tabla, orient=VERTICAL)
        scroll_y.pack(side=RIGHT, fill=Y)

        self.tabla_procesos = ttk.Treeview(fr_tabla, columns=cols, show='headings',
                                           yscrollcommand=scroll_y.set, height=20)
        scroll_y.config(command=self.tabla_procesos.yview)

        for col in cols:
            self.tabla_procesos.heading(col, text=col)
            self.tabla_procesos.column(col, width=180, anchor='center')

        self.tabla_procesos.pack(fill=BOTH, expand=True)
        self._cargar_procesos_tabla(obtener_procesos())

    def _cargar_procesos_tabla(self, procesos):
        """Llena la tabla con la lista de procesos."""
        for fila in self.tabla_procesos.get_children():
            self.tabla_procesos.delete(fila)
        for p in procesos:
            self.tabla_procesos.insert('', END,
                values=(p['pid'], p['nombre'], f"{p['memoria']}%", f"{p['cpu']}%"))

    def _filtrar_procesos(self):
        """Filtra los procesos según el texto de búsqueda."""
        termino = self.entrada_buscar.get().lower()
        todos = obtener_procesos()
        filtrados = [p for p in todos if termino in p['nombre'].lower()]
        self._cargar_procesos_tabla(filtrados)
        self.barra_estado.config(text=f"{len(filtrados)} procesos encontrados.")

    def _finalizar_proceso_seleccionado(self):
        """Finaliza el proceso seleccionado en la tabla."""
        seleccion = self.tabla_procesos.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Selecciona un proceso primero.")
            return
        valores = self.tabla_procesos.item(seleccion[0], 'values')
        pid = int(valores[0])
        nombre = valores[1]

        confirmar = messagebox.askyesno("Confirmar",
            f"¿Deseas finalizar el proceso '{nombre}' (PID: {pid})?")
        if confirmar:
            exito, mensaje = finalizar_proceso(pid)
            if exito:
                messagebox.showinfo("Éxito", mensaje)
                registrar_actividad("Proceso finalizado", f"PID {pid} - {nombre}")
                self.mostrar_modulo_procesos()
            else:
                messagebox.showerror("Error", mensaje)

    # ---- MÓDULO 3: ORGANIZADOR ----

    def mostrar_modulo_organizador(self):
        self._limpiar_contenido()
        self._titulo_seccion("📁  Organizador Automático de Archivos")
        self.barra_estado.config(text="Módulo: Organizador de Archivos")

        fr = Frame(self.frame_contenido, bg=self.colores['panel'], padx=15, pady=15)
        fr.pack(fill=X, pady=(0, 10))

        Label(fr, text="Selecciona la carpeta a organizar:",
              font=('Segoe UI', 10, 'bold'),
              bg=self.colores['panel'], fg=self.colores['texto']).pack(anchor='w', pady=(0, 5))

        fr_ruta = Frame(fr, bg=self.colores['panel'])
        fr_ruta.pack(fill=X)

        self.entrada_org = Entry(fr_ruta, font=('Segoe UI', 9),
                                  bg=self.colores['fondo'], fg=self.colores['texto'],
                                  insertbackground='white', relief='flat', width=55)
        self.entrada_org.pack(side=LEFT, ipady=4, padx=(0, 5))

        self._boton(fr_ruta, "📂 Explorar", lambda: self._seleccionar_carpeta(self.entrada_org)).pack(side=LEFT)

        Label(fr, text="Categorías que se crearán: Documentos, Imágenes, Videos, Audio, Código, Comprimidos, Otros",
              font=('Segoe UI', 8), bg=self.colores['panel'],
              fg=self.colores['texto_sec']).pack(anchor='w', pady=(8, 0))

        self._boton(fr, "⚡ Organizar Archivos", self._ejecutar_organizador).pack(pady=10, anchor='w')

        # Log de salida
        Label(self.frame_contenido, text="Registro de la operación:",
              font=('Segoe UI', 9, 'bold'),
              bg=self.colores['fondo'], fg=self.colores['texto']).pack(anchor='w', pady=(5, 2))

        self.log_org = Text(self.frame_contenido, height=14, font=('Courier', 9),
                            bg=self.colores['panel'], fg=self.colores['texto'],
                            relief='flat', wrap=WORD)
        self.log_org.pack(fill=BOTH, expand=True)

    def _seleccionar_carpeta(self, entrada):
        carpeta = filedialog.askdirectory()
        if carpeta:
            entrada.delete(0, END)
            entrada.insert(0, carpeta)

    def _ejecutar_organizador(self):
        carpeta = self.entrada_org.get().strip()
        if not carpeta:
            messagebox.showwarning("Atención", "Selecciona una carpeta primero.")
            return

        self.log_org.delete(1.0, END)
        self.log_org.insert(END, f"Iniciando organización en: {carpeta}\n")

        def log_cb(msg):
            self.log_org.insert(END, msg + "\n")
            self.log_org.see(END)

        total, mensaje = organizar_archivos(carpeta, callback_log=log_cb)
        self.log_org.insert(END, f"\n✅ {mensaje}\n")
        self.barra_estado.config(text=mensaje)
        registrar_actividad("Organización de archivos", f"{carpeta} - {total} archivos")

    # ---- MÓDULO 4: BACKUP ----

    def mostrar_modulo_backup(self):
        self._limpiar_contenido()
        self._titulo_seccion("💾  Sistema de Copias de Seguridad")
        self.barra_estado.config(text="Módulo: Backups")

        fr = Frame(self.frame_contenido, bg=self.colores['panel'], padx=15, pady=15)
        fr.pack(fill=X, pady=(0, 10))

        # Carpeta origen
        Label(fr, text="Carpeta origen:", font=('Segoe UI', 9, 'bold'),
              bg=self.colores['panel'], fg=self.colores['texto']).pack(anchor='w')
        fr_o = Frame(fr, bg=self.colores['panel'])
        fr_o.pack(fill=X, pady=(3, 8))
        self.entrada_backup_origen = Entry(fr_o, font=('Segoe UI', 9),
                                            bg=self.colores['fondo'], fg=self.colores['texto'],
                                            insertbackground='white', relief='flat', width=55)
        self.entrada_backup_origen.pack(side=LEFT, ipady=4, padx=(0, 5))
        self._boton(fr_o, "📂 Explorar",
                    lambda: self._seleccionar_carpeta(self.entrada_backup_origen)).pack(side=LEFT)

        # Carpeta destino
        Label(fr, text="Carpeta destino:", font=('Segoe UI', 9, 'bold'),
              bg=self.colores['panel'], fg=self.colores['texto']).pack(anchor='w')
        fr_d = Frame(fr, bg=self.colores['panel'])
        fr_d.pack(fill=X, pady=(3, 8))
        self.entrada_backup_destino = Entry(fr_d, font=('Segoe UI', 9),
                                             bg=self.colores['fondo'], fg=self.colores['texto'],
                                             insertbackground='white', relief='flat', width=55)
        self.entrada_backup_destino.pack(side=LEFT, ipady=4, padx=(0, 5))
        self._boton(fr_d, "📂 Explorar",
                    lambda: self._seleccionar_carpeta(self.entrada_backup_destino)).pack(side=LEFT)

        self._boton(fr, "💾 Realizar Backup Ahora", self._ejecutar_backup).pack(pady=8, anchor='w')

        # Historial de backups
        Label(self.frame_contenido, text="Historial de backups:",
              font=('Segoe UI', 9, 'bold'),
              bg=self.colores['fondo'], fg=self.colores['texto']).pack(anchor='w', pady=(5, 2))

        cols = ('Fecha', 'Hora', 'Archivos', 'Destino')
        self.tabla_backup = ttk.Treeview(self.frame_contenido, columns=cols, show='headings', height=8)
        for col in cols:
            self.tabla_backup.heading(col, text=col)
        self.tabla_backup.column('Fecha', width=100)
        self.tabla_backup.column('Hora', width=80)
        self.tabla_backup.column('Archivos', width=80, anchor='center')
        self.tabla_backup.column('Destino', width=400)
        self.tabla_backup.pack(fill=X)

        self._actualizar_tabla_backup()

        self.log_backup = Text(self.frame_contenido, height=6, font=('Courier', 9),
                               bg=self.colores['panel'], fg=self.colores['texto'],
                               relief='flat')
        self.log_backup.pack(fill=BOTH, expand=True, pady=(8, 0))

    def _actualizar_tabla_backup(self):
        for fila in self.tabla_backup.get_children():
            self.tabla_backup.delete(fila)
        for reg in LOG_BACKUPS:
            self.tabla_backup.insert('', END,
                values=(reg['fecha'], reg['hora'], reg['archivos'], reg['destino']))

    def _ejecutar_backup(self):
        origen = self.entrada_backup_origen.get().strip()
        destino = self.entrada_backup_destino.get().strip()
        if not origen or not destino:
            messagebox.showwarning("Atención", "Completa las rutas de origen y destino.")
            return

        self.log_backup.delete(1.0, END)
        self.log_backup.insert(END, "Iniciando backup...\n")

        def log_cb(msg):
            self.log_backup.insert(END, msg + "\n")
            self.log_backup.see(END)

        total, mensaje = realizar_backup(origen, destino, callback_log=log_cb)
        self.log_backup.insert(END, f"\n✅ {mensaje}\n")
        self.barra_estado.config(text=mensaje)
        self._actualizar_tabla_backup()
        registrar_actividad("Backup realizado", f"{origen} → {destino} ({total} archivos)")

    # ---- MÓDULO 5: REPORTES ----

    def mostrar_modulo_reportes(self):
        self._limpiar_contenido()
        self._titulo_seccion("📄  Generación de Reportes")
        self.barra_estado.config(text="Módulo: Reportes")

        fr = Frame(self.frame_contenido, bg=self.colores['panel'], padx=15, pady=15)
        fr.pack(fill=X, pady=(0, 10))

        Label(fr, text="Carpeta de destino del reporte:",
              font=('Segoe UI', 9, 'bold'),
              bg=self.colores['panel'], fg=self.colores['texto']).pack(anchor='w')

        fr_r = Frame(fr, bg=self.colores['panel'])
        fr_r.pack(fill=X, pady=(3, 10))
        self.entrada_reporte = Entry(fr_r, font=('Segoe UI', 9),
                                      bg=self.colores['fondo'], fg=self.colores['texto'],
                                      insertbackground='white', relief='flat', width=55)
        self.entrada_reporte.pack(side=LEFT, ipady=4, padx=(0, 5))
        self._boton(fr_r, "📂 Explorar",
                    lambda: self._seleccionar_carpeta(self.entrada_reporte)).pack(side=LEFT)

        Label(fr, text="Formato del reporte:",
              font=('Segoe UI', 9, 'bold'),
              bg=self.colores['panel'], fg=self.colores['texto']).pack(anchor='w', pady=(5, 3))

        fr_btn = Frame(fr, bg=self.colores['panel'])
        fr_btn.pack(anchor='w')
        self._boton(fr_btn, "📄 Generar TXT", lambda: self._generar_reporte('txt')).pack(side=LEFT, padx=(0, 8))
        self._boton(fr_btn, "📊 Generar CSV", lambda: self._generar_reporte('csv')).pack(side=LEFT)

        self.log_reporte = Text(self.frame_contenido, height=15, font=('Courier', 9),
                                bg=self.colores['panel'], fg=self.colores['texto'],
                                relief='flat', wrap=WORD)
        self.log_reporte.pack(fill=BOTH, expand=True, pady=(10, 0))

    def _generar_reporte(self, formato):
        carpeta = self.entrada_reporte.get().strip()
        if not carpeta:
            messagebox.showwarning("Atención", "Selecciona una carpeta de destino.")
            return

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        ruta = os.path.join(carpeta, f"reporte_{timestamp}.{formato}")

        try:
            if formato == 'txt':
                generar_reporte_txt(ruta)
            elif formato == 'csv':
                generar_reporte_csv(ruta)

            self.log_reporte.delete(1.0, END)
            with open(ruta, 'r', encoding='utf-8') as f:
                self.log_reporte.insert(END, f.read())

            self.barra_estado.config(text=f"Reporte generado: {ruta}")
            registrar_actividad("Reporte generado", f"Formato: {formato.upper()} → {ruta}")
            messagebox.showinfo("Éxito", f"Reporte guardado en:\n{ruta}")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---- MÓDULO 6: AUTOMATIZACIÓN ----

    def mostrar_modulo_automatizacion(self):
        self._limpiar_contenido()
        self._titulo_seccion("⏰  Automatización Programada")
        self.barra_estado.config(text="Módulo: Automatización")

        fr = Frame(self.frame_contenido, bg=self.colores['panel'], padx=15, pady=15)
        fr.pack(fill=X, pady=(0, 10))

        Label(fr, text="Programar Backup Automático",
              font=('Segoe UI', 10, 'bold'),
              bg=self.colores['panel'], fg=self.colores['acento2']).pack(anchor='w', pady=(0, 8))

        # Campos de backup programado
        for lbl, attr in [("Carpeta origen:", 'ent_auto_origen'),
                           ("Carpeta destino:", 'ent_auto_destino')]:
            Label(fr, text=lbl, font=('Segoe UI', 9),
                  bg=self.colores['panel'], fg=self.colores['texto']).pack(anchor='w')
            fr_f = Frame(fr, bg=self.colores['panel'])
            fr_f.pack(fill=X, pady=(2, 6))
            ent = Entry(fr_f, font=('Segoe UI', 9),
                        bg=self.colores['fondo'], fg=self.colores['texto'],
                        insertbackground='white', relief='flat', width=50)
            ent.pack(side=LEFT, ipady=4, padx=(0, 5))
            self._boton(fr_f, "📂", lambda e=ent: self._seleccionar_carpeta(e)).pack(side=LEFT)
            setattr(self, attr, ent)

        fr_int = Frame(fr, bg=self.colores['panel'])
        fr_int.pack(fill=X, pady=(0, 8))
        Label(fr_int, text="Intervalo (minutos):", font=('Segoe UI', 9),
              bg=self.colores['panel'], fg=self.colores['texto']).pack(side=LEFT, padx=(0, 8))
        self.ent_intervalo = Entry(fr_int, font=('Segoe UI', 9),
                                    bg=self.colores['fondo'], fg=self.colores['texto'],
                                    insertbackground='white', relief='flat', width=6)
        self.ent_intervalo.insert(0, "30")
        self.ent_intervalo.pack(side=LEFT, ipady=4)

        self._boton(fr, "✅ Programar Backup", self._programar_backup_auto).pack(anchor='w', pady=(0, 10))

        # Tareas programadas activas
        Label(self.frame_contenido, text="Tareas programadas activas:",
              font=('Segoe UI', 9, 'bold'),
              bg=self.colores['fondo'], fg=self.colores['texto']).pack(anchor='w', pady=(5, 2))

        cols = ('Tipo', 'Intervalo', 'Detalle')
        self.tabla_auto = ttk.Treeview(self.frame_contenido, columns=cols, show='headings', height=8)
        for col in cols:
            self.tabla_auto.heading(col, text=col)
        self.tabla_auto.column('Tipo', width=150)
        self.tabla_auto.column('Intervalo', width=150)
        self.tabla_auto.column('Detalle', width=400)
        self.tabla_auto.pack(fill=X)

        self._actualizar_tabla_auto()

    def _programar_backup_auto(self):
        origen = self.ent_auto_origen.get().strip()
        destino = self.ent_auto_destino.get().strip()
        try:
            intervalo = int(self.ent_intervalo.get().strip())
        except ValueError:
            messagebox.showwarning("Error", "El intervalo debe ser un número entero.")
            return

        if not origen or not destino:
            messagebox.showwarning("Atención", "Completa las rutas de origen y destino.")
            return

        programar_backup(origen, destino, intervalo)
        self._actualizar_tabla_auto()
        self.barra_estado.config(text=f"Backup programado cada {intervalo} minutos.")
        registrar_actividad("Tarea programada", f"Backup cada {intervalo} min: {origen}")
        messagebox.showinfo("Tarea Programada", f"Backup automático configurado.\nSe ejecutará cada {intervalo} minutos.")

    def _actualizar_tabla_auto(self):
        for fila in self.tabla_auto.get_children():
            self.tabla_auto.delete(fila)
        for t in TAREAS_PROGRAMADAS:
            detalle = t.get('origen', t.get('destino', ''))
            self.tabla_auto.insert('', END, values=(t['tipo'], t['intervalo'], detalle))

    # ---- HISTORIAL ----

    def mostrar_historial(self):
        self._limpiar_contenido()
        self._titulo_seccion("📋  Historial de Actividades")
        self.barra_estado.config(text="Módulo: Historial")

        cols = ('Fecha', 'Hora', 'Acción', 'Detalle')
        fr_t = Frame(self.frame_contenido, bg=self.colores['fondo'])
        fr_t.pack(fill=BOTH, expand=True)

        scroll = ttk.Scrollbar(fr_t, orient=VERTICAL)
        scroll.pack(side=RIGHT, fill=Y)

        tabla = ttk.Treeview(fr_t, columns=cols, show='headings',
                              yscrollcommand=scroll.set, height=25)
        scroll.config(command=tabla.yview)

        for col in cols:
            tabla.heading(col, text=col)
        tabla.column('Fecha', width=100)
        tabla.column('Hora', width=80)
        tabla.column('Acción', width=180)
        tabla.column('Detalle', width=400)

        for h in reversed(HISTORIAL):
            tabla.insert('', END, values=(h['fecha'], h['hora'], h['accion'], h['detalle']))

        tabla.pack(fill=BOTH, expand=True)

        self._boton(self.frame_contenido, "🗑 Limpiar Historial",
                    lambda: [HISTORIAL.clear(), self.mostrar_historial()],
                    color=self.colores['error']).pack(pady=8, anchor='w')


# ========================
# PUNTO DE ENTRADA
# ========================

if __name__ == '__main__':
    root = Tk()
    app = SysAdminApp(root)
    root.mainloop()
    detener_scheduler()
