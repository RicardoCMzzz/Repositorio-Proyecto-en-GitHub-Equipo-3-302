'''CREATE DATABASE CRUD;
USE CRUD;

CREATE TABLE grupos (
    Id_grupo INT AUTO_INCREMENT PRIMARY KEY,
    Nombre VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE usuarios (
    Id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    Usuario VARCHAR(50) NOT NULL UNIQUE,
    Contrasena VARCHAR(255) NOT NULL,
    Rol VARCHAR(20) NOT NULL,
    Estado VARCHAR(20) NOT NULL
);

CREATE TABLE directores (
    Id_director INT AUTO_INCREMENT PRIMARY KEY,
    Id_usuario INT NOT NULL,
    Nombre VARCHAR(40),
    Apellido VARCHAR(40),
    FOREIGN KEY (id_usuario)
    REFERENCES usuarios(id_usuario)
);

-- Tabla de control: identifica al unico Director autorizado
-- y establece el limite de seis cuentas docentes.
-- Tabla de control de cuentas: ejecutar este bloque una sola vez al crear CRUD.
-- La aplicación valida y prepara esta estructura mediante su rutina de migración.
CREATE TABLE control_sistema (
    id_control TINYINT NOT NULL PRIMARY KEY,
    id_director INT NULL UNIQUE,
    limite_docentes TINYINT NOT NULL DEFAULT 6,
    CONSTRAINT fk_control_director
        FOREIGN KEY (id_director) REFERENCES directores(id_director)
) ENGINE=InnoDB;

INSERT INTO control_sistema (id_control, id_director, limite_docentes)
VALUES (1, NULL, 6);

CREATE TABLE docentes (
    Id_docente INT AUTO_INCREMENT PRIMARY KEY,
    Id_usuario INT NOT NULL,
    Nombre VARCHAR(40),
    Apellido VARCHAR(40),
    Id_grupo INT NULL,
    FOREIGN KEY (id_usuario)
    REFERENCES usuarios(id_usuario),
    FOREIGN KEY (id_grupo)
    REFERENCES grupos(id_grupo)
);

CREATE TABLE alumnos (
    Id_alumno INT AUTO_INCREMENT PRIMARY KEY,
    Numero_lista INT NOT NULL,
    Matricula VARCHAR(30) NULL UNIQUE,
    Nombre VARCHAR(40),
    Apellido VARCHAR(80),
    Nombre_tutor VARCHAR(100) NULL,
    Telefono_tutor VARCHAR(20) NULL,
    Id_grupo INT NOT NULL,
    Fecha_ingreso DATE NOT NULL,
    Estado VARCHAR(20) NOT NULL,
    UNIQUE KEY uq_alumno_grupo_lista (Id_grupo, Numero_lista),
    FOREIGN KEY (id_grupo)
    REFERENCES grupos(id_grupo)
);

CREATE TABLE asistencias (
    Id_asistencia INT AUTO_INCREMENT PRIMARY KEY,
    Id_alumno INT NOT NULL,
    Fecha DATE NOT NULL,
    Estado VARCHAR(12) NOT NULL,
    UNIQUE KEY uq_asistencia_alumno_fecha (id_alumno, fecha),
    FOREIGN KEY (id_alumno)
    REFERENCES alumnos(id_alumno)
);

CREATE TABLE calificaciones (
    Id_calificacion INT AUTO_INCREMENT PRIMARY KEY,
    Id_alumno INT NOT NULL,
    Calificacion DECIMAL(4,2) NOT NULL,
    Fecha DATE NOT NULL,
    FOREIGN KEY (id_alumno)
    REFERENCES alumnos(id_alumno)
);

CREATE TABLE justificantes (
    Id_justificante INT AUTO_INCREMENT PRIMARY KEY,
    Id_alumno INT NOT NULL,
    Fecha DATE NOT NULL,
    Motivo VARCHAR(255) NOT NULL,
    FOREIGN KEY (id_alumno)
    REFERENCES alumnos(id_alumno)
);


CREATE TABLE reportes (
    Id_reporte INT AUTO_INCREMENT PRIMARY KEY,
    Id_alumno INT NOT NULL,
    Fecha DATE NOT NULL,
    Nivel VARCHAR(20) NOT NULL,
    Descripcion VARCHAR(255) NOT NULL,
    Registrado_por VARCHAR(30) NOT NULL,
    FOREIGN KEY (id_alumno)
    REFERENCES alumnos(id_alumno)
);

CREATE TABLE inscripciones (
    Id_inscripcion INT AUTO_INCREMENT PRIMARY KEY,
    Id_alumno INT NOT NULL,
    Ciclo_escolar VARCHAR(20) NOT NULL,
    Fecha_inscripcion DATE NOT NULL,
    FOREIGN KEY (id_alumno)
    REFERENCES alumnos(id_alumno)
);

CREATE TABLE IF NOT EXISTS cartas_compromisos (
id_carta BIGINT AUTO_INCREMENT PRIMARY KEY,
id_alumno INT NOT NULL,
id_reporte INT NULL,
motivo_generacion VARCHAR(100) NOT NULL,
motivo_marcado VARCHAR(100) NOT  NULL,
fecha_generacion DATE NOT NULL,
ruta_archivo VARCHAR(255) NULL,
CONSTRAINT fk_carta_alumno
FOREIGN KEY (id_alumno) REFERENCES alumnos(id_alumno),
CONSTRAINT fk_carta_reporte
FOREIGN KEY (id_reporte) REFERENCES reportes(id_reporte)) ENGINE=InnoDB '''



import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import date, timedelta
import csv
import hashlib
import secrets
import hmac
import mysql.connector
from mysql.connector import Error
import os
import json
import random

# ===== TEMAS CLARO Y OSCURO =====
PALETAS_TEMA = {
    "oscuro": {
        "fondo": "#0B1726", "panel": "#14263A", "azul": "#7FA7E8",
        "azul_oscuro": "#071522", "dorado": "#B8D8F0", "texto": "#E7EEF6",
        "suave": "#A7B6C7", "verde": "#2E7D32", "rojo": "#B71C1C",
        "amarillo": "#DCEAF5", "borde": "#31465D", "tabla_par": "#1B3045",
        "campo": "#0F2032", "banner": "#203A54",
        "tarjeta_inicio": "#1B3045", "tarjeta_inicio_titulo": "#B8C9DA",
        "tarjeta_inicio_valor": "#E7EEF6", "tarjeta_inicio_borde": "#3A5875"
    },
    "claro": {
        "fondo": "#EEF3F8", "panel": "#FFFFFF", "azul": "#171C5D",
        "azul_oscuro": "#10243A", "dorado": "#42617F", "texto": "#203449",
        "suave": "#667085", "verde": "#2E7D32", "rojo": "#B71C1C",
        "amarillo": "#E8EEF5", "borde": "#D5DFEA", "tabla_par": "#EEF3F8",
        "campo": "#F8FAFC", "banner": "#E8EFF7",
        "tarjeta_inicio": "#C8DCEF", "tarjeta_inicio_titulo": "#38536F",
        "tarjeta_inicio_valor": "#102E4F", "tarjeta_inicio_borde": "#91ABC5"
    }
}

ARCHIVO_PREFERENCIA_TEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preferencia_tema.json")
MODO_OSCURO = True

def cargar_preferencia_tema():
    global MODO_OSCURO
    try:
        if os.path.exists(ARCHIVO_PREFERENCIA_TEMA):
            with open(ARCHIVO_PREFERENCIA_TEMA, "r", encoding="utf-8") as archivo:
                MODO_OSCURO = bool(json.load(archivo).get("oscuro", True))
    except (OSError, ValueError, TypeError):
        MODO_OSCURO = True


def aplicar_paleta_tema():
    global COLOR_FONDO, COLOR_PANEL, COLOR_AZUL, COLOR_AZUL_OSCURO
    global COLOR_DORADO, COLOR_TEXTO, COLOR_SUAVE, COLOR_VERDE, COLOR_ROJO
    global COLOR_AMARILLO, COLOR_BORDE, COLOR_TABLA_PAR, COLOR_CAMPO, COLOR_BANNER
    global COLOR_TARJETA_INICIO, COLOR_TARJETA_INICIO_TITULO
    global COLOR_TARJETA_INICIO_VALOR, COLOR_TARJETA_INICIO_BORDE
    paleta = PALETAS_TEMA["oscuro" if MODO_OSCURO else "claro"]
    COLOR_FONDO = paleta["fondo"]
    COLOR_PANEL = paleta["panel"]
    COLOR_AZUL = paleta["azul"]
    COLOR_AZUL_OSCURO = paleta["azul_oscuro"]
    COLOR_DORADO = paleta["dorado"]
    COLOR_TEXTO = paleta["texto"]
    COLOR_SUAVE = paleta["suave"]
    COLOR_VERDE = paleta["verde"]
    COLOR_ROJO = paleta["rojo"]
    COLOR_AMARILLO = paleta["amarillo"]
    COLOR_BORDE = paleta["borde"]
    COLOR_TABLA_PAR = paleta["tabla_par"]
    COLOR_CAMPO = paleta["campo"]
    COLOR_BANNER = paleta["banner"]
    COLOR_TARJETA_INICIO = paleta["tarjeta_inicio"]
    COLOR_TARJETA_INICIO_TITULO = paleta["tarjeta_inicio_titulo"]
    COLOR_TARJETA_INICIO_VALOR = paleta["tarjeta_inicio_valor"]
    COLOR_TARJETA_INICIO_BORDE = paleta["tarjeta_inicio_borde"]


cargar_preferencia_tema()
aplicar_paleta_tema()


def guardar_preferencia_tema():
    try:
        with open(ARCHIVO_PREFERENCIA_TEMA, "w", encoding="utf-8") as archivo:
            json.dump({"oscuro": MODO_OSCURO}, archivo, ensure_ascii=False, indent=2)
    except OSError:
        pass


def alternar_tema():
    """Cambia el tema y vuelve a dibujar la pantalla del usuario actual."""
    global MODO_OSCURO
    MODO_OSCURO = not MODO_OSCURO
    aplicar_paleta_tema()
    guardar_preferencia_tema()
    ventana.configure(bg=COLOR_FONDO)
    # El cambio de tema sí reconstruye la pantalla para actualizar todos los colores.
    limpiar_ventana()
    if usuario_actual_id is not None:
        if str(rol_actual or "").lower() == "directivo":
            mostrar_director(vista_actual)
        else:
            mostrar_profesor(vista_actual)
    else:
        mostrar_login()


def aplicar_tema_widgets(parent):
    """Aplica la paleta activa a widgets clásicos y corrige texto sin contraste."""
    clases_texto = ("Label", "Message", "Radiobutton", "Checkbutton", "Button", "Menubutton")

    fondos_claros_a_tema = {
        "white": COLOR_PANEL,
        "#fff": COLOR_PANEL,
        "#ffffff": COLOR_PANEL,
        "#f8fafc": COLOR_CAMPO,
        "#f2f4f7": COLOR_CAMPO,
        "#eef3f8": COLOR_FONDO,
        "#eaf1f8": COLOR_BANNER,
        "#e8eff7": COLOR_BANNER,
    }
    fondos_oscuros_a_tema = {
        "#0b1726": COLOR_FONDO,
        "#14263a": COLOR_PANEL,
        "#10243a": COLOR_AZUL_OSCURO,
        "#071522": COLOR_AZUL_OSCURO,
        "#0b2a4a": COLOR_AZUL_OSCURO,
        "#1b3045": COLOR_BANNER,
        "#0f2032": COLOR_CAMPO,
    }

    def luminancia(widget, color):
        try:
            rojo, verde, azul = widget.winfo_rgb(color)
            canales = [rojo / 65535, verde / 65535, azul / 65535]
            canales = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in canales]
            return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]
        except (tk.TclError, TypeError, ValueError):
            return 0.5

    def contraste(a, b):
        alto, bajo = max(a, b), min(a, b)
        return (alto + 0.05) / (bajo + 0.05)

    def mejor_color_texto(widget, fondo):
        brillo_fondo = luminancia(widget, fondo)
        candidatos = (COLOR_TEXTO, "#FFFFFF", "#10243A")
        return max(candidatos, key=lambda color: contraste(brillo_fondo, luminancia(widget, color)))

    try:
        estilo = ttk.Style()
        estilo.configure(
            "TCombobox", fieldbackground=COLOR_CAMPO, background=COLOR_PANEL,
            foreground=COLOR_TEXTO, arrowcolor=COLOR_TEXTO
        )
        estilo.map(
            "TCombobox",
            fieldbackground=[("readonly", COLOR_CAMPO), ("!disabled", COLOR_CAMPO)],
            foreground=[("readonly", COLOR_TEXTO), ("!disabled", COLOR_TEXTO)],
            selectbackground=[("readonly", COLOR_AZUL_OSCURO)],
            selectforeground=[("readonly", "#FFFFFF")]
        )
        estilo.configure(
            "Treeview", background=COLOR_PANEL, fieldbackground=COLOR_PANEL,
            foreground=COLOR_TEXTO, bordercolor=COLOR_BORDE,
            rowheight=29
        )
        estilo.configure(
            "Treeview.Heading", background=COLOR_AZUL_OSCURO,
            foreground="#FFFFFF", relief="flat"
        )
        estilo.map(
            "Treeview", background=[("selected", COLOR_AZUL)],
            foreground=[("selected", mejor_color_texto(parent, COLOR_AZUL))]
        )
    except tk.TclError:
        pass

    def recorrer(contenedor):
        try:
            hijos = contenedor.winfo_children()
        except tk.TclError:
            return

        for widget in hijos:
            try:
                clase = widget.winfo_class()
                try:
                    fondo = str(widget.cget("bg")).lower()
                except tk.TclError:
                    fondo = ""

                # Sustituye colores fijos heredados por el equivalente del tema.
                mapa = fondos_claros_a_tema if MODO_OSCURO else fondos_oscuros_a_tema
                if fondo in mapa:
                    widget.configure(bg=mapa[fondo])
                    fondo = str(mapa[fondo]).lower()

                if clase in ("Entry", "Text", "Spinbox"):
                    widget.configure(
                        bg=COLOR_CAMPO, fg=COLOR_TEXTO,
                        insertbackground=COLOR_TEXTO,
                        highlightbackground=COLOR_BORDE,
                        highlightcolor=COLOR_AZUL
                    )
                elif clase == "Listbox":
                    widget.configure(
                        bg=COLOR_CAMPO, fg=COLOR_TEXTO,
                        highlightbackground=COLOR_BORDE,
                        highlightcolor=COLOR_AZUL,
                        selectbackground=COLOR_AZUL_OSCURO,
                        selectforeground="#FFFFFF"
                    )
                elif clase in clases_texto:
                    # Recalcula el contraste según el fondo real del propio widget.
                    try:
                        frente = str(widget.cget("fg"))
                        brillo_fondo = luminancia(widget, fondo or COLOR_FONDO)
                        brillo_frente = luminancia(widget, frente)
                        if contraste(brillo_fondo, brillo_frente) < 4.5:
                            widget.configure(fg=mejor_color_texto(widget, fondo or COLOR_FONDO))
                    except tk.TclError:
                        pass

                # Controles de texto y botones deben tener estados activos legibles.
                if clase in ("Radiobutton", "Checkbutton"):
                    try:
                        widget.configure(selectcolor=COLOR_PANEL, activebackground=COLOR_BANNER)
                    except tk.TclError:
                        pass
                if clase == "Canvas":
                    try:
                        canvas_bg = str(widget.cget("bg")).lower()
                        if canvas_bg in fondos_claros_a_tema or canvas_bg in fondos_oscuros_a_tema:
                            mapa_canvas = fondos_claros_a_tema if MODO_OSCURO else fondos_oscuros_a_tema
                            widget.configure(bg=mapa_canvas[canvas_bg])
                    except tk.TclError:
                        pass

            except tk.TclError:
                pass
            recorrer(widget)

    recorrer(parent)


def crear_burbuja_roja(parent, texto, comando):
    burbuja = tk.Canvas(parent, width=150, height=38, bg=COLOR_AZUL_OSCURO, highlightthickness=0, cursor="hand2")
    burbuja.create_oval(2, 2, 148, 36, fill="#D32F2F", outline="#B71C1C", width=2)
    burbuja.create_text(75, 19, text=texto, fill="white", font=("Arial", 11, "bold"))
    burbuja.bind("<Button-1>", lambda e: comando())
    return burbuja

ARCHIVO_RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ruta_evidencias.json")

def cargar_ruta_evidencias():
    if os.path.exists(ARCHIVO_RUTA):
        try:
            with open(ARCHIVO_RUTA, "r") as f:
                ruta = json.load(f).get("ruta")
                if ruta and os.path.exists(ruta):
                    return ruta
        except:
            pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "Evidencias_Justificantes")

CARPETA_EVIDENCIAS = cargar_ruta_evidencias()
os.makedirs(CARPETA_EVIDENCIAS, exist_ok=True)

def cambiar_carpeta_evidencias():
    global CARPETA_EVIDENCIAS
    from tkinter import filedialog
    nueva = filedialog.askdirectory(title="Elige donde guardar los justificantes")
    if nueva:
        CARPETA_EVIDENCIAS = nueva
        os.makedirs(CARPETA_EVIDENCIAS, exist_ok=True)
        with open(ARCHIVO_RUTA, "w") as f:
            json.dump({"ruta": nueva}, f)
        messagebox.showinfo("Carpeta cambiada", f"Ahora se guardarán en:\n{nueva}")
        recargar_vista_actual()

# ===== CONFIG CARPETA REPORTES =====
CARPETA_REPORTES = os.path.join(os.getcwd(), "Reportes_Archivados")
ARCHIVO_CARPETA = os.path.join(os.getcwd(), "carpeta_reportes.txt")
FILTRO_REPORTES = "Pendiente"

def cargar_carpeta_reportes():
    global CARPETA_REPORTES
    try:
        if os.path.exists(ARCHIVO_CARPETA):
            with open(ARCHIVO_CARPETA, "r", encoding="utf-8") as f:
                ruta = f.read().strip()
                if ruta:
                    CARPETA_REPORTES = ruta
    except:
        pass
    try:
        os.makedirs(CARPETA_REPORTES, exist_ok=True)
    except:
        pass

def elegir_carpeta_reportes(entry=None):
    global CARPETA_REPORTES
    ruta = filedialog.askdirectory(title="Elige la carpeta donde se guardarán los reportes archivados")
    if ruta:
        CARPETA_REPORTES = ruta
        os.makedirs(CARPETA_REPORTES, exist_ok=True)
        try:
            with open(ARCHIVO_CARPETA, "w", encoding="utf-8") as f:
                f.write(ruta)
        except:
            pass
        if entry is not None:
            try:
                if entry.winfo_exists():
                    entry.delete(0, "end")
                    entry.insert(0, ruta)
            except:
                pass
        messagebox.showinfo("Carpeta lista", f"Los reportes archivados se guardarán en:\n{ruta}")

cargar_carpeta_reportes()

FUENTE_TITULO = "Times New Roman"
FUENTE_TEXTO = "Arial"

ANCHO_INICIAL = 1050
ALTO_INICIAL = 760



# CONFIGURACIÓN DE MYSQL: cambia estos datos si tu instalación es diferente.
CONFIG_BD = {
    "host": "localhost",
    "user": "root",
    "password": "",       # Escribe aquí tu contraseña de MySQL si tienes una.
    "database": "CRUD"
}

grupo_actual = "1A"
fecha_seleccionada = date.today()
grupos = {}
usuario_actual_id = None
rol_actual = None
nombre_usuario_actual = None
mensaje_bienvenida_sesion = None
panel_rol_actual = None
panel_opciones_actuales = None
boton_notificaciones_header = None
etiqueta_notificaciones_dashboard = None
tabla_notificaciones_actual = None


def preparar_tabla_control():
    """Aplica una migración segura para el control del único Director autorizado.

    Consulta el catálogo de MySQL antes de crear la tabla; no depende de
    las instrucciones condicionales del DDL ni inserciones que ignoren errores.
    Si la tabla ya existe, conserva su contenido y solo completa lo que falte.
    """
    cursor = conexion.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(
            "SELECT TABLE_NAME FROM information_schema.tables "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s LIMIT 1",
            ("control_sistema",)
        )
        tabla_existente = cursor.fetchone()

        if not tabla_existente:
            try:
                cursor.execute("""
                    CREATE TABLE control_sistema (
                        id_control TINYINT NOT NULL PRIMARY KEY,
                        id_director INT NULL UNIQUE,
                        limite_docentes TINYINT NOT NULL DEFAULT 6,
                        CONSTRAINT fk_control_director
                            FOREIGN KEY (id_director)
                            REFERENCES directores(id_director)
                    ) ENGINE=InnoDB
                """)
            except Error as error:
                # Evita fallar si otra instancia creó la tabla simultáneamente.
                if getattr(error, "errno", None) != 1050:
                    raise

        # La fila singleton (id_control=1) se inserta solo cuando no existe.
        cursor.execute(
            "SELECT id_control, id_director FROM control_sistema "
            "WHERE id_control=%s FOR UPDATE",
            (1,)
        )
        control = cursor.fetchone()
        if control is None:
            # La clave primaria garantiza una sola fila de control, incluso
            # si dos instancias inician por primera vez casi al mismo tiempo.
            cursor.execute("""
                INSERT INTO control_sistema
                    (id_control, id_director, limite_docentes)
                VALUES (1, NULL, 6)
                ON DUPLICATE KEY UPDATE id_control = id_control
            """)
            cursor.execute(
                "SELECT id_control, id_director FROM control_sistema "
                "WHERE id_control=%s FOR UPDATE",
                (1,)
            )
            control = cursor.fetchone()

        if control is None:
            raise Error("No fue posible inicializar el control del Director.")
        director_controlado = control["id_director"]

        # Migración de instalaciones anteriores: vincula solo el primer
        # perfil directivo existente cuando todavía no hay uno autorizado.
        if director_controlado is None:
            cursor.execute(
                "SELECT id_director FROM directores ORDER BY id_director LIMIT 1"
            )
            director_existente = cursor.fetchone()
            if director_existente:
                cursor.execute(
                    "UPDATE control_sistema SET id_director=%s "
                    "WHERE id_control=1 AND id_director IS NULL",
                    (director_existente["id_director"],)
                )

        conexion.commit()
        return True
    except Error:
        conexion.rollback()
        raise
    finally:
        cursor.close()



def director_ya_registrado():
    """Devuelve True si el registro único está ocupado o no puede verificarse.

    Ante un error de consulta, la interfaz cierra el registro por seguridad.
    """
    filas = ejecutar_sql(
        "SELECT id_director FROM control_sistema WHERE id_control=1",
        obtener=True
    )
    return not filas or filas[0]["id_director"] is not None


def contar_docentes():
    filas = ejecutar_sql(
        "SELECT COUNT(*) AS total FROM docentes d "
        "INNER JOIN usuarios u ON u.id_usuario=d.id_usuario WHERE u.rol='Profesor'",
        obtener=True
    )
    if filas is None:
        return 6
    return int(filas[0]["total"])


def es_director_autorizado():
    if usuario_actual_id is None or (rol_actual or "").lower() != "directivo":
        return False
    filas = ejecutar_sql(
        "SELECT d.id_usuario FROM control_sistema c "
        "INNER JOIN directores d ON d.id_director=c.id_director "
        "WHERE c.id_control=1",
        obtener=True
    )
    return bool(filas) and filas[0]["id_usuario"] == usuario_actual_id







ventana = tk.Tk()
ventana.title("SAT NEZA HQX - Sistema de Control Escolar")
ventana.geometry("1250x850")
ventana.minsize(850, 620)
ventana.configure(bg=COLOR_FONDO)

# En Windows abre maximizada; en otros sistemas usa casi toda la pantalla.
try:
    ventana.state("zoomed")
except tk.TclError:
    ancho = ventana.winfo_screenwidth()
    alto = ventana.winfo_screenheight()
    ventana.geometry(f"{int(ancho * 0.92)}x{int(alto * 0.88)}")




def crear_boton(parent, texto, comando, color=COLOR_AZUL):
    """Crea botones con el mismo estilo para todas las pantallas."""
    return tk.Button(
        parent,
        text=texto,
        command=comando,
        bg=color,
        fg="white",
        activebackground=COLOR_DORADO,
        activeforeground="white",
        font=(FUENTE_TITULO, 12, "bold"),
        relief="flat",
        padx=12,
        pady=7,
        cursor="hand2"
    )


def crear_titulo(parent, texto, color_fondo=COLOR_FONDO):
    """Muestra un título centrado."""
    return tk.Label(
        parent,
        text=texto,
        font=(FUENTE_TITULO, 20, "bold"),
        bg=color_fondo,
        fg="white"
    )


def crear_etiqueta(parent, texto, tamano=11, color_fondo=COLOR_FONDO,
                   color_texto="white", negrita=False):
    """Crea una etiqueta de texto con el estilo general."""
    estilo = "bold" if negrita else "normal"
    return tk.Label(
        parent,
        text=texto,
        font=(FUENTE_TEXTO, tamano, estilo),
        bg=color_fondo,
        fg=color_texto
    )


def crear_campo(parent, ancho=30, ocultar=False):
    """Crea un campo de entrada."""
    campo = tk.Entry(
        parent,
        width=ancho,
        font=(FUENTE_TEXTO, 12),
        relief="solid",
        bd=1
    )
    if ocultar:
        campo.configure(show="*")
    return campo


def mostrar_encabezado(titulo, rol):
    """Barra superior reutilizada en las pantallas internas."""
    barra = tk.Frame(ventana, bg=COLOR_AZUL, padx=15, pady=10)
    barra.pack(fill="x")

    tk.Label(
        barra,
        text=titulo,
        font=(FUENTE_TITULO, 19, "bold"),
        bg=COLOR_AZUL,
        fg="white"
    ).pack(side="left")

    tk.Label(
        barra,
        text=rol,
        font=(FUENTE_TEXTO, 10, "bold"),
        bg=COLOR_AZUL,
        fg=COLOR_DORADO
    ).pack(side="left", padx=15)

    global boton_notificaciones_header
    boton_notificaciones_header = None
    boton_tema = tk.Button(
        barra,
        text="☀ Modo claro" if MODO_OSCURO else "☾ Modo oscuro",
        command=alternar_tema,
        bg=COLOR_AZUL_OSCURO,
        fg="white",
        activebackground=COLOR_AZUL,
        activeforeground="white",
        font=(FUENTE_TEXTO, 9, "bold"),
        relief="flat",
        padx=12,
        pady=7,
        cursor="hand2"
    )
    boton_tema.pack(side="right", padx=(8, 2))
    if str(rol).strip().upper() in ("DIRECTIVO", "DIRECTOR"):
        boton_notificaciones_header = tk.Button(
            barra,
            text="🔔 0",
            command=lambda: mostrar_director("Notificaciones"),
            bg=COLOR_VERDE,
            fg="white",
            activebackground=COLOR_VERDE,
            activeforeground="white",
            font=(FUENTE_TEXTO, 11, "bold"),
            relief="flat",
            padx=16,
            pady=7,
            cursor="hand2"
        )
        boton_notificaciones_header.pack(side="right", padx=(8, 2))
        actualizar_boton_notificaciones()


def crear_area_contenido():
    """Crea el contenedor principal para los controles de cada pantalla."""
    area = tk.Frame(ventana, bg=COLOR_FONDO)
    area.pack(fill="both", expand=True, padx=12, pady=8)
    return area









def crear_hash(clave):
    """Protege una contraseña nueva sin cambiar la estructura de MySQL."""
    sal = secrets.token_hex(16)
    rondas = 200000
    resultado = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal.encode("utf-8"), rondas).hex()
    return f"pbkdf2${rondas}${sal}${resultado}"


def comprobar_clave(clave, guardada):
    """Acepta cuentas antiguas y las nuevas contraseñas protegidas."""
    if guardada.startswith("pbkdf2$"):
        try:
            _, rondas, sal, esperado = guardada.split("$", 3)
            calculado = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal.encode("utf-8"), int(rondas)).hex()
            return hmac.compare_digest(calculado, esperado)
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(clave, guardada)


def mostrar_registro():
    """Permite crear la unica cuenta inicial de Director."""
    if director_ya_registrado():
        messagebox.showinfo(
            "Registro cerrado",
            "La cuenta del Director ya fue creada. Los usuarios Docentes deben ser registrados por él."
        )
        mostrar_login()
        return

    limpiar_ventana()
    ventana.configure(bg=COLOR_FONDO)

    contenedor = tk.Frame(ventana, bg=COLOR_FONDO)
    contenedor.pack(fill="both", expand=True)

    tk.Label(contenedor, text="CONFIGURACIÓN INICIAL", font=(FUENTE_TITULO, 30, "bold"),
             fg="white", bg=COLOR_FONDO).pack(pady=(25, 12))

    tarjeta = tk.Frame(contenedor, bg=COLOR_PANEL, padx=45, pady=28,
                       highlightbackground=COLOR_DORADO, highlightthickness=2)
    tarjeta.pack(padx=20, pady=10)

    tk.Label(tarjeta, text="Crear cuenta del Director", font=(FUENTE_TITULO, 23, "bold"),
             fg=COLOR_AZUL, bg=COLOR_PANEL).pack(pady=(0, 18))
    tk.Label(tarjeta, text="Esta será la única cuenta con permisos de Dirección.",
             font=(FUENTE_TEXTO, 10), fg=COLOR_SUAVE, bg=COLOR_PANEL).pack(pady=(0, 10))

    campos = {}
    for etiqueta, clave in (("Nombre", "nombre"), ("Apellido", "apellido"),
                            ("Nombre de usuario", "usuario"), ("Contraseña", "clave"),
                            ("Confirmar contraseña", "confirmar")):
        tk.Label(tarjeta, text=etiqueta, font=(FUENTE_TEXTO, 12, "bold"),
                 fg=COLOR_TEXTO, bg=COLOR_PANEL).pack(anchor="w", pady=(7, 2))
        campos[clave] = crear_campo(tarjeta, ancho=38,
                                    ocultar=clave in ("clave", "confirmar"))
        campos[clave].pack(fill="x", pady=(0, 4), ipady=5)

    def guardar_director():
        nombre = campos["nombre"].get().strip()
        apellido = campos["apellido"].get().strip()
        usuario = campos["usuario"].get().strip()
        clave = campos["clave"].get()
        confirmar = campos["confirmar"].get()

        if not all((nombre, apellido, usuario, clave, confirmar)):
            messagebox.showwarning("Registro", "Completa todos los campos.")
            return
        if len(usuario) < 4:
            messagebox.showwarning("Registro", "El usuario debe tener al menos 4 caracteres.")
            return
        if len(clave) < 8:
            messagebox.showwarning("Registro", "La contraseña debe tener al menos 8 caracteres.")
            return
        if clave != confirmar:
            messagebox.showwarning("Registro", "Las contraseñas no coinciden.")
            return

        cursor = conexion.cursor()
        try:
            # Cierra una transacción de lectura previa antes de iniciar la escritura.
            if conexion.in_transaction:
                conexion.commit()
            conexion.start_transaction()
            cursor.execute(
                "SELECT id_director FROM control_sistema WHERE id_control=1 FOR UPDATE"
            )
            control = cursor.fetchone()
            if not control or control[0] is not None:
                conexion.rollback()
                messagebox.showwarning("Registro cerrado", "Ya existe una cuenta de Director.")
                mostrar_login()
                return

            cursor.execute("SELECT id_usuario FROM usuarios WHERE usuario=%s", (usuario,))
            if cursor.fetchone():
                conexion.rollback()
                messagebox.showwarning("Registro", "Ese nombre de usuario ya está ocupado.")
                return

            cursor.execute(
                "INSERT INTO usuarios (usuario, contrasena, rol, estado) VALUES (%s,%s,'Directivo','Activo')",
                (usuario, crear_hash(clave))
            )
            id_usuario = cursor.lastrowid
            cursor.execute(
                "INSERT INTO directores (id_usuario, nombre, apellido) VALUES (%s,%s,%s)",
                (id_usuario, nombre, apellido)
            )
            id_director = cursor.lastrowid
            cursor.execute(
                "UPDATE control_sistema SET id_director=%s WHERE id_control=1 AND id_director IS NULL",
                (id_director,)
            )
            if cursor.rowcount != 1:
                raise Error("No se pudo asignar la cuenta única de Director.")
            conexion.commit()
            messagebox.showinfo(
                "Cuenta creada",
                "La cuenta única del Director se creó correctamente. "
                "Ahora podrá iniciar sesión y registrar hasta seis Docentes."
            )
            mostrar_login()
        except Error as error:
            conexion.rollback()
            messagebox.showerror("Error al crear Director", str(error))
        finally:
            cursor.close()

    crear_boton(tarjeta, "Crear cuenta de Director", guardar_director, COLOR_VERDE).pack(
        fill="x", pady=(20, 7), ipady=5
    )
    crear_boton(tarjeta, "Volver al inicio de sesión", mostrar_login, COLOR_AZUL_OSCURO).pack(
        fill="x", ipady=5
    )
    tk.Label(contenedor, text="SAT NEZA HQX  •  CONTROL ESCOLAR",
             font=(FUENTE_TEXTO, 10, "bold"), fg=COLOR_DORADO,
             bg=COLOR_FONDO).pack(pady=12)
    aplicar_tema_widgets(ventana)


def contar_estado(alumno, estado):
    """Cuenta cuántas veces aparece un estado de asistencia."""
    return sum(
        valor == estado
        for valor in alumno["asistencia"].values()
    )


def resumen_asistencia(alumno):
    """Devuelve un texto breve con el resumen de asistencia."""
    presentes = contar_estado(alumno, "Presente")
    retardos = contar_estado(alumno, "Retardo")
    faltas = contar_estado(alumno, "Falta")

    return (
        f"Presentes: {presentes} | "
        f"Retardos: {retardos} | "
        f"Faltas: {faltas}"
    )


def registrar_asistencia(alumno, estado, fecha=None):
    """Guarda la asistencia de un alumno para una fecha."""
    if fecha is None:
        fecha = date.today()

    alumno["asistencia"][str(fecha)] = estado


def seleccionar_alumno_dialogo(titulo):
    """Pide el nombre de un alumno y lo busca en el grupo actual."""
    if not obtener_alumnos():
        messagebox.showinfo(
            titulo,
            "No hay alumnos registrados en este grupo."
        )
        return None

    nombres = "\n".join(
        alumno["nombre"]
        for alumno in obtener_alumnos()
    )

    nombre = simpledialog.askstring(
        titulo,
        "Escribe el nombre exacto del alumno:\n\n" + nombres
    )

    if not nombre:
        return None

    alumno = buscar_alumno(nombre.strip())
    if alumno is None:
        messagebox.showwarning(
            titulo,
            "No se encontró ese alumno en el grupo seleccionado."
        )
    return alumno



def eliminar_alumno():
    """Elimina un alumno seleccionado por nombre."""
    alumno = seleccionar_alumno_dialogo("Eliminar alumno")
    if alumno is None:
        return

    confirmar = messagebox.askyesno(
        "Confirmar eliminación",
        f"¿Deseas eliminar a {alumno['nombre']}?"
    )

    if confirmar:
        ejecutar_sql("UPDATE alumnos SET estado='Baja' WHERE id_alumno=%s", (alumno["id_alumno"],))
        cargar_datos()
        actualizar_lista_director()



def exportar_reporte():
    """Guarda en un archivo de texto los registros del grupo actual."""
    ruta = filedialog.asksaveasfilename(
        title="Guardar reporte escolar",
        defaultextension=".txt",
        filetypes=[("Archivo de texto", "*.txt")]
    )

    if not ruta:
        return

    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write("SAT NEZA HQX - REPORTE ESCOLAR\n")
        archivo.write(f"Grupo: {grupo_actual}\n")
        archivo.write(f"Fecha de generación: {date.today()}\n")
        archivo.write("=" * 55 + "\n\n")

        for alumno in obtener_alumnos():
            archivo.write(f"Alumno: {alumno['nombre']}\n")
            archivo.write(resumen_asistencia(alumno) + "\n")
            archivo.write(f"Calificaciones: {alumno['calificaciones']}\n")
            archivo.write("Justificantes:\n")

            for justificante in alumno["justificantes"]:
                archivo.write(f"  - {justificante}\n")

            archivo.write("Conducta:\n")
            for reporte in alumno["conducta"]:
                archivo.write(f"  - {reporte}\n")

            archivo.write("\n" + "-" * 55 + "\n\n")

    messagebox.showinfo(
        "Reporte exportado",
        "El reporte se guardó correctamente."
    )

lista_director = None
etiqueta_fecha_director = None

def agregar_grupo():
    """Permite al directivo crear un grupo nuevo."""
    nombre_grupo = simpledialog.askstring("Agregar grupo", "Nombre del grupo (ej: 1A, 2B):")
    if not nombre_grupo or not nombre_grupo.strip():
        return

    nombre_grupo = nombre_grupo.strip().upper()

    if nombre_grupo in grupos:
        messagebox.showwarning("Agregar grupo", f"El grupo {nombre_grupo} ya existe.")
        return

    nuevo_id = ejecutar_sql(
        "INSERT INTO grupos (nombre) VALUES (%s)",
        (nombre_grupo,)
    )
    if nuevo_id:
        cargar_datos()
        global grupo_actual
        grupo_actual = nombre_grupo
        actualizar_lista_director()
        # Recarga la pantalla para que el selector ya muestre el grupo nuevo
        mostrar_director()
        messagebox.showinfo("Grupo creado", f"Grupo {nombre_grupo} creado correctamente.")


def vista_inicio_profesor():
    """Contenido de la página de inicio del profesor."""
    panel = tk.Frame(
        ventana,
        bg=COLOR_PANEL,
        padx=25,
        pady=25
    )
    panel.pack(fill="x", padx=25, pady=15)

    tk.Label(
        panel,
        text="Bienvenido al sistema de control escolar",
        font=(FUENTE_TITULO, 17, "bold"),
        bg=COLOR_PANEL,
        fg=COLOR_AZUL
    ).pack(pady=8)

    tk.Label(
        panel,
        text=f"Grupo seleccionado: {grupo_actual}",
        font=(FUENTE_TEXTO, 12),
        bg=COLOR_PANEL,
        fg=COLOR_TEXTO
    ).pack(pady=4)

    tk.Label(
        panel,
        text=f"Alumnos registrados: {len(obtener_alumnos())}",
        font=(FUENTE_TEXTO, 12, "bold"),
        bg=COLOR_PANEL,
        fg=COLOR_TEXTO
    ).pack(pady=4)

    tk.Label(
        panel,
        text="Utiliza el menú superior para registrar asistencias,\n"
             "justificantes, calificaciones y reportes de conducta.",
        font=(FUENTE_TEXTO, 11),
        bg=COLOR_PANEL,
        fg=COLOR_SUAVE,
        justify="center"
    ).pack(pady=8)

def crear_selector_alumno(parent):
    """Crea un selector con los nombres de los alumnos del grupo actual."""
    nombres = [
        alumno["nombre"]
        for alumno in obtener_alumnos()
    ]

    variable = tk.StringVar(
        value=nombres[0] if nombres else ""
    )

    selector = ttk.Combobox(
        parent,
        textvariable=variable,
        values=nombres,
        state="readonly",
        width=30
    )
    selector.pack(pady=6)

    return variable, selector

def vista_asistencias_profesor():
    """Permite registrar asistencia, retardo o falta para la fecha actual."""
    crear_etiqueta(
        ventana,
        "Selecciona al alumno y su estado de asistencia.",
        tamano=11
    ).pack(pady=4)

    nombre, selector = crear_selector_alumno(ventana)

    estado = tk.StringVar(value="Presente")
    opciones = tk.Frame(ventana, bg=COLOR_FONDO)
    opciones.pack(pady=6)

    for valor in ("Presente", "Retardo", "Falta"):
        tk.Radiobutton(
            opciones,
            text=valor,
            value=valor,
            variable=estado,
            font=(FUENTE_TEXTO, 11),
            bg=COLOR_FONDO,
            fg="white",
            selectcolor=COLOR_AZUL,
            activebackground=COLOR_FONDO,
            activeforeground="white"
        ).pack(side="left", padx=8)

    resultado = crear_etiqueta(
        ventana,
        "",
        tamano=11,
        color_texto=COLOR_DORADO
    )
    resultado.pack(pady=4)

    def guardar_asistencia():
        alumno = buscar_alumno(nombre.get())

        if alumno is None:
            messagebox.showwarning(
                "Asistencia",
                "Selecciona un alumno registrado."
            )
            return

        registrar_asistencia(
            alumno,
            estado.get(),
            date.today()
        )
        guardado = ejecutar_sql(
            "INSERT INTO asistencias (id_alumno,fecha,estado) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE estado=VALUES(estado)",
            (alumno["id_alumno"], date.today(), estado.get())
        )
        if guardado is not None:
            registrar_evento_asistencia(alumno, estado.get())

        resultado.config(
            text=f"{alumno['nombre']}: {estado.get()} guardado."
        )
        actualizar_lista_director_si_existe()

    crear_boton(
        ventana,
        "Guardar asistencia de hoy",
        guardar_asistencia,
        COLOR_AZUL_OSCURO
    ).pack(pady=6)

    lista = mostrar_lista(ventana, altura=7)
    for alumno in obtener_alumnos():
        estado_hoy = alumno["asistencia"].get(
            str(date.today()),
            "Sin registrar"
        )
        lista.insert(
            "end",
            f"{alumno['nombre']} — {estado_hoy}"
        )

def actualizar_lista_director_si_existe():
    """Actualiza la lista del directivo si esa pantalla sigue abierta."""
    if lista_director is not None and lista_director.winfo_exists():
        actualizar_lista_director()


def vista_justificantes_profesor():
    """Permite guardar justificantes y ver los ya registrados."""
    crear_etiqueta(
        ventana,
        "Selecciona un alumno y escribe el motivo del justificante.",
        tamano=11
    ).pack(pady=4)

    nombre, selector = crear_selector_alumno(ventana)

    entrada_motivo = crear_campo(
        ventana,
        ancho=45
    )
    entrada_motivo.pack(pady=8)
    entrada_motivo.insert(0, "Motivo del justificante")

    def guardar_justificante():
        alumno = buscar_alumno(nombre.get())
        motivo = entrada_motivo.get().strip()

        if alumno is None:
            messagebox.showwarning(
                "Justificante",
                "Selecciona un alumno."
            )
            return

        if not motivo or motivo == "Motivo del justificante":
            messagebox.showwarning(
                "Justificante",
                "Escribe el motivo del justificante."
            )
            return

        alumno["justificantes"].append(
            f"{date.today()} — {motivo}"
        )
        ejecutar_sql(
            "INSERT INTO justificantes (id_alumno,fecha,motivo) VALUES (%s,%s,%s)",
            (alumno["id_alumno"], date.today(), motivo)
        )

        messagebox.showinfo(
            "Justificante",
            "El justificante se guardó correctamente."
        )
        mostrar_profesor("Justificantes")

    crear_boton(
        ventana,
        "Guardar justificante",
        guardar_justificante,
        COLOR_AZUL_OSCURO
    ).pack(pady=5)

    lista = mostrar_lista(ventana, altura=7)

    for alumno in obtener_alumnos():
        for justificante in alumno["justificantes"]:
            lista.insert(
                "end",
                f"{alumno['nombre']} — {justificante}"
            )


def vista_calificaciones_profesor():
    """Permite agregar calificaciones de 0 a 10 y consultar registros."""
    crear_etiqueta(
        ventana,
        "Selecciona un alumno y escribe una calificación de 0 a 10.",
        tamano=11
    ).pack(pady=4)

    nombre, selector = crear_selector_alumno(ventana)

    entrada_nota = crear_campo(
        ventana,
        ancho=14
    )
    entrada_nota.pack(pady=7)

    def guardar_calificacion():
        alumno = buscar_alumno(nombre.get())

        if alumno is None:
            messagebox.showwarning(
                "Calificaciones",
                "Selecciona un alumno."
            )
            return

        try:
            nota = float(entrada_nota.get())
            if nota < 0 or nota > 10:
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Calificaciones",
                "Escribe una calificación válida entre 0 y 10."
            )
            return

        alumno["calificaciones"].append(nota)
        ejecutar_sql(
            "INSERT INTO calificaciones (id_alumno,calificacion,fecha) VALUES (%s,%s,%s)",
            (alumno["id_alumno"], nota, date.today())
        )

        messagebox.showinfo(
            "Calificaciones",
            f"Se guardó la calificación {nota:g} para {alumno['nombre']}."
        )
        mostrar_profesor("Calificaciones")

    crear_boton(
        ventana,
        "Guardar calificación",
        guardar_calificacion,
        COLOR_AZUL_OSCURO
    ).pack(pady=5)

    lista = mostrar_lista(ventana, altura=7)

    for alumno in obtener_alumnos():
        if alumno["calificaciones"]:
            notas = ", ".join(
                f"{nota:g}"
                for nota in alumno["calificaciones"]
            )
        else:
            notas = "Sin calificaciones"

        lista.insert(
            "end",
            f"{alumno['nombre']}: {notas}"
        )

def vista_conducta_profesor():
    """Reportes de conducta en un solo panel, sin ventanas emergentes."""
    # --- FORMULARIO ARRIBA ---
    panel = tk.Frame(ventana, bg=COLOR_PANEL, padx=20, pady=15)
    panel.pack(fill="x", padx=25, pady=10)

    tk.Label(panel, text="Nuevo reporte de conducta", font=(FUENTE_TITULO, 15, "bold"),
             bg=COLOR_PANEL, fg=COLOR_AZUL).pack(anchor="w", pady=(0, 10))

    # Fila 1: Alumno + Nivel
    fila1 = tk.Frame(panel, bg=COLOR_PANEL)
    fila1.pack(fill="x", pady=3)

    tk.Label(fila1, text="Alumno:", font=(FUENTE_TEXTO, 11, "bold"),
             bg=COLOR_PANEL, fg=COLOR_TEXTO).pack(side="left")
    var_alumno, _ = crear_selector_alumno(fila1)
    # Lo movemos para que quede bien en la fila
    # Si te queda raro, es porque crear_selector_alumno hace pack, lo dejamos así

    tk.Label(fila1, text="Nivel:", font=(FUENTE_TEXTO, 11, "bold"),
             bg=COLOR_PANEL, fg=COLOR_TEXTO).pack(side="left", padx=(15, 5))
    var_nivel = tk.StringVar(value="Leve")
    ttk.Combobox(fila1, textvariable=var_nivel, values=["Leve", "Medio", "Grave"],
                 state="readonly", width=12).pack(side="left")

    # Fila 2: Descripción
    tk.Label(panel, text="Descripción:", font=(FUENTE_TEXTO, 11, "bold"),
             bg=COLOR_PANEL, fg=COLOR_TEXTO).pack(anchor="w", pady=(10, 3))
    entrada_desc = tk.Entry(panel, font=(FUENTE_TEXTO, 11), width=70)
    entrada_desc.pack(fill="x", ipady=6)

    def guardar_desde_panel():
        alumno = buscar_alumno(var_alumno.get())
        descripcion = entrada_desc.get().strip()
        if alumno is None:
            messagebox.showwarning("Reporte", "Selecciona un alumno.")
            return
        if not descripcion:
            messagebox.showwarning("Reporte", "Escribe la descripción.")
            return
        nivel = var_nivel.get()
        alumno["conducta"].append(f"{date.today()} | {nivel} | {descripcion} (registrado por profesor)")
        id_reporte = ejecutar_sql(
            "INSERT INTO reportes (id_alumno, fecha, nivel, descripcion, registrado_por) VALUES (%s,%s,%s,%s,'Profesor')",
            (alumno["id_alumno"], date.today(), nivel, descripcion)
        )
        if id_reporte is not None:
            notificar_director_desde_docente(
                nivel,
                "Incidencia",
                f"Incidencia {nivel.lower()} · {alumno['nombre']}",
                f"Se registró una incidencia para {alumno['nombre']}: {descripcion}",
                id_grupo=alumno.get("id_grupo") or grupo_docente_id,
                id_alumno=alumno["id_alumno"],
                clave_evento=f"incidencia_{id_reporte}"
            )
        entrada_desc.delete(0, "end")
        mostrar_profesor("Conducta")  # recarga y ya aparece en la lista de abajo

    crear_boton(panel, "Guardar reporte", guardar_desde_panel, COLOR_VERDE).pack(pady=(12, 0))

    # --- LISTA ABAJO ---
    crear_etiqueta(ventana, "Reportes del grupo seleccionado:", tamano=11).pack(pady=(5, 0))
    lista = mostrar_lista(ventana, altura=10)
    hay = False
    for alumno in obtener_alumnos():
        for reporte in alumno["conducta"]:
            lista.insert("end", f"{alumno['nombre']} — {reporte}")
            hay = True
    if not hay:
        lista.insert("end", "No hay reportes de conducta en este grupo.")


# ============================================================================
# SAT NEZA HQX - ACTUALIZACIÓN DE GRUPOS, LISTAS Y NAVEGACIÓN
# Esta sección reemplaza las vistas anteriores sin eliminar las tablas existentes.
# ============================================================================

area_contenido = None
vista_actual = "Inicio"
grupo_docente_id = None
grupo_docente_nombre = None
tabla_alumnos_actual = None

def preparar_esquema_complementario():
    """Migra alumnos y docentes sin borrar datos ni tablas existentes."""
    cursor = conexion.cursor(dictionary=True, buffered=True)
    try:
        # Asegurar los seis grupos fijos.
        for nombre_grupo in ("1A", "2A", "3A", "4A", "5A", "6A"):
            cursor.execute("INSERT IGNORE INTO grupos (nombre) VALUES (%s)", (nombre_grupo,))

        # Agregar número de lista si todavía no existe.
        cursor.execute(
            "SELECT COLUMN_NAME FROM information_schema.columns "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='alumnos' AND COLUMN_NAME='numero_lista'"
        )
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE alumnos ADD COLUMN numero_lista INT NULL AFTER id_alumno")

        # Matrícula deja de ser obligatoria; la columna se conserva para no perder datos viejos.
        cursor.execute(
            "SELECT IS_NULLABLE FROM information_schema.columns "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='alumnos' AND COLUMN_NAME='matricula'"
        )
        matricula_col = cursor.fetchone()
        if matricula_col and matricula_col["IS_NULLABLE"] == "NO":
            cursor.execute("ALTER TABLE alumnos MODIFY COLUMN matricula VARCHAR(30) NULL")

        cursor.execute(
            "SELECT CHARACTER_MAXIMUM_LENGTH FROM information_schema.columns "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='alumnos' AND COLUMN_NAME='apellido'"
        )
        apellido_col = cursor.fetchone()
        if apellido_col and int(apellido_col["CHARACTER_MAXIMUM_LENGTH"] or 0) < 80:
            cursor.execute("ALTER TABLE alumnos MODIFY COLUMN apellido VARCHAR(80) NULL")

        # Datos de contacto familiar: se agregan sin borrar ni alterar alumnos existentes.
        cursor.execute(
            "SELECT COLUMN_NAME FROM information_schema.columns "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='alumnos' AND COLUMN_NAME='nombre_tutor'"
        )
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE alumnos ADD COLUMN nombre_tutor VARCHAR(100) NULL AFTER apellido")

        cursor.execute(
            "SELECT COLUMN_NAME FROM information_schema.columns "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='alumnos' AND COLUMN_NAME='telefono_tutor'"
        )
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE alumnos ADD COLUMN telefono_tutor VARCHAR(20) NULL AFTER nombre_tutor")

        # Completar números de lista faltantes y corregir duplicados existentes por grupo.
        cursor.execute(
            "SELECT id_alumno, id_grupo, numero_lista FROM alumnos "
            "ORDER BY id_grupo, id_alumno"
        )
        filas = cursor.fetchall()
        por_grupo = {}
        for fila in filas:
            por_grupo.setdefault(fila["id_grupo"], []).append(fila)
        for id_grupo, alumnos_grupo in por_grupo.items():
            usados = set()
            pendientes = []
            for fila in alumnos_grupo:
                numero = fila["numero_lista"]
                if numero is None or int(numero) <= 0 or int(numero) in usados:
                    pendientes.append(fila["id_alumno"])
                else:
                    usados.add(int(numero))
            siguiente = max(usados, default=0) + 1
            for id_alumno in pendientes:
                while siguiente in usados:
                    siguiente += 1
                cursor.execute(
                    "UPDATE alumnos SET numero_lista=%s WHERE id_alumno=%s",
                    (siguiente, id_alumno)
                )
                usados.add(siguiente)
                siguiente += 1

        # Índice para que el número de lista no se repita dentro del mismo grupo.
        cursor.execute(
            "SELECT INDEX_NAME FROM information_schema.statistics "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='alumnos' "
            "AND INDEX_NAME='uq_alumno_grupo_lista'"
        )
        if not cursor.fetchone():
            cursor.execute(
                "ALTER TABLE alumnos ADD UNIQUE INDEX uq_alumno_grupo_lista (id_grupo, numero_lista)"
            )

        # Un docente por grupo. Si hay asignaciones duplicadas heredadas, la app
        # sigue validando al crear; no se modifica ni elimina ninguna cuenta previa.
        cursor.execute(
            "SELECT id_grupo FROM docentes WHERE id_grupo IS NOT NULL "
            "GROUP BY id_grupo HAVING COUNT(*) > 1"
        )
        grupos_repetidos = cursor.fetchall()
        cursor.execute(
            "SELECT INDEX_NAME FROM information_schema.statistics "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='docentes' "
            "AND INDEX_NAME='uq_docente_grupo'"
        )
        if not cursor.fetchone() and not grupos_repetidos:
            cursor.execute(
                "ALTER TABLE docentes ADD UNIQUE INDEX uq_docente_grupo (id_grupo)"
            )

        # Agrega Estado y Seguimiento a tu tabla reportes (con tu estilo de nombres)
        cursor.execute("SELECT COLUMN_NAME FROM information_schema.columns WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='reportes' AND COLUMN_NAME='Estado'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE reportes ADD COLUMN Estado VARCHAR(20) NOT NULL DEFAULT 'Pendiente'")
        cursor.execute("SELECT COLUMN_NAME FROM information_schema.columns WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='reportes' AND COLUMN_NAME='Seguimiento'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE reportes ADD COLUMN Seguimiento TEXT NULL")

        # ===== EVIDENCIA JUSTIFICANTE - SOLO ESTA COLUMNA NUEVA =====
        cursor.execute(
            "SELECT COLUMN_NAME FROM information_schema.columns "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='justificantes' AND COLUMN_NAME='Ruta_evidencia'"
        )
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE justificantes ADD COLUMN Ruta_evidencia VARCHAR(255) NULL")

        # Evidencia fotográfica almacenada en MySQL para que Dirección pueda verla
        # incluso cuando el docente y el Director usan computadoras diferentes.
        columnas_evidencia = (
            ("evidencia_blob", "LONGBLOB NULL"),
            ("nombre_evidencia", "VARCHAR(255) NULL"),
            ("tipo_evidencia", "VARCHAR(80) NULL")
        )
        for nombre_columna, definicion in columnas_evidencia:
            cursor.execute(
                "SELECT COLUMN_NAME FROM information_schema.columns "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='justificantes' AND COLUMN_NAME=%s",
                (nombre_columna,)
            )
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE justificantes ADD COLUMN {nombre_columna} {definicion}"
                )

        # Centro de notificaciones: conserva avisos enviados por cualquier docente.
        # Se crea automáticamente y no elimina ni modifica las 11 tablas existentes.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notificaciones (
                id_notificacion BIGINT AUTO_INCREMENT PRIMARY KEY,
                id_grupo INT NULL,
                id_alumno INT NULL,
                id_usuario_origen INT NULL,
                nivel VARCHAR(12) NOT NULL DEFAULT 'Normal',
                tipo VARCHAR(40) NOT NULL,
                titulo VARCHAR(120) NOT NULL,
                mensaje VARCHAR(500) NOT NULL,
                clave_evento VARCHAR(160) NULL UNIQUE,
                fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                leida TINYINT(1) NOT NULL DEFAULT 0,
                INDEX idx_notificaciones_fecha (fecha_creacion),
                INDEX idx_notificaciones_leida (leida, nivel),
                CONSTRAINT fk_notificaciones_grupo
                    FOREIGN KEY (id_grupo) REFERENCES grupos(id_grupo),
                CONSTRAINT fk_notificaciones_alumno
                    FOREIGN KEY (id_alumno) REFERENCES alumnos(id_alumno),
                CONSTRAINT fk_notificaciones_usuario
                    FOREIGN KEY (id_usuario_origen) REFERENCES usuarios(id_usuario)
            ) ENGINE=InnoDB
        """)

        # Calendario escolar del Director.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS eventos_calendario (
                id_evento INT AUTO_INCREMENT PRIMARY KEY,
                fecha DATE NOT NULL,
                titulo VARCHAR(120) NOT NULL,
                descripcion VARCHAR(500) NULL,
                creado_por VARCHAR(100) NULL,
                fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_eventos_fecha (fecha)
            ) ENGINE=InnoDB
        """)

        # Cartas compromiso (el código ya consultaba esta tabla, pero nadie la creaba).
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cartas_compromiso (
                id_carta BIGINT AUTO_INCREMENT PRIMARY KEY,
                id_alumno INT NOT NULL,
                id_reporte INT NULL,
                motivo_generacion VARCHAR(100) NOT NULL,
                motivo_marcado VARCHAR(100) NOT NULL,
                fecha_generacion DATE NOT NULL,
                ruta_archivo VARCHAR(255) NULL,
                CONSTRAINT fk_cartac_alumno
                    FOREIGN KEY (id_alumno) REFERENCES alumnos(id_alumno),
                CONSTRAINT fk_cartac_reporte
                    FOREIGN KEY (id_reporte) REFERENCES reportes(id_reporte)
            ) ENGINE=InnoDB
        """)

        conexion.commit()
        return True
    except Error:
        conexion.rollback()
        raise
    finally:
        cursor.close()


def conectar_bd():
    """Conecta a CRUD y aplica las migraciones que requiere esta versión."""
    global conexion
    try:
        conexion = mysql.connector.connect(**CONFIG_BD)
        preparar_tabla_control()
        preparar_esquema_complementario()
        return True
    except Error as error:
        messagebox.showerror(
            "Conexión o actualización de MySQL",
            "No se pudo preparar la base CRUD. Revisa que existan las 11 tablas actuales "
            "y que MySQL esté iniciado. La tabla de notificaciones se crea automáticamente.\n\nDetalle: " + str(error)
        )
        return False


def crear_alumno(nombre, numero_lista=None, id_grupo=None, apellido="", nombre_tutor="", telefono_tutor=""):
    return {
        "nombre": nombre,
        "apellido": apellido,
        "nombre_tutor": nombre_tutor or "",
        "telefono_tutor": telefono_tutor or "",
        "numero_lista": numero_lista,
        "id_grupo": id_grupo,
        "asistencia": {},
        "calificaciones": [],
        "justificantes": [],
        "conducta": []
    }


def cargar_datos():
    """Carga todos los grupos y alumnos con sus registros de MySQL."""
    global grupos, grupo_actual
    grupos = {}
    filas_grupos = ejecutar_sql(
        "SELECT id_grupo, nombre FROM grupos ORDER BY nombre", obtener=True
    )
    if filas_grupos is None:
        return False
    mapa_grupos = {}
    for fila in filas_grupos:
        grupos[fila["nombre"]] = []
        mapa_grupos[fila["id_grupo"]] = fila["nombre"]

    alumnos = ejecutar_sql(
        "SELECT id_alumno, numero_lista, nombre, apellido, nombre_tutor, telefono_tutor, id_grupo "
        "FROM alumnos WHERE estado='Activo' "
        "ORDER BY id_grupo, numero_lista, apellido, nombre",
        obtener=True
    )
    if alumnos is None:
        return False

    por_id = {}
    for fila in alumnos:
        nombre_completo = " ".join(
            str(parte).strip() for parte in (fila["nombre"], fila["apellido"])
            if parte and str(parte).strip()
        )
        alumno = crear_alumno(
            nombre_completo,
            fila["numero_lista"],
            fila["id_grupo"],
            fila["apellido"] or "",
            fila.get("nombre_tutor") or "",
            fila.get("telefono_tutor") or ""
        )
        alumno["id_alumno"] = fila["id_alumno"]
        nombre_grupo = mapa_grupos.get(fila["id_grupo"])
        if nombre_grupo:
            grupos[nombre_grupo].append(alumno)
            por_id[fila["id_alumno"]] = alumno

    consultas = (
        ("asistencia", "SELECT id_alumno, fecha, estado FROM asistencias"),
        ("calificaciones", "SELECT id_alumno, calificacion, fecha FROM calificaciones"),
        ("justificantes", "SELECT id_alumno, fecha, motivo FROM justificantes"),
        ("conducta", "SELECT id_alumno, fecha, nivel, descripcion, registrado_por FROM reportes")
    )
    for tipo, consulta in consultas:
        registros = ejecutar_sql(consulta, obtener=True)
        if registros is None:
            return False
        for registro in registros:
            alumno = por_id.get(registro["id_alumno"])
            if not alumno:
                continue
            if tipo == "asistencia":
                alumno["asistencia"][str(registro["fecha"])] = registro["estado"]
            elif tipo == "calificaciones":
                alumno["calificaciones"].append(float(registro["calificacion"]))
            elif tipo == "justificantes":
                alumno["justificantes"].append(
                    f"{registro['fecha']} — {registro['motivo']}"
                )
            else:
                alumno["conducta"].append(
                    f"{registro['fecha']} | {registro['nivel']} | "
                    f"{registro['descripcion']} (registrado por {registro['registrado_por']})"
                )

    if rol_actual and str(rol_actual).lower() == "profesor" and grupo_docente_nombre:
        grupo_actual = grupo_docente_nombre
    elif grupos and grupo_actual not in grupos:
        grupo_actual = next(iter(grupos))
    return True


def obtener_alumnos():
    """Los docentes solo reciben la lista de su grupo asignado."""
    if str(rol_actual or "").lower() == "profesor":
        if not grupo_docente_nombre:
            return []
        return grupos.get(grupo_docente_nombre, [])
    return grupos.get(grupo_actual, [])


def limpiar_ventana():
    global area_contenido, tabla_alumnos_actual
    global boton_notificaciones_header, etiqueta_notificaciones_dashboard, tabla_notificaciones_actual
    global panel_rol_actual, panel_opciones_actuales
    for widget in ventana.winfo_children():
        widget.destroy()
    area_contenido = None
    tabla_alumnos_actual = None
    boton_notificaciones_header = None
    etiqueta_notificaciones_dashboard = None
    tabla_notificaciones_actual = None
    panel_rol_actual = None
    panel_opciones_actuales = None


def obtener_grupos_disponibles():
    filas = ejecutar_sql(
        "SELECT g.id_grupo, g.nombre FROM grupos g "
        "LEFT JOIN docentes d ON d.id_grupo=g.id_grupo "
        "WHERE d.id_docente IS NULL ORDER BY g.nombre",
        obtener=True
    )
    return filas or []


def construir_panel(rol, titulo, opciones):
    """Conserva encabezado y navegación; actualiza solamente el área central."""
    global area_contenido, panel_rol_actual, panel_opciones_actuales
    global tabla_alumnos_actual, etiqueta_notificaciones_dashboard, tabla_notificaciones_actual

    firma_opciones = tuple(texto for texto, _comando in opciones)
    rol_panel = str(rol).upper()

    # Cuando el rol y las opciones laterales no cambian, se reutiliza el marco.
    if (area_contenido is not None
            and panel_rol_actual == rol_panel
            and panel_opciones_actuales == firma_opciones):
        try:
            if area_contenido.winfo_exists():
                for widget in area_contenido.winfo_children():
                    widget.destroy()
                tk.Label(
                    area_contenido, text=titulo, bg=COLOR_FONDO, fg=COLOR_TEXTO,
                    font=(FUENTE_TITULO, 22, "bold")
                ).pack(anchor="w", pady=(2, 14))
                tabla_alumnos_actual = None
                etiqueta_notificaciones_dashboard = None
                tabla_notificaciones_actual = None
                return area_contenido
        except tk.TclError:
            pass

    limpiar_ventana()
    mostrar_encabezado("SAT NEZA HQX", rol_panel)

    cuerpo = tk.Frame(ventana, bg=COLOR_FONDO)
    cuerpo.pack(fill="both", expand=True)

    lateral = tk.Frame(cuerpo, bg=COLOR_AZUL_OSCURO, width=225)
    lateral.pack(side="left", fill="y")
    lateral.pack_propagate(False)

    tk.Label(
        lateral, text="NAVEGACIÓN", bg=COLOR_AZUL_OSCURO, fg=COLOR_DORADO,
        font=(FUENTE_TEXTO, 10, "bold")
    ).pack(fill="x", padx=16, pady=(14, 6), anchor="w")

    for texto, comando in opciones:
        if texto == "Importar o exportar archivos":
            texto = "Importar / Exportar"
        tk.Button(
            lateral, text=texto, command=comando,
            bg=COLOR_AZUL_OSCURO, fg="white", activebackground=COLOR_AZUL,
            activeforeground="white", font=(FUENTE_TEXTO, 10, "bold"),
            relief="flat", anchor="w", padx=16, pady=6, cursor="hand2",
            wraplength=195, justify="left"
        ).pack(fill="x", padx=6, pady=1)

    tk.Frame(lateral, bg=COLOR_AZUL_OSCURO).pack(fill="both", expand=True)

    tk.Button(
        lateral, text="↩  Cerrar sesión", command=mostrar_login,
        bg=COLOR_ROJO, fg="white", activebackground=COLOR_ROJO,
        activeforeground="white", font=(FUENTE_TEXTO, 10, "bold"),
        relief="flat", padx=16, pady=10, cursor="hand2", anchor="w"
    ).pack(fill="x", padx=10, pady=(6, 6))

    tk.Label(
        lateral, text="SAT NEZA HQX\nControl escolar", bg=COLOR_AZUL_OSCURO,
        fg="#C5D1E0", font=(FUENTE_TEXTO, 9), justify="left"
    ).pack(fill="x", padx=18, pady=(0, 12))

    area_contenido = tk.Frame(cuerpo, bg=COLOR_FONDO)
    area_contenido.pack(side="left", fill="both", expand=True, padx=18, pady=16)
    tk.Label(
        area_contenido, text=titulo, bg=COLOR_FONDO, fg=COLOR_TEXTO,
        font=(FUENTE_TITULO, 22, "bold")
    ).pack(anchor="w", pady=(2, 14))

    panel_rol_actual = rol_panel
    panel_opciones_actuales = firma_opciones
    return area_contenido

def crear_tabla(parent, columnas, anchos=None, altura=15):
    estilo = ttk.Style()
    try:
        estilo.theme_use("clam")
    except tk.TclError:
        pass
    estilo.configure(
        "Treeview", rowheight=29, font=(FUENTE_TEXTO, 10),
        background=COLOR_PANEL, fieldbackground=COLOR_PANEL, foreground=COLOR_TEXTO
    )
    estilo.configure(
        "Treeview.Heading", font=(FUENTE_TEXTO, 10, "bold"),
        background=COLOR_AZUL, foreground="white", relief="flat"
    )
    estilo.map("Treeview", background=[("selected", "#B8D8F0")],
               foreground=[("selected", COLOR_TEXTO)])

    marco = tk.Frame(parent, bg=COLOR_PANEL, bd=1, relief="solid")
    marco.pack(fill="both", expand=True, pady=8)
    tabla = ttk.Treeview(marco, columns=columnas, show="headings", height=altura)
    for i, columna in enumerate(columnas):
        tabla.heading(columna, text=columna)
        ancho = anchos[i] if anchos and i < len(anchos) else 130
        tabla.column(columna, width=ancho, minwidth=70, anchor="w")
    barra_y = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
    barra_x = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
    tabla.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
    tabla.grid(row=0, column=0, sticky="nsew")
    barra_y.grid(row=0, column=1, sticky="ns")
    barra_x.grid(row=1, column=0, sticky="ew")
    marco.grid_rowconfigure(0, weight=1)
    marco.grid_columnconfigure(0, weight=1)
    tabla.tag_configure("par", background=COLOR_TABLA_PAR)
    tabla.tag_configure("impar", background=COLOR_PANEL)
    tabla.tag_configure("presente", foreground="#176B3A")
    tabla.tag_configure("retardo", foreground="#9A6700")
    tabla.tag_configure("falta", foreground="#B42318")
    tabla.tag_configure("normal", foreground="#176B3A")
    tabla.tag_configure("leve", foreground="#946200")
    tabla.tag_configure("medio", foreground="#B7791F")
    tabla.tag_configure("grave", foreground="#B42318")
    return tabla


def nombre_docente_por_grupo():
    filas = ejecutar_sql(
        "SELECT d.id_grupo, d.nombre, d.apellido, u.usuario "
        "FROM docentes d INNER JOIN usuarios u ON u.id_usuario=d.id_usuario "
        "WHERE u.estado='Activo'",
        obtener=True
    )
    resultado = {}
    for fila in filas or []:
        completo = " ".join(x for x in (fila["nombre"] or "", fila["apellido"] or "") if x).strip()
        resultado[fila["id_grupo"]] = {"nombre": completo or fila["usuario"], "usuario": fila["usuario"]}
    return resultado


def id_grupo_actual():
    if str(rol_actual or "").lower() == "profesor":
        return grupo_docente_id
    filas = ejecutar_sql("SELECT id_grupo FROM grupos WHERE nombre=%s", (grupo_actual,), True)
    return filas[0]["id_grupo"] if filas else None


def grupo_de_alumno(id_alumno):
    filas = ejecutar_sql(
        "SELECT g.nombre FROM alumnos a INNER JOIN grupos g ON g.id_grupo=a.id_grupo "
        "WHERE a.id_alumno=%s", (id_alumno,), True
    )
    return filas[0]["nombre"] if filas else ""


def seleccionar_alumno_tabla():
    if tabla_alumnos_actual is None:
        return None
    seleccion = tabla_alumnos_actual.selection()
    if not seleccion:
        messagebox.showwarning("Seleccionar alumno", "Selecciona primero un alumno de la tabla.")
        return None
    try:
        id_alumno = int(seleccion[0])
    except (ValueError, TypeError):
        return None
    for alumno in obtener_alumnos():
        if alumno.get("id_alumno") == id_alumno:
            return alumno
    # Si la vista es del Director, el grupo seleccionado se consulta directamente.
    filas = ejecutar_sql(
        "SELECT id_alumno, numero_lista, nombre, apellido, id_grupo "
        "FROM alumnos WHERE id_alumno=%s", (id_alumno,), True
    )
    if filas:
        fila = filas[0]
        return {
            "id_alumno": fila["id_alumno"],
            "numero_lista": fila["numero_lista"],
            "nombre": (fila["nombre"] + " " + fila["apellido"]).strip(),
            "id_grupo": fila["id_grupo"]
        }
    return None


def recargar_vista_actual():
    cargar_datos()
    if usuario_actual_id is None:
        return
    if str(rol_actual or "").lower() == "directivo":
        mostrar_director(vista_actual)
    else:
        mostrar_profesor(vista_actual)


def guardar_asistencia_seleccionada(estado):
    alumno = seleccionar_alumno_tabla()
    if not alumno:
        return
    resultado = ejecutar_sql(
        "INSERT INTO asistencias (id_alumno, fecha, estado) VALUES (%s,%s,%s) "
        "ON DUPLICATE KEY UPDATE estado=VALUES(estado)",
        (alumno["id_alumno"], date.today(), estado)
    )
    if resultado is not None:
        registrar_evento_asistencia(alumno, estado)
        recargar_vista_actual()
        messagebox.showinfo("Asistencia guardada", f"{alumno['nombre']}: {estado.lower()} registrado para {date.today()}.")

def seleccionar_foto_justificante(parent, etiqueta, referencia):
    """Selecciona una foto válida: JPG/PNG/WEBP, hasta 5 MB y tamaño razonable."""
    ruta = filedialog.askopenfilename(
        parent=parent,
        title="Seleccionar fotografía del justificante",
        filetypes=[("Fotografías JPG, PNG o WEBP", "*.jpg *.jpeg *.png *.webp")]
    )
    if not ruta:
        return

    extension = os.path.splitext(ruta)[1].lower()
    tipos = {
        ".jpg": ("JPEG", "image/jpeg"),
        ".jpeg": ("JPEG", "image/jpeg"),
        ".png": ("PNG", "image/png"),
        ".webp": ("WEBP", "image/webp")
    }
    if extension not in tipos:
        messagebox.showwarning(
            "Formato no permitido",
            "Solo se permiten fotografías JPG, JPEG, PNG o WEBP.",
            parent=parent
        )
        return

    try:
        tamanio = os.path.getsize(ruta)
        if tamanio <= 0:
            raise ValueError("El archivo está vacío.")
        if tamanio > 5 * 1024 * 1024:
            messagebox.showwarning(
                "Foto demasiado grande",
                "La fotografía no debe superar los 5 MB.",
                parent=parent
            )
            return
        with open(ruta, "rb") as archivo:
            contenido = archivo.read()

        formato_esperado, tipo_mime = tipos[extension]
        # Comprueba la firma real del archivo, no solamente su extensión.
        firma_valida = (
            (formato_esperado == "JPEG" and contenido.startswith(b"\xff\xd8\xff")) or
            (formato_esperado == "PNG" and contenido.startswith(b"\x89PNG\r\n\x1a\n")) or
            (formato_esperado == "WEBP" and contenido.startswith(b"RIFF") and contenido[8:12] == b"WEBP")
        )
        if not firma_valida:
            messagebox.showwarning(
                "Archivo no válido",
                "El contenido del archivo no coincide con el formato de imagen seleccionado.",
                parent=parent
            )
            return

        # Pillow valida que sea una imagen legible y evita imágenes diminutas o enormes.
        try:
            from io import BytesIO
            from PIL import Image
            with Image.open(BytesIO(contenido)) as imagen:
                if imagen.format not in ("JPEG", "PNG", "WEBP"):
                    raise ValueError("El archivo no es una fotografía compatible.")
                ancho, alto = imagen.size
                if ancho < 150 or alto < 150:
                    raise ValueError("La fotografía debe medir al menos 150 x 150 píxeles.")
                if ancho * alto > 24000000:
                    raise ValueError("La fotografía no puede superar los 24 megapíxeles.")
                imagen.verify()
        except ImportError:
            messagebox.showerror(
                "Falta una librería",
                "Para validar las fotografías instala Pillow desde la terminal:\n\npip install pillow",
                parent=parent
            )
            return

        nombre_archivo = os.path.basename(ruta)
        referencia["contenido"] = contenido
        referencia["nombre"] = nombre_archivo
        referencia["tipo"] = tipo_mime
        etiqueta.config(
            text=f"📷 {nombre_archivo}  ·  {tamanio / 1024 / 1024:.2f} MB",
            fg=COLOR_VERDE
        )
    except Exception as error:
        messagebox.showerror("Fotografía", f"No se pudo leer la imagen:\n{error}", parent=parent)


def abrir_formulario_justificante(alumno=None):
    if alumno is None:
        alumno = seleccionar_alumno_tabla()
    if not alumno:
        return

    ventana_form = tk.Toplevel(ventana)
    ventana_form.title("Justificante")
    ventana_form.geometry("560x520")
    ventana_form.minsize(500, 470)
    ventana_form.configure(bg=COLOR_PANEL)
    ventana_form.transient(ventana)
    ventana_form.grab_set()

    header = tk.Frame(ventana_form, bg=COLOR_AZUL_OSCURO, padx=20, pady=14)
    header.pack(fill="x")
    tk.Label(header, text="SAT NEZA HQX  •  JUSTIFICANTE", bg=COLOR_AZUL_OSCURO,
             fg=COLOR_DORADO, font=(FUENTE_TEXTO, 9, "bold")).pack(anchor="w")
    tk.Label(header, text="Justificante de inasistencia", bg=COLOR_AZUL_OSCURO,
             fg="white", font=(FUENTE_TITULO, 17, "bold")).pack(anchor="w", pady=(2, 0))

    cuerpo = tk.Frame(ventana_form, bg=COLOR_PANEL, padx=25, pady=15)
    cuerpo.pack(fill="both", expand=True)

    tk.Label(cuerpo, text=f"Alumno: {alumno['nombre']}", bg=COLOR_PANEL,
             fg=COLOR_AZUL, font=(FUENTE_TEXTO, 12, "bold")).pack(anchor="w")
    tk.Label(cuerpo,
             text=f"Grupo: {grupo_docente_nombre or grupo_actual}  •  No. lista: {alumno.get('numero_lista') or '—'}",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10)).pack(anchor="w", pady=(2, 12))

    tk.Label(cuerpo, text="Fecha de la inasistencia:", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w")
    fila_fecha = tk.Frame(cuerpo, bg=COLOR_PANEL)
    fila_fecha.pack(fill="x", pady=(4, 10))
    hoy = date.today()
    c_dia = ttk.Combobox(fila_fecha, values=[str(i) for i in range(1, 32)], width=5, state="readonly")
    c_dia.pack(side="left")
    c_dia.set(str(hoy.day))
    tk.Label(fila_fecha, text=" / ", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 12, "bold")).pack(side="left")
    meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
             "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    c_mes = ttk.Combobox(fila_fecha, values=meses, width=13, state="readonly")
    c_mes.pack(side="left")
    c_mes.set(meses[hoy.month - 1])
    tk.Label(fila_fecha, text=" / ", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 12, "bold")).pack(side="left")
    c_anio = ttk.Combobox(fila_fecha, values=[str(i) for i in range(2024, 2031)], width=7, state="readonly")
    c_anio.pack(side="left")
    c_anio.set(str(hoy.year))

    tk.Label(cuerpo, text="Motivo de la inasistencia:", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w")
    txt_motivo = tk.Text(cuerpo, height=4, font=(FUENTE_TEXTO, 11),
                         bg=COLOR_CAMPO, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO,
                         relief="solid", bd=1)
    txt_motivo.pack(fill="x", pady=(4, 8))
    txt_motivo.focus_set()

    foto = {"contenido": None, "nombre": None, "tipo": None}
    lbl_foto = tk.Label(cuerpo, text="Sin fotografía adjunta (opcional).", bg=COLOR_PANEL,
                        fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9, "italic"), wraplength=460)
    lbl_foto.pack(anchor="w", pady=(2, 0))
    tk.Label(
        cuerpo,
        text="Fotografía opcional: JPG, PNG o WEBP · máximo 5 MB · mínimo 150 × 150 px · hasta 24 MP.",
        bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9), wraplength=470, justify="left"
    ).pack(anchor="w", pady=(5, 2))
    crear_boton(
        cuerpo, "📎  Adjuntar fotografía", lambda: seleccionar_foto_justificante(ventana_form, lbl_foto, foto), COLOR_AZUL
    ).pack(anchor="w", pady=(3, 6))

    def guardar():
        motivo = txt_motivo.get("1.0", "end").strip()
        if not motivo:
            messagebox.showwarning("Justificante", "Escribe el motivo.", parent=ventana_form)
            return
        try:
            mes_num = meses.index(c_mes.get()) + 1
            fecha = date(int(c_anio.get()), mes_num, int(c_dia.get()))
        except Exception:
            messagebox.showwarning("Fecha", "Revisa la fecha.", parent=ventana_form)
            return

        guardado = ejecutar_sql(
            "INSERT INTO justificantes "
            "(id_alumno, fecha, motivo, Ruta_evidencia, evidencia_blob, nombre_evidencia, tipo_evidencia) "
            "VALUES (%s,%s,%s,NULL,%s,%s,%s)",
            (alumno["id_alumno"], fecha, motivo, foto["contenido"], foto["nombre"], foto["tipo"])
        )
        if guardado is None:
            return

        texto_foto = f" Fotografía adjunta: {foto['nombre']}." if foto["contenido"] else " Sin fotografía adjunta."
        notificar_director_desde_docente(
            "Normal",
            "Justificante",
            f"Justificante recibido · {alumno['nombre']}",
            f"Se registró un justificante para {alumno['nombre']} con fecha {fecha}. Motivo: {motivo}.{texto_foto}",
            id_grupo=alumno.get("id_grupo") or grupo_docente_id,
            id_alumno=alumno["id_alumno"],
            clave_evento=f"justificante_{guardado}"
        )
        ventana_form.destroy()
        recargar_vista_actual()
        messagebox.showinfo(
            "Justificante guardado",
            f"Justificante guardado para {alumno['nombre']}.\nFecha: {fecha}\nLa notificación fue enviada a Dirección."
        )

    fila_btn = tk.Frame(cuerpo, bg=COLOR_PANEL)
    fila_btn.pack(fill="x", pady=(10, 0))
    crear_boton(fila_btn, "✅  Guardar justificante", guardar, COLOR_VERDE).pack(side="left", padx=(0, 8))
    crear_boton(fila_btn, "Cancelar", ventana_form.destroy, COLOR_AZUL_OSCURO).pack(side="left")
    aplicar_tema_widgets(ventana_form)

def abrir_formulario_incidencia(alumno=None):
    if alumno is None:
        alumno = seleccionar_alumno_tabla()
    if not alumno:
        return
    ventana_form = tk.Toplevel(ventana)
    ventana_form.title("Registrar incidencia")
    ventana_form.geometry("500x350")
    ventana_form.configure(bg=COLOR_PANEL)
    ventana_form.transient(ventana)
    ventana_form.grab_set()

    tk.Label(ventana_form, text="Nueva incidencia", font=(FUENTE_TITULO, 19, "bold"),
             bg=COLOR_PANEL, fg=COLOR_AZUL).pack(pady=(18, 5))
    tk.Label(ventana_form, text=f"Alumno: {alumno['nombre']}", bg=COLOR_PANEL,
             fg=COLOR_TEXTO, font=(FUENTE_TEXTO, 11, "bold")).pack(pady=5)
    fila = tk.Frame(ventana_form, bg=COLOR_PANEL)
    fila.pack(fill="x", padx=25, pady=8)
    tk.Label(fila, text="Nivel:", bg=COLOR_PANEL, fg=COLOR_TEXTO).pack(side="left")
    nivel = tk.StringVar(value="Leve")
    ttk.Combobox(fila, textvariable=nivel, values=("Leve", "Medio", "Grave"),
                 state="readonly", width=15).pack(side="left", padx=10)
    tk.Label(ventana_form, text="Descripción:", bg=COLOR_PANEL, fg=COLOR_TEXTO).pack(anchor="w", padx=25)
    descripcion = tk.Text(ventana_form, height=5, width=52, font=(FUENTE_TEXTO, 10))
    descripcion.pack(padx=25, pady=5, fill="x")

    def guardar():
        texto = descripcion.get("1.0", "end").strip()
        if not texto:
            messagebox.showwarning("Incidencia", "Escribe la descripción de la incidencia.", parent=ventana_form)
            return
        quien = "Directivo" if str(rol_actual).lower() == "directivo" else "Profesor"
        ok = ejecutar_sql(
            "INSERT INTO reportes (id_alumno, fecha, nivel, descripcion, registrado_por) "
            "VALUES (%s,%s,%s,%s,%s)",
            (alumno["id_alumno"], date.today(), nivel.get(), texto, quien)
        )
        if ok is not None:
                        # ===== CARTA AUTOMATICA - NO CAMBIA LO ANTERIOR =====
            id_carta = verificar_y_generar_carta(alumno["id_alumno"], ok, nivel.get())
            if id_carta:
                if messagebox.askyesno("Carta Compromiso", "Se genero una Carta Compromiso para este alumno.\n¿Quieres abrirla para imprimirla ahora?", parent=ventana_form):
                    abrir_carta_compromiso(id_carta)
            nivel_aviso = nivel.get()
            titulo_aviso = f"Incidencia {nivel_aviso.lower()} · {alumno['nombre']}"
            notificar_director_desde_docente(
                nivel_aviso,
                "Incidencia",
                titulo_aviso,
                f"Se registró una incidencia para {alumno['nombre']}: {texto}",
                id_grupo=alumno.get("id_grupo") or grupo_docente_id,
                id_alumno=alumno["id_alumno"],
                clave_evento=f"incidencia_{ok}"
            )
            ventana_form.destroy()
            recargar_vista_actual()
            messagebox.showinfo("Incidencia", "La incidencia se registró correctamente.")

    fila_botones = tk.Frame(ventana_form, bg=COLOR_PANEL)
    fila_botones.pack(pady=12)
    crear_boton(fila_botones, "Guardar", guardar, COLOR_VERDE).pack(side="left", padx=5)
    crear_boton(fila_botones, "Cancelar", ventana_form.destroy, COLOR_AZUL_OSCURO).pack(side="left", padx=5)
    aplicar_tema_widgets(ventana_form)


def agregar_alumno():
    """Registra alumno, apellidos y datos de contacto de su padre o tutor."""
    id_grupo = id_grupo_actual()
    if id_grupo is None:
        messagebox.showerror("Grupo", "No se encontró el grupo para registrar al alumno.")
        return
    if str(rol_actual or "").lower() == "profesor" and id_grupo != grupo_docente_id:
        messagebox.showerror("Acceso restringido", "Solo puedes registrar alumnos en tu grupo asignado.")
        return
    nombre_grupo = grupo_actual if str(rol_actual or "").lower() == "directivo" else grupo_docente_nombre

    formulario = tk.Toplevel(ventana)
    formulario.title("Agregar alumno")
    formulario.geometry("560x690")
    formulario.minsize(520, 650)
    formulario.configure(bg=COLOR_PANEL)
    formulario.transient(ventana)
    formulario.grab_set()

    tk.Label(formulario, text="Registro de alumno", font=(FUENTE_TITULO, 21, "bold"),
             bg=COLOR_PANEL, fg=COLOR_AZUL).pack(pady=(18, 5))
    tk.Label(formulario, text=f"Grupo: {nombre_grupo}  |  Número de lista automático",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10, "bold")).pack(pady=(0, 10))

    campos = {}
    datos_formulario = (
        ("Nombre(s) del alumno", "nombre"),
        ("Primer apellido", "apellido1"),
        ("Segundo apellido", "apellido2"),
        ("Nombre del padre, madre o tutor", "nombre_tutor"),
        ("Número de teléfono del padre o tutor", "telefono_tutor")
    )
    for etiqueta, llave in datos_formulario:
        tk.Label(formulario, text=etiqueta, bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w", padx=38, pady=(9, 2))
        campo = tk.Entry(formulario, font=(FUENTE_TEXTO, 12), relief="solid", bd=1,
                         bg=COLOR_CAMPO, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
        campo.pack(fill="x", padx=38, ipady=6)
        campos[llave] = campo

    tk.Label(formulario, text="El teléfono debe contener entre 10 y 15 dígitos.",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w", padx=38, pady=(6, 0))
    error = tk.Label(formulario, text="", bg=COLOR_PANEL, fg=COLOR_ROJO,
                     font=(FUENTE_TEXTO, 10, "bold"))
    error.pack(pady=7)

    def guardar():
        nombre = campos["nombre"].get().strip()
        apellido1 = campos["apellido1"].get().strip()
        apellido2 = campos["apellido2"].get().strip()
        nombre_tutor = campos["nombre_tutor"].get().strip()
        telefono_tutor = campos["telefono_tutor"].get().strip()

        if not all((nombre, apellido1, apellido2, nombre_tutor, telefono_tutor)):
            error.config(text="Completa todos los datos del alumno y de su padre o tutor.")
            messagebox.showwarning(
                "Datos incompletos",
                "Se requiere nombre, los dos apellidos, nombre del padre o tutor y teléfono.",
                parent=formulario
            )
            return

        digitos_telefono = "".join(caracter for caracter in telefono_tutor if caracter.isdigit())
        if not (10 <= len(digitos_telefono) <= 15):
            error.config(text="El teléfono debe tener entre 10 y 15 dígitos.")
            messagebox.showwarning(
                "Teléfono no válido",
                "Escribe un número de teléfono con entre 10 y 15 dígitos.",
                parent=formulario
            )
            return

        apellido_completo = f"{apellido1} {apellido2}"
        duplicado = ejecutar_sql(
            "SELECT id_alumno FROM alumnos WHERE id_grupo=%s AND LOWER(nombre)=%s "
            "AND LOWER(apellido)=%s AND estado='Activo'",
            (id_grupo, nombre.lower(), apellido_completo.lower()), True
        )
        if duplicado:
            error.config(text="Ese alumno ya está registrado en este grupo.")
            return

        numero = ejecutar_sql(
            "SELECT COALESCE(MAX(numero_lista),0)+1 AS siguiente FROM alumnos WHERE id_grupo=%s",
            (id_grupo,), True
        )
        siguiente = int(numero[0]["siguiente"]) if numero else 1
        try:
            nuevo_id = ejecutar_sql(
                "INSERT INTO alumnos "
                "(matricula, numero_lista, nombre, apellido, nombre_tutor, telefono_tutor, id_grupo, fecha_ingreso, estado) "
                "VALUES (NULL,%s,%s,%s,%s,%s,%s,%s,'Activo')",
                (siguiente, nombre, apellido_completo, nombre_tutor, telefono_tutor, id_grupo, date.today())
            )
        except Exception as exc:
            messagebox.showerror("Registro", str(exc), parent=formulario)
            return

        if nuevo_id:
            ejecutar_sql(
                "INSERT INTO inscripciones (id_alumno, ciclo_escolar, fecha_inscripcion) VALUES (%s,%s,%s)",
                (nuevo_id, f"{date.today().year}-{date.today().year + 1}", date.today())
            )
            notificar_director_desde_docente(
                "Normal",
                "Alumno",
                f"Nuevo alumno registrado · {nombre}",
                f"Se agregó a {nombre} {apellido_completo} con el número de lista {siguiente}.",
                id_grupo=id_grupo,
                id_alumno=nuevo_id,
                clave_evento=f"nuevo_alumno_{nuevo_id}"
            )
            formulario.destroy()
            recargar_vista_actual()
            messagebox.showinfo(
                "Alumno registrado",
                f"{nombre} {apellido_completo} quedó registrado con el número {siguiente}."
            )

    botones = tk.Frame(formulario, bg=COLOR_PANEL)
    botones.pack(pady=10)
    crear_boton(botones, "Guardar alumno", guardar, COLOR_VERDE).pack(side="left", padx=5)
    crear_boton(botones, "Cancelar", formulario.destroy, COLOR_AZUL_OSCURO).pack(side="left", padx=5)
    aplicar_tema_widgets(formulario)



def importar_alumnos_csv():
    """Importa CSV; nombre_tutor y telefono_tutor son columnas opcionales."""
    ruta = filedialog.askopenfilename(
        title="Seleccionar lista de alumnos CSV",
        filetypes=[("Archivos CSV", "*.csv")]
    )
    if not ruta:
        return
    agregados = 0
    omitidos = 0
    try:
        with open(ruta, "r", encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            columnas = {c.strip().lower() for c in (lector.fieldnames or [])}
            necesarias = {"nombre", "apellido_paterno", "apellido_materno", "grupo"}
            if not necesarias.issubset(columnas):
                messagebox.showwarning(
                    "Formato CSV incorrecto",
                    "El archivo debe incluir: nombre, apellido_paterno, apellido_materno, grupo."
                )
                return
            for fila in lector:
                nombre = (fila.get("nombre") or "").strip()
                ap1 = (fila.get("apellido_paterno") or "").strip()
                ap2 = (fila.get("apellido_materno") or "").strip()
                grupo = (fila.get("grupo") or "").strip().upper()
                if not nombre or not ap1 or not ap2 or grupo not in grupos:
                    omitidos += 1
                    continue
                if str(rol_actual or "").lower() == "profesor" and grupo != grupo_docente_nombre:
                    omitidos += 1
                    continue
                id_grupo_rows = ejecutar_sql("SELECT id_grupo FROM grupos WHERE nombre=%s", (grupo,), True)
                if not id_grupo_rows:
                    omitidos += 1
                    continue
                id_grupo = id_grupo_rows[0]["id_grupo"]
                siguiente = ejecutar_sql(
                    "SELECT COALESCE(MAX(numero_lista),0)+1 AS siguiente FROM alumnos WHERE id_grupo=%s",
                    (id_grupo,), True
                )
                numero = int(siguiente[0]["siguiente"]) if siguiente else 1
                apellido = f"{ap1} {ap2}"
                nombre_tutor = (fila.get("nombre_tutor") or fila.get("padre_tutor") or "").strip()
                telefono_tutor = (fila.get("telefono_tutor") or fila.get("telefono") or "").strip()
                nuevo_id = ejecutar_sql(
                    "INSERT INTO alumnos "
                    "(matricula, numero_lista, nombre, apellido, nombre_tutor, telefono_tutor, id_grupo, fecha_ingreso, estado) "
                    "VALUES (NULL,%s,%s,%s,%s,%s,%s,%s,'Activo')",
                    (numero, nombre, apellido, nombre_tutor, telefono_tutor, id_grupo, date.today())
                )
                if nuevo_id:
                    ejecutar_sql(
                        "INSERT INTO inscripciones (id_alumno, ciclo_escolar, fecha_inscripcion) VALUES (%s,%s,%s)",
                        (nuevo_id, f"{date.today().year}-{date.today().year + 1}", date.today())
                    )
                    agregados += 1
                else:
                    omitidos += 1
        cargar_datos()
        if str(rol_actual or "").lower() == "directivo":
            mostrar_director(vista_actual)
        else:
            mostrar_profesor(vista_actual)
        messagebox.showinfo("Importación terminada", f"Alumnos agregados: {agregados}\nFilas omitidas: {omitidos}")
    except (OSError, csv.Error, UnicodeError) as error:
        messagebox.showerror("Error al importar", str(error))


def crear_cuenta_docente():
    """Vista para que solo el Director cree cuentas vinculadas a 1A-6A."""
    global vista_actual
    vista_actual = "Crear docente"
    if not es_director_autorizado():
        messagebox.showerror("Acceso restringido", "Solo el Director autorizado puede crear cuentas docentes.")
        mostrar_login()
        return
    if contar_docentes() >= 6:
        messagebox.showwarning("Límite alcanzado", "Ya existen seis cuentas docentes.")
        return

    opciones = (
        ("Inicio", lambda: mostrar_director("Inicio")),
        ("Alumnos", lambda: navegar_director("Alumnos")),
        ("Grupos y docentes", lambda: navegar_director("Docentes")),
        ("Reportes e incidencias", lambda: mostrar_director("Reportes")),
        ("Justificantes", lambda: navegar_director("Justificantes")),
        ("Exportar e importar reportes", exportar_reporte),
        ("Seguridad y cuentas", mostrar_cambiar_clave_director)
    )
    parent = construir_panel("DIRECTIVO", "Crear y asignar docente", opciones)
    disponibles = obtener_grupos_disponibles()
    if not disponibles:
        tk.Label(parent, text="No hay grupos disponibles. Cada grupo solo puede tener un docente asignado.",
                 bg=COLOR_FONDO, fg=COLOR_ROJO, font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w", pady=12)
        return

    tarjeta = tk.Frame(parent, bg=COLOR_PANEL, padx=25, pady=20)
    tarjeta.pack(fill="x", pady=8)
    tk.Label(tarjeta, text="Nueva cuenta docente", bg=COLOR_PANEL, fg=COLOR_AZUL,
             font=(FUENTE_TITULO, 17, "bold")).pack(anchor="w", pady=(0, 8))
    campos = {}
    for etiqueta, llave in (("Nombre(s)", "nombre"), ("Apellidos", "apellido"), ("Nombre de usuario", "usuario"),
                            ("Contraseña inicial", "clave"), ("Confirmar contraseña", "confirmar")):
        tk.Label(tarjeta, text=etiqueta, bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(3, 1))
        entry = tk.Entry(tarjeta, font=(FUENTE_TEXTO, 11), show="*" if llave in ("clave", "confirmar") else "")
        entry.pack(fill="x", ipady=3)
        campos[llave] = entry

    tk.Label(tarjeta, text="Grupo / año escolar (1A a 6A)", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(8, 2))
    grupo_var = tk.StringVar(value=disponibles[0]["nombre"])
    selector_grupo = ttk.Combobox(
        tarjeta, textvariable=grupo_var,
        values=[fila["nombre"] for fila in disponibles], state="readonly"
    )
    selector_grupo.pack(fill="x", ipady=2)
    aviso = tk.Label(tarjeta, text="", bg=COLOR_PANEL, fg=COLOR_ROJO,
                     font=(FUENTE_TEXTO, 10, "bold"))
    aviso.pack(anchor="w", pady=(5, 2))

    def validar_confirmacion(_evento=None):
        clave = campos["clave"].get()
        confirmar = campos["confirmar"].get()
        if confirmar and clave != confirmar:
            aviso.config(text="Las contraseñas no coinciden.", fg=COLOR_ROJO)
        elif confirmar and clave == confirmar:
            aviso.config(text="Las contraseñas coinciden.", fg=COLOR_VERDE)
        else:
            aviso.config(text="")
    campos["clave"].bind("<KeyRelease>", validar_confirmacion)
    campos["confirmar"].bind("<KeyRelease>", validar_confirmacion)

    def guardar():
        if not es_director_autorizado():
            messagebox.showerror("Acceso restringido", "La sesión no corresponde al Director autorizado.")
            return
        nombre = campos["nombre"].get().strip()
        apellido = campos["apellido"].get().strip()
        usuario = campos["usuario"].get().strip()
        clave = campos["clave"].get()
        confirmar = campos["confirmar"].get()
        grupo_seleccionado = grupo_var.get()
        if not all((nombre, apellido, usuario, clave, confirmar, grupo_seleccionado)):
            aviso.config(text="Completa todos los campos.", fg=COLOR_ROJO)
            messagebox.showwarning("Datos incompletos", "Completa todos los campos.")
            return
        if len(usuario) < 4:
            aviso.config(text="El usuario debe tener al menos 4 caracteres.", fg=COLOR_ROJO)
            return
        if len(clave) < 8:
            aviso.config(text="La contraseña debe tener al menos 8 caracteres.", fg=COLOR_ROJO)
            return
        if clave != confirmar:
            aviso.config(text="Las contraseñas no coinciden.", fg=COLOR_ROJO)
            messagebox.showwarning("Contraseña incorrecta", "La contraseña y su confirmación no coinciden.")
            return

        cursor = conexion.cursor()
        try:
            # Cierra una transacción de lectura previa antes de iniciar la escritura.
            if conexion.in_transaction:
                conexion.commit()
            conexion.start_transaction()
            cursor.execute(
                "SELECT id_director, limite_docentes FROM control_sistema WHERE id_control=1 FOR UPDATE"
            )
            control = cursor.fetchone()
            cursor.execute("SELECT id_director FROM directores WHERE id_usuario=%s", (usuario_actual_id,))
            director = cursor.fetchone()
            if not control or not director or control[0] != director[0]:
                conexion.rollback()
                messagebox.showerror("Acceso restringido", "No se pudo validar al Director.")
                return
            cursor.execute("SELECT COUNT(*) FROM docentes")
            cantidad = int(cursor.fetchone()[0])
            if cantidad >= int(control[1] or 6):
                conexion.rollback()
                messagebox.showwarning("Límite alcanzado", "Ya se registraron las seis cuentas docentes.")
                return
            cursor.execute("SELECT id_grupo FROM grupos WHERE nombre=%s", (grupo_seleccionado,))
            fila_grupo = cursor.fetchone()
            if not fila_grupo:
                conexion.rollback()
                messagebox.showerror("Grupo", "El grupo seleccionado no existe.")
                return
            id_grupo = fila_grupo[0]
            cursor.execute("SELECT id_docente FROM docentes WHERE id_grupo=%s FOR UPDATE", (id_grupo,))
            if cursor.fetchone():
                conexion.rollback()
                messagebox.showwarning("Grupo ocupado", "Ese grupo ya tiene un docente asignado.")
                mostrar_director("Docentes")
                return
            cursor.execute("SELECT id_usuario FROM usuarios WHERE usuario=%s", (usuario,))
            if cursor.fetchone():
                conexion.rollback()
                aviso.config(text="Ese nombre de usuario ya está ocupado.", fg=COLOR_ROJO)
                return
            cursor.execute(
                "INSERT INTO usuarios (usuario, contrasena, rol, estado) VALUES (%s,%s,'Profesor','Activo')",
                (usuario, crear_hash(clave))
            )
            id_usuario = cursor.lastrowid
            cursor.execute(
                "INSERT INTO docentes (id_usuario, nombre, apellido, id_grupo) VALUES (%s,%s,%s,%s)",
                (id_usuario, nombre, apellido, id_grupo)
            )
            conexion.commit()
            messagebox.showinfo(
                "Cuenta creada",
                f"Docente asignado a {grupo_seleccionado}.\n\nUsuario: {usuario}\nContraseña inicial: {clave}\n\n"
                "Entrega estas credenciales al profesor. La contraseña no se podrá consultar después."
            )
            cargar_datos()
            mostrar_director("Docentes")
        except Error as error:
            conexion.rollback()
            messagebox.showerror("Error al crear docente", str(error))
        finally:
            cursor.close()

    botones = tk.Frame(tarjeta, bg=COLOR_PANEL)
    botones.pack(fill="x", pady=(5, 4))
    crear_boton(botones, "Crear cuenta docente", guardar, COLOR_VERDE).pack(side="left", padx=(0, 8))
    crear_boton(botones, "Cancelar", lambda: mostrar_director("Docentes"), COLOR_AZUL_OSCURO).pack(side="left")

    tk.Label(
        tarjeta,
        text="Cada grupo puede tener un solo docente. El profesor quedará vinculado únicamente al grupo seleccionado.",
        bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9),
        wraplength=650, justify="left"
    ).pack(anchor="w", pady=(2, 0))


def mostrar_gestion_docentes():
    mostrar_director("Docentes")


def vista_lista_docentes():
    parent = area_contenido
    fila_acciones_docentes = tk.Frame(parent, bg=COLOR_FONDO)
    fila_acciones_docentes.pack(anchor="w", pady=(0, 10))
    crear_boton(fila_acciones_docentes, "Agregar docente y asignar grupo", crear_cuenta_docente, COLOR_VERDE).pack(side="left")
    crear_boton(fila_acciones_docentes, "Editar docente", lambda: editar_docente_seleccionado(tabla), COLOR_AZUL).pack(side="left", padx=(8, 0))
    tabla = crear_tabla(parent, ("Grupo", "Docente", "Usuario", "Estado", "Alumnos"), (90, 230, 170, 100, 90), 12)
    filas = ejecutar_sql(
        "SELECT g.id_grupo, g.nombre AS grupo, d.nombre, d.apellido, u.usuario, u.estado, "
        "(SELECT COUNT(*) FROM alumnos a WHERE a.id_grupo=g.id_grupo AND a.estado='Activo') AS alumnos "
        "FROM grupos g LEFT JOIN docentes d ON d.id_grupo=g.id_grupo "
        "LEFT JOIN usuarios u ON u.id_usuario=d.id_usuario ORDER BY g.nombre",
        obtener=True
    )
    for i, fila in enumerate(filas or []):
        nombre = " ".join(p for p in (fila["nombre"] or "", fila["apellido"] or "") if p).strip()
        tabla.insert("", "end", iid=str(fila["id_grupo"]), values=(
            fila["grupo"], nombre or "Sin docente asignado", fila["usuario"] or "—",
            fila["estado"] or "—", fila["alumnos"]
        ), tags=("par" if i % 2 == 0 else "impar",))

    tk.Label(parent, text="Cada grupo (1A a 6A) puede tener un solo docente asignado.",
             bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=5)

    pendientes = ejecutar_sql(
        "SELECT d.id_docente, d.nombre, d.apellido, u.usuario "
        "FROM docentes d INNER JOIN usuarios u ON u.id_usuario=d.id_usuario "
        "WHERE d.id_grupo IS NULL AND u.rol='Profesor' ORDER BY d.id_docente",
        obtener=True
    )
    if pendientes:
        tk.Label(parent, text="Cuentas de versiones anteriores sin grupo asignado:",
                 bg=COLOR_FONDO, fg=COLOR_DORADO, font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(12, 3))
        tabla_pendientes = crear_tabla(parent, ("Docente", "Usuario"), (250, 180), 4)
        for fila in pendientes:
            tabla_pendientes.insert("", "end", iid=str(fila["id_docente"]),
                                    values=(f"{fila['nombre']} {fila['apellido']}", fila["usuario"]))
        disponibles = obtener_grupos_disponibles()
        if disponibles:
            fila_asignar = tk.Frame(parent, bg=COLOR_FONDO)
            fila_asignar.pack(anchor="w", pady=6)
            tk.Label(fila_asignar, text="Asignar grupo:", bg=COLOR_FONDO, fg="white").pack(side="left")
            grupo_var = tk.StringVar(value=disponibles[0]["nombre"])
            ttk.Combobox(fila_asignar, textvariable=grupo_var,
                         values=[x["nombre"] for x in disponibles], state="readonly", width=10).pack(side="left", padx=7)
            def asignar():
                elegido = tabla_pendientes.selection()
                if not elegido:
                    messagebox.showwarning("Asignar grupo", "Selecciona una cuenta docente sin grupo.")
                    return
                grupo_rows = ejecutar_sql("SELECT id_grupo FROM grupos WHERE nombre=%s", (grupo_var.get(),), True)
                if not grupo_rows:
                    return
                docente_id = int(elegido[0])
                ok = ejecutar_sql("UPDATE docentes SET id_grupo=%s WHERE id_docente=%s AND id_grupo IS NULL",
                                  (grupo_rows[0]["id_grupo"], docente_id))
                if ok is not None:
                    messagebox.showinfo("Asignación", f"La cuenta quedó asignada a {grupo_var.get()}.")
                    cargar_datos()
                    mostrar_director("Docentes")
            crear_boton(fila_asignar, "Asignar al docente seleccionado", asignar, COLOR_VERDE).pack(side="left", padx=8)


def vista_tabla_alumnos(parent, mostrar_selector=True, solo_consulta=False):
    global tabla_alumnos_actual
    if mostrar_selector and str(rol_actual or "").lower() == "directivo":
        fila = tk.Frame(parent, bg=COLOR_FONDO)
        fila.pack(fill="x", pady=(0, 8))
        tk.Label(fila, text="Grupo:", bg=COLOR_FONDO, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 11, "bold")).pack(side="left", padx=(0, 8))
        variable = tk.StringVar(value=grupo_actual)
        selector = ttk.Combobox(fila, textvariable=variable, values=list(grupos.keys()),
                                state="readonly", width=12)
        selector.pack(side="left")
        def cambiar(_evento=None):
            global grupo_actual
            grupo_actual = variable.get()
            mostrar_director(vista_actual)
        selector.bind("<<ComboboxSelected>>", cambiar)
    else:
        tk.Label(parent, text=f"Grupo asignado: {grupo_docente_nombre or grupo_actual}",
                 bg=COLOR_FONDO, fg=COLOR_DORADO, font=(FUENTE_TEXTO, 12, "bold")).pack(anchor="w", pady=(0, 8))

    tk.Label(parent, text=f"Lista de alumnos · {date.today().strftime('%d/%m/%Y')}",
             bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10)).pack(anchor="w")

    if not solo_consulta:
        acciones = tk.Frame(parent, bg=COLOR_FONDO)
        acciones.pack(fill="x", pady=7)
        crear_boton(acciones, "Presente", lambda: guardar_asistencia_seleccionada("Presente"), COLOR_VERDE).pack(side="left", padx=3)
        crear_boton(acciones, "Retardo", lambda: guardar_asistencia_seleccionada("Retardo"), "#946200").pack(side="left", padx=3)
        crear_boton(acciones, "Falta", lambda: guardar_asistencia_seleccionada("Falta"), COLOR_ROJO).pack(side="left", padx=3)
        crear_boton(acciones, "Justificante", abrir_formulario_justificante, COLOR_AZUL_OSCURO).pack(side="left", padx=3)
        crear_boton(acciones, "Incidencia", abrir_formulario_incidencia, COLOR_AZUL).pack(side="left", padx=3)
        crear_boton(acciones, "Agregar alumno", agregar_alumno, COLOR_VERDE).pack(side="left", padx=3)
        if str(rol_actual or "").lower() == "directivo":
            crear_boton(acciones, "Importar CSV", importar_alumnos_csv, COLOR_AZUL_OSCURO).pack(side="left", padx=3)
            crear_boton(acciones, "Dar de baja", dar_de_baja_alumno_seleccionado, COLOR_ROJO).pack(side="left", padx=3)
            fila_carta = tk.Frame(parent, bg=COLOR_FONDO)
            fila_carta.pack(fill="x", pady=(0, 4))
            crear_boton(fila_carta, "📄 Generar carta compromiso", generar_carta_alumno_seleccionado, "#6A1B9A").pack(side="left", padx=3)

    tabla = crear_tabla(
        parent,
        ("No. lista", "Nombre completo", "Grupo", "Padre / tutor", "Teléfono", "Asistencia de hoy", "Docente responsable"),
        (75, 230, 70, 190, 125, 130, 190),
        15
    )
    tabla_alumnos_actual = tabla
    idg = id_grupo_actual()
    lista = obtener_alumnos()
    docente_map = nombre_docente_por_grupo()
    nombre_g = grupo_docente_nombre if str(rol_actual or "").lower() == "profesor" else grupo_actual
    if str(rol_actual or "").lower() == "directivo":
        nombre_g = grupo_actual
    for i, alumno in enumerate(lista):
        estado = alumno["asistencia"].get(str(date.today()), "Sin registrar")
        docente = docente_map.get(alumno.get("id_grupo"), {}).get("nombre", "Sin asignar")
        tag_estado = estado.lower() if estado.lower() in ("presente", "retardo", "falta") else ("par" if i % 2 == 0 else "impar")
        tabla.insert("", "end", iid=str(alumno["id_alumno"]), values=(
            alumno.get("numero_lista") or "—", alumno["nombre"], nombre_g,
            alumno.get("nombre_tutor") or "—", alumno.get("telefono_tutor") or "—",
            estado, docente
        ), tags=(tag_estado,))
    if not lista:
        tk.Label(parent, text="Todavía no hay alumnos registrados en este grupo.",
                 bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 11)).pack(anchor="w", pady=8)


def vista_inicio_director():
    """Panel inicial directivo: bienvenida y cuatro indicadores centrales."""
    global etiqueta_notificaciones_dashboard
    parent = area_contenido
    agregar_bienvenida(parent, "director")

    resumen = ejecutar_sql(
        "SELECT (SELECT COUNT(*) FROM alumnos WHERE estado='Activo') AS alumnos, "
        "(SELECT COUNT(*) FROM docentes) AS docentes",
        obtener=True
    )
    datos = resumen[0] if resumen else {"alumnos": 0, "docentes": 0}

    zona_centrada = tk.Frame(parent, bg=COLOR_FONDO)
    zona_centrada.pack(expand=True, pady=(12, 20))
    tarjetas = tk.Frame(zona_centrada, bg=COLOR_FONDO)
    tarjetas.pack(anchor="center")

    def crear_tarjeta(indice, titulo, valor, descripcion, accion=None):
        tarjeta = tk.Frame(
            tarjetas, bg=COLOR_TARJETA_INICIO, padx=22, pady=17,
            highlightbackground=COLOR_TARJETA_INICIO_BORDE, highlightthickness=1,
            width=285, height=125, cursor="hand2" if accion else "arrow"
        )
        tarjeta.grid(row=indice // 2, column=indice % 2, padx=10, pady=9, sticky="nsew")
        tarjeta.grid_propagate(False)
        tk.Label(tarjeta, text=titulo, bg=COLOR_TARJETA_INICIO, fg=COLOR_TARJETA_INICIO_TITULO,
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
        tk.Label(tarjeta, text=str(valor), bg=COLOR_TARJETA_INICIO, fg=COLOR_TARJETA_INICIO_VALOR,
                 font=(FUENTE_TITULO, 25, "bold")).pack(anchor="w", pady=(5, 1))
        tk.Label(tarjeta, text=descripcion, bg=COLOR_TARJETA_INICIO, fg=COLOR_TARJETA_INICIO_TITULO,
                 font=(FUENTE_TEXTO, 9)).pack(anchor="w")
        if accion:
            tarjeta.bind("<Button-1>", lambda _evento: accion())
            for hijo in tarjeta.winfo_children():
                hijo.bind("<Button-1>", lambda _evento: accion())
        return tarjeta

    crear_tarjeta(0, "Alumnos activos", datos["alumnos"], "Estudiantes registrados")
    crear_tarjeta(1, "Docentes registrados", f"{datos['docentes']} / 6", "Cuentas docentes creadas")
    crear_tarjeta(2, "Grupos escolares", 6, "Grupos de 1A a 6A")

    tarjeta_notificaciones = tk.Frame(
        tarjetas, bg=COLOR_TARJETA_INICIO, padx=22, pady=17,
        highlightbackground=COLOR_TARJETA_INICIO_BORDE, highlightthickness=1,
        width=285, height=125, cursor="hand2"
    )
    tarjeta_notificaciones.grid(row=1, column=1, padx=10, pady=9, sticky="nsew")
    tarjeta_notificaciones.grid_propagate(False)
    tk.Label(tarjeta_notificaciones, text="Notificaciones", bg=COLOR_TARJETA_INICIO,
             fg=COLOR_TARJETA_INICIO_TITULO, font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
    etiqueta_notificaciones_dashboard = tk.Label(
        tarjeta_notificaciones, text="0 nuevas", bg=COLOR_TARJETA_INICIO,
        fg=COLOR_TARJETA_INICIO_VALOR, font=(FUENTE_TITULO, 25, "bold"), cursor="hand2"
    )
    etiqueta_notificaciones_dashboard.pack(anchor="w", pady=(5, 1))
    tk.Label(tarjeta_notificaciones, text="Abrir centro de avisos", bg=COLOR_TARJETA_INICIO,
             fg=COLOR_TARJETA_INICIO_TITULO, font=(FUENTE_TEXTO, 9), cursor="hand2").pack(anchor="w")
    for widget in tarjeta_notificaciones.winfo_children() + [tarjeta_notificaciones]:
        widget.bind("<Button-1>", lambda _evento: navegar_director("Notificaciones"))

    actualizar_boton_notificaciones()



def vista_grupos_docentes():
    vista_lista_docentes()


def vista_reportes_director():
    global FILTRO_REPORTES
    parent = area_contenido

    # ===== ENCABEZADO =====
    tk.Label(parent, text="Reportes e incidencias escolares", bg=COLOR_FONDO,
             fg="white", font=(FUENTE_TITULO, 22, "bold")).pack(anchor="w", pady=(0, 10))

    # ===== TARJETA SUPERIOR: CARPETA + ESTADÍSTICAS =====
    top = tk.Frame(parent, bg="#FFFFFF", padx=16, pady=12)
    top.pack(fill="x", pady=(0, 12))
    tk.Label(top, text="📁  Carpeta de archivados", bg="#FFFFFF",
             fg="#0B2A4A", font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w")
    fila_carpeta = tk.Frame(top, bg="#FFFFFF")
    fila_carpeta.pack(fill="x", pady=(6, 0))
    entry_ruta = tk.Entry(fila_carpeta, font=(FUENTE_TEXTO, 10), bg="#F2F4F7", relief="flat", width=60)
    entry_ruta.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=6)
    entry_ruta.insert(0, CARPETA_EVIDENCIAS)
    # Ya no usamos elegir_carpeta_reportes aquí, esa es para reportes
    btn_carpeta = tk.Button(fila_carpeta, text="Cambiar carpeta", bg=COLOR_AZUL_OSCURO, fg="white",
                            font=(FUENTE_TEXTO, 10, "bold"), relief="flat", padx=16, pady=6,
                            cursor="hand2", command=cambiar_carpeta_evidencias)
    btn_carpeta.pack(side="left")
    tk.Label(top, text="Al dar Atendido, se crea un .txt en esa carpeta con todo el reporte + seguimiento.",
             bg="#FFFFFF", fg="#6B7A8F", font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(6, 0))

    # ===== FILTRO COMO PÍLDORAS =====
    fila_filtro = tk.Frame(parent, bg=COLOR_FONDO)
    fila_filtro.pack(fill="x", pady=(0, 12))
    tk.Label(fila_filtro, text="Mostrar:", bg=COLOR_FONDO, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 11, "bold")).pack(side="left", padx=(0, 10))

    def cambiar_filtro(nuevo):
        global FILTRO_REPORTES
        FILTRO_REPORTES = nuevo
        mostrar_director("Reportes")

    for texto, emoji in [("Pendiente", "🟡"), ("Atendido", "🟢"), ("Todos", "📋")]:
        activo = (FILTRO_REPORTES == texto)
        color = "#FFC107" if texto == "Pendiente" else "#28A745" if texto == "Atendido" else "#FFFFFF"
        bg = COLOR_AZUL if activo else COLOR_AZUL_OSCURO
        b = tk.Button(fila_filtro, text=f"{emoji}  {texto}", bg=bg, fg=color,
                      font=(FUENTE_TEXTO, 10, "bold"), relief="flat", padx=18, pady=7,
                      cursor="hand2", command=lambda t=texto: cambiar_filtro(t))
        b.pack(side="left", padx=4)

    # ===== BUSCAR DATOS =====
    filtro_sql = ""
    if FILTRO_REPORTES == "Pendiente":
        filtro_sql = " WHERE COALESCE(r.Estado,'Pendiente')='Pendiente' "
    elif FILTRO_REPORTES == "Atendido":
        filtro_sql = " WHERE r.Estado='Atendido' "

    filas = ejecutar_sql(
        "SELECT r.Id_reporte AS id_reporte, r.Fecha AS fecha, g.Nombre AS grupo, "
        "a.Numero_lista AS numero_lista, a.Nombre AS nombre, a.Apellido AS apellido, "
        "r.Nivel AS nivel, r.Descripcion AS descripcion, r.Registrado_por AS registrado_por, "
        "COALESCE(r.Estado,'Pendiente') AS estado, COALESCE(r.Seguimiento,'') AS seguimiento "
        "FROM reportes r INNER JOIN alumnos a ON a.Id_alumno=r.Id_alumno "
        "INNER JOIN grupos g ON g.Id_grupo=a.Id_grupo " + filtro_sql +
        "ORDER BY r.Fecha DESC, g.Nombre, a.Numero_lista",
        obtener=True
    )

    if not filas:
        vacio = tk.Frame(parent, bg="#FFFFFF", padx=20, pady=30)
        vacio.pack(fill="x")
        tk.Label(vacio, text="✨  No hay reportes en esta vista", bg="#FFFFFF",
                 fg="#0B2A4A", font=(FUENTE_TEXTO, 13, "bold")).pack()
        tk.Label(vacio, text="Cuando haya un reporte pendiente, aparecerá aquí como una tarjeta.",
                 bg="#FFFFFF", fg="#6B7A8F", font=(FUENTE_TEXTO, 10)).pack()
        return

    # ===== SCROLL PARA LAS TARJETAS =====
    canvas = tk.Canvas(parent, bg=COLOR_FONDO, highlightthickness=0)
    scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    contenedor = tk.Frame(canvas, bg=COLOR_FONDO)
    contenedor.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=contenedor, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    for fila in filas:
        crear_tarjeta_reporte(contenedor, fila)

    # Scroll con rueda del mouse
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

def generar_carta_compromiso(id_alumno, id_reporte, motivo_generacion, motivo_marcado):
    """Genera la Carta Compromiso en .txt y la deja lista para imprimir. No borra reportes."""
    filas = ejecutar_sql(
        "SELECT a.Nombre AS nombre, a.Apellido AS apellido, a.Numero_lista AS numero_lista, "
        "g.Nombre AS grupo, a.Nombre_tutor AS nombre_tutor FROM alumnos a INNER JOIN grupos g ON g.Id_grupo=a.Id_grupo "
        "WHERE a.Id_alumno=%s", (id_alumno,), True
    )
    if not filas:
        return None
    r = filas[0]
    alumno = f"{r['nombre']} {r['apellido']}"
    hoy = date.today()
    # Para no generar 2 cartas por el mismo reporte
    existe = ejecutar_sql(
        "SELECT id_carta FROM cartas_compromiso WHERE id_reporte=%s", (id_reporte,), True
    )
    if existe:
        return existe[0]["id_carta"]

    os.makedirs(CARPETA_REPORTES, exist_ok=True)
    nombre_limpio = "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in alumno).replace(" ", "_")
    nombre_archivo = f"Carta_Compromiso_{id_alumno}_{hoy}_{nombre_limpio}.txt"
    ruta = os.path.join(CARPETA_REPORTES, nombre_archivo)

    # Marcar la casilla que corresponde, igual que tu PDF
    marcas = {
        "Inasistencias frecuentes": "[ ]",
        "Retardos reiterados": "[ ]",
        "Incidencia de convivencia / conducta": "[ ]",
        "Situación de salud o seguimiento especial": "[ ]",
    }
    if motivo_marcado in marcas:
        marcas[motivo_marcado] = "[X]"

    contenido = (
        "CARTA COMPROMISO DE ACOMPANAMIENTO ESCOLAR\n"
        "Escuela Primaria Nezahualcoyotl - Seguimiento de Asistencia y Bienestar Escolar\n"
        f"Lugar y fecha: ___________________________  {hoy.strftime('%d/%m/%Y')}\n\n"
        f"Quien suscribe, C. ________________________________________, en mi caracter de madre / padre / tutor/a del alumno/a {alumno}, "
        f"cursante del ____ grado, grupo {r['grupo']}, reconozco haber sido informado(a) sobre la situacion detectada en el seguimiento escolar relacionada con:\n\n"
        f"{marcas['Inasistencias frecuentes']} Inasistencias frecuentes\n"
        f"{marcas['Retardos reiterados']} Retardos reiterados\n"
        f"{marcas['Incidencia de convivencia / conducta']} Incidencia de convivencia / conducta\n"
        f"{marcas['Situación de salud o seguimiento especial']} Situacion de salud o seguimiento especial\n\n"
        f"Motivo de generacion automatica: {motivo_generacion}\n\n"
        "Compromisos de la familia / tutor(a):\n"
        "1. Favorecer la puntualidad y asistencia regular del alumno/a, notificando oportunamente a la escuela cuando existan motivos de salud, traslado u otra eventualidad.\n"
        "2. Dar seguimiento en casa a las indicaciones, tareas o apoyos acordados con el docente para que el alumno/a no pierda continuidad en sus clases.\n"
        "3. Mantener comunicacion respetuosa y constante con el docente y, en su caso, con la direccion escolar.\n\n"
        "Compromisos de la escuela / seguimiento:\n"
        "1. Registrar y dar seguimiento oportuno a la asistencia y evolucion del alumno/a.\n"
        "2. Orientar a la familia sobre las medidas de apoyo academico o de atencion escolar que correspondan dentro de las posibilidades institucionales.\n\n"
        "Leido el presente documento y de comun acuerdo, firmamos de conformidad:\n\n\n"
        "_________________________________                 _____________________________________\n"
        "Nombre y firma de madre, padre o tutor/a               Nombre y firma del docente / autoridad escolar\n"
    )
    # Carta en PDF a partir de la plantilla precargada. Si no se puede, se usa el .txt de siempre.
    conteo_rep = contar_reportes_alumno(id_alumno)
    ruta_pdf = crear_pdf_carta_compromiso({
        "alumno": alumno, "tutor": r.get("nombre_tutor") or "", "grupo": r["grupo"], "fecha": hoy,
        "marcado": motivo_marcado, "motivo": motivo_generacion,
        "resumen": f"Reportes: {conteo_rep['leve']} leve(s), {conteo_rep['medio']} medio(s), {conteo_rep['grave']} grave(s)."
    }, os.path.splitext(ruta)[0] + "_" + time.strftime("%H%M%S") + ".pdf")
    try:
        if ruta_pdf:
            ruta = ruta_pdf
        else:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(contenido)
    except Exception as e:
        messagebox.showerror("Carta", f"No se pudo guardar la carta:\n{e}")
        return None

    id_carta = ejecutar_sql(
        "INSERT INTO cartas_compromiso (id_alumno, id_reporte, motivo_generacion, motivo_marcado, fecha_generacion, ruta_archivo) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (id_alumno, id_reporte, motivo_generacion, motivo_marcado, hoy, ruta)
    )
    return id_carta

def verificar_y_generar_carta(id_alumno, id_reporte, nivel):
    """Regla: 1 Grave = carta. 3 Leves/Medias acumuladas = carta. Se llama al guardar un reporte."""
    nivel_limpio = str(nivel).strip().lower()
    if "grave" in nivel_limpio:
        return generar_carta_compromiso(id_alumno, id_reporte, "1 incidencia Grave", "Incidencia de convivencia / conducta")

    # Contar Leves + Medias de ese alumno (sin contar la actual dos veces, ya está guardada)
    conteo = ejecutar_sql(
        "SELECT COUNT(*) AS total FROM reportes WHERE id_alumno=%s AND LOWER(nivel) IN ('leve','medio')",
        (id_alumno,), True
    )
    total = int(conteo[0]["total"]) if conteo else 0
    # Genera solo cuando llega a 3, 6, 9... para no repetir carta en cada reporte 4, 5, etc.
    if total > 0 and total % 3 == 0:
        return generar_carta_compromiso(id_alumno, id_reporte, f"{total} incidencias Leves/Medias acumuladas", "Incidencia de convivencia / conducta")
    return None

def abrir_carta_compromiso(id_carta):
    """Abre la carta para imprimirla (Bloc de notas / navegador)."""
    filas = ejecutar_sql("SELECT ruta_archivo FROM cartas_compromiso WHERE id_carta=%s", (id_carta,), True)
    if not filas or not filas[0]["ruta_archivo"] or not os.path.exists(filas[0]["ruta_archivo"]):
        messagebox.showwarning("Carta", "No se encontro el archivo de la carta.")
        return
    import webbrowser
    webbrowser.open(filas[0]["ruta_archivo"])

def crear_tarjeta_reporte(parent, r):
    """Una tarjeta bonita por reporte, con sus 3 botones en la misma tarjeta."""
    id_reporte = int(r['id_reporte'])
    alumno = f"{r['nombre']} {r['apellido']}"
    inicial = r['nombre'][0].upper() if r['nombre'] else "A"

    # Color según nivel
    nivel = str(r['nivel']).lower()
    if "grave" in nivel or "alto" in nivel:
        color_nivel, bg_nivel = "white", "#DC3545"
    elif "moderado" in nivel or "medio" in nivel:
        color_nivel, bg_nivel = "#3A2A00", "#FFC107"
    else:
        color_nivel, bg_nivel = "white", "#28A745"

    # Color según estado
    es_atendido = r['estado'] == 'Atendido'
    color_borde = "#28A745" if es_atendido else "#FFC107"

    card = tk.Frame(parent, bg="white", padx=16, pady=12, highlightthickness=3, highlightbackground=color_borde)
    card.pack(fill="x", pady=6, padx=2)

    # --- Fila 1: Avatar + Nombre + Fecha ---
    fila1 = tk.Frame(card, bg=COLOR_PANEL)
    fila1.pack(fill="x")
    avatar = tk.Label(fila1, text=inicial, bg="#0B2A4A", fg="white",
                      font=(FUENTE_TEXTO, 14, "bold"), width=3, height=1, padx=6, pady=4)
    avatar.pack(side="left", padx=(0, 12))
    info = tk.Frame(fila1, bg=COLOR_PANEL)
    info.pack(side="left", fill="x", expand=True)
    tk.Label(info, text=alumno, bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 13, "bold")).pack(anchor="w")
    tk.Label(info, text=f"Grupo {r['grupo']}  •  No. lista {r['numero_lista']}  •  {r['fecha']}  •  Por: {r['registrado_por']}",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w")
    # Badge de nivel
    tk.Label(fila1, text=f"  {r['nivel']}  ", bg=bg_nivel, fg=color_nivel,
             font=(FUENTE_TEXTO, 10, "bold"), padx=10, pady=4).pack(side="right")
    # Badge de estado
    txt_estado = "✅ ATENDIDO" if es_atendido else "🟡 PENDIENTE"
    tk.Label(fila1, text=txt_estado, bg="white", fg="#0B2A4A",
             font=(FUENTE_TEXTO, 9, "bold")).pack(side="right", padx=(0, 10))

    # --- Descripción ---
    tk.Label(card, text=r['descripcion'], bg="white", fg="#2B2B2B",
             font=(FUENTE_TEXTO, 11), wraplength=700, justify="left").pack(anchor="w", pady=(10, 2))

    # --- Seguimiento ---
    seg = r['seguimiento'].strip() if r['seguimiento'] else ""
    texto_seg = f"📝 Seguimiento: {seg.splitlines()[-1] if seg else 'Sin notas todavía.'}"
    tk.Label(card, text=texto_seg, bg="white", fg="#6B7A8F",
             font=(FUENTE_TEXTO, 9, "italic"), wraplength=700, justify="left").pack(anchor="w", pady=(2, 10))

    # --- BOTONES EN LA MISMA TARJETA ---
    fila_btn = tk.Frame(card, bg=COLOR_PANEL)
    fila_btn.pack(fill="x")

    def btn(texto, bg, comando):
        b = tk.Button(fila_btn, text=texto, bg=bg, fg="white",
                      font=(FUENTE_TEXTO, 10, "bold"), relief="flat",
                      padx=16, pady=7, cursor="hand2", command=comando)
        b.pack(side="left", padx=(0, 8))
        return b

    if not es_atendido:
        btn("✅  Atendido  •  Archivar", "#28A745", lambda: archivar_reporte_por_id(id_reporte))
    else:
        tk.Label(fila_btn, text="📄 Ya archivado en .txt", bg="white", fg="#28A745",
                 font=(FUENTE_TEXTO, 10, "bold")).pack(side="left", padx=(0, 8))

    btn("📝  Seguimiento", "#0B7AEA", lambda: abrir_seguimiento_por_id(id_reporte))
    btn("🗑️  Eliminar", "#DC3545", lambda: eliminar_reporte_por_id(id_reporte))
         # Si ya tiene carta, mostrar boton para imprimirla
    carta = ejecutar_sql("SELECT id_carta FROM cartas_compromiso WHERE id_reporte=%s ORDER BY id_carta DESC LIMIT 1", (id_reporte,), True)
    if carta:
        btn("📄  Carta Compromiso", "#6A1B9A", lambda: abrir_carta_compromiso(carta[0]["id_carta"]))

def archivar_reporte_por_id(id_reporte):
    filas = ejecutar_sql(
        "SELECT r.Fecha AS fecha, g.Nombre AS grupo, a.Numero_lista AS numero_lista, "
        "a.Nombre AS nombre, a.Apellido AS apellido, r.Nivel AS nivel, "
        "r.Descripcion AS descripcion, r.Registrado_por AS registrado_por, "
        "COALESCE(r.Seguimiento,'') AS seguimiento, COALESCE(r.Estado,'Pendiente') AS estado "
        "FROM reportes r INNER JOIN alumnos a ON a.Id_alumno=r.Id_alumno "
        "INNER JOIN grupos g ON g.Id_grupo=a.Id_grupo WHERE r.Id_reporte=%s",
        (id_reporte,), True
    )
    if not filas:
        return
    r = filas[0]
    if r['estado'] == 'Atendido':
        messagebox.showinfo("Atendido", "Este reporte ya está archivado.")
        return
    alumno = f"{r['nombre']} {r['apellido']}"
    os.makedirs(CARPETA_REPORTES, exist_ok=True)
    nombre_limpio = "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in alumno).replace(" ", "_")
    nombre_archivo = f"Reporte_{id_reporte}_{r['fecha']}_{nombre_limpio}.txt"
    ruta_completa = os.path.join(CARPETA_REPORTES, nombre_archivo)
    contenido = (
        "SAT NEZA HQX - REPORTE ARCHIVADO\n"
        "================================\n"
        f"ID: {id_reporte}\nFecha: {r['fecha']}\nArchivado: {date.today()}\n"
        f"Grupo: {r['grupo']}\nNo. Lista: {r['numero_lista']}\nAlumno: {alumno}\n"
        f"Nivel: {r['nivel']}\nRegistrado por: {r['registrado_por']}\nEstado: Atendido\n\n"
        f"Descripcion:\n{r['descripcion']}\n\nSeguimiento:\n{r['seguimiento'] or 'Sin notas.'}\n"
    )
    try:
        with open(ruta_completa, "w", encoding="utf-8") as f:
            f.write(contenido)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo guardar:\n{e}")
        return
    ejecutar_sql("UPDATE reportes SET Estado='Atendido' WHERE Id_reporte=%s", (id_reporte,))
    global FILTRO_REPORTES
    FILTRO_REPORTES = "Pendiente"
    messagebox.showinfo("Archivado", f"Guardado en:\n{nombre_archivo}\n\nCarpeta:\n{CARPETA_REPORTES}")
    recargar_vista_actual()

def eliminar_reporte_por_id(id_reporte):
    if not messagebox.askyesno("Eliminar", "¿Eliminar este reporte?\nNO se guardará, se borrará por completo."):
        return
    ejecutar_sql("DELETE FROM reportes WHERE Id_reporte=%s", (id_reporte,))
    messagebox.showinfo("Eliminado", "Reporte eliminado.")
    recargar_vista_actual()

def abrir_seguimiento_por_id(id_reporte):
    filas = ejecutar_sql(
        "SELECT a.Nombre AS nombre, a.Apellido AS apellido, r.Descripcion AS descripcion, "
        "COALESCE(r.Seguimiento,'') AS seguimiento "
        "FROM reportes r INNER JOIN alumnos a ON a.Id_alumno=r.Id_alumno WHERE r.Id_reporte=%s",
        (id_reporte,), True
    )
    if not filas:
        return
    r = filas[0]
    ventana_form = tk.Toplevel(ventana)
    ventana_form.title("Seguimiento")
    ventana_form.geometry("560x440")
    ventana_form.configure(bg="white")
    ventana_form.transient(ventana)
    ventana_form.grab_set()
    tk.Label(ventana_form, text="📝  Acciones de seguimiento", bg="white", fg="#0B2A4A",
             font=(FUENTE_TITULO, 18, "bold")).pack(pady=(15, 5))
    tk.Label(ventana_form, text=f"{r['nombre']} {r['apellido']}  •  {r['descripcion']}",
             bg="white", fg="#6B7A8F", font=(FUENTE_TEXTO, 10), wraplength=500).pack(padx=20)
    tk.Label(ventana_form, text="Historial:", bg="white", fg="#0B2A4A",
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", padx=20, pady=(15, 0))
    hist = tk.Text(ventana_form, height=6, font=(FUENTE_TEXTO, 10), bg="#F2F4F7", relief="flat")
    hist.pack(fill="x", padx=20, pady=5)
    hist.insert("1.0", r['seguimiento'] or "Sin notas todavía.")
    hist.configure(state="disabled")
    tk.Label(ventana_form, text="Nueva nota:", bg="white", fg="#0B2A4A",
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", padx=20)
    entrada = tk.Text(ventana_form, height=4, font=(FUENTE_TEXTO, 10))
    entrada.pack(fill="x", padx=20, pady=5)
    def guardar():
        nota = entrada.get("1.0", "end").strip()
        if not nota:
            return
        nuevo = (r['seguimiento'].strip() + f"\n[{date.today()}] {nota}") if r['seguimiento'].strip() else f"[{date.today()}] {nota}"
        ejecutar_sql("UPDATE reportes SET Seguimiento=%s WHERE Id_reporte=%s", (nuevo, id_reporte))
        ventana_form.destroy()
        messagebox.showinfo("Seguimiento", "Nota guardada.")
        recargar_vista_actual()
    tk.Button(ventana_form, text="Guardar nota", bg="#28A745", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=20, pady=8,
              cursor="hand2", command=guardar).pack(pady=10)
    aplicar_tema_widgets(ventana_form)

def dar_de_baja_alumno_seleccionado():
    alumno = seleccionar_alumno_tabla()
    if not alumno:
        return
    confirmar = messagebox.askyesno(
        "Confirmar baja",
        f"¿Deseas dar de baja a {alumno['nombre']}? Sus registros históricos se conservarán."
    )
    if not confirmar:
        return
    ok = ejecutar_sql("UPDATE alumnos SET estado='Baja' WHERE id_alumno=%s", (alumno["id_alumno"],))
    if ok is not None:
        recargar_vista_actual()
        messagebox.showinfo("Alumno", "El alumno quedó dado de baja; su historial se conservó.")

def vista_exportar_reporte_director():
    parent = area_contenido
    tk.Label(parent, text="Exportar reporte del grupo", bg=COLOR_FONDO,
             fg="white", font=(FUENTE_TITULO, 22, "bold")).pack(anchor="w", pady=(0, 10))
    top = tk.Frame(parent, bg="#FFFFFF", padx=16, pady=12)
    top.pack(fill="x", pady=(0, 12))
    tk.Label(top, text="Elige un grupo y exporta su reporte en Bloc de notas o PDF.",
             bg="#FFFFFF", fg="#6B7A8F", font=(FUENTE_TEXTO, 9)).pack(anchor="w")

    filas_grupos = ejecutar_sql("SELECT Id_grupo, Nombre FROM grupos ORDER BY Nombre", obtener=True)
    if not filas_grupos:
        messagebox.showerror("Error", "No hay grupos.")
        return
    grupo_var = tk.StringVar(value=filas_grupos[0]["Nombre"])
    grupo_ids = {f["Nombre"]: f["Id_grupo"] for f in filas_grupos}
    tk.Label(top, text="Grupo:", bg="#FFFFFF", fg="#0B2A4A",
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(12, 4))
    ttk.Combobox(top, textvariable=grupo_var, values=[f["Nombre"] for f in filas_grupos],
                 state="readonly", font=(FUENTE_TEXTO, 10), width=30).pack(anchor="w")

    def exportar():
        nombre_grupo = grupo_var.get()
        id_grupo = grupo_ids[nombre_grupo]

        # AQUÍ YA ES TXT O PDF, NO EXCEL
        ruta = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Bloc de notas", "*.txt"), ("PDF", "*.pdf")],
            initialfile=f"Reporte_{nombre_grupo}.txt",
            title="Guardar reporte del grupo"
        )
        if not ruta:
            return

        try:
            alumnos = ejecutar_sql(
                "SELECT Numero_lista, Matricula, Nombre, Apellido FROM alumnos WHERE Id_grupo=%s AND Estado='Activo' ORDER BY Numero_lista",
                (id_grupo,), obtener=True) or []
            justs = ejecutar_sql(
                "SELECT j.Id_justificante, a.Nombre, a.Apellido, j.Fecha, j.Motivo, j.Ruta_evidencia "
                "FROM justificantes j JOIN alumnos a ON j.Id_alumno=a.Id_alumno "
                "WHERE a.Id_grupo=%s ORDER BY j.Fecha DESC",
                (id_grupo,), obtener=True) or []
            asist = ejecutar_sql(
                "SELECT a.Nombre, a.Apellido, s.Fecha, s.Estado FROM asistencias s "
                "JOIN alumnos a ON s.Id_alumno=a.Id_alumno WHERE a.Id_grupo=%s ORDER BY s.Fecha DESC",
                (id_grupo,), obtener=True) or []

            # ===== TXT - BLOC DE NOTAS =====
            if ruta.endswith(".txt"):
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write("SAT NEZA HQX - REPORTE ESCOLAR\n")
                    f.write(f"Grupo: {nombre_grupo}\n")
                    f.write(f"Fecha de generación: {date.today()}\n")
                    f.write("=" * 55 + "\n\n")
                    f.write("ALUMNOS\n")
                    for al in alumnos:
                        f.write(f"{al['Numero_lista']} - {al['Nombre']} {al['Apellido']} - Matricula: {al['Matricula']}\n")
                    f.write("\nJUSTIFICANTES\n")
                    for j in justs:
                        f.write(f"- {j['Fecha']} | {j['Nombre']} {j['Apellido']} | {j['Motivo']} | Evidencia: {j['Ruta_evidencia'] or 'Sin evidencia'}\n")
                    f.write("\nASISTENCIAS\n")
                    for a in asist:
                        f.write(f"- {a['Fecha']} | {a['Nombre']} {a['Apellido']} | {a['Estado']}\n")

            # ===== PDF =====
            else:
                try:
                    from reportlab.lib.pagesizes import letter
                    from reportlab.pdfgen import canvas
                except ImportError:
                    messagebox.showerror("Falta librería", "Para PDF instala esto en tu terminal:\npip install reportlab\n\nPor mientras guarda en .txt")
                    return
                c = canvas.Canvas(ruta, pagesize=letter)
                x, y = 50, 750
                c.setFont("Helvetica-Bold", 14)
                c.drawString(x, y, "SAT NEZA HQX - REPORTE ESCOLAR"); y -= 20
                c.setFont("Helvetica", 11)
                c.drawString(x, y, f"Grupo: {nombre_grupo}  |  Fecha: {date.today()}"); y -= 25
                c.setFont("Helvetica-Bold", 12)
                c.drawString(x, y, "ALUMNOS"); y -= 18
                c.setFont("Helvetica", 10)
                for al in alumnos:
                    if y < 60:
                        c.showPage(); y = 750; c.setFont("Helvetica", 10)
                    c.drawString(x, y, f"{al['Numero_lista']} - {al['Nombre']} {al['Apellido']} - {al['Matricula']}"); y -= 15
                y -= 10
                c.setFont("Helvetica-Bold", 12); c.drawString(x, y, "JUSTIFICANTES"); y -= 18
                c.setFont("Helvetica", 10)
                for j in justs:
                    if y < 60:
                        c.showPage(); y = 750; c.setFont("Helvetica", 10)
                    c.drawString(x, y, f"{j['Fecha']} | {j['Nombre']} {j['Apellido']} | {j['Motivo'][:60]}"); y -= 15
                c.save()

            messagebox.showinfo("Listo", f"Reporte guardado en:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar:\n{e}")

    tk.Button(top, text="📥  Exportar reporte", bg="#0B7AEA", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=16, pady=8,
              command=exportar).pack(anchor="w", pady=(16, 0))

def mostrar_preview_importacion(ruta, lineas, titulo, on_confirmar):
    """Muestra lo que se va a importar antes de guardarlo.
    Si es .txt: lo muestra en una ventanita como Bloc de notas.
    Si es .pdf: lo abre en el navegador + muestra el texto extraído."""
    import webbrowser

    # Si es PDF, ábrelo en el navegador
    if ruta.lower().endswith(".pdf"):
        try:
            webbrowser.open(ruta)
        except:
            pass

    ventana_prev = tk.Toplevel(ventana)
    ventana_prev.title(f"Vista previa - {titulo}")
    ventana_prev.geometry("620x520")
    ventana_prev.configure(bg="white")
    ventana_prev.transient(ventana)
    ventana_prev.grab_set()

    tk.Label(ventana_prev, text=f"📄  Archivo: {os.path.basename(ruta)}",
             bg="white", fg="#0B2A4A", font=(FUENTE_TITULO, 15, "bold")).pack(anchor="w", padx=20, pady=(15, 2))
    if ruta.lower().endswith(".pdf"):
        tk.Label(ventana_prev, text="PDF abierto en tu navegador. Abajo ves el texto que se va a importar.",
                 bg="white", fg="#0B7AEA", font=(FUENTE_TEXTO, 10)).pack(anchor="w", padx=20, pady=(0, 8))
    else:
        tk.Label(ventana_prev, text="Contenido del Bloc de notas que vas a importar:",
                 bg="white", fg="#6B7A8F", font=(FUENTE_TEXTO, 10)).pack(anchor="w", padx=20, pady=(0, 8))

    txt = tk.Text(ventana_prev, font=("Consolas", 11), bg="#F2F4F7", relief="flat", wrap="word")
    txt.pack(fill="both", expand=True, padx=20, pady=5)
    txt.insert("1.0", "\n".join(lineas) if lineas else "(Archivo vacío)")
    txt.configure(state="disabled")

    fila = tk.Frame(ventana_prev, bg="white")
    fila.pack(fill="x", padx=20, pady=(5, 15))
    tk.Button(fila, text="✅  Confirmar importación", bg="#28A745", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=18, pady=8,
              cursor="hand2",
              command=lambda: (ventana_prev.destroy(), on_confirmar())).pack(side="left", padx=(0, 8))
    tk.Button(fila, text="❌  Cancelar", bg="#DC3545", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=18, pady=8,
              cursor="hand2", command=ventana_prev.destroy).pack(side="left")
    if ruta.lower().endswith(".pdf"):
        tk.Button(fila, text="🌐  Abrir PDF en navegador", bg="#0B7AEA", fg="white",
                  font=(FUENTE_TEXTO, 10, "bold"), relief="flat", padx=12, pady=8,
                  cursor="hand2", command=lambda: webbrowser.open(ruta)).pack(side="right")
    aplicar_tema_widgets(ventana_prev)

# ===== NUEVO: IMPORTAR REPORTES POR GRUPO - SOLO TXT O PDF =====
def vista_importar_reportes_grupo():
    parent = area_contenido
    tk.Label(parent, text="Importar reportes por grupo", bg=COLOR_FONDO,
             fg="white", font=(FUENTE_TITULO, 22, "bold")).pack(anchor="w", pady=(0, 10))
    top = tk.Frame(parent, bg="#FFFFFF", padx=16, pady=12)
    top.pack(fill="x", pady=(0, 12))
    tk.Label(top, text="Archivo .txt o .pdf con una línea por reporte:",
             bg="#FFFFFF", fg="#6B7A8F", font=(FUENTE_TEXTO, 9)).pack(anchor="w")
    tk.Label(top, text="1 | 2026-11-29 | Leve | No entregó tarea",
             bg="#FFFFFF", fg="#0B7AEA", font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(4, 0))
    tk.Label(top, text="Formato: numero_lista | fecha | nivel | descripcion",
             bg="#FFFFFF", fg="#6B7A8F", font=(FUENTE_TEXTO, 9)).pack(anchor="w")

    filas_grupos = ejecutar_sql("SELECT Id_grupo, Nombre FROM grupos ORDER BY Nombre", obtener=True)
    if not filas_grupos:
        return
    grupo_var = tk.StringVar(value=filas_grupos[0]["Nombre"])
    grupo_ids = {f["Nombre"]: f["Id_grupo"] for f in filas_grupos}
    ttk.Combobox(top, textvariable=grupo_var, values=[f["Nombre"] for f in filas_grupos],
                 state="readonly", font=(FUENTE_TEXTO, 10), width=30).pack(anchor="w", pady=(12, 0))

    def leer_archivo_txt_pdf(ruta):
        # Devuelve lista de líneas de texto, sea .txt o .pdf
        if ruta.lower().endswith(".pdf"):
            try:
                from PyPDF2 import PdfReader
            except ImportError:
                messagebox.showerror("Falta librería", "Para leer PDF instala:\npip install PyPDF2")
                return None
            texto = ""
            reader = PdfReader(ruta)
            for pagina in reader.pages:
                texto += (pagina.extract_text() or "") + "\n"
            return texto.splitlines()
        else:
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                return f.read().splitlines()

    def importar():
        id_grupo = grupo_ids[grupo_var.get()]
        ruta = filedialog.askopenfilename(title="Importar reportes", filetypes=[("Bloc de notas", "*.txt"), ("PDF", "*.pdf")])
        if not ruta:
            return
        lineas = leer_archivo_txt_pdf(ruta)
        if lineas is None:
            return

        def confirmar():
            agregados = 0; omitidos = 0
            for linea in lineas:
                linea = linea.strip()
                if not linea or linea.lower().startswith("numero"):
                    continue
                partes = [p.strip() for p in linea.split("|")]
                if len(partes) < 4:
                    omitidos += 1; continue
                try:
                    num = int(partes[0]); fecha = partes[1]; nivel = partes[2]; desc = partes[3]
                    al = ejecutar_sql("SELECT Id_alumno FROM alumnos WHERE Id_grupo=%s AND Numero_lista=%s AND Estado='Activo'",
                                      (id_grupo, num), obtener=True)
                    if not al:
                        omitidos += 1; continue
                    ok = ejecutar_sql("INSERT INTO reportes (Id_alumno, Fecha, Nivel, Descripcion, Registrado_por, Estado) VALUES (%s,%s,%s,%s,'Directivo','Pendiente')",
                                      (al[0]["Id_alumno"], fecha, nivel, desc))
                    if ok is not None: agregados += 1
                    else: omitidos += 1
                except:
                    omitidos += 1
            messagebox.showinfo("Importación", f"Reportes agregados: {agregados}\nOmitidos: {omitidos}")
            recargar_vista_actual()

        mostrar_preview_importacion(ruta, lineas, "Importar reportes por grupo", confirmar)

    tk.Button(top, text="📥  Importar reportes del grupo (.txt / .pdf)", bg="#28A745", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=16, pady=8,
              command=importar).pack(anchor="w", pady=(16, 0))

def preguntar_tipo_importacion():
    """Ventana propia: ¿Reportes o Justificantes?
    Devuelve 'reporte', 'justificante' o None si le das Cancelar."""
    resultado = {"tipo": None}

    ventana_preg = tk.Toplevel(ventana)
    ventana_preg.title("Importar")
    ventana_preg.geometry("420x200")
    ventana_preg.configure(bg="white")
    ventana_preg.transient(ventana)
    ventana_preg.grab_set()

    tk.Label(ventana_preg, text="¿Quieres importar Reportes / Justificantes?",
             bg="white", fg="#0B2A4A", font=(FUENTE_TITULO, 14, "bold"),
             wraplength=360, justify="center").pack(pady=(25, 5))
    tk.Label(ventana_preg, text="Elige qué tipo de archivo vas a importar:",
             bg="white", fg="#6B7A8F", font=(FUENTE_TEXTO, 10)).pack(pady=(0, 15))

    fila = tk.Frame(ventana_preg, bg="white")
    fila.pack()

    def elegir(tipo):
        resultado["tipo"] = tipo
        ventana_preg.destroy()

    tk.Button(fila, text="Reportes", bg="#0B7AEA", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=22, pady=8,
              cursor="hand2", command=lambda: elegir("reporte")).pack(side="left", padx=5)
    tk.Button(fila, text="Justificantes", bg="#28A745", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=22, pady=8,
              cursor="hand2", command=lambda: elegir("justificante")).pack(side="left", padx=5)
    tk.Button(fila, text="Cancelar", bg="#DC3545", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=18, pady=8,
              cursor="hand2", command=lambda: elegir(None)).pack(side="left", padx=5)
    aplicar_tema_widgets(ventana_preg)

    ventana.wait_window(ventana_preg)
    return resultado["tipo"]

# ===== NUEVO: EXPORTAR E IMPORTAR DE UN SOLO ALUMNO - SOLO TXT O PDF =====
def vista_reporte_un_alumno():
    parent = area_contenido
    tk.Label(parent, text="Reportes y justificantes de un alumno", bg=COLOR_FONDO,
             fg="white", font=(FUENTE_TITULO, 22, "bold")).pack(anchor="w", pady=(0, 10))
    top = tk.Frame(parent, bg="#FFFFFF", padx=16, pady=12)
    top.pack(fill="x", pady=(0, 12))

    filas_grupos = ejecutar_sql("SELECT Id_grupo, Nombre FROM grupos ORDER BY Nombre", obtener=True)
    grupo_var = tk.StringVar(value=filas_grupos[0]["Nombre"] if filas_grupos else "")
    grupo_ids = {f["Nombre"]: f["Id_grupo"] for f in (filas_grupos or [])}
    tk.Label(top, text="Grupo:", bg="#FFFFFF", fg="#0B2A4A", font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
    combo_grupo = ttk.Combobox(top, textvariable=grupo_var, values=[f["Nombre"] for f in (filas_grupos or [])],
                               state="readonly", width=30)
    combo_grupo.pack(anchor="w", pady=(4, 8))
    tk.Label(top, text="Alumno:", bg="#FFFFFF", fg="#0B2A4A", font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
    alumno_var = tk.StringVar()
    combo_alumno = ttk.Combobox(top, textvariable=alumno_var, state="readonly", width=45)
    combo_alumno.pack(anchor="w", pady=(4, 0))
    alumnos_map = {}

    def cargar_alumnos(_e=None):
        id_grupo = grupo_ids.get(grupo_var.get())
        if not id_grupo: return
        filas = ejecutar_sql("SELECT Id_alumno, Numero_lista, Nombre, Apellido FROM alumnos WHERE Id_grupo=%s AND Estado='Activo' ORDER BY Numero_lista",
                              (id_grupo,), obtener=True) or []
        alumnos_map.clear(); valores = []
        for a in filas:
            nombre = f"{a['Numero_lista']} - {a['Nombre']} {a['Apellido']}"
            valores.append(nombre); alumnos_map[nombre] = a["Id_alumno"]
        combo_alumno.config(values=valores)
        if valores: alumno_var.set(valores[0])
    combo_grupo.bind("<<ComboboxSelected>>", cargar_alumnos)
    cargar_alumnos()

    def leer_archivo_txt_pdf(ruta):
        if ruta.lower().endswith(".pdf"):
            try:
                from PyPDF2 import PdfReader
            except ImportError:
                messagebox.showerror("Falta librería", "Para leer PDF instala:\npip install PyPDF2")
                return None
            texto = ""
            reader = PdfReader(ruta)
            for pagina in reader.pages:
                texto += (pagina.extract_text() or "") + "\n"
            return texto.splitlines()
        else:
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                return f.read().splitlines()

    def get_alumno():
        nombre = alumno_var.get()
        if not nombre or nombre not in alumnos_map:
            messagebox.showwarning("Aviso", "Elige un alumno.")
            return None, nombre
        return alumnos_map[nombre], nombre

    def exportar_alumno():
        id_alumno, nombre = get_alumno()
        if not id_alumno: return
        ruta = filedialog.asksaveasfilename(defaultextension=".txt",
            filetypes=[("Bloc de notas", "*.txt"), ("PDF", "*.pdf")],
            initialfile=f"Reporte_{nombre.replace(' ', '_')}.txt", title="Guardar reporte del alumno")
        if not ruta: return
        reps = ejecutar_sql("SELECT Fecha, Nivel, Descripcion, Registrado_por, Estado, Seguimiento FROM reportes WHERE Id_alumno=%s ORDER BY Fecha DESC",
                            (id_alumno,), obtener=True) or []
        justs = ejecutar_sql("SELECT Fecha, Motivo, Ruta_evidencia FROM justificantes WHERE Id_alumno=%s ORDER BY Fecha DESC",
                             (id_alumno,), obtener=True) or []
        if ruta.endswith(".txt"):
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(f"SAT NEZA HQX - REPORTE DE UN ALUMNO\nAlumno: {nombre}\nGrupo: {grupo_var.get()}\nFecha: {date.today()}\n{'='*55}\n\n")
                f.write("REPORTES / INCIDENCIAS\n")
                for r in reps: f.write(f"- {r['Fecha']} | {r['Nivel']} | {r['Descripcion']} | {r['Estado']}\n")
                f.write("\nJUSTIFICANTES\n")
                for j in justs: f.write(f"- {j['Fecha']} | {j['Motivo']} | Evidencia: {j['Ruta_evidencia'] or 'Sin evidencia'}\n")
        else:
            try:
                from reportlab.lib.pagesizes import letter
                from reportlab.pdfgen import canvas
            except ImportError:
                messagebox.showerror("Falta librería", "Instala: pip install reportlab")
                return
            c = canvas.Canvas(ruta, pagesize=letter)
            x, y = 50, 750
            c.setFont("Helvetica-Bold", 13); c.drawString(x, y, f"Reporte de: {nombre}"); y -= 25
            c.setFont("Helvetica", 11); c.drawString(x, y, f"Grupo: {grupo_var.get()} | {date.today()}"); y -= 25
            c.setFont("Helvetica-Bold", 11); c.drawString(x, y, "REPORTES"); y -= 18
            c.setFont("Helvetica", 10)
            for r in reps:
                if y < 60: c.showPage(); y = 750
                c.drawString(x, y, f"{r['Fecha']} | {r['Nivel']} | {str(r['Descripcion'])[:70]}"); y -= 15
            y -= 10; c.setFont("Helvetica-Bold", 11); c.drawString(x, y, "JUSTIFICANTES"); y -= 18
            c.setFont("Helvetica", 10)
            for j in justs:
                if y < 60: c.showPage(); y = 750
                c.drawString(x, y, f"{j['Fecha']} | {str(j['Motivo'])[:70]}"); y -= 15
            c.save()
        messagebox.showinfo("Listo", f"Guardado en:\n{ruta}")

    def importar_alumno():
        id_alumno, nombre = get_alumno()
        if not id_alumno: return
        tipo = preguntar_tipo_importacion()
        if tipo is None:
            return
        es_reporte = (tipo == "reporte")
        ruta = filedialog.askopenfilename(title="Importar", filetypes=[("Bloc de notas", "*.txt"), ("PDF", "*.pdf")])
        if not ruta: return
        lineas = leer_archivo_txt_pdf(ruta)
        if lineas is None: return

        def confirmar():
            agregados = 0; omitidos = 0
            for linea in lineas:
                linea = linea.strip()
                if not linea: continue
                partes = [p.strip() for p in linea.split("|")]
                try:
                    if es_reporte:
                        if len(partes) < 3: omitidos += 1; continue
                        fecha, nivel, desc = partes[0], partes[1], partes[2]
                        if not desc: omitidos += 1; continue
                        ok = ejecutar_sql("INSERT INTO reportes (Id_alumno, Fecha, Nivel, Descripcion, Registrado_por, Estado) VALUES (%s,%s,%s,%s,'Directivo','Pendiente')",
                                          (id_alumno, fecha, nivel, desc))
                    else:
                        if len(partes) < 2: omitidos += 1; continue
                        fecha, motivo = partes[0], partes[1]
                        if not motivo: omitidos += 1; continue
                        ok = ejecutar_sql("INSERT INTO justificantes (Id_alumno, Fecha, Motivo) VALUES (%s,%s,%s)",
                                          (id_alumno, fecha, motivo))
                    if ok is not None: agregados += 1
                    else: omitidos += 1
                except: omitidos += 1
            messagebox.showinfo("Importación", f"Agregados para {nombre}: {agregados}\nOmitidos: {omitidos}")
            recargar_vista_actual()

        titulo_prev = "Importar reporte de un alumno" if es_reporte else "Importar justificante de un alumno"
        mostrar_preview_importacion(ruta, lineas, titulo_prev, confirmar)

    fila_btn = tk.Frame(top, bg="#FFFFFF")
    fila_btn.pack(anchor="w", pady=(16, 0))
    tk.Button(fila_btn, text="📤  Exportar este alumno (.txt / .pdf)", bg="#0B7AEA", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=14, pady=8, command=exportar_alumno).pack(side="left", padx=(0, 8))
    tk.Button(fila_btn, text="📥  Importar para este alumno (.txt / .pdf)", bg="#28A745", fg="white",
              font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=14, pady=8, command=importar_alumno).pack(side="left")
    tk.Label(top, text="Para importar reportes de un alumno, el .txt debe ser:\n2026-11-29 | Leve | No entregó tarea\nPara justificantes:\n2026-11-28 | Enfermedad",
             bg="#FFFFFF", fg="#6B7A8F", font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(10, 0))

def vista_importar_exportar_archivos():
    parent = area_contenido

    tk.Label(parent, text="Importar o exportar archivos", bg=COLOR_FONDO,
             fg="white", font=(FUENTE_TITULO, 22, "bold")).pack(anchor="w", pady=(0, 4))
    tk.Label(parent, text="Solo se usan Bloc de notas (.txt) y PDF (.pdf). No se usa CSV ni Excel.",
             bg=COLOR_FONDO, fg=COLOR_DORADO, font=(FUENTE_TEXTO, 11)).pack(anchor="w", pady=(0, 10))

    # ===== SCROLL PARA QUE NO SE CORTE LA 3 =====
    canvas = tk.Canvas(parent, bg=COLOR_FONDO, highlightthickness=0)
    scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    contenedor = tk.Frame(canvas, bg=COLOR_FONDO)
    contenedor.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=contenedor, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def tarjeta(titulo, descripcion, archivo_perm, boton_texto, color, comando):
        card = tk.Frame(contenedor, bg="white", padx=18, pady=14, highlightthickness=1, highlightbackground="#D5DFEA")
        card.pack(fill="x", pady=6)
        tk.Label(card, text=titulo, bg="white", fg=COLOR_AZUL,
                 font=(FUENTE_TITULO, 16, "bold")).pack(anchor="w")
        tk.Label(card, text=descripcion, bg="white", fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 10), wraplength=750, justify="left").pack(anchor="w", pady=(4, 6))
        tk.Label(card, text=f"Archivos permitidos: {archivo_perm}", bg="white", fg="#0B7AEA",
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(0, 10))
        tk.Button(card, text=boton_texto, bg=color, fg="white",
                  font=(FUENTE_TEXTO, 11, "bold"), relief="flat", padx=16, pady=8,
                  cursor="hand2", command=comando).pack(anchor="w")

    tarjeta(
        "1. Exportar reporte del grupo",
        "Exporta todos los alumnos de un grupo con sus reportes, justificantes y asistencias.",
        "Solo para EXPORTAR: .txt (Bloc de notas) y .pdf",
        "📤  Ir a Exportar reporte del grupo",
        "#0B7AEA",
        lambda: mostrar_director("Exportar reporte del grupo")
    )

    tarjeta(
        "2. Importar reportes por grupo",
        "Importa muchos reportes a la vez para un grupo. Cada línea del archivo es un reporte.\nFormato en el archivo:  numero_lista | fecha | nivel | descripcion\nEjemplo:  1 | 2026-11-29 | Leve | No entregó tarea",
        "Solo para IMPORTAR: .txt (Bloc de notas) y .pdf",
        "📥  Ir a Importar reportes por grupo",
        "#28A745",
        lambda: mostrar_director("Importar reportes")
    )

    tarjeta(
        "3. Un alumno - Exportar e importar",
        "Elige un grupo, luego un alumno.\n• Exportar: guarda sus reportes y justificantes en un solo archivo.\n• Importar: agrega reportes o justificantes solo a ese alumno.\nPara importar reportes:  fecha | nivel | descripcion\nPara importar justificantes:  fecha | motivo",
        "Para EXPORTAR e IMPORTAR: .txt (Bloc de notas) y .pdf",
        "👤  Ir a Un alumno",
        "#946200",
        lambda: mostrar_director("Un alumno")
    )

def navegar_director(vista):
    """Evita reconstruir y parpadear la pantalla si ya estamos en esa sección."""
    if vista == vista_actual and area_contenido is not None:
        try:
            if area_contenido.winfo_exists():
                return
        except tk.TclError:
            pass
    mostrar_director(vista)


def navegar_profesor(vista):
    """Evita reconstruir y parpadear la pantalla si ya estamos en esa sección."""
    if vista == vista_actual and area_contenido is not None:
        try:
            if area_contenido.winfo_exists():
                return
        except tk.TclError:
            pass
    mostrar_profesor(vista)


def mostrar_director(vista="Inicio"):
    global vista_actual, lista_director
    if not es_director_autorizado():
        messagebox.showerror("Acceso restringido", "Solo el Director autorizado puede entrar a esta sección.")
        mostrar_login()
        return
    vista_actual = vista
    # Conserva la pantalla de seguridad al alternar entre tema claro y oscuro.
    if vista == "Seguridad":
        mostrar_cambiar_clave_director()
        return
    opciones = (
        ("Inicio", lambda: navegar_director("Inicio")),
        ("Alumnos", lambda: navegar_director("Alumnos")),
        ("Grupos y docentes", lambda: navegar_director("Docentes")),
        ("Notificaciones", lambda: navegar_director("Notificaciones")),
        ("Reportes e incidencias", lambda: navegar_director("Reportes e incidencias")),
        ("Justificantes", lambda: navegar_director("Justificantes")),
        ("Calendario", lambda: navegar_director("Calendario")),
        ("Seguridad y cuentas", mostrar_cambiar_clave_director),
        ("Importar o exportar archivos", lambda: navegar_director("Importar o exportar")),
    )
    titulos = {
        "Inicio": "Panel general",
        "Alumnos": "Alumnos y control de asistencia",
        "Docentes": "Grupos y docentes asignados",
        "Notificaciones": "Centro de notificaciones",
        "Reportes": "Reportes e incidencias escolares",
        "Calendario": "Calendario escolar"
    }
    construir_panel("DIRECTIVO", titulos.get(vista, "Panel de control"), opciones)
    if vista in ("Inicio", "Alumnos"):
        vista_tabla_alumnos(area_contenido, True) if vista == "Alumnos" else vista_inicio_director()
    elif vista == "Docentes":
        vista_grupos_docentes()
    elif vista == "Notificaciones":
        vista_notificaciones_director()
    elif vista == "Reportes":
        vista_reportes_director()
    elif vista == "Justificantes":
        vista_justificantes_director()   
    elif vista == "Calendario":
        vista_calendario_director()
    elif vista == "Reportes e incidencias":
        vista_reportes_director() 
    elif vista == "Exportar reporte del grupo":
        vista_exportar_reporte_director()    
    elif vista == "Importar reportes":
        vista_importar_reportes_grupo()
    elif vista == "Un alumno":
        vista_reporte_un_alumno()    
    elif vista == "Importar o exportar":
        vista_importar_exportar_archivos()    
    else:
        vista_tabla_alumnos(area_contenido, True)
    aplicar_tema_widgets(ventana)


def mostrar_profesor(vista="Inicio"):
    global vista_actual, grupo_actual
    if not grupo_docente_id or not grupo_docente_nombre:
        messagebox.showerror("Grupo no asignado", "Esta cuenta docente no tiene un grupo asignado. Contacta al Director.")
        mostrar_login()
        return
    grupo_actual = grupo_docente_nombre
    vista_actual = vista
    opciones = (
        ("Mi grupo", lambda: navegar_profesor("Inicio")),
        ("Asistencias", lambda: navegar_profesor("Asistencias")),
        ("Justificantes", lambda: navegar_profesor("Justificantes")),
        ("Calificaciones", lambda: navegar_profesor("Calificaciones")),
        ("Incidencias", lambda: navegar_profesor("Incidencias"))
    )
    titulos = {
        "Inicio": f"Grupo {grupo_docente_nombre} · Lista de alumnos",
        "Asistencias": f"Asistencia de {grupo_docente_nombre}",
        "Justificantes": "Justificantes del grupo",
        "Calificaciones": "Calificaciones del grupo",
        "Incidencias": "Incidencias y conducta"
    }
    construir_panel("DOCENTE", titulos.get(vista, "Panel docente"), opciones)
    if vista == "Inicio":
        vista_tabla_alumnos(area_contenido, False, solo_consulta=True)
    elif vista == "Asistencias":
        vista_tabla_alumnos(area_contenido, False)
    elif vista == "Justificantes":
        vista_justificantes_tabla()
    elif vista == "Calificaciones":
        vista_calificaciones_tabla()
    elif vista == "Incidencias":
        vista_incidencias_docente()
    else:
        vista_tabla_alumnos(area_contenido, False)
    aplicar_tema_widgets(ventana)


# ===== JUSTIFICANTES COMO REPORTES =====
FILTRO_JUSTIFICANTES = "Todos"

def vista_justificantes_tabla():
    """Muestra el formulario y el historial en dos paneles del mismo tamaño."""
    parent = area_contenido
    global FILTRO_JUSTIFICANTES

    # Carpeta de archivos: se conserva la configuración que ya utilizaba el sistema.
    top = tk.Frame(parent, bg=COLOR_PANEL, padx=16, pady=10,
                   highlightbackground=COLOR_BORDE, highlightthickness=1)
    top.pack(fill="x", pady=(0, 10))

    tk.Label(
        top, text="📁  Carpeta de archivos archivados",
        bg=COLOR_PANEL, fg=COLOR_TEXTO,
        font=(FUENTE_TEXTO, 10, "bold")
    ).pack(anchor="w")

    fila_carpeta = tk.Frame(top, bg=COLOR_PANEL)
    fila_carpeta.pack(fill="x", pady=(5, 0))

    entry_ruta = tk.Entry(
        fila_carpeta, font=(FUENTE_TEXTO, 9), bg=COLOR_CAMPO,
        fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO,
        relief="flat", width=55
    )
    entry_ruta.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=5)
    entry_ruta.insert(0, CARPETA_REPORTES)

    tk.Button(
        fila_carpeta, text="Cambiar carpeta",
        bg=COLOR_AZUL_OSCURO, fg="white",
        font=(FUENTE_TEXTO, 9, "bold"), relief="flat",
        padx=13, pady=5, cursor="hand2",
        command=lambda: elegir_carpeta_reportes(entry_ruta)
    ).pack(side="left")

    tk.Label(
        top,
        text="Las fotografías se guardan en MySQL y se notifican a Dirección.",
        bg=COLOR_PANEL, fg=COLOR_SUAVE,
        font=(FUENTE_TEXTO, 8)
    ).pack(anchor="w", pady=(5, 0))

    # Filtros.
    fila_filtro = tk.Frame(parent, bg=COLOR_FONDO)
    fila_filtro.pack(fill="x", pady=(0, 9))

    tk.Label(
        fila_filtro, text="Mostrar:",
        bg=COLOR_FONDO, fg=COLOR_TEXTO,
        font=(FUENTE_TEXTO, 10, "bold")
    ).pack(side="left", padx=(0, 8))

    def cambiar_filtro(nuevo):
        global FILTRO_JUSTIFICANTES
        if nuevo == FILTRO_JUSTIFICANTES:
            return
        FILTRO_JUSTIFICANTES = nuevo
        mostrar_profesor("Justificantes")

    for texto, emoji in [("Todos", "📋"), ("Con evidencia", "📎"), ("Sin evidencia", "📄")]:
        activo = FILTRO_JUSTIFICANTES == texto
        color_fondo = COLOR_AZUL if activo else COLOR_AZUL_OSCURO
        tk.Button(
            fila_filtro, text=f"{emoji}  {texto}",
            bg=color_fondo, fg="white",
            activebackground=COLOR_AZUL, activeforeground="white",
            font=(FUENTE_TEXTO, 9, "bold"), relief="flat",
            padx=12, pady=5, cursor="hand2",
            command=lambda t=texto: cambiar_filtro(t)
        ).pack(side="left", padx=3)

    # Consultar justificantes del grupo docente.
    filtro_sql = ""
    if FILTRO_JUSTIFICANTES == "Con evidencia":
        filtro_sql = (
            " AND ((j.Ruta_evidencia IS NOT NULL AND j.Ruta_evidencia != '') "
            "OR j.evidencia_blob IS NOT NULL) "
        )
    elif FILTRO_JUSTIFICANTES == "Sin evidencia":
        filtro_sql = (
            " AND ((j.Ruta_evidencia IS NULL OR j.Ruta_evidencia = '') "
            "AND j.evidencia_blob IS NULL) "
        )

    filas = ejecutar_sql(
        "SELECT j.Id_justificante AS id_justificante, j.Fecha AS fecha, "
        "j.Motivo AS motivo, j.Ruta_evidencia AS ruta_evidencia, "
        "j.nombre_evidencia AS nombre_evidencia, "
        "(j.evidencia_blob IS NOT NULL) AS tiene_evidencia_blob, "
        "a.Numero_lista AS numero_lista, a.Nombre AS nombre, "
        "a.Apellido AS apellido, g.Nombre AS grupo "
        "FROM justificantes j "
        "INNER JOIN alumnos a ON a.Id_alumno=j.Id_alumno "
        "INNER JOIN grupos g ON g.Id_grupo=a.Id_grupo "
        "WHERE g.Nombre=%s " + filtro_sql +
        "ORDER BY j.Fecha DESC, j.Id_justificante DESC",
        (grupo_docente_nombre or grupo_actual,), True
    ) or []

    # Dos columnas iguales: mismo ancho y misma altura para ambos paneles.
    zona_paneles = tk.Frame(parent, bg=COLOR_FONDO)
    zona_paneles.pack(fill="both", expand=True)

    zona_paneles.grid_columnconfigure(0, weight=1, uniform="paneles_justificantes")
    zona_paneles.grid_columnconfigure(1, weight=1, uniform="paneles_justificantes")
    zona_paneles.grid_rowconfigure(0, weight=1)

    panel_nuevo = tk.Frame(
        zona_paneles, bg=COLOR_PANEL, padx=18, pady=16,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    panel_nuevo.grid(row=0, column=0, sticky="nsew", padx=(0, 7))

    panel_historial = tk.Frame(
        zona_paneles, bg=COLOR_PANEL, padx=18, pady=16,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    panel_historial.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

    # PANEL IZQUIERDO: nuevo justificante.
    tk.Label(
        panel_nuevo, text="＋  Nuevo justificante",
        bg=COLOR_PANEL, fg=COLOR_TEXTO,
        font=(FUENTE_TITULO, 16, "bold")
    ).pack(anchor="w")

    tk.Label(
        panel_nuevo,
        text="Registra el motivo de la inasistencia de un alumno y adjunta una fotografía si es necesario.",
        bg=COLOR_PANEL, fg=COLOR_SUAVE,
        font=(FUENTE_TEXTO, 9), wraplength=360,
        justify="left"
    ).pack(anchor="w", pady=(6, 16))

    separador_nuevo = tk.Frame(panel_nuevo, bg=COLOR_BORDE, height=1)
    separador_nuevo.pack(fill="x", pady=(0, 16))

    alumnos_grupo = obtener_alumnos()
    mapa_alumnos = {}
    opciones_alumnos = []

    for alumno in alumnos_grupo:
        etiqueta = f"{alumno.get('numero_lista') or '—'}  ·  {alumno['nombre']}"
        mapa_alumnos[etiqueta] = alumno
        opciones_alumnos.append(etiqueta)

    tk.Label(
        panel_nuevo, text="Alumno",
        bg=COLOR_PANEL, fg=COLOR_TEXTO,
        font=(FUENTE_TEXTO, 10, "bold")
    ).pack(anchor="w", pady=(0, 5))

    alumno_var = tk.StringVar(
        value=opciones_alumnos[0] if opciones_alumnos else ""
    )
    selector_nuevo = ttk.Combobox(
        panel_nuevo, textvariable=alumno_var,
        values=opciones_alumnos, state="readonly"
    )
    selector_nuevo.pack(fill="x", ipady=4)

    def abrir_nuevo_justificante():
        alumno_seleccionado = mapa_alumnos.get(alumno_var.get())
        if alumno_seleccionado is None:
            messagebox.showwarning(
                "Justificante", "Selecciona un alumno del grupo."
            )
            return
        abrir_formulario_justificante(alumno_seleccionado)

    boton_nuevo = tk.Button(
        panel_nuevo, text="＋  Crear justificante",
        command=abrir_nuevo_justificante,
        bg=COLOR_VERDE, fg="white",
        activebackground=COLOR_VERDE, activeforeground="white",
        font=(FUENTE_TEXTO, 10, "bold"),
        relief="flat", padx=14, pady=10, cursor="hand2"
    )
    boton_nuevo.pack(fill="x", pady=(14, 12))

    nota_evidencia = tk.Frame(
        panel_nuevo, bg=COLOR_CAMPO, padx=12, pady=11,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    nota_evidencia.pack(fill="x", pady=(2, 0))

    tk.Label(
        nota_evidencia, text="📎  Evidencia fotográfica opcional",
        bg=COLOR_CAMPO, fg=COLOR_TEXTO,
        font=(FUENTE_TEXTO, 9, "bold")
    ).pack(anchor="w")

    tk.Label(
        nota_evidencia,
        text="Puedes adjuntar JPG, PNG o WEBP. Máximo 5 MB.",
        bg=COLOR_CAMPO, fg=COLOR_SUAVE,
        font=(FUENTE_TEXTO, 8), wraplength=350,
        justify="left"
    ).pack(anchor="w", pady=(4, 0))

    if not alumnos_grupo:
        boton_nuevo.configure(state="disabled", bg=COLOR_SUAVE)
        tk.Label(
            panel_nuevo, text="No hay alumnos registrados en este grupo.",
            bg=COLOR_PANEL, fg=COLOR_ROJO,
            font=(FUENTE_TEXTO, 9, "bold")
        ).pack(anchor="w", pady=(10, 0))

    # PANEL DERECHO: historial de justificantes.
    encabezado_historial = tk.Frame(panel_historial, bg=COLOR_PANEL)
    encabezado_historial.pack(fill="x")

    tk.Label(
        encabezado_historial, text="▤  Justificantes registrados",
        bg=COLOR_PANEL, fg=COLOR_TEXTO,
        font=(FUENTE_TITULO, 16, "bold")
    ).pack(side="left", anchor="w")

    tk.Label(
        encabezado_historial, text=str(len(filas)),
        bg=COLOR_AZUL_OSCURO, fg="white",
        font=(FUENTE_TEXTO, 9, "bold"),
        padx=9, pady=3
    ).pack(side="right")

    tk.Label(
        panel_historial,
        text=f"Grupo {grupo_docente_nombre or grupo_actual} · Más recientes primero",
        bg=COLOR_PANEL, fg=COLOR_SUAVE,
        font=(FUENTE_TEXTO, 8)
    ).pack(anchor="w", pady=(5, 10))

    separador_historial = tk.Frame(panel_historial, bg=COLOR_BORDE, height=1)
    separador_historial.pack(fill="x", pady=(0, 8))

    zona_lista = tk.Frame(panel_historial, bg=COLOR_PANEL)
    zona_lista.pack(fill="both", expand=True)

    if not filas:
        vacio = tk.Frame(zona_lista, bg=COLOR_CAMPO, padx=15, pady=24,
                         highlightbackground=COLOR_BORDE, highlightthickness=1)
        vacio.pack(fill="x", pady=6)
        tk.Label(
            vacio, text="Aún no hay justificantes",
            bg=COLOR_CAMPO, fg=COLOR_TEXTO,
            font=(FUENTE_TEXTO, 11, "bold")
        ).pack()
        tk.Label(
            vacio, text="Cuando registres uno, aparecerá aquí.",
            bg=COLOR_CAMPO, fg=COLOR_SUAVE,
            font=(FUENTE_TEXTO, 9)
        ).pack(pady=(4, 0))
    else:
        canvas = tk.Canvas(
            zona_lista, bg=COLOR_PANEL, highlightthickness=0,
            bd=0
        )
        scrollbar = tk.Scrollbar(
            zona_lista, orient="vertical", command=canvas.yview
        )
        lista_interior = tk.Frame(canvas, bg=COLOR_PANEL)

        ventana_lista = canvas.create_window(
            (0, 0), window=lista_interior, anchor="nw"
        )

        def ajustar_scroll_region(_evento=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def ajustar_ancho_lista(evento):
            canvas.itemconfigure(ventana_lista, width=evento.width)

        lista_interior.bind("<Configure>", ajustar_scroll_region)
        canvas.bind("<Configure>", ajustar_ancho_lista)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for fila in filas:
            id_jus = int(fila["id_justificante"])
            alumno_nombre = f"{fila['nombre']} {fila['apellido']}".strip()

            tarjeta = tk.Frame(
                lista_interior, bg=COLOR_CAMPO,
                padx=10, pady=9,
                highlightbackground=COLOR_BORDE,
                highlightthickness=1
            )
            tarjeta.pack(fill="x", padx=2, pady=4)

            fila_titulo = tk.Frame(tarjeta, bg=COLOR_CAMPO)
            fila_titulo.pack(fill="x")

            tk.Label(
                fila_titulo, text=alumno_nombre,
                bg=COLOR_CAMPO, fg=COLOR_TEXTO,
                font=(FUENTE_TEXTO, 9, "bold")
            ).pack(side="left", anchor="w", fill="x", expand=True)

            tk.Label(
                fila_titulo, text=str(fila["fecha"]),
                bg=COLOR_CAMPO, fg=COLOR_SUAVE,
                font=(FUENTE_TEXTO, 8)
            ).pack(side="right")

            tk.Label(
                tarjeta,
                text=f"No. lista {fila['numero_lista']}  ·  {fila['grupo']}",
                bg=COLOR_CAMPO, fg=COLOR_SUAVE,
                font=(FUENTE_TEXTO, 8)
            ).pack(anchor="w", pady=(2, 4))

            tk.Label(
                tarjeta, text=fila["motivo"],
                bg=COLOR_CAMPO, fg=COLOR_TEXTO,
                font=(FUENTE_TEXTO, 9),
                wraplength=330, justify="left"
            ).pack(anchor="w", pady=(0, 7))

            fila_acciones = tk.Frame(tarjeta, bg=COLOR_CAMPO)
            fila_acciones.pack(fill="x")

            if fila.get("tiene_evidencia_blob"):
                tk.Button(
                    fila_acciones, text="📷 Ver foto",
                    command=lambda i=id_jus: ver_foto_justificante_desde_bd(i),
                    bg=COLOR_AZUL, fg="white",
                    activebackground=COLOR_AZUL, activeforeground="white",
                    font=(FUENTE_TEXTO, 8, "bold"),
                    relief="flat", padx=9, pady=5,
                    cursor="hand2"
                ).pack(side="left", padx=(0, 5))
            elif fila.get("ruta_evidencia"):
                tk.Button(
                    fila_acciones, text="📎 Ver evidencia",
                    command=lambda r=fila.get("ruta_evidencia"): abrir_evidencia_justificante(r),
                    bg=COLOR_AZUL, fg="white",
                    activebackground=COLOR_AZUL, activeforeground="white",
                    font=(FUENTE_TEXTO, 8, "bold"),
                    relief="flat", padx=9, pady=5,
                    cursor="hand2"
                ).pack(side="left", padx=(0, 5))

            tk.Button(
                fila_acciones, text="📁 Archivar",
                command=lambda i=id_jus: archivar_justificante_por_id(i),
                bg="#946200", fg="white",
                activebackground="#946200", activeforeground="white",
                font=(FUENTE_TEXTO, 8, "bold"),
                relief="flat", padx=9, pady=5,
                cursor="hand2"
            ).pack(side="left", padx=(0, 5))

            tk.Button(
                fila_acciones, text="Eliminar",
                command=lambda i=id_jus: eliminar_justificante_por_id(i),
                bg=COLOR_ROJO, fg="white",
                activebackground=COLOR_ROJO, activeforeground="white",
                font=(FUENTE_TEXTO, 8, "bold"),
                relief="flat", padx=9, pady=5,
                cursor="hand2"
            ).pack(side="left")

        def desplazar_rueda(evento):
            canvas.yview_scroll(int(-1 * (evento.delta / 120)), "units")

        canvas.bind("<MouseWheel>", desplazar_rueda)

def vista_justificantes_director():
    parent = area_contenido

    tk.Label(parent, text="Justificantes de todos los grupos", bg=COLOR_FONDO,
             fg=COLOR_TEXTO, font=(FUENTE_TITULO, 22, "bold")).pack(anchor="w", pady=(0, 10))

    top = tk.Frame(parent, bg=COLOR_PANEL, padx=16, pady=12,
                   highlightbackground=COLOR_BORDE, highlightthickness=1)
    top.pack(fill="x", pady=(0, 12))
    tk.Label(top, text="📁  Copias locales de fotografías", bg=COLOR_PANEL,
             fg=COLOR_TEXTO, font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w")
    tk.Label(top, text="Todos los justificantes y sus fotografías se guardan en MySQL. Al pulsar ‘Ver fotografía’, se abre una copia en esta carpeta.",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9), wraplength=850, justify="left").pack(anchor="w", pady=(4, 0))
    tk.Label(top, text=f"Ruta: {CARPETA_EVIDENCIAS}",
             bg=COLOR_PANEL, fg=COLOR_AZUL, font=(FUENTE_TEXTO, 9, "bold")).pack(anchor="w", pady=(2, 0))
    tk.Button(top, text="📁  Cambiar carpeta", bg=COLOR_AZUL, fg="white",
              font=(FUENTE_TEXTO, 10, "bold"), relief="flat", padx=12, pady=6,
              command=cambiar_carpeta_evidencias).pack(anchor="w", pady=(8, 0))

    # Todos los grupos, no solo el del profesor
    filas = ejecutar_sql(
        "SELECT j.Id_justificante AS id_justificante, j.Fecha AS fecha, j.Motivo AS motivo, "
        "j.Ruta_evidencia AS ruta_evidencia, j.nombre_evidencia AS nombre_evidencia, "
        "(j.evidencia_blob IS NOT NULL) AS tiene_evidencia_blob, "
        "a.Numero_lista AS numero_lista, a.Nombre AS nombre, a.Apellido AS apellido, g.Nombre AS grupo "
        "FROM justificantes j INNER JOIN alumnos a ON a.Id_alumno=j.Id_alumno "
        "INNER JOIN grupos g ON g.Id_grupo=a.Id_grupo "
        "ORDER BY j.Fecha DESC",
        (), True
    )

    if not filas:
        vacio = tk.Frame(parent, bg=COLOR_PANEL, padx=20, pady=30,
                         highlightbackground=COLOR_BORDE, highlightthickness=1)
        vacio.pack(fill="x")
        tk.Label(vacio, text="✨  No hay justificantes todavía", bg=COLOR_PANEL,
                 fg=COLOR_TEXTO, font=(FUENTE_TEXTO, 13, "bold")).pack()
        tk.Label(vacio, text="Cuando un profesor guarde un justificante, aparecerá aquí.",
                 bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10)).pack()
        return

    canvas = tk.Canvas(parent, bg=COLOR_FONDO, highlightthickness=0)
    scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    contenedor = tk.Frame(canvas, bg=COLOR_FONDO)
    contenedor.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=contenedor, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    for fila in filas:
        crear_tarjeta_justificante(contenedor, fila)

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

def archivar_justificante_por_id(id_justificante):
    filas = ejecutar_sql(
        "SELECT j.Fecha AS fecha, j.Motivo AS motivo, j.Ruta_evidencia AS ruta_evidencia, "
        "j.nombre_evidencia AS nombre_evidencia, (j.evidencia_blob IS NOT NULL) AS tiene_evidencia_blob, "
        "a.Nombre AS nombre, a.Apellido AS apellido, a.Numero_lista AS numero_lista, g.Nombre AS grupo "
        "FROM justificantes j INNER JOIN alumnos a ON a.Id_alumno=j.Id_alumno "
        "INNER JOIN grupos g ON g.Id_grupo=a.Id_grupo WHERE j.Id_justificante=%s",
        (id_justificante,), True
    )
    if not filas:
        return
    r = filas[0]
    alumno = f"{r['nombre']} {r['apellido']}"
    os.makedirs(CARPETA_EVIDENCIAS, exist_ok=True)
    nombre_limpio = "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in alumno).replace(" ", "_")
    nombre_archivo = f"Justificante_{id_justificante}_{r['fecha']}_{nombre_limpio}.txt"
    ruta_completa = os.path.join(CARPETA_EVIDENCIAS, nombre_archivo)
    contenido = (
        "SAT NEZA HQX - JUSTIFICANTE ARCHIVADO\n"
        "====================================\n"
        f"ID: {id_justificante}\nFecha falta: {r['fecha']}\nArchivado: {date.today()}\n"
        f"Grupo: {r['grupo']}\nNo. Lista: {r['numero_lista']}\nAlumno: {alumno}\n\n"
        f"Motivo:\n{r['motivo']}\n\nEvidencia:\n{r['nombre_evidencia'] if r.get('tiene_evidencia_blob') else (r['ruta_evidencia'] or 'Sin evidencia adjunta')}\n"
    )
    try:
        with open(ruta_completa, "w", encoding="utf-8") as f:
            f.write(contenido)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo archivar:\n{e}")
        return
    messagebox.showinfo("Archivado", f"Guardado en:\n{nombre_archivo}\n\nCarpeta:\n{CARPETA_EVIDENCIAS}")

def ver_foto_justificante_desde_bd(id_justificante):
    """Descarga una foto desde MySQL y la abre en el equipo de Dirección."""
    filas = ejecutar_sql(
        "SELECT evidencia_blob, nombre_evidencia FROM justificantes WHERE Id_justificante=%s",
        (id_justificante,), True
    )
    if not filas or not filas[0].get("evidencia_blob"):
        messagebox.showwarning("Evidencia", "Este justificante no tiene una fotografía guardada.")
        return

    contenido = filas[0]["evidencia_blob"]
    nombre_original = os.path.basename(filas[0].get("nombre_evidencia") or "evidencia.jpg")
    extension = os.path.splitext(nombre_original)[1].lower()
    if extension not in (".jpg", ".jpeg", ".png", ".webp"):
        extension = ".jpg"
    nombre_local = f"Justificante_{id_justificante}{extension}"
    try:
        os.makedirs(CARPETA_EVIDENCIAS, exist_ok=True)
        ruta_local = os.path.join(CARPETA_EVIDENCIAS, nombre_local)
        with open(ruta_local, "wb") as archivo:
            archivo.write(bytes(contenido))
        if os.name == "nt":
            os.startfile(ruta_local)
        else:
            import webbrowser
            webbrowser.open("file://" + os.path.abspath(ruta_local))
    except Exception as error:
        messagebox.showerror("Evidencia", f"No se pudo abrir la fotografía:\n{error}")


def crear_tarjeta_justificante(parent, r):
    """Tarjeta igualita a la de Reportes de tu foto."""
    id_jus = int(r['id_justificante'])
    alumno = f"{r['nombre']} {r['apellido']}"
    inicial = r['nombre'][0].upper() if r['nombre'] else "A"

    card = tk.Frame(parent, bg=COLOR_PANEL, padx=16, pady=12,
                    highlightthickness=1, highlightbackground=COLOR_BORDE)
    card.pack(fill="x", pady=6, padx=2)

    # Fila 1: Avatar + Nombre + Fecha - IGUAL QUE TU FOTO
    fila1 = tk.Frame(card, bg=COLOR_PANEL)
    fila1.pack(fill="x")
    avatar = tk.Label(fila1, text=inicial, bg="#0B2A4A", fg="white",
                      font=(FUENTE_TEXTO, 14, "bold"), width=3, height=1, padx=6, pady=4)
    avatar.pack(side="left", padx=(0, 12))
    info = tk.Frame(fila1, bg=COLOR_PANEL)
    info.pack(side="left", fill="x", expand=True)
    tk.Label(info, text=alumno, bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 13, "bold")).pack(anchor="w")
    tk.Label(info, text=f"Grupo {r['grupo']}  •  No. lista {r['numero_lista']}  •  Fecha falta: {r['fecha']}",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w")
    tk.Label(fila1, text="  JUSTIFICANTE  ", bg="#28A745", fg="white",
             font=(FUENTE_TEXTO, 10, "bold"), padx=10, pady=4).pack(side="right")

    # Motivo - como la Descripción de Reportes
    tk.Label(card, text=r['motivo'], bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 11), wraplength=700, justify="left").pack(anchor="w", pady=(10, 10))

    # Botones en la misma tarjeta
    fila_btn = tk.Frame(card, bg=COLOR_PANEL)
    fila_btn.pack(fill="x")
    def btn(texto, bg, comando):
        b = tk.Button(fila_btn, text=texto, bg=bg, fg="white",
                      font=(FUENTE_TEXTO, 10, "bold"), relief="flat",
                      padx=16, pady=7, cursor="hand2", command=comando)
        b.pack(side="left", padx=(0, 8))
        return b

    if r.get("tiene_evidencia_blob"):
        btn("📷  Ver fotografía", "#0B7AEA", lambda: ver_foto_justificante_desde_bd(id_jus))
    elif r.get('ruta_evidencia'):
        btn("📎  Ver evidencia", "#0B7AEA", lambda: abrir_evidencia_justificante(r.get('ruta_evidencia')))
    else:
        tk.Label(fila_btn, text="Sin fotografía adjunta", bg=COLOR_PANEL, fg=COLOR_SUAVE,
                 font=(FUENTE_TEXTO, 10, "italic")).pack(side="left", padx=(0, 8))

    btn("📁  Archivar", "#946200", lambda: archivar_justificante_por_id(id_jus))
    btn("🗑️  Eliminar", "#DC3545", lambda: eliminar_justificante_por_id(id_jus))

def eliminar_justificante_por_id(id_justificante):
    if not messagebox.askyesno("Eliminar", "¿Eliminar este justificante?"):
        return
    ejecutar_sql("DELETE FROM justificantes WHERE Id_justificante=%s", (id_justificante,))
    messagebox.showinfo("Eliminado", "Justificante eliminado.")
    recargar_vista_actual()

def abrir_evidencia_justificante(ruta):
    import webbrowser
    if ruta and os.path.exists(ruta):
        webbrowser.open(ruta)
    else:
        messagebox.showwarning("Evidencia", "No se encontró el archivo de evidencia.")

def vista_calificaciones_tabla():
    parent = area_contenido
    filas_alumnos = obtener_alumnos()
    encabezado = tk.Frame(parent, bg=COLOR_FONDO)
    encabezado.pack(fill="x", pady=(0, 7))
    tabla = crear_tabla(parent, ("No. lista", "Alumno", "Calificaciones registradas", "Promedio"),
                        (90, 240, 280, 110), 15)
    for i, alumno in enumerate(filas_alumnos):
        notas = alumno["calificaciones"]
        promedio = sum(notas) / len(notas) if notas else 0
        tabla.insert("", "end", iid=str(alumno["id_alumno"]), values=(
            alumno["numero_lista"], alumno["nombre"], ", ".join(f"{n:g}" for n in notas) or "Sin registrar",
            f"{promedio:.2f}" if notas else "—"
        ), tags=("par" if i % 2 == 0 else "impar",))
    crear_boton(encabezado, "Registrar calificación del alumno seleccionado",
                lambda: registrar_calificacion_desde_tabla(tabla), COLOR_VERDE).pack(side="left")


def registrar_calificacion_desde_tabla(tabla):
    seleccion = tabla.selection()
    if not seleccion:
        messagebox.showwarning("Calificación", "Selecciona un alumno de la tabla.")
        return
    id_alumno = int(seleccion[0])
    nota_texto = simpledialog.askstring("Calificación", "Escribe una calificación de 0 a 10:")
    if not nota_texto:
        return
    try:
        nota = float(nota_texto)
        if nota < 0 or nota > 10:
            raise ValueError
    except ValueError:
        messagebox.showwarning("Calificación no válida", "La calificación debe ser un número entre 0 y 10.")
        return
    ok = ejecutar_sql(
        "INSERT INTO calificaciones (id_alumno, calificacion, fecha) VALUES (%s,%s,%s)",
        (id_alumno, nota, date.today())
    )
    if ok is not None:
        if str(rol_actual or "").lower() == "profesor" and nota < 6:
            filas_alumno = ejecutar_sql(
                "SELECT numero_lista, nombre, apellido, id_grupo FROM alumnos WHERE id_alumno=%s",
                (id_alumno,), True
            )
            if filas_alumno:
                fila_alumno = filas_alumno[0]
                nombre_completo = f"{fila_alumno['nombre']} {fila_alumno['apellido']}".strip()
                notificar_director_desde_docente(
                    "Leve",
                    "Calificación",
                    f"Calificación menor a 6 · {nombre_completo}",
                    f"Se registró una calificación de {nota:g} para {nombre_completo} "
                    f"(lista {fila_alumno['numero_lista']}).",
                    id_grupo=fila_alumno["id_grupo"],
                    id_alumno=id_alumno,
                    clave_evento=f"calificacion_baja_{ok}"
                )
        cargar_datos()
        mostrar_profesor("Calificaciones")
        messagebox.showinfo("Calificación", "La calificación se guardó correctamente.")


def vista_incidencias_docente():
    parent = area_contenido
    tk.Label(parent, text="Selecciona un alumno de tu grupo y usa el botón Incidencia.",
             bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10)).pack(anchor="w")
    vista_tabla_alumnos(parent, False)



def mostrar_reporte_conducta_director():
    mostrar_director("Reportes")


def mostrar_cambiar_clave_director():
    """Centro de seguridad exclusivo del Director para administrar Director y docentes."""
    global vista_actual
    vista_actual = "Seguridad"
    if not es_director_autorizado():
        messagebox.showerror("Acceso restringido", "Solo el Director autorizado puede administrar las cuentas.")
        mostrar_login()
        return

    opciones_seguridad = (
        ("Inicio", lambda: navegar_director("Inicio")),
        ("Alumnos", lambda: navegar_director("Alumnos")),
        ("Grupos y docentes", lambda: navegar_director("Docentes")),
        ("Notificaciones", lambda: navegar_director("Notificaciones")),
        ("Reportes e incidencias", lambda: navegar_director("Reportes e incidencias")),
        ("Justificantes", lambda: navegar_director("Justificantes")),
        ("Calendario", lambda: navegar_director("Calendario")),
        ("Seguridad y cuentas", mostrar_cambiar_clave_director),
        ("Importar o exportar archivos", lambda: navegar_director("Importar o exportar")),
    )
    parent = construir_panel("DIRECTIVO", "Seguridad y administración de cuentas", opciones_seguridad)

    # Área desplazable: permite recorrer las tarjetas incluso en pantallas pequeñas.
    zona_desplazable = tk.Frame(parent, bg=COLOR_FONDO)
    zona_desplazable.pack(fill="both", expand=True)
    lienzo = tk.Canvas(zona_desplazable, bg=COLOR_FONDO, highlightthickness=0)
    barra_vertical = ttk.Scrollbar(zona_desplazable, orient="vertical", command=lienzo.yview)
    lienzo.configure(yscrollcommand=barra_vertical.set)
    barra_vertical.pack(side="right", fill="y")
    lienzo.pack(side="left", fill="both", expand=True)
    contenido_scroll = tk.Frame(lienzo, bg=COLOR_FONDO)
    ventana_scroll = lienzo.create_window((0, 0), window=contenido_scroll, anchor="nw")

    def actualizar_region_scroll(_evento=None):
        lienzo.configure(scrollregion=lienzo.bbox("all"))

    def ajustar_ancho_scroll(evento):
        lienzo.itemconfigure(ventana_scroll, width=evento.width)

    contenido_scroll.bind("<Configure>", actualizar_region_scroll)
    lienzo.bind("<Configure>", ajustar_ancho_scroll)

    def desplazar_rueda(evento):
        if getattr(evento, "num", None) == 4:
            lienzo.yview_scroll(-3, "units")
        elif getattr(evento, "num", None) == 5:
            lienzo.yview_scroll(3, "units")
        elif getattr(evento, "delta", 0):
            lienzo.yview_scroll(int(-evento.delta / 120), "units")

    # La rueda funciona sobre el lienzo y sus controles, sin afectar otras pantallas.
    def instalar_rueda(widget):
        widget.bind("<MouseWheel>", desplazar_rueda, add="+")
        widget.bind("<Button-4>", desplazar_rueda, add="+")
        widget.bind("<Button-5>", desplazar_rueda, add="+")
        for hijo in widget.winfo_children():
            instalar_rueda(hijo)

    instalar_rueda(lienzo)

    # Encabezado de seguridad
    tk.Label(
        contenido_scroll, text="ADMINISTRACIÓN DE ACCESOS", bg=COLOR_FONDO,
        fg=COLOR_AZUL, font=(FUENTE_TITULO, 18, "bold")
    ).pack(anchor="w", pady=(0, 3))
    tk.Label(
        contenido_scroll,
        text="Administra tu contraseña y las credenciales de las cuentas docentes. Esta sección solo está disponible para el Director.",
        bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10),
        wraplength=1000, justify="left"
    ).pack(anchor="w", pady=(0, 12))

    def crear_campo_clave(parent_campo, etiqueta, ancho=24):
        """Campo de contraseña con botón para mostrar u ocultar su contenido."""
        bloque = tk.Frame(parent_campo, bg=COLOR_PANEL)
        tk.Label(bloque, text=etiqueta, bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 9, "bold")).pack(anchor="w", pady=(0, 4))
        fila = tk.Frame(bloque, bg=COLOR_CAMPO, highlightbackground=COLOR_BORDE,
                        highlightthickness=1)
        fila.pack(fill="x")
        entrada = tk.Entry(
            fila, show="*", width=ancho, font=(FUENTE_TEXTO, 10),
            bg=COLOR_CAMPO, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO,
            relief="flat", bd=0
        )
        entrada.pack(side="left", fill="x", expand=True, padx=(7, 2), ipady=6)
        visible = tk.BooleanVar(value=False)
        boton_ver = tk.Button(
            fila, text="Mostrar", bg=COLOR_CAMPO, fg=COLOR_AZUL,
            activebackground=COLOR_BANNER, activeforeground=COLOR_TEXTO,
            relief="flat", bd=0, font=(FUENTE_TEXTO, 8, "bold"), cursor="hand2"
        )

        def alternar_visibilidad():
            visible.set(not visible.get())
            entrada.configure(show="" if visible.get() else "*")
            boton_ver.configure(text="Ocultar" if visible.get() else "Mostrar")

        boton_ver.configure(command=alternar_visibilidad)
        boton_ver.pack(side="right", padx=7)
        return bloque, entrada

    # 1. Contraseña personal del Director.
    tarjeta_propia = tk.Frame(
        contenido_scroll, bg=COLOR_PANEL, padx=18, pady=15,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    tarjeta_propia.pack(fill="x", pady=(0, 12))
    tk.Label(tarjeta_propia, text="1. CONTRASEÑA DEL DIRECTOR", bg=COLOR_PANEL,
             fg=COLOR_AZUL, font=(FUENTE_TITULO, 14, "bold")).pack(anchor="w")
    tk.Label(tarjeta_propia, text="Para actualizar tu acceso, escribe tu contraseña actual y confirma la nueva.",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(3, 10))

    fila_campos = tk.Frame(tarjeta_propia, bg=COLOR_PANEL)
    fila_campos.pack(fill="x")
    campos = {}
    for columna, (etiqueta, llave) in enumerate((
        ("Contraseña actual", "actual"),
        ("Nueva contraseña", "nueva"),
        ("Confirmar nueva contraseña", "confirmar")
    )):
        bloque, entrada = crear_campo_clave(fila_campos, etiqueta)
        bloque.grid(row=0, column=columna, sticky="ew", padx=(0, 10))
        fila_campos.grid_columnconfigure(columna, weight=1)
        campos[llave] = entrada

    aviso_propio = tk.Label(tarjeta_propia, text="", bg=COLOR_PANEL, fg=COLOR_ROJO,
                            font=(FUENTE_TEXTO, 9, "bold"))
    aviso_propio.pack(anchor="w", pady=(7, 0))

    def guardar_clave_director():
        actual = campos["actual"].get()
        nueva = campos["nueva"].get()
        confirmar = campos["confirmar"].get()
        if not all((actual, nueva, confirmar)):
            aviso_propio.config(text="Completa los tres campos.", fg=COLOR_ROJO)
            return
        if len(nueva) < 8:
            aviso_propio.config(text="La nueva contraseña debe tener al menos 8 caracteres.", fg=COLOR_ROJO)
            return
        if nueva != confirmar:
            aviso_propio.config(text="La nueva contraseña y su confirmación no coinciden.", fg=COLOR_ROJO)
            return
        filas = ejecutar_sql(
            "SELECT contrasena FROM usuarios WHERE id_usuario=%s AND rol='Directivo'",
            (usuario_actual_id,), True
        )
        if not filas or not comprobar_clave(actual, filas[0]["contrasena"]):
            aviso_propio.config(text="La contraseña actual es incorrecta.", fg=COLOR_ROJO)
            return
        resultado = ejecutar_sql(
            "UPDATE usuarios SET contrasena=%s WHERE id_usuario=%s AND rol='Directivo'",
            (crear_hash(nueva), usuario_actual_id)
        )
        if resultado is not None:
            for entrada in campos.values():
                entrada.delete(0, "end")
            aviso_propio.config(text="Tu contraseña se actualizó correctamente.", fg=COLOR_VERDE)
            messagebox.showinfo("Seguridad", "La contraseña del Director se actualizó correctamente.")

    crear_boton(tarjeta_propia, "Actualizar mi contraseña", guardar_clave_director, COLOR_VERDE).pack(
        anchor="w", pady=(9, 0)
    )

    # 2. Directorio docente, con lista propia y desplazamiento vertical.
    tarjeta_docentes = tk.Frame(
        contenido_scroll, bg=COLOR_PANEL, padx=18, pady=15,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    tarjeta_docentes.pack(fill="x", pady=(0, 12))
    tk.Label(tarjeta_docentes, text="2. CUENTAS Y CONTRASEÑAS DE DOCENTES", bg=COLOR_PANEL,
             fg=COLOR_AZUL, font=(FUENTE_TITULO, 14, "bold")).pack(anchor="w")
    tk.Label(
        tarjeta_docentes,
        text="Selecciona al docente que olvidó su contraseña y pulsa su botón para asignarle una nueva. El Director puede restablecer las cuentas de los seis grupos; las cuentas de alumnos no se modifican desde aquí.",
        bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9),
        wraplength=1000, justify="left"
    ).pack(anchor="w", pady=(3, 9))

    tabla_docentes = crear_tabla(
        tarjeta_docentes,
        ("Grupo", "Nombre del docente", "Nombre de usuario", "Estado"),
        (90, 260, 220, 110), altura=6
    )

    filas_docentes = []

    def cargar_cuentas_docentes():
        filas = ejecutar_sql(
            "SELECT d.id_docente, d.id_usuario, d.nombre, d.apellido, "
            "g.nombre AS grupo, u.usuario, u.estado "
            "FROM docentes d INNER JOIN usuarios u ON u.id_usuario=d.id_usuario "
            "LEFT JOIN grupos g ON g.id_grupo=d.id_grupo "
            "WHERE u.rol='Profesor' ORDER BY g.nombre, d.id_docente",
            obtener=True
        ) or []
        for iid in tabla_docentes.get_children():
            tabla_docentes.delete(iid)
        for fila in filas:
            nombre = " ".join(
                parte for parte in (fila.get("nombre") or "", fila.get("apellido") or "") if parte
            ).strip()
            tabla_docentes.insert(
                "", "end", iid=str(fila["id_docente"]),
                values=(fila.get("grupo") or "Sin grupo", nombre or "Sin nombre",
                        fila.get("usuario") or "—", fila.get("estado") or "—")
            )
        contador.config(text=f"Cuentas docentes registradas: {len(filas)} de 6")
        return filas

    contador = tk.Label(
        tarjeta_docentes, text="Cuentas docentes registradas: 0 de 6",
        bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9, "bold")
    )
    contador.pack(anchor="w", pady=(5, 0))

    def restablecer_clave_docente():
        if not es_director_autorizado():
            messagebox.showerror("Acceso restringido", "La sesión del Director ya no está autorizada.")
            mostrar_login()
            return
        seleccion = tabla_docentes.selection()
        if not seleccion:
            messagebox.showwarning("Restablecer contraseña", "Selecciona al docente al que necesitas cambiarle la contraseña.")
            return
        docente_id = int(seleccion[0])
        encontrado = next((fila for fila in filas_docentes
                           if int(fila["id_docente"]) == docente_id), None)
        if not encontrado:
            messagebox.showerror("Restablecer contraseña", "No se encontró la cuenta seleccionada. Actualiza la lista.")
            return

        usuario_docente = encontrado.get("usuario") or ""
        nombre_docente = " ".join(
            parte for parte in (encontrado.get("nombre") or "", encontrado.get("apellido") or "") if parte
        ).strip()
        grupo_docente = encontrado.get("grupo") or "Sin grupo"

        dialogo = tk.Toplevel(ventana)
        dialogo.title("Restablecer contraseña docente")
        dialogo.geometry("500x420")
        dialogo.minsize(460, 390)
        dialogo.resizable(True, True)
        dialogo.configure(bg=COLOR_PANEL)
        dialogo.transient(ventana)
        dialogo.grab_set()

        encabezado = tk.Frame(dialogo, bg=COLOR_AZUL_OSCURO, padx=20, pady=14)
        encabezado.pack(fill="x")
        tk.Label(encabezado, text="RESTABLECER CONTRASEÑA DOCENTE", bg=COLOR_AZUL_OSCURO,
                 fg="white", font=(FUENTE_TEXTO, 11, "bold")).pack(anchor="w")
        tk.Label(encabezado, text="Acción administrativa exclusiva del Director.",
                 bg=COLOR_AZUL_OSCURO, fg="#D9E4F0", font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(3, 0))

        cuerpo = tk.Frame(dialogo, bg=COLOR_PANEL, padx=22, pady=17)
        cuerpo.pack(fill="both", expand=True)
        tk.Label(cuerpo, text=f"Docente: {nombre_docente or 'Sin nombre'}  ·  Grupo {grupo_docente}",
                 bg=COLOR_PANEL, fg=COLOR_TEXTO, font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
        tk.Label(cuerpo, text=f"Nombre de usuario: {usuario_docente}", bg=COLOR_PANEL,
                 fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(3, 12))

        bloque_nueva, entrada_nueva = crear_campo_clave(cuerpo, "Nueva contraseña")
        bloque_nueva.pack(fill="x", pady=(0, 9))
        bloque_confirmar, entrada_confirmar = crear_campo_clave(cuerpo, "Confirmar nueva contraseña")
        bloque_confirmar.pack(fill="x")
        aviso = tk.Label(cuerpo, text="", bg=COLOR_PANEL, fg=COLOR_ROJO,
                         font=(FUENTE_TEXTO, 9, "bold"))
        aviso.pack(anchor="w", pady=(8, 2))

        def guardar_nueva_clave():
            nueva = entrada_nueva.get()
            confirmar = entrada_confirmar.get()
            if not nueva or not confirmar:
                aviso.config(text="Completa los dos campos.", fg=COLOR_ROJO)
                return
            if len(nueva) < 8:
                aviso.config(text="La contraseña debe tener al menos 8 caracteres.", fg=COLOR_ROJO)
                return
            if nueva != confirmar:
                aviso.config(text="Las contraseñas no coinciden.", fg=COLOR_ROJO)
                return
            if not es_director_autorizado():
                messagebox.showerror("Acceso restringido", "La sesión del Director ya no está autorizada.", parent=dialogo)
                dialogo.destroy()
                mostrar_login()
                return
            # La consulta afecta únicamente a usuarios con rol Profesor.
            resultado = ejecutar_sql(
                "UPDATE usuarios SET contrasena=%s WHERE id_usuario=%s AND rol='Profesor'",
                (crear_hash(nueva), encontrado["id_usuario"])
            )
            if resultado is not None:
                dialogo.destroy()
                messagebox.showinfo(
                    "Contraseña actualizada",
                    f"Se restableció la contraseña de {nombre_docente or usuario_docente}.\n\n"
                    f"Usuario: {usuario_docente}\nNueva contraseña temporal: {nueva}\n\n"
                    "Entrégala directamente al docente. Esta contraseña no se podrá consultar de nuevo."
                )
                cargar_datos()
                actualizar_lista()

        botones = tk.Frame(cuerpo, bg=COLOR_PANEL)
        botones.pack(anchor="e", pady=(12, 0))
        crear_boton(botones, "Guardar nueva contraseña", guardar_nueva_clave, COLOR_VERDE).pack(side="left", padx=(0, 7))
        crear_boton(botones, "Cancelar", dialogo.destroy, COLOR_AZUL_OSCURO).pack(side="left")
        aplicar_tema_widgets(dialogo)

    fila_acciones = tk.Frame(tarjeta_docentes, bg=COLOR_PANEL)
    fila_acciones.pack(fill="x", pady=(10, 0))
    crear_boton(
        fila_acciones, "Restablecer contraseña del docente seleccionado",
        restablecer_clave_docente, COLOR_AZUL_OSCURO
    ).pack(side="left", padx=(0, 8))
    crear_boton(
        fila_acciones, "Actualizar lista", lambda: actualizar_lista(), COLOR_AZUL
    ).pack(side="left")

    def actualizar_lista():
        nonlocal filas_docentes
        filas_docentes = cargar_cuentas_docentes()

    filas_docentes = cargar_cuentas_docentes()
    aplicar_tema_widgets(parent)


def mostrar_lista(parent, altura=10):
    lista = tk.Listbox(parent, height=altura, font=(FUENTE_TEXTO, 10), bg=COLOR_PANEL,
                       fg=COLOR_TEXTO, selectbackground=COLOR_AZUL, selectforeground="white", relief="flat")
    lista.pack(fill="both", expand=True, padx=5, pady=8)
    return lista


def mostrar_selector_grupo(parent, funcion_cambio=None):
    """No permite que el docente cambie fuera de su grupo."""
    fila = tk.Frame(parent, bg=COLOR_FONDO)
    fila.pack(fill="x", padx=8, pady=6)
    if str(rol_actual or "").lower() == "profesor":
        tk.Label(fila, text=f"Grupo asignado: {grupo_docente_nombre}", bg=COLOR_FONDO,
                 fg=COLOR_DORADO, font=(FUENTE_TEXTO, 11, "bold")).pack(side="left")
        return None
    tk.Label(fila, text="Grupo escolar:", bg=COLOR_FONDO, fg="white",
             font=(FUENTE_TEXTO, 11, "bold")).pack(side="left", padx=(0, 8))
    variable = tk.StringVar(value=grupo_actual)
    selector = ttk.Combobox(fila, textvariable=variable, values=list(grupos.keys()), state="readonly", width=12)
    selector.pack(side="left")
    def cambiar(_evento=None):
        global grupo_actual
        grupo_actual = variable.get()
        if funcion_cambio:
            funcion_cambio()
    selector.bind("<<ComboboxSelected>>", cambiar)
    return selector


def buscar_alumno(nombre):
    for alumno in obtener_alumnos():
        if alumno["nombre"] == nombre:
            return alumno
    return None


def agregar_alumno_profesor():
    agregar_alumno()


def mover_fecha_director(dias):
    global fecha_seleccionada
    fecha_seleccionada += timedelta(days=dias)
    mostrar_director(vista_actual)


def actualizar_lista_director():
    # Las listas antiguas fueron sustituidas por Treeview en el nuevo panel.
    if usuario_actual_id and str(rol_actual).lower() == "directivo":
        mostrar_director(vista_actual)


def ejecutar_sql(consulta, valores=(), obtener=False):
    """Ejecuta consultas y siempre cierra el cursor."""
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True, buffered=True)
        cursor.execute(consulta, valores)
        if obtener:
            return cursor.fetchall()
        conexion.commit()
        return cursor.lastrowid
    except Error as error:
        if conexion and conexion.is_connected():
            conexion.rollback()
        messagebox.showerror("Error de base de datos", str(error))
        return None
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Error:
                pass



def obtener_resumen_notificaciones():
    """Devuelve cantidad de avisos no leídos y prioridad máxima."""
    filas = ejecutar_sql(
        "SELECT COUNT(*) AS total, "
        "COALESCE(MAX(CASE "
        "WHEN UPPER(nivel)='GRAVE' THEN 3 "
        "WHEN UPPER(nivel)='MEDIO' THEN 2 "
        "WHEN UPPER(nivel)='LEVE' THEN 1 ELSE 0 END),0) AS prioridad "
        "FROM notificaciones WHERE leida=0",
        obtener=True
    )
    if not filas:
        return 0, 0
    return int(filas[0]["total"] or 0), int(filas[0]["prioridad"] or 0)


def actualizar_boton_notificaciones():
    """Cambia la campana según el aviso no leído de mayor prioridad."""
    total, prioridad = obtener_resumen_notificaciones()
    color = COLOR_VERDE
    if prioridad in (1, 2):
        color = "#D69E00"
    elif prioridad >= 3:
        color = COLOR_ROJO

    try:
        if boton_notificaciones_header is not None and boton_notificaciones_header.winfo_exists():
            boton_notificaciones_header.configure(
                text=f"🔔 {total}", bg=color, activebackground=color
            )
    except tk.TclError:
        pass

    try:
        if etiqueta_notificaciones_dashboard is not None and etiqueta_notificaciones_dashboard.winfo_exists():
            etiqueta_notificaciones_dashboard.configure(text=f"{total} nuevas")
    except tk.TclError:
        pass
    return total, prioridad


def guardar_notificacion(nivel, tipo, titulo, mensaje, id_grupo=None,
                         id_alumno=None, id_usuario_origen=None, clave_evento=None):
    """Guarda un aviso para que el Director lo consulte desde su panel."""
    resultado = ejecutar_sql(
        "INSERT INTO notificaciones "
        "(id_grupo, id_alumno, id_usuario_origen, nivel, tipo, titulo, mensaje, clave_evento) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
        "ON DUPLICATE KEY UPDATE id_notificacion=LAST_INSERT_ID(id_notificacion)",
        (id_grupo, id_alumno, id_usuario_origen, nivel, tipo, titulo, mensaje, clave_evento)
    )
    actualizar_boton_notificaciones()
    return resultado


def notificar_director_desde_docente(nivel, tipo, titulo, mensaje,
                                     id_grupo=None, id_alumno=None, clave_evento=None):
    """Solo los eventos capturados por un docente generan avisos al Director."""
    if str(rol_actual or "").strip().lower() != "profesor":
        return None

    actor = nombre_usuario_actual or "Docente"
    grupo = grupo_docente_nombre or "Grupo sin identificar"
    mensaje_final = f"{actor} · {grupo}: {mensaje}"
    return guardar_notificacion(
        nivel=nivel,
        tipo=tipo,
        titulo=titulo,
        mensaje=mensaje_final,
        id_grupo=id_grupo or grupo_docente_id,
        id_alumno=id_alumno,
        id_usuario_origen=usuario_actual_id,
        clave_evento=clave_evento
    )


def registrar_resumen_asistencia_grupo(id_grupo):
    """Al terminar la lista diaria, manda al Director un resumen del grupo."""
    if str(rol_actual or "").strip().lower() != "profesor" or not id_grupo:
        return

    filas = ejecutar_sql(
        "SELECT g.nombre AS grupo, "
        "COUNT(a.id_alumno) AS total, "
        "SUM(CASE WHEN s.id_asistencia IS NOT NULL THEN 1 ELSE 0 END) AS registrados, "
        "SUM(CASE WHEN s.estado='Presente' THEN 1 ELSE 0 END) AS presentes, "
        "SUM(CASE WHEN s.estado='Retardo' THEN 1 ELSE 0 END) AS retardos, "
        "SUM(CASE WHEN s.estado='Falta' THEN 1 ELSE 0 END) AS faltas "
        "FROM grupos g "
        "LEFT JOIN alumnos a ON a.id_grupo=g.id_grupo AND a.estado='Activo' "
        "LEFT JOIN asistencias s ON s.id_alumno=a.id_alumno AND s.fecha=%s "
        "WHERE g.id_grupo=%s GROUP BY g.id_grupo, g.nombre",
        (date.today(), id_grupo),
        obtener=True
    )
    if not filas:
        return

    r = filas[0]
    total = int(r["total"] or 0)
    registrados = int(r["registrados"] or 0)
    presentes = int(r["presentes"] or 0)
    retardos = int(r["retardos"] or 0)
    faltas = int(r["faltas"] or 0)

    # Solo genera el resumen cuando todos los alumnos activos tienen un estado.
    if total == 0 or registrados < total:
        return

    if faltas:
        nivel = "Medio"
    elif retardos:
        nivel = "Leve"
    else:
        nivel = "Normal"

    mensaje = (
        f"Lista del grupo {r['grupo']} completada: {total} alumnos registrados. "
        f"Presentes: {presentes}; retardos: {retardos}; faltas: {faltas}."
    )
    clave = f"resumen_asistencia_{id_grupo}_{date.today().strftime('%Y%m%d')}"
    notificar_director_desde_docente(
        nivel, "Asistencia", f"Asistencia diaria completada · {r['grupo']}",
        mensaje, id_grupo=id_grupo, clave_evento=clave
    )


def registrar_evento_asistencia(alumno, estado):
    """Notifica retardos/faltas y detecta ausencias repetidas."""
    if str(rol_actual or "").strip().lower() != "profesor":
        return
    id_alumno = alumno.get("id_alumno")
    id_grupo = alumno.get("id_grupo") or grupo_docente_id
    nombre = alumno.get("nombre", "Alumno")
    numero = alumno.get("numero_lista") or "—"
    hoy = date.today()
    estado_limpio = str(estado).strip()

    if estado_limpio in ("Retardo", "Falta"):
        clave = f"estado_{id_alumno}_{hoy.strftime('%Y%m%d')}_{estado_limpio.lower()}"
        notificar_director_desde_docente(
            "Leve",
            "Asistencia",
            f"{estado_limpio} registrado · {nombre}",
            f"Se registró {estado_limpio.lower()} para {nombre} (lista {numero}) el {hoy}.",
            id_grupo=id_grupo,
            id_alumno=id_alumno,
            clave_evento=clave
        )

    if estado_limpio == "Falta":
        conteo = ejecutar_sql(
            "SELECT COUNT(*) AS total FROM asistencias "
            "WHERE id_alumno=%s AND estado='Falta' "
            "AND fecha >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)",
            (id_alumno,),
            obtener=True
        )
        faltas_30_dias = int(conteo[0]["total"] or 0) if conteo else 0
        if faltas_30_dias >= 3:
            nivel = "Grave" if faltas_30_dias >= 5 else "Medio"
            clave = f"ausencias_repetidas_{id_alumno}_{hoy.strftime('%Y%m%d')}"
            notificar_director_desde_docente(
                nivel,
                "Ausencias",
                f"Ausencias repetidas · {nombre}",
                f"{nombre} (lista {numero}) acumula {faltas_30_dias} faltas en los últimos 30 días. Se recomienda revisar el caso.",
                id_grupo=id_grupo,
                id_alumno=id_alumno,
                clave_evento=clave
            )

    registrar_resumen_asistencia_grupo(id_grupo)


def agregar_bienvenida(parent, tipo, grupo=None):
    """Muestra un saludo fijo durante toda la sesión del usuario."""
    global mensaje_bienvenida_sesion
    nombre = nombre_usuario_actual or ("Director" if tipo == "director" else "Docente")
    grupo_texto = grupo or grupo_docente_nombre or "tu grupo"

    if tipo == "director":
        mensajes = (
            f"¡Hola, {nombre}! Un nuevo día es una oportunidad para fortalecer el trabajo de toda la comunidad escolar.",
            f"¡Buen día, {nombre}! Tu liderazgo ayuda a que cada grupo avance con organización y compromiso.",
            f"¡Bienvenido de nuevo, {nombre}! Hoy tienes una nueva oportunidad para impulsar una escuela mejor.",
            f"¡Hola, {nombre}! Cada decisión tomada con responsabilidad contribuye al bienestar de nuestros alumnos.",
            f"¡Excelente día, {nombre}! La coordinación y el diálogo son la base de una comunidad escolar fuerte.",
            f"¡Qué gusto tenerte de vuelta, {nombre}! La actividad de los seis grupos está lista para tu seguimiento.",
            f"¡Buen día, {nombre}! Tu panel reúne la información necesaria para acompañar el trabajo docente.",
            f"¡Hola, {nombre}! Detrás de cada registro hay estudiantes, familias y docentes que cuentan con tu apoyo.",
            f"¡Que tengas una jornada productiva, {nombre}! Hoy puedes reconocer avances y atender nuevas necesidades.",
            f"¡Bienvenido, {nombre}! La organización escolar también se construye con atención a los pequeños detalles.",
            f"¡Hola, {nombre}! Tu compromiso con la educación deja huella en el presente y futuro de los alumnos.",
            f"¡Buen día, {nombre}! Revisa la actividad de los grupos y continúa guiando con respeto y responsabilidad.",
            f"¡Un nuevo comienzo, {nombre}! Cada reporte puede convertirse en una oportunidad para mejorar.",
            f"¡Hola, {nombre}! Gracias por mantener el rumbo y promover un ambiente escolar respetuoso.",
            f"¡Que hoy sea un gran día, {nombre}! Tu trabajo ayuda a que docentes y alumnos cuenten con mejores condiciones.",
            f"¡Bienvenido al panel de Dirección, {nombre}! La información de asistencia y seguimiento está a tu alcance.",
            f"¡Buen día, {nombre}! Escuchar, orientar y dar seguimiento también son formas de transformar la educación.",
            f"¡Hola, {nombre}! Cada grupo tiene sus propios logros; hoy es un buen momento para conocerlos y apoyarlos.",
            f"¡Te deseamos una excelente jornada, {nombre}! Tu coordinación fortalece el trabajo de todo el plantel.",
            f"¡Bienvenido de nuevo, {nombre}! Mantener una comunicación clara ayuda a resolver situaciones a tiempo.",
            f"¡Hola, {nombre}! La constancia en la organización escolar hace posible alcanzar grandes objetivos.",
            f"¡Buen día, {nombre}! Hoy puedes impulsar acuerdos que favorezcan el aprendizaje y la convivencia.",
            f"¡Que tengas una jornada llena de buenos resultados, {nombre}! Tu acompañamiento es valioso para cada docente.",
            f"¡Hola, {nombre}! Cada asistencia registrada representa un paso más en el seguimiento de nuestros estudiantes.",
            f"¡Bienvenido, {nombre}! Consulta los avisos, reconoce los avances y atiende cada situación con criterio.",
            f"¡Excelente inicio de día, {nombre}! Una dirección cercana construye confianza en toda la comunidad.",
            f"¡Hola, {nombre}! Tu dedicación permite que la escuela avance con orden, atención y sentido humano.",
            f"¡Buen día, {nombre}! Hoy es una nueva oportunidad para fortalecer la colaboración entre los seis grupos.",
            f"¡Que tengas un día positivo, {nombre}! La prevención y el seguimiento oportuno hacen la diferencia.",
            f"¡Bienvenido al sistema, {nombre}! Tu panel está listo para acompañar las actividades escolares de hoy.",
            f"¡Hola, {nombre}! La educación mejora cuando cada integrante de la escuela trabaja con un propósito común.",
            f"¡Buen día, {nombre}! Tu labor administrativa también contribuye directamente al aprendizaje de los alumnos.",
            f"¡Te damos la bienvenida, {nombre}! Hoy puedes convertir la información del sistema en acciones de apoyo.",
            f"¡Hola, {nombre}! La atención a docentes, estudiantes y familias fortalece nuestra comunidad.",
            f"¡Que sea una jornada provechosa, {nombre}! Cada avance merece reconocimiento y cada dificultad, seguimiento.",
            f"¡Buen día, {nombre}! Mantén la mirada en lo importante: el bienestar y aprendizaje de nuestros alumnos.",
            f"¡Hola, {nombre}! Tu compromiso diario ayuda a que cada grupo se sienta acompañado y organizado.",
            f"¡Bienvenido de nuevo, {nombre}! Hoy puedes promover soluciones con diálogo, respeto y responsabilidad.",
            f"¡Excelente día, {nombre}! La coordinación escolar convierte los esfuerzos individuales en logros compartidos.",
            f"¡Hola, {nombre}! Gracias por impulsar una escuela donde aprender y convivir sea una tarea de todos."
        )
    else:
        mensajes = (
            f"¡Hola, {nombre}! Te damos la bienvenida. Tu grupo {grupo_texto} está listo para comenzar un nuevo día de aprendizaje.",
            f"¡Buen día, {nombre}! Cada alumno de {grupo_texto} tiene algo valioso que aprender y compartir hoy.",
            f"¡Excelente jornada, {nombre}! Tu paciencia y dedicación pueden convertir cada clase de {grupo_texto} en una gran experiencia.",
            f"¡Bienvenido, {nombre}! Gracias por acompañar con compromiso a los estudiantes de {grupo_texto}.",
            f"¡Hola, {nombre}! Hoy es una nueva oportunidad para despertar la curiosidad y confianza de tu grupo {grupo_texto}.",
            f"¡Que tengas un gran día, {nombre}! Cada pequeño avance de tus alumnos de {grupo_texto} merece reconocimiento.",
            f"¡Buen inicio de jornada, {nombre}! Tu trabajo en {grupo_texto} ayuda a construir futuros con más oportunidades.",
            f"¡Hola, {nombre}! Una palabra de ánimo puede hacer una gran diferencia en el día de un alumno de {grupo_texto}.",
            f"¡Bienvenido a tu espacio docente, {nombre}! Organiza la asistencia y disfruta el aprendizaje con {grupo_texto}.",
            f"¡Excelente día, {nombre}! Enseñar también es escuchar, orientar y descubrir el talento de cada estudiante.",
            f"¡Hola, {nombre}! Tu grupo {grupo_texto} cuenta contigo para aprender con respeto, entusiasmo y confianza.",
            f"¡Buen día, {nombre}! La constancia de hoy se convierte en los logros de mañana para tus alumnos.",
            f"¡Que tengas una jornada inspiradora, {nombre}! Cada clase es una oportunidad para dejar una huella positiva.",
            f"¡Hola, {nombre}! Gracias por hacer de {grupo_texto} un espacio donde todos pueden participar y aprender.",
            f"¡Bienvenido, {nombre}! Tu dedicación ayuda a que cada estudiante de {grupo_texto} se sienta tomado en cuenta.",
            f"¡Buen inicio de día, {nombre}! Revisa la asistencia y continúa guiando a tu grupo con entusiasmo.",
            f"¡Hola, {nombre}! Recuerda que enseñar con respeto y paciencia también fortalece la confianza de tus alumnos.",
            f"¡Excelente jornada, {nombre}! Los retos de {grupo_texto} pueden convertirse en oportunidades para crecer juntos.",
            f"¡Buen día, {nombre}! Tu creatividad puede hacer que hoy un concepto difícil se convierta en un gran descubrimiento.",
            f"¡Hola, {nombre}! Cada alumno aprende a su ritmo; tu acompañamiento hace que el camino sea más seguro.",
            f"¡Bienvenido de nuevo, {nombre}! Tu grupo {grupo_texto} tiene nuevas metas y tú puedes ayudar a alcanzarlas.",
            f"¡Que tengas un día lleno de aprendizajes, {nombre}! Reconoce el esfuerzo, no solamente el resultado.",
            f"¡Hola, {nombre}! La confianza que construyes en el aula ayuda a tus alumnos a atreverse a aprender.",
            f"¡Buen día, {nombre}! Gracias por registrar y acompañar el progreso de cada estudiante de {grupo_texto}.",
            f"¡Excelente inicio, {nombre}! Una clase con respeto, participación y curiosidad puede cambiar el día de todos.",
            f"¡Hola, {nombre}! Tu labor va más allá de enseñar: también inspiras, orientas y acompañas a {grupo_texto}.",
            f"¡Bienvenido, {nombre}! Hoy es una buena ocasión para reconocer el esfuerzo y la responsabilidad de tus alumnos.",
            f"¡Que tengas una jornada tranquila y productiva, {nombre}! Tu organización facilita el trabajo de {grupo_texto}.",
            f"¡Hola, {nombre}! Cada asistencia y cada actividad registrada ayudan a dar seguimiento a tus estudiantes.",
            f"¡Buen día, {nombre}! Tu ejemplo de respeto puede fortalecer la convivencia dentro y fuera del aula.",
            f"¡Excelente día, {nombre}! Sigue motivando a {grupo_texto} a preguntar, participar y confiar en sus capacidades.",
            f"¡Hola, {nombre}! Los grandes aprendizajes comienzan con pequeños pasos y con alguien que cree en sus alumnos.",
            f"¡Bienvenido a tu panel, {nombre}! Desde aquí puedes organizar la asistencia y atender las necesidades de {grupo_texto}.",
            f"¡Buen inicio de jornada, {nombre}! Tu compromiso hace que cada estudiante tenga una oportunidad para avanzar.",
            f"¡Hola, {nombre}! La empatía y la firmeza pueden convivir; ambas ayudan a crear un buen ambiente en {grupo_texto}.",
            f"¡Que hoy sea un día especial, {nombre}! Celebra las preguntas, los intentos y los progresos de tus alumnos.",
            f"¡Buen día, {nombre}! Tu acompañamiento puede ayudar a que un estudiante encuentre confianza para seguir aprendiendo.",
            f"¡Hola, {nombre}! Gracias por cuidar la asistencia, la convivencia y el aprendizaje de tu grupo {grupo_texto}.",
            f"¡Excelente jornada, {nombre}! Cada día en el aula es una oportunidad para construir recuerdos y conocimientos.",
            f"¡Bienvenido, {nombre}! Que hoy no falten la paciencia, la curiosidad y las ganas de aprender en {grupo_texto}."
        )

    if mensaje_bienvenida_sesion is None:
        mensaje_bienvenida_sesion = random.choice(mensajes)
    texto = mensaje_bienvenida_sesion

    banner = tk.Frame(
        parent, bg=COLOR_BANNER, padx=18, pady=13,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    banner.pack(fill="x", pady=(0, 12))
    tk.Label(
        banner, text=texto, bg=COLOR_BANNER, fg=COLOR_TEXTO,
        font=(FUENTE_TEXTO, 11, "bold"), anchor="w", justify="left",
        wraplength=1000
    ).pack(fill="x")



def consultar_notificaciones():
    return ejecutar_sql(
        "SELECT n.id_notificacion, n.fecha_creacion, n.nivel, n.tipo, n.titulo, "
        "n.mensaje, n.leida, COALESCE(g.nombre,'—') AS grupo, "
        "CASE WHEN a.id_alumno IS NULL THEN '—' "
        "ELSE CONCAT(a.numero_lista, '. ', a.nombre, ' ', a.apellido) END AS alumno "
        "FROM notificaciones n "
        "LEFT JOIN grupos g ON g.id_grupo=n.id_grupo "
        "LEFT JOIN alumnos a ON a.id_alumno=n.id_alumno "
        "WHERE n.leida=0 "
        "ORDER BY n.fecha_creacion DESC, n.id_notificacion DESC LIMIT 250",
        obtener=True
    ) or []


def refrescar_tabla_notificaciones_sin_reconstruir():
    """Actualiza la tabla de notificaciones sin reconstruir la ventana."""
    if tabla_notificaciones_actual is None or not tabla_notificaciones_actual.winfo_exists():
        return
    filas = consultar_notificaciones()
    ids = set()
    for indice, fila in enumerate(filas):
        iid = str(fila["id_notificacion"])
        ids.add(iid)
        estado = "Leída" if int(fila["leida"] or 0) else "Nueva"
        fecha = fila["fecha_creacion"].strftime("%d/%m/%Y %H:%M") if fila["fecha_creacion"] else ""
        nivel = str(fila["nivel"] or "Normal")
        tag = nivel.lower() if nivel.lower() in ("normal", "leve", "medio", "grave") else ("par" if indice % 2 == 0 else "impar")
        valores = (fecha, nivel, fila["grupo"], fila["alumno"], fila["titulo"], estado)
        if tabla_notificaciones_actual.exists(iid):
            tabla_notificaciones_actual.item(iid, values=valores, tags=(tag,))
        else:
            tabla_notificaciones_actual.insert("", "end", iid=iid, values=valores, tags=(tag,))
    for iid in tabla_notificaciones_actual.get_children():
        if iid not in ids:
            tabla_notificaciones_actual.delete(iid)

def navegar_desde_notificacion(fila):
    """Lleva al Director a la pestaña que corresponde a la notificación."""
    global grupo_actual
    tipo = str(fila.get("tipo") or "").lower()
    titulo = str(fila.get("titulo") or "").lower()

    # Si la notificación es de un grupo, dejar ese grupo seleccionado
    if fila.get("grupo") and fila.get("grupo") != "—":
        grupo_actual = fila["grupo"]

    if "justificante" in tipo or "justificante" in titulo:
        mostrar_director("Justificantes")
    elif "incidencia" in tipo or "reporte" in tipo or "conducta" in tipo or "calificaci" in titulo:
        # Calificación baja y Conducta se revisan en Reportes
        mostrar_director("Reportes e incidencias")
    elif "asistencia" in tipo or "ausencia" in tipo or "retardo" in tipo or "falta" in tipo:
        # Asistencia / Faltas se ven en Alumnos
        mostrar_director("Alumnos")
    elif "carta" in tipo or "carta" in titulo:
        mostrar_director("Reportes e incidencias")
    else:
        # Por defecto, a Inicio
        mostrar_director("Inicio")

def vista_notificaciones_director():
    """Centro de notificaciones para el Director."""
    global tabla_notificaciones_actual
    parent = area_contenido

    total, prioridad = obtener_resumen_notificaciones()
    tk.Label(
        parent,
        text="Avisos enviados por los docentes y actividad de los grupos.",
        bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10)
    ).pack(anchor="w", pady=(0, 8))

    resumen = tk.Frame(parent, bg=COLOR_PANEL, padx=14, pady=10)
    resumen.pack(fill="x")
    color = COLOR_VERDE if prioridad == 0 else ("#D69E00" if prioridad < 3 else COLOR_ROJO)
    tk.Label(resumen, text=f"🔔  {total} notificaciones nuevas",
             bg=COLOR_PANEL, fg=color, font=(FUENTE_TEXTO, 13, "bold")).pack(anchor="w")
    tk.Label(resumen, text="Verde: normal · Amarillo: leve/medio · Rojo: grave",
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(3, 0))

    barra = tk.Frame(parent, bg=COLOR_FONDO)
    barra.pack(fill="x", pady=(10, 4))

    tabla = crear_tabla(
        parent,
        ("Fecha", "Nivel", "Grupo", "Alumno", "Notificación", "Estado"),
        (135, 85, 70, 220, 250, 85),
        13
    )
    tabla_notificaciones_actual = tabla

    detalle = tk.Label(
        parent, text="Selecciona una notificación para ver su descripción. Doble click para ir a su ventana",
        bg=COLOR_PANEL, fg=COLOR_TEXTO, justify="left",
        anchor="w", wraplength=900, padx=12, pady=10
    )
    detalle.pack(fill="x", pady=(4, 7))

    filas = consultar_notificaciones()
    for fila in filas:
        iid = str(fila["id_notificacion"])
        fecha = fila["fecha_creacion"].strftime("%d/%m/%Y %H:%M") if fila["fecha_creacion"] else ""
        nivel = str(fila["nivel"] or "Normal")
        estado = "Leída" if int(fila["leida"] or 0) else "Nueva"
        tag = nivel.lower() if nivel.lower() in ("normal", "leve", "medio", "grave") else "par"
        tabla.insert("", "end", iid=iid, values=(
            fecha, nivel, fila["grupo"], fila["alumno"], fila["titulo"], estado
        ), tags=(tag,))

    def mostrar_detalle(_evento=None):
        seleccionado = tabla.selection()
        if not seleccionado:
            return
        filas_actuales = consultar_notificaciones()
        for fila in filas_actuales:
            if str(fila["id_notificacion"]) == seleccionado[0]:
                detalle.config(text=f"{fila['titulo']}\n{fila['mensaje']}")
                return

    tabla.bind("<<TreeviewSelect>>", mostrar_detalle)

    def mostrar_archivo_notificaciones():
        """Ventanita con las notificaciones archivadas de días pasados."""
        ventana_archivo = tk.Toplevel(ventana)
        ventana_archivo.title("Notificaciones archivadas")
        ventana_archivo.geometry("900x450")
        ventana_archivo.configure(bg=COLOR_PANEL)
        ventana_archivo.transient(ventana)

        tk.Label(
            ventana_archivo, text="Notificaciones archivadas de días pasados",
            bg=COLOR_PANEL, fg=COLOR_AZUL, font=(FUENTE_TITULO, 16, "bold")
        ).pack(anchor="w", padx=14, pady=(12, 4))
        tk.Label(
            ventana_archivo, text="Son las que ya abriste con doble clic y que no son de hoy.",
            bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 10)
        ).pack(anchor="w", padx=14, pady=(0, 10))

        archivadas = ejecutar_sql(
            "SELECT n.fecha_creacion, n.nivel, COALESCE(g.nombre,'—') AS grupo, "
            "CASE WHEN a.id_alumno IS NULL THEN '—' "
            "ELSE CONCAT(a.numero_lista, '. ', a.nombre, ' ', a.apellido) END AS alumno, "
            "n.titulo, n.mensaje "
            "FROM notificaciones n "
            "LEFT JOIN grupos g ON g.id_grupo=n.id_grupo "
            "LEFT JOIN alumnos a ON a.id_alumno=n.id_alumno "
            "WHERE n.leida=1 "
            "ORDER BY n.fecha_creacion DESC LIMIT 250",
            obtener=True
        ) or []

        tabla_archivo = crear_tabla(
            ventana_archivo,
            ("Fecha", "Nivel", "Grupo", "Alumno", "Notificación"),
            (135, 85, 70, 220, 300),
            11
        )
        detalle_archivo = tk.Label(
            ventana_archivo, text="Selecciona una para ver su descripción.",
            bg=COLOR_PANEL, fg=COLOR_TEXTO, justify="left",
            anchor="w", wraplength=860, padx=12, pady=10
        )
        detalle_archivo.pack(fill="x", padx=14, pady=(6, 6))

        for fila in archivadas:
            fecha = fila["fecha_creacion"].strftime("%d/%m/%Y %H:%M") if fila["fecha_creacion"] else ""
            tabla_archivo.insert("", "end", values=(
                fecha, fila["nivel"] or "Normal", fila["grupo"], fila["alumno"], fila["titulo"]
            ))

        def ver_detalle_archivo(_evento=None):
            sel = tabla_archivo.selection()
            if not sel:
                return
            indice = tabla_archivo.index(sel[0])
            if 0 <= indice < len(archivadas):
                f = archivadas[indice]
                detalle_archivo.config(text=f"{f['titulo']}\n{f['mensaje']}")

        tabla_archivo.bind("<<TreeviewSelect>>", ver_detalle_archivo)
        crear_boton(ventana_archivo, "Cerrar", ventana_archivo.destroy, COLOR_AZUL_OSCURO).pack(pady=10)

    def ir_al_origen(_evento=None):
        """Doble clic: archiva la notificación y abre la ventanita de archivadas."""
        seleccion = tabla.selection()
        if not seleccion:
            return
        ejecutar_sql(
            "UPDATE notificaciones SET leida=1 WHERE id_notificacion=%s",
            (int(seleccion[0]),)
        )
        mostrar_director("Notificaciones")
        mostrar_archivo_notificaciones()

    tabla.bind("<Double-1>", ir_al_origen)

    def marcar_todas():
        ejecutar_sql("UPDATE notificaciones SET leida=1 WHERE leida=0")
        mostrar_director("Notificaciones")

    crear_boton(barra, "Marcar todas como leídas", marcar_todas, COLOR_VERDE).pack(side="left", padx=(0, 7))
    crear_boton(barra, "Ver archivadas", mostrar_archivo_notificaciones, COLOR_AZUL_OSCURO).pack(side="left", padx=(0, 7))
    crear_boton(barra, "Actualizar", lambda: mostrar_director("Notificaciones"), COLOR_AZUL_OSCURO).pack(side="left")

def refrescar_tabla_alumnos_sin_reconstruir():
    """Actualiza las filas existentes sin destruir ni volver a dibujar la pantalla."""
    if tabla_alumnos_actual is None or not tabla_alumnos_actual.winfo_exists():
        return

    seleccion = tabla_alumnos_actual.selection()
    lista = obtener_alumnos()
    docentes = nombre_docente_por_grupo()
    nombre_grupo = (
        grupo_docente_nombre
        if str(rol_actual or "").lower() == "profesor"
        else grupo_actual
    )
    ids_actuales = set()

    for indice, alumno in enumerate(lista):
        iid = str(alumno["id_alumno"])
        ids_actuales.add(iid)
        estado = alumno["asistencia"].get(str(date.today()), "Sin registrar")
        docente = docentes.get(alumno.get("id_grupo"), {}).get("nombre", "Sin asignar")
        tag = estado.lower() if estado.lower() in ("presente", "retardo", "falta") else ("par" if indice % 2 == 0 else "impar")
        valores = (
            alumno.get("numero_lista") or "—",
            alumno["nombre"],
            nombre_grupo,
            alumno.get("nombre_tutor") or "—",
            alumno.get("telefono_tutor") or "—",
            estado,
            docente
        )
        if tabla_alumnos_actual.exists(iid):
            tabla_alumnos_actual.item(iid, values=valores, tags=(tag,))
        else:
            tabla_alumnos_actual.insert("", "end", iid=iid, values=valores, tags=(tag,))

    for iid in tabla_alumnos_actual.get_children():
        if iid not in ids_actuales:
            tabla_alumnos_actual.delete(iid)

    if seleccion:
        seleccion_valida = [iid for iid in seleccion if tabla_alumnos_actual.exists(iid)]
        if seleccion_valida:
            tabla_alumnos_actual.selection_set(seleccion_valida)


def programar_actualizacion_automatica():
    """Sincroniza MySQL cada 8 segundos sin reconstruir la interfaz."""
    try:
        if usuario_actual_id is not None and conexion and conexion.is_connected():
            actualizar_boton_notificaciones()
            if cargar_datos() and vista_actual in ("Inicio", "Alumnos", "Asistencias"):
                # Solo se modifican los datos de la tabla; no se destruyen widgets.
                refrescar_tabla_alumnos_sin_reconstruir()
            elif vista_actual == "Notificaciones":
                refrescar_tabla_notificaciones_sin_reconstruir()
    except (Error, tk.TclError):
        pass
    finally:
        try:
            ventana.after(8000, programar_actualizacion_automatica)
        except tk.TclError:
            pass


def mostrar_login():
    """Inicio de sesión institucional en dos paneles, con temas claro y oscuro."""
    global usuario_actual_id, rol_actual, grupo_docente_id, grupo_docente_nombre, grupo_actual
    global nombre_usuario_actual, mensaje_bienvenida_sesion
    usuario_actual_id = None
    rol_actual = None
    nombre_usuario_actual = None
    mensaje_bienvenida_sesion = None
    grupo_docente_id = None
    grupo_docente_nombre = None
    limpiar_ventana()
    ventana.configure(bg=COLOR_FONDO)

    contenedor = tk.Frame(ventana, bg=COLOR_FONDO)
    contenedor.pack(fill="both", expand=True)

    # Barra superior como en el diseño elegido: nombre institucional y selector de tema.
    barra_superior = tk.Frame(contenedor, bg=COLOR_FONDO)
    barra_superior.pack(fill="x", padx=24, pady=(14, 4))
    tk.Label(
        barra_superior, text="SAT NEZA HQX  ·  CONTROL ESCOLAR",
        bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9, "bold")
    ).pack(side="left")
    tk.Button(
        barra_superior,
        text="☀  Modo claro" if MODO_OSCURO else "☾  Modo oscuro",
        command=alternar_tema,
        bg=COLOR_AZUL_OSCURO, fg="white",
        activebackground=COLOR_AZUL, activeforeground="white",
        font=(FUENTE_TEXTO, 9, "bold"), relief="flat",
        padx=14, pady=7, cursor="hand2"
    ).pack(side="right")

    contenido = tk.Frame(contenedor, bg=COLOR_FONDO)
    contenido.pack(fill="both", expand=True, padx=24, pady=(8, 22))

    # Panel institucional izquierdo.
    marca = tk.Frame(
        contenido, bg=COLOR_AZUL_OSCURO, width=340,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    marca.pack(side="left", fill="y")
    marca.pack_propagate(False)
    tk.Label(
        marca, text="NZ", bg=COLOR_AZUL_OSCURO, fg=COLOR_DORADO,
        font=(FUENTE_TITULO, 56, "bold")
    ).pack(pady=(70, 18))
    tk.Label(
        marca, text="PRIMARIA\nNEZAHUALCÓYOTL", bg=COLOR_AZUL_OSCURO,
        fg="white", font=(FUENTE_TITULO, 24, "bold"), justify="center"
    ).pack(padx=18, pady=(0, 12))
    tk.Label(
        marca, text="SISTEMA DE CONTROL ESCOLAR", bg=COLOR_AZUL_OSCURO,
        fg=COLOR_DORADO, font=(FUENTE_TEXTO, 10, "bold"), justify="center"
    ).pack(padx=16, pady=(4, 10))
    tk.Frame(marca, bg=COLOR_DORADO, height=2, width=95).pack(pady=12)
    tk.Label(
        marca, text="Asistencia  •  Seguimiento  •  Gestión", bg=COLOR_AZUL_OSCURO,
        fg="#D9E4F0", font=(FUENTE_TEXTO, 9), justify="center", wraplength=260
    ).pack(padx=18, pady=6)
    tk.Label(
        marca, text="COMPROMETIDOS CON LA EDUCACIÓN Y EL FUTURO",
        bg=COLOR_AZUL_OSCURO, fg="#D9E4F0", font=(FUENTE_TEXTO, 9, "bold"),
        justify="center", wraplength=260
    ).pack(side="bottom", padx=20, pady=28)

    # Panel derecho de acceso.
    zona_acceso = tk.Frame(contenido, bg=COLOR_FONDO)
    zona_acceso.pack(side="left", fill="both", expand=True, padx=(26, 8))
    centro = tk.Frame(zona_acceso, bg=COLOR_FONDO)
    centro.pack(expand=True)

    tk.Label(
        centro, text="Bienvenido", bg=COLOR_FONDO, fg=COLOR_TEXTO,
        font=(FUENTE_TITULO, 29, "bold")
    ).pack(anchor="w", pady=(0, 4))
    tk.Label(
        centro, text="Inicia sesión para ingresar al sistema escolar",
        bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 11)
    ).pack(anchor="w", pady=(0, 17))

    tarjeta = tk.Frame(
        centro, bg=COLOR_PANEL, padx=34, pady=27,
        highlightbackground=COLOR_BORDE, highlightthickness=1
    )
    tarjeta.pack(fill="x")
    tk.Label(
        tarjeta, text="Acceso a la plataforma", bg=COLOR_PANEL, fg=COLOR_AZUL,
        font=(FUENTE_TITULO, 17, "bold")
    ).pack(anchor="w", pady=(0, 4))
    tk.Label(
        tarjeta, text="Escribe los datos de tu cuenta autorizada.",
        bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)
    ).pack(anchor="w", pady=(0, 17))

    tk.Label(tarjeta, text="Nombre de usuario", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
    entrada_usuario = tk.Entry(
        tarjeta, font=(FUENTE_TEXTO, 11), bg=COLOR_CAMPO, fg=COLOR_TEXTO,
        insertbackground=COLOR_TEXTO, relief="solid", bd=1
    )
    entrada_usuario.pack(fill="x", ipady=7, pady=(5, 13))

    tk.Label(tarjeta, text="Contraseña", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")
    fila_clave = tk.Frame(
        tarjeta, bg=COLOR_CAMPO, bd=1, relief="solid",
        highlightthickness=1, highlightbackground=COLOR_BORDE
    )
    fila_clave.pack(fill="x", pady=(5, 12), ipady=2)
    entrada_clave = tk.Entry(
        fila_clave, font=(FUENTE_TEXTO, 11), relief="flat", bd=0,
        show="*", bg=COLOR_CAMPO, fg=COLOR_TEXTO,
        insertbackground=COLOR_TEXTO
    )
    entrada_clave.pack(side="left", fill="x", expand=True, padx=(9, 3), ipady=7)
    ver = tk.BooleanVar(value=False)

    def alternar_visibilidad_login():
        ver.set(not ver.get())
        entrada_clave.configure(show="" if ver.get() else "*")
        boton_ver.configure(text="Ocultar" if ver.get() else "Mostrar")

    boton_ver = tk.Button(
        fila_clave, text="Mostrar", command=alternar_visibilidad_login,
        bg=COLOR_CAMPO, fg=COLOR_AZUL, activebackground=COLOR_BANNER,
        activeforeground=COLOR_TEXTO, relief="flat", bd=0,
        cursor="hand2", font=(FUENTE_TEXTO, 8, "bold")
    )
    boton_ver.pack(side="right", padx=(2, 8), pady=2)

    aviso_login = tk.Label(tarjeta, text="", bg=COLOR_PANEL, fg=COLOR_ROJO,
                           font=(FUENTE_TEXTO, 9, "bold"))
    aviso_login.pack(anchor="w", pady=(0, 4))

    def ingresar():
        global usuario_actual_id, rol_actual, grupo_docente_id, grupo_docente_nombre, grupo_actual
        global nombre_usuario_actual, mensaje_bienvenida_sesion
        usuario = entrada_usuario.get().strip()
        clave = entrada_clave.get()
        if not usuario or not clave:
            aviso_login.config(text="Escribe tu nombre de usuario y contraseña.", fg=COLOR_ROJO)
            return
        cuenta = ejecutar_sql(
            "SELECT id_usuario, usuario, contrasena, rol FROM usuarios "
            "WHERE usuario=%s AND estado='Activo'", (usuario,), True
        )
        if not cuenta or not comprobar_clave(clave, cuenta[0]["contrasena"]):
            aviso_login.config(text="El usuario o la contraseña son incorrectos.", fg=COLOR_ROJO)
            entrada_clave.delete(0, "end")
            entrada_clave.focus_set()
            return
        id_usuario = cuenta[0]["id_usuario"]
        rol = (cuenta[0]["rol"] or "").strip().lower()
        if rol == "directivo":
            director = ejecutar_sql(
                "SELECT d.id_usuario FROM control_sistema c "
                "INNER JOIN directores d ON d.id_director=c.id_director WHERE c.id_control=1", obtener=True
            )
            if not director or director[0]["id_usuario"] != id_usuario:
                aviso_login.config(text="Esta cuenta no es el Director autorizado.", fg=COLOR_ROJO)
                return
            perfil = ejecutar_sql(
                "SELECT nombre, apellido FROM directores WHERE id_usuario=%s",
                (id_usuario,), True
            )
            if perfil:
                nombre_usuario_actual = " ".join(
                    parte for parte in (perfil[0]["nombre"] or "", perfil[0]["apellido"] or "") if parte
                ).strip() or usuario
            else:
                nombre_usuario_actual = usuario
            destino = mostrar_director
        elif rol == "profesor":
            docente = ejecutar_sql(
                "SELECT d.id_grupo, g.nombre AS grupo, d.nombre, d.apellido "
                "FROM docentes d INNER JOIN grupos g ON g.id_grupo=d.id_grupo "
                "WHERE d.id_usuario=%s", (id_usuario,), True
            )
            if not docente or docente[0]["id_grupo"] is None:
                aviso_login.config(text="El Director debe asignar un grupo antes de ingresar.", fg=COLOR_ROJO)
                return
            grupo_docente_id = docente[0]["id_grupo"]
            grupo_docente_nombre = docente[0]["grupo"]
            grupo_actual = grupo_docente_nombre
            nombre_usuario_actual = " ".join(
                parte for parte in (docente[0]["nombre"] or "", docente[0]["apellido"] or "") if parte
            ).strip() or usuario
            destino = mostrar_profesor
        else:
            aviso_login.config(text="La cuenta no tiene un rol autorizado.", fg=COLOR_ROJO)
            return
        if not cuenta[0]["contrasena"].startswith("pbkdf2$"):
            ejecutar_sql(
                "UPDATE usuarios SET contrasena=%s WHERE id_usuario=%s",
                (crear_hash(clave), id_usuario)
            )
        usuario_actual_id = id_usuario
        rol_actual = cuenta[0]["rol"]
        mensaje_bienvenida_sesion = None
        cargar_datos()
        destino("Inicio")

    crear_boton(tarjeta, "Iniciar sesión", ingresar, COLOR_AZUL_OSCURO).pack(
        fill="x", pady=(7, 9), ipady=8
    )
    entrada_clave.bind("<Return>", lambda _evento: ingresar())
    entrada_usuario.bind("<Return>", lambda _evento: entrada_clave.focus_set())

    if not director_ya_registrado():
        crear_boton(tarjeta, "Crear cuenta inicial del Director", mostrar_registro, COLOR_VERDE).pack(
            fill="x", ipady=7
        )
        tk.Label(
            tarjeta, text="El registro de Dirección solo está disponible durante la configuración inicial.",
            bg=COLOR_PANEL, fg=COLOR_SUAVE, wraplength=400,
            font=(FUENTE_TEXTO, 8), justify="left"
        ).pack(anchor="w", pady=(7, 0))
    else:
        tk.Label(
            tarjeta, text="Las cuentas docentes son creadas y asignadas por el Director.",
            bg=COLOR_PANEL, fg=COLOR_SUAVE, wraplength=400,
            font=(FUENTE_TEXTO, 8), justify="left"
        ).pack(anchor="w", pady=(5, 0))

    tk.Label(
        zona_acceso, text="ASISTENCIA  •  RETARDOS  •  FALTAS  •  INCIDENCIAS",
        font=(FUENTE_TEXTO, 9, "bold"), fg=COLOR_DORADO, bg=COLOR_FONDO
    ).pack(side="bottom", pady=(4, 12))
    aplicar_tema_widgets(ventana)


# =====================================================================
# MEJORAS AGREGADAS (el código original no se modifica en estas partes)
#   1) Calendario escolar del Director: eventos, navegación por meses
#      y buscador de día.
#   2) Carta Compromiso en PDF: la plantilla precargada se rellena sola
#      con los datos del alumno y su número de reportes.
#   3) Editar docente (pestaña "Grupos y docentes").
# =====================================================================
import calendar as modulo_calendario
import io
import re
import time

MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
            "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS_SEMANA_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
DIAS_CORTOS_ES = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

calendario_mes_visible = date.today().replace(day=1)
calendario_dia_elegido = date.today()


def fecha_larga_es(fecha, con_dia_semana=True):
    texto = f"{fecha.day} de {MESES_ES[fecha.month - 1]} de {fecha.year}"
    return f"{DIAS_SEMANA_ES[fecha.weekday()]} {texto}" if con_dia_semana else texto


def interpretar_fecha_busqueda(texto, anio_por_defecto):
    """Convierte lo escrito en el buscador a una fecha.

    Acepta: 25/12/2026, 25-12-2026, 2026-12-25, 25/12 (año visible),
    25 de diciembre de 2026, 25 dic 2026.
    Devuelve None si el texto no parece una fecha y lanza ValueError si
    parece fecha pero no existe (por ejemplo 31/02/2026).
    """
    texto = texto.strip().lower()
    dia = mes = anio = None
    m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", texto)
    if m:
        dia, mes, anio = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.fullmatch(r"(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})", texto)
        if m:
            anio, mes, dia = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})", texto)
            if m:
                dia, mes, anio = int(m.group(1)), int(m.group(2)), anio_por_defecto
            else:
                m = re.fullmatch(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]{3,})(?:\s+(?:del?\s+)?(\d{4}))?", texto)
                if m:
                    candidatos = [i + 1 for i, nombre in enumerate(MESES_ES) if nombre.startswith(m.group(2))]
                    if not candidatos:
                        return None
                    dia, mes = int(m.group(1)), candidatos[0]
                    anio = int(m.group(3)) if m.group(3) else anio_por_defecto
    if dia is None:
        return None
    if not 1990 <= anio <= 2100:
        raise ValueError("año fuera de rango")
    return date(anio, mes, dia)


def eventos_por_dia_del_mes(anio, mes):
    ultimo = modulo_calendario.monthrange(anio, mes)[1]
    filas = ejecutar_sql(
        "SELECT id_evento, fecha, titulo, descripcion FROM eventos_calendario "
        "WHERE fecha BETWEEN %s AND %s ORDER BY fecha, id_evento",
        (date(anio, mes, 1), date(anio, mes, ultimo)), True
    ) or []
    por_dia = {}
    for fila in filas:
        por_dia.setdefault(fila["fecha"].day, []).append(fila)
    return por_dia


def vista_calendario_director():
    """Calendario escolar: navegar por meses, buscar un día y registrar eventos."""
    parent = area_contenido
    var_mes = tk.StringVar()
    var_anio = tk.StringVar()

    # ---------- Navegación ----------
    barra = tk.Frame(parent, bg=COLOR_FONDO)
    barra.pack(fill="x", pady=(0, 6))

    def ir_a_mes(anio, mes):
        global calendario_mes_visible
        anio = max(1990, min(2100, int(anio)))
        calendario_mes_visible = date(anio, mes, 1)
        dibujar()

    def mover_meses(cantidad):
        total = calendario_mes_visible.year * 12 + (calendario_mes_visible.month - 1) + cantidad
        ir_a_mes(total // 12, total % 12 + 1)

    def elegir_dia(fecha):
        global calendario_dia_elegido
        calendario_dia_elegido = fecha
        dibujar()

    def ir_a_fecha(fecha):
        global calendario_dia_elegido
        calendario_dia_elegido = fecha
        ir_a_mes(fecha.year, fecha.month)

    def ir_a_hoy():
        ir_a_fecha(date.today())

    def al_cambiar_mes(_evento=None):
        nombres = [m.capitalize() for m in MESES_ES]
        if var_mes.get() in nombres:
            ir_a_mes(calendario_mes_visible.year, nombres.index(var_mes.get()) + 1)

    def al_cambiar_anio(_evento=None):
        try:
            ir_a_mes(int(var_anio.get()), calendario_mes_visible.month)
        except ValueError:
            var_anio.set(str(calendario_mes_visible.year))

    crear_boton(barra, "« Año", lambda: mover_meses(-12), COLOR_AZUL_OSCURO).pack(side="left", padx=2)
    crear_boton(barra, "‹ Mes", lambda: mover_meses(-1), COLOR_AZUL_OSCURO).pack(side="left", padx=2)
    selector_mes = ttk.Combobox(barra, textvariable=var_mes, values=[m.capitalize() for m in MESES_ES],
                                state="readonly", width=12, font=(FUENTE_TEXTO, 11))
    selector_mes.pack(side="left", padx=(8, 4), ipady=3)
    selector_mes.bind("<<ComboboxSelected>>", al_cambiar_mes)
    selector_anio = ttk.Spinbox(barra, from_=1990, to=2100, textvariable=var_anio, width=6,
                                font=(FUENTE_TEXTO, 11), command=al_cambiar_anio)
    selector_anio.pack(side="left", padx=(0, 8), ipady=3)
    selector_anio.bind("<Return>", al_cambiar_anio)
    crear_boton(barra, "Mes ›", lambda: mover_meses(1), COLOR_AZUL_OSCURO).pack(side="left", padx=2)
    crear_boton(barra, "Año »", lambda: mover_meses(12), COLOR_AZUL_OSCURO).pack(side="left", padx=2)
    crear_boton(barra, "Hoy", ir_a_hoy, COLOR_VERDE).pack(side="left", padx=(10, 0))

    # ---------- Buscador de día ----------
    fila_busqueda = tk.Frame(parent, bg=COLOR_FONDO)
    fila_busqueda.pack(fill="x", pady=(0, 8))
    tk.Label(fila_busqueda, text="Buscar día:", bg=COLOR_FONDO, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(side="left", padx=(0, 6))
    entrada_busqueda = crear_campo(fila_busqueda, ancho=24)
    entrada_busqueda.pack(side="left", ipady=3)

    def mostrar_resultados(filas):
        ventana_res = tk.Toplevel(ventana)
        ventana_res.title("Resultados de la búsqueda")
        ventana_res.geometry("520x330")
        ventana_res.configure(bg=COLOR_PANEL)
        ventana_res.transient(ventana)
        tk.Label(ventana_res, text=f"{len(filas)} eventos encontrados (doble clic para ir al día)",
                 bg=COLOR_PANEL, fg=COLOR_TEXTO, font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        lista = tk.Listbox(ventana_res, font=(FUENTE_TEXTO, 10), activestyle="none")
        lista.pack(fill="both", expand=True, padx=14, pady=4)
        for fila in filas:
            lista.insert("end", f"{fila['fecha'].strftime('%d/%m/%Y')}   ·   {fila['titulo']}")

        def abrir(_evento=None):
            seleccion = lista.curselection()
            if seleccion:
                fecha = filas[seleccion[0]]["fecha"]
                ventana_res.destroy()
                ir_a_fecha(fecha)

        lista.bind("<Double-Button-1>", abrir)
        crear_boton(ventana_res, "Ir al día", abrir, COLOR_VERDE).pack(pady=10)

    def buscar(_evento=None):
        texto = entrada_busqueda.get().strip()
        if not texto:
            return
        try:
            fecha = interpretar_fecha_busqueda(texto, calendario_mes_visible.year)
        except ValueError:
            messagebox.showwarning("Buscar día", "Esa fecha no existe o está fuera del rango 1990–2100.\n"
                                                 "Revisa el día, el mes y el año.")
            return
        if fecha is not None:
            ir_a_fecha(fecha)
            return
        filas = ejecutar_sql(
            "SELECT fecha, titulo FROM eventos_calendario "
            "WHERE titulo LIKE %s OR descripcion LIKE %s ORDER BY fecha LIMIT 100",
            (f"%{texto}%", f"%{texto}%"), True
        )
        if not filas:
            messagebox.showinfo("Buscar día", "No se encontró ninguna fecha ni evento con ese texto.")
        elif len(filas) == 1:
            ir_a_fecha(filas[0]["fecha"])
        else:
            mostrar_resultados(filas)

    entrada_busqueda.bind("<Return>", buscar)
    crear_boton(fila_busqueda, "Buscar", buscar, COLOR_AZUL).pack(side="left", padx=6)
    tk.Label(fila_busqueda, text="Ej.: 25/12/2026 · 2026-12-25 · 25 de diciembre · o el nombre de un evento",
             bg=COLOR_FONDO, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9)).pack(side="left", padx=6)

    # ---------- Cuerpo: mes a la izquierda, día a la derecha ----------
    cuerpo = tk.Frame(parent, bg=COLOR_FONDO)
    cuerpo.pack(fill="both", expand=True)
    zona_dia = tk.Frame(cuerpo, bg=COLOR_PANEL, padx=14, pady=12, width=290,
                        highlightbackground=COLOR_BORDE, highlightthickness=1)
    zona_dia.pack(side="right", fill="y", padx=(12, 0))
    zona_dia.pack_propagate(False)
    zona_mes = tk.Frame(cuerpo, bg=COLOR_FONDO)
    zona_mes.pack(side="left", fill="both", expand=True)

    def crear_celda(cuadricula, fila_n, col, dia, lista_eventos):
        fecha = date(calendario_mes_visible.year, calendario_mes_visible.month, dia)
        es_hoy = fecha == date.today()
        es_elegido = fecha == calendario_dia_elegido
        fondo = COLOR_AZUL if es_elegido else COLOR_PANEL
        if es_elegido:
            color_dia = COLOR_AZUL_OSCURO if MODO_OSCURO else "white"
            color_evento = "#3D2600" if MODO_OSCURO else "#FFC857"
        else:
            color_dia = COLOR_TEXTO
            color_evento = "#F5B73B" if MODO_OSCURO else "#B26A00"
        celda = tk.Frame(cuadricula, bg=fondo, cursor="hand2",
                         highlightthickness=2 if es_hoy else 1,
                         highlightbackground="#E0A100" if es_hoy else COLOR_BORDE)
        celda.grid(row=fila_n, column=col, sticky="nsew", padx=1, pady=1)
        etiqueta_dia = tk.Label(celda, text=str(dia), bg=fondo, fg=color_dia,
                                font=(FUENTE_TEXTO, 12, "bold"), cursor="hand2")
        etiqueta_dia.pack(anchor="nw", padx=6, pady=(4, 0))
        widgets = [celda, etiqueta_dia]
        if lista_eventos:
            etiqueta_ev = tk.Label(celda, text=f"● {len(lista_eventos)}", bg=fondo, fg=color_evento,
                                   font=(FUENTE_TEXTO, 9, "bold"), cursor="hand2")
            etiqueta_ev.pack(anchor="nw", padx=6)
            widgets.append(etiqueta_ev)
        for widget in widgets:
            widget.bind("<Button-1>", lambda _e, f=fecha: elegir_dia(f))

    def eliminar_evento(id_evento):
        if messagebox.askyesno("Eliminar evento", "¿Deseas eliminar este evento del calendario?"):
            ejecutar_sql("DELETE FROM eventos_calendario WHERE id_evento=%s", (id_evento,))
            dibujar()

    def mostrar_panel_dia():
        fecha = calendario_dia_elegido
        tk.Label(zona_dia, text=fecha_larga_es(fecha), bg=COLOR_PANEL, fg=COLOR_AZUL,
                 font=(FUENTE_TITULO, 15, "bold"), wraplength=255, justify="left").pack(anchor="w")
        if fecha == date.today():
            tk.Label(zona_dia, text="Hoy", bg=COLOR_PANEL, fg=COLOR_VERDE,
                     font=(FUENTE_TEXTO, 9, "bold")).pack(anchor="w")

        tk.Label(zona_dia, text="Título del evento", bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(10, 2))
        entrada_titulo = crear_campo(zona_dia, ancho=24)
        entrada_titulo.pack(fill="x", ipady=3)
        tk.Label(zona_dia, text="Descripción (opcional)", bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(6, 2))
        texto_desc = tk.Text(zona_dia, height=3, width=24, font=(FUENTE_TEXTO, 10),
                             relief="solid", bd=1, wrap="word")
        texto_desc.pack(fill="x")

        def guardar_evento():
            titulo = entrada_titulo.get().strip()
            descripcion = texto_desc.get("1.0", "end").strip()
            if not titulo:
                messagebox.showwarning("Calendario", "Escribe el título del evento.")
                return
            if len(titulo) > 120 or len(descripcion) > 500:
                messagebox.showwarning("Calendario", "El título admite hasta 120 caracteres y la descripción hasta 500.")
                return
            ok = ejecutar_sql(
                "INSERT INTO eventos_calendario (fecha, titulo, descripcion, creado_por) VALUES (%s,%s,%s,%s)",
                (fecha, titulo, descripcion or None, (nombre_usuario_actual or "Directivo")[:100])
            )
            if ok is not None:
                dibujar()

        crear_boton(zona_dia, "Registrar evento", guardar_evento, COLOR_VERDE).pack(fill="x", pady=(8, 10))

        eventos = ejecutar_sql(
            "SELECT id_evento, titulo, descripcion FROM eventos_calendario WHERE fecha=%s ORDER BY id_evento",
            (fecha,), True
        ) or []
        tk.Label(zona_dia, text=f"Eventos del día ({len(eventos)})", bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w")

        marco_lista = tk.Frame(zona_dia, bg=COLOR_PANEL)
        marco_lista.pack(fill="both", expand=True, pady=(4, 0))
        lienzo = tk.Canvas(marco_lista, bg=COLOR_PANEL, highlightthickness=0, width=240)
        barra_lista = ttk.Scrollbar(marco_lista, orient="vertical", command=lienzo.yview)
        interior = tk.Frame(lienzo, bg=COLOR_PANEL)
        interior.bind("<Configure>", lambda _e: lienzo.configure(scrollregion=lienzo.bbox("all")))
        lienzo.create_window((0, 0), window=interior, anchor="nw", width=235)
        lienzo.configure(yscrollcommand=barra_lista.set)
        lienzo.pack(side="left", fill="both", expand=True)
        barra_lista.pack(side="right", fill="y")

        if not eventos:
            tk.Label(interior, text="Sin eventos registrados este día.", bg=COLOR_PANEL, fg=COLOR_SUAVE,
                     font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=4)
        for ev in eventos:
            tarjeta = tk.Frame(interior, bg=COLOR_TABLA_PAR, padx=8, pady=6)
            tarjeta.pack(fill="x", pady=3)
            fila = tk.Frame(tarjeta, bg=COLOR_TABLA_PAR)
            fila.pack(fill="x")
            tk.Button(fila, text="✕", command=lambda i=ev["id_evento"]: eliminar_evento(i),
                      bg=COLOR_TABLA_PAR, fg=COLOR_ROJO, relief="flat", cursor="hand2",
                      font=(FUENTE_TEXTO, 10, "bold"), bd=0).pack(side="right")
            tk.Label(fila, text=ev["titulo"], bg=COLOR_TABLA_PAR, fg=COLOR_TEXTO,
                     font=(FUENTE_TEXTO, 10, "bold"), wraplength=170, justify="left").pack(side="left", anchor="w")
            if ev["descripcion"]:
                tk.Label(tarjeta, text=ev["descripcion"], bg=COLOR_TABLA_PAR, fg=COLOR_SUAVE,
                         font=(FUENTE_TEXTO, 9), wraplength=200, justify="left").pack(anchor="w", pady=(3, 0))

    def dibujar():
        for widget in zona_mes.winfo_children():
            widget.destroy()
        for widget in zona_dia.winfo_children():
            widget.destroy()
        anio, mes = calendario_mes_visible.year, calendario_mes_visible.month
        var_mes.set(MESES_ES[mes - 1].capitalize())
        var_anio.set(str(anio))
        eventos = eventos_por_dia_del_mes(anio, mes)

        cuadricula = tk.Frame(zona_mes, bg=COLOR_FONDO)
        cuadricula.pack(fill="both", expand=True)
        for col, nombre in enumerate(DIAS_CORTOS_ES):
            tk.Label(cuadricula, text=nombre, bg=COLOR_AZUL_OSCURO, fg="white",
                     font=(FUENTE_TEXTO, 9, "bold"), pady=5).grid(row=0, column=col, sticky="nsew", padx=1, pady=1)
            cuadricula.grid_columnconfigure(col, weight=1, uniform="dia")
        semanas = modulo_calendario.Calendar(firstweekday=0).monthdayscalendar(anio, mes)
        for fila_n, semana in enumerate(semanas, start=1):
            cuadricula.grid_rowconfigure(fila_n, weight=1, minsize=56)
            for col, dia in enumerate(semana):
                if dia == 0:
                    tk.Frame(cuadricula, bg=COLOR_FONDO).grid(row=fila_n, column=col, sticky="nsew", padx=1, pady=1)
                else:
                    crear_celda(cuadricula, fila_n, col, dia, eventos.get(dia, []))
        mostrar_panel_dia()

    dibujar()


# ---------------------------------------------------------------------
# CARTA COMPROMISO EN PDF (plantilla precargada)
# ---------------------------------------------------------------------
PLANTILLA_CARTA_PDF = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "Carta_Compromiso_Acompanamiento_Escolar.pdf")
MOTIVO_SIN_PDF = ""
MOTIVOS_CARTA = (
    "Incidencia de convivencia / conducta",
    "Inasistencias frecuentes",
    "Retardos reiterados",
    "Situación de salud o seguimiento especial",
)
# Posición (línea base en puntos PDF) de cada casilla "[ ]" de la plantilla.
LINEA_CASILLAS_CARTA = {
    "Inasistencias frecuentes": 588.16,
    "Retardos reiterados": 567.46,
    "Incidencia de convivencia / conducta": 546.77,
    "Situación de salud o seguimiento especial": 526.07,
}


def contar_reportes_alumno(id_alumno):
    """Cuenta los reportes de un alumno por nivel (leve, medio, grave)."""
    filas = ejecutar_sql(
        "SELECT LOWER(nivel) AS nivel, COUNT(*) AS total FROM reportes "
        "WHERE id_alumno=%s GROUP BY LOWER(nivel)", (id_alumno,), True
    ) or []
    conteo = {"leve": 0, "medio": 0, "grave": 0, "otros": 0}
    for fila in filas:
        nivel = str(fila["nivel"] or "")
        if "grave" in nivel:
            clave = "grave"
        elif "medio" in nivel:
            clave = "medio"
        elif "leve" in nivel:
            clave = "leve"
        else:
            clave = "otros"
        conteo[clave] += int(fila["total"])
    conteo["total"] = sum(conteo.values())
    return conteo


def crear_pdf_carta_compromiso(datos, ruta_pdf):
    """Rellena la plantilla PDF con los datos del alumno. Devuelve la ruta o None.

    Si faltan las librerías (reportlab, pypdf) o la plantilla, devuelve None y
    deja la causa en MOTIVO_SIN_PDF; entonces se usa el .txt original.
    """
    global MOTIVO_SIN_PDF
    MOTIVO_SIN_PDF = ""
    try:
        from pypdf import PdfReader, PdfWriter
        from reportlab.pdfgen import canvas as lienzo_pdf
        from reportlab.pdfbase.pdfmetrics import stringWidth
    except ImportError:
        MOTIVO_SIN_PDF = "Faltan las librerías para crear PDF. Instálalas con:\npip install reportlab pypdf"
        return None
    if not os.path.exists(PLANTILLA_CARTA_PDF):
        MOTIVO_SIN_PDF = "No se encontró la plantilla:\n" + PLANTILLA_CARTA_PDF
        return None
    try:
        pagina = PdfReader(PLANTILLA_CARTA_PDF).pages[0]
        capa = io.BytesIO()
        lienzo = lienzo_pdf.Canvas(capa, pagesize=(float(pagina.mediabox.width), float(pagina.mediabox.height)))
        lienzo.setFillColorRGB(0.05, 0.1, 0.4)

        def escribir(texto, x, y, ancho_max, tam=11, centrado=False):
            texto = str(texto or "").strip()
            if not texto:
                return
            while tam > 7 and stringWidth(texto, "Helvetica", tam) > ancho_max:
                tam -= 0.5
            lienzo.setFont("Helvetica", tam)
            if centrado:
                lienzo.drawCentredString(x, y, texto)
            else:
                lienzo.drawString(x, y, texto)

        grupo = str(datos.get("grupo") or "")
        m = re.match(r"^(\d+)\s*(.*)$", grupo)
        grado, letra = (m.group(1), m.group(2)) if m else ("", grupo)

        escribir(fecha_larga_es(datos["fecha"], False), 125, 691.9, 175)           # Lugar y fecha
        escribir(datos.get("tutor"), 154, 671.2, 262)                              # Madre / padre / tutor
        escribir(datos.get("alumno"), 199, 650.5, 228)                             # Alumno/a
        escribir(grado, 518.6, 650.5, 24, centrado=True)                           # Grado
        escribir(letra, 92.2, 629.8, 24, centrado=True)                            # Grupo

        marcado = datos.get("marcado")
        if marcado in LINEA_CASILLAS_CARTA:
            lienzo.setFont("Helvetica-Bold", 8)
            lienzo.drawCentredString(47.7, LINEA_CASILLAS_CARTA[marcado] + 0.4, "X")

        lienzo.setFillColorRGB(0.4, 0.4, 0.4)
        lienzo.setFont("Helvetica", 7)
        pie = (f"Generada automáticamente por SAT NEZA HQX el {datos['fecha'].strftime('%d/%m/%Y')}. "
               f"{datos.get('resumen', '')}  Motivo: {datos.get('motivo', '')}")
        lienzo.drawString(42.5, 24, pie[:150])
        lienzo.save()
        capa.seek(0)

        pagina.merge_page(PdfReader(capa).pages[0])
        escritor = PdfWriter()
        escritor.add_page(pagina)
        with open(ruta_pdf, "wb") as archivo:
            escritor.write(archivo)
        return ruta_pdf
    except Exception as error:
        MOTIVO_SIN_PDF = f"No se pudo crear el PDF: {error}"
        return None


def generar_carta_alumno_seleccionado():
    """Botón del Director: genera la Carta Compromiso del alumno elegido en la tabla."""
    alumno = seleccionar_alumno_tabla()
    if not alumno:
        return
    id_alumno = alumno["id_alumno"]
    conteo = contar_reportes_alumno(id_alumno)
    cumple = conteo["grave"] >= 1 or (conteo["leve"] + conteo["medio"]) >= 3

    dialogo = tk.Toplevel(ventana)
    dialogo.title("Generar Carta Compromiso")
    dialogo.geometry("540x430")
    dialogo.configure(bg=COLOR_PANEL)
    dialogo.transient(ventana)
    dialogo.grab_set()

    tk.Label(dialogo, text="Carta Compromiso", font=(FUENTE_TITULO, 19, "bold"),
             bg=COLOR_PANEL, fg=COLOR_AZUL).pack(pady=(16, 4))
    tk.Label(dialogo, text=f"Alumno: {alumno['nombre']}", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 12, "bold")).pack()
    tk.Label(dialogo,
             text=(f"Reportes registrados: {conteo['total']}\n"
                   f"Leves: {conteo['leve']}   ·   Medios: {conteo['medio']}   ·   Graves: {conteo['grave']}"),
             bg=COLOR_PANEL, fg=COLOR_TEXTO, font=(FUENTE_TEXTO, 11), justify="center").pack(pady=(10, 4))
    tk.Label(dialogo,
             text=("✔ Cumple la regla: se recomienda generar la carta." if cumple else
                   "⚠ Aún no alcanza el número de reportes (1 grave o 3 leves/medios)."),
             bg=COLOR_PANEL, fg=COLOR_VERDE if cumple else COLOR_ROJO,
             font=(FUENTE_TEXTO, 10, "bold"), wraplength=480).pack(pady=(0, 10))

    tk.Label(dialogo, text="Situación que se marcará en la carta:", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", padx=30)
    motivo_var = tk.StringVar(value=MOTIVOS_CARTA[0])
    ttk.Combobox(dialogo, textvariable=motivo_var, values=MOTIVOS_CARTA, state="readonly",
                 width=48).pack(padx=30, pady=(4, 8), anchor="w")
    tk.Label(dialogo,
             text=("La carta se crea a partir de la plantilla PDF (nombre del alumno, tutor, grado, grupo, "
                   "fecha y casilla marcada se llenan solos)."),
             bg=COLOR_PANEL, fg=COLOR_SUAVE, font=(FUENTE_TEXTO, 9), wraplength=480, justify="left").pack(padx=30, anchor="w")

    def generar():
        if not cumple and not messagebox.askyesno(
                "Carta Compromiso",
                "Este alumno todavía no alcanza el número de reportes para que la carta se genere "
                "automáticamente (1 grave o 3 leves/medios).\n\n¿Quieres generarla de todos modos?",
                parent=dialogo):
            return
        ultimo = ejecutar_sql(
            "SELECT id_reporte FROM reportes WHERE id_alumno=%s ORDER BY fecha DESC, id_reporte DESC LIMIT 1",
            (id_alumno,), True
        )
        id_reporte = ultimo[0]["id_reporte"] if ultimo else None
        if id_reporte is not None:
            existente = ejecutar_sql(
                "SELECT id_carta FROM cartas_compromiso WHERE id_reporte=%s ORDER BY id_carta DESC LIMIT 1",
                (id_reporte,), True
            )
            if existente:
                # Ventanita propia con sus 3 botones
                decision = {"valor": "salir"}

                ventana_existe = tk.Toplevel(dialogo)
                ventana_existe.title("Carta Compromiso")
                ventana_existe.geometry("420x210")
                ventana_existe.configure(bg=COLOR_PANEL)
                ventana_existe.transient(dialogo)
                ventana_existe.grab_set()

                tk.Label(
                    ventana_existe, text="Carta Compromiso",
                    font=(FUENTE_TITULO, 16, "bold"),
                    bg=COLOR_PANEL, fg=COLOR_AZUL
                ).pack(pady=(16, 6))
                tk.Label(
                    ventana_existe,
                    text="Este alumno ya tiene una carta generada\npara su último reporte.\n\n¿Qué quieres hacer?",
                    bg=COLOR_PANEL, fg=COLOR_TEXTO,
                    font=(FUENTE_TEXTO, 11), justify="center"
                ).pack(pady=(0, 14))

                fila_existe = tk.Frame(ventana_existe, bg=COLOR_PANEL)
                fila_existe.pack()

                def elegir(valor):
                    decision["valor"] = valor
                    ventana_existe.destroy()

                crear_boton(fila_existe, "Abrir la existente", lambda: elegir("abrir"), COLOR_AZUL).pack(side="left", padx=4)
                crear_boton(fila_existe, "Generar nueva", lambda: elegir("nueva"), COLOR_VERDE).pack(side="left", padx=4)
                crear_boton(fila_existe, "Salir", lambda: elegir("salir"), COLOR_AZUL_OSCURO).pack(side="left", padx=4)

                dialogo.wait_window(ventana_existe)

                if decision["valor"] == "salir":
                    return
                if decision["valor"] == "abrir":
                    dialogo.destroy()
                    abrir_carta_compromiso(existente[0]["id_carta"])
                    return
                # Si es "nueva", sigue abajo y genera otra
                id_reporte = None  # carta nueva: no reutiliza la anterior
        if conteo["grave"] >= 1:
            motivo_generacion = f"{conteo['grave']} incidencia(s) Grave(s)"
        elif conteo["leve"] + conteo["medio"] >= 3:
            motivo_generacion = f"{conteo['leve'] + conteo['medio']} incidencias Leves/Medias acumuladas"
        else:
            motivo_generacion = f"Generada por el Director ({conteo['total']} reporte(s))"
        id_carta = generar_carta_compromiso(id_alumno, id_reporte, motivo_generacion, motivo_var.get())
        if not id_carta:
            return
        fila_ruta = ejecutar_sql("SELECT ruta_archivo FROM cartas_compromiso WHERE id_carta=%s", (id_carta,), True)
        ruta = (fila_ruta[0]["ruta_archivo"] if fila_ruta else "") or ""
        dialogo.destroy()
        aviso = f"Carta generada:\n{ruta}"
        if ruta.lower().endswith(".txt") and MOTIVO_SIN_PDF:
            aviso += "\n\nSe creó en .txt porque no fue posible hacer el PDF:\n" + MOTIVO_SIN_PDF
        if messagebox.askyesno("Carta Compromiso", aviso + "\n\n¿Quieres abrirla para imprimirla ahora?"):
            abrir_carta_compromiso(id_carta)

    fila_botones = tk.Frame(dialogo, bg=COLOR_PANEL)
    fila_botones.pack(pady=16)
    crear_boton(fila_botones, "Generar carta", generar, COLOR_VERDE).pack(side="left", padx=5)
    crear_boton(fila_botones, "Cancelar", dialogo.destroy, COLOR_AZUL_OSCURO).pack(side="left", padx=5)


# ---------------------------------------------------------------------
# EDITAR DOCENTE
# ---------------------------------------------------------------------
def editar_docente_seleccionado(tabla):
    """Edita nombre, usuario, estado, grupo y (opcionalmente) la contraseña de un docente."""
    if not es_director_autorizado():
        messagebox.showerror("Acceso restringido", "Solo el Director autorizado puede editar docentes.")
        return
    seleccion = tabla.selection()
    if not seleccion:
        messagebox.showwarning("Editar docente", "Selecciona primero un docente de la tabla.")
        return
    try:
        id_grupo_sel = int(seleccion[0])
    except (ValueError, TypeError):
        return
    filas = ejecutar_sql(
        "SELECT d.id_docente, d.id_usuario, d.nombre, d.apellido, d.id_grupo, g.nombre AS grupo, "
        "u.usuario, u.estado FROM docentes d "
        "INNER JOIN usuarios u ON u.id_usuario=d.id_usuario "
        "INNER JOIN grupos g ON g.id_grupo=d.id_grupo WHERE d.id_grupo=%s",
        (id_grupo_sel,), True
    )
    if not filas:
        messagebox.showwarning("Editar docente", "Ese grupo todavía no tiene docente asignado.\n"
                                                 "Usa «Agregar docente y asignar grupo».")
        return
    docente = filas[0]
    opciones_grupo = sorted({docente["grupo"]} | {fila["nombre"] for fila in obtener_grupos_disponibles()})

    dialogo = tk.Toplevel(ventana)
    dialogo.title("Editar docente")
    dialogo.geometry("460x640")
    dialogo.configure(bg=COLOR_PANEL)
    dialogo.transient(ventana)
    dialogo.grab_set()

    tk.Label(dialogo, text="Editar docente", font=(FUENTE_TITULO, 19, "bold"),
             bg=COLOR_PANEL, fg=COLOR_AZUL).pack(pady=(16, 6))
    cuerpo = tk.Frame(dialogo, bg=COLOR_PANEL)
    cuerpo.pack(fill="x", padx=30)

    campos = {}
    for etiqueta, llave, valor, oculto in (
            ("Nombre(s)", "nombre", docente["nombre"] or "", False),
            ("Apellidos", "apellido", docente["apellido"] or "", False),
            ("Nombre de usuario", "usuario", docente["usuario"] or "", False),
            ("Nueva contraseña (déjala vacía para no cambiarla)", "clave", "", True),
            ("Confirmar nueva contraseña", "confirmar", "", True)):
        tk.Label(cuerpo, text=etiqueta, bg=COLOR_PANEL, fg=COLOR_TEXTO,
                 font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(6, 1))
        entrada = tk.Entry(cuerpo, font=(FUENTE_TEXTO, 11), show="*" if oculto else "")
        entrada.insert(0, valor)
        entrada.pack(fill="x", ipady=3)
        campos[llave] = entrada

    tk.Label(cuerpo, text="Grupo asignado", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(8, 1))
    grupo_var = tk.StringVar(value=docente["grupo"])
    ttk.Combobox(cuerpo, textvariable=grupo_var, values=opciones_grupo, state="readonly").pack(fill="x", ipady=2)

    tk.Label(cuerpo, text="Estado de la cuenta", bg=COLOR_PANEL, fg=COLOR_TEXTO,
             font=(FUENTE_TEXTO, 10, "bold")).pack(anchor="w", pady=(8, 1))
    estado_var = tk.StringVar(value=docente["estado"] if docente["estado"] in ("Activo", "Inactivo") else "Activo")
    ttk.Combobox(cuerpo, textvariable=estado_var, values=("Activo", "Inactivo"), state="readonly").pack(fill="x", ipady=2)
    tk.Label(cuerpo, text="Una cuenta Inactiva no puede iniciar sesión.", bg=COLOR_PANEL, fg=COLOR_SUAVE,
             font=(FUENTE_TEXTO, 9)).pack(anchor="w", pady=(2, 0))

    def guardar():
        nombre = campos["nombre"].get().strip()
        apellido = campos["apellido"].get().strip()
        usuario = campos["usuario"].get().strip()
        clave = campos["clave"].get()
        confirmar = campos["confirmar"].get()
        if not all((nombre, apellido, usuario)):
            messagebox.showwarning("Editar docente", "Nombre, apellidos y usuario son obligatorios.", parent=dialogo)
            return
        if len(usuario) < 4:
            messagebox.showwarning("Editar docente", "El usuario debe tener al menos 4 caracteres.", parent=dialogo)
            return
        if clave or confirmar:
            if len(clave) < 8:
                messagebox.showwarning("Editar docente", "La contraseña debe tener al menos 8 caracteres.", parent=dialogo)
                return
            if clave != confirmar:
                messagebox.showwarning("Editar docente", "La contraseña y su confirmación no coinciden.", parent=dialogo)
                return

        cursor = conexion.cursor()
        try:
            if conexion.in_transaction:
                conexion.commit()
            conexion.start_transaction()
            cursor.execute("SELECT id_usuario FROM usuarios WHERE usuario=%s AND id_usuario<>%s",
                           (usuario, docente["id_usuario"]))
            if cursor.fetchone():
                conexion.rollback()
                messagebox.showwarning("Editar docente", "Ese nombre de usuario ya está ocupado.", parent=dialogo)
                return
            cursor.execute("SELECT id_grupo FROM grupos WHERE nombre=%s", (grupo_var.get(),))
            fila_grupo = cursor.fetchone()
            if not fila_grupo:
                conexion.rollback()
                messagebox.showerror("Editar docente", "El grupo seleccionado no existe.", parent=dialogo)
                return
            nuevo_grupo = fila_grupo[0]
            cursor.execute("SELECT id_docente FROM docentes WHERE id_grupo=%s AND id_docente<>%s FOR UPDATE",
                           (nuevo_grupo, docente["id_docente"]))
            if cursor.fetchone():
                conexion.rollback()
                messagebox.showwarning("Grupo ocupado", "Ese grupo ya tiene otro docente asignado.", parent=dialogo)
                return
            if clave:
                cursor.execute("UPDATE usuarios SET usuario=%s, estado=%s, contrasena=%s WHERE id_usuario=%s",
                               (usuario, estado_var.get(), crear_hash(clave), docente["id_usuario"]))
            else:
                cursor.execute("UPDATE usuarios SET usuario=%s, estado=%s WHERE id_usuario=%s",
                               (usuario, estado_var.get(), docente["id_usuario"]))
            cursor.execute("UPDATE docentes SET nombre=%s, apellido=%s, id_grupo=%s WHERE id_docente=%s",
                           (nombre, apellido, nuevo_grupo, docente["id_docente"]))
            conexion.commit()
        except Error as error:
            conexion.rollback()
            messagebox.showerror("Error al editar docente", str(error), parent=dialogo)
            return
        finally:
            cursor.close()
        dialogo.destroy()
        messagebox.showinfo("Docente actualizado", f"Los datos de {nombre} {apellido} se guardaron correctamente.")
        cargar_datos()
        mostrar_director("Docentes")

    fila_botones = tk.Frame(dialogo, bg=COLOR_PANEL)
    fila_botones.pack(pady=16)
    crear_boton(fila_botones, "Guardar cambios", guardar, COLOR_VERDE).pack(side="left", padx=5)
    crear_boton(fila_botones, "Cancelar", dialogo.destroy, COLOR_AZUL_OSCURO).pack(side="left", padx=5)


# Arranque: ejecutar solo esta versión de la interfaz.
if __name__ == "__main__":
    ventana.configure(bg=COLOR_FONDO)
    if conectar_bd():
        if cargar_datos():
            mostrar_login()
            try:
                ventana.after(8000, programar_actualizacion_automatica)
                ventana.mainloop()
            finally:
                if conexion and conexion.is_connected():
                    conexion.close()
