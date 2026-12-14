#!/usr/bin/env python3
"""Genera las transparencias (PPTX) y el guion/escaleta (docs/guion.md).

Uso:
    python herramientas/generar_presentacion.py --repo-url https://github.com/luchuya/rabbitmq-sgdi-2026 \
                                 --autores "Nombre 1, Nombre 2, Nombre 3"
Después, exportar a PDF (PowerPoint: Archivo > Exportar, o `soffice --headless --convert-to pdf`).
Requiere: pip install python-pptx   (opcional: segno o qrcode para dibujar un QR del repositorio)
"""
import argparse
import io
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

RAIZ = Path(__file__).resolve().parents[1]

# ------------------------------------------------------------------ paleta y fuentes
# Identidad visual de la Universidad Complutense de Madrid (granate, vino y dorado),
# la misma que usa la presentación de referencia de la asignatura.
GRANATE, VINO, ORO = "B71234", "8C0E28", "9B8942"
TEXT, SLATE, GRAY, WHITE = "1E1E1E", "4A4A4A", "767676", "FFFFFF"
LIGHT, CARD, LINEA = "FFFFFF", "F3F3F3", "C8C8C8"
ROSA, ORO_L, VINO_L = "F6E3E7", "F1ECDA", "EBD3D9"
NAVY = VINO                       # relleno de franjas y cabeceras
ORANGE, ORANGE_L = GRANATE, ROSA
TEAL, TEAL_L = ORO, ORO_L
RED, RED_L = VINO, ROSA
GREEN, GREEN_L = ORO, ORO_L
BLUE, BLUE_L = SLATE, CARD
PURPLE, PURPLE_L = VINO, VINO_L
FONT, TITULO, MONO = "Arial", "Times New Roman", "Consolas"
PIE = "Sistemas de Gestión de Datos y de la Información · Universidad Complutense de Madrid · Curso 2026/27"


def rgb(h):
    return RGBColor.from_string(h)


# ------------------------------------------------------------------ primitivas
def _runs(p, text, size, color, bold, font, italic=False):
    for i, parte in enumerate(text.split("**")):
        if not parte:
            continue
        r = p.add_run()
        r.text = parte
        f = r.font
        f.size, f.name, f.italic = Pt(size), font, italic
        f.bold = bold or (i % 2 == 1)
        f.color.rgb = rgb(color)


def _bullet(p, char="•", indent=0.28):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(-int(Inches(indent))))
    etree.SubElement(pPr, qn("a:buChar")).set("char", char)


ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def fill_tf(tf, lines, size, color, bold, align, anchor, font, bullets, space_after, margins=0.05,
            italic=False):
    tf.word_wrap = True
    tf.vertical_anchor = ANCHOR[anchor]
    tf.margin_left = tf.margin_right = Inches(margins)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    if isinstance(lines, str):
        lines = [lines]
    for i, linea in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN[align]
        p.space_after = Pt(space_after)
        _runs(p, linea, size, color, bold, font, italic)
        if bullets:
            _bullet(p)


def tx(slide, x, y, w, h, lines, size=17, color=TEXT, bold=False, align="l", anchor="t",
       font=FONT, bullets=False, space_after=6, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_tf(tb.text_frame, lines, size, color, bold, align, anchor, font, bullets, space_after,
            italic=italic)
    return tb


def box(slide, x, y, w, h, lines="", fill=CARD, line=None, size=16, color=TEXT, bold=False,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, align="c", anchor="m", font=FONT, radius=0.12,
        lw=1.5, bullets=False, space_after=4, margins=0.1):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(radius, 0.2 / min(w, h))
    s.shadow.inherit = False
    st = s._element.find(qn('p:style'))
    if st is not None:
        s._element.remove(st)
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(min(lw, 1.25))
    else:
        s.line.fill.background()
    if lines != "":
        fill_tf(s.text_frame, lines, size, color, bold, align, anchor, font, bullets, space_after, margins)
    return s


def arrow(slide, x1, y1, x2, y2, color=GRAY, w=2.5):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(w)
    etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd")).set("type", "triangle")
    return c


def pill(slide, texto, x, y, w, h, fill=ORANGE, color=WHITE, size=12):
    return box(slide, x, y, w, h, texto, fill=fill, size=size, color=color, bold=True, radius=0.5, margins=0.04)


def tabla(slide, x, y, col_w, filas, size=15, row_h=0.62, head_fill=NAVY, first_bold=True,
          head_h=0.5):
    n, m = len(filas), len(filas[0])
    alto = head_h + row_h * (n - 1)
    gf = slide.shapes.add_table(n, m, Inches(x), Inches(y), Inches(sum(col_w)), Inches(alto))
    t = gf.table
    for j, w in enumerate(col_w):
        t.columns[j].width = Inches(w)
    for i in range(n):
        t.rows[i].height = Inches(head_h if i == 0 else row_h)
        for j in range(m):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.1)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = rgb(head_fill)
                col, bold = WHITE, True
            else:
                c.fill.fore_color.rgb = rgb(CARD if i % 2 else WHITE)
                col, bold = TEXT, (j == 0 and first_bold)
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            _runs(p, filas[i][j], size, col, bold, FONT)
    return gf


# ------------------------------------------------------------------ marco de diapositiva
class Deck:
    def __init__(self, repo, autores):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.meta = []
        self.repo, self.autores = repo, autores

    SUBTITULOS = {
        2: "El caso que usamos en toda la charla: una web de venta de entradas",
        3: "Primero los fundamentos; después, un bloque por cada parte del temario, con su demo",
        4: "De las bases de datos que guardan a los brokers que mueven",
        5: "Tres razones para poner un intermediario entre quien envía y quien recibe",
        6: "Del productor al consumidor, pasando por el exchange y la cola",
        7: "Cuatro formas de decidir a qué cola va cada mensaje · Demo 01",
        8: "Cómo evitar perder mensajes por el camino",
        9: "Captura y preprocesamiento de datos de la web · Demo 02",
        10: "Almacenamiento: tres estructuras para guardar mensajes · Demo 03",
        11: "De la cola a una base NoSQL sin duplicar datos · Demo 03",
        12: "Bases de datos distribuidas: replicación con consenso Raft",
        13: "Demo 04: qué pasa cuando se cae un servidor",
        14: "RabbitMQ mueve los datos; Spark y Hadoop los calculan · Demo 05",
        15: "Extracción de información y minería sobre datos en movimiento · Demo 06",
        16: "Dos herramientas parecidas que resuelven problemas distintos",
        17: "Lo que suele salir mal cuando se empieza",
        18: "Saber cuándo usarlo es la mitad del trabajo",
        19: "Tres ideas para llevarse",
        20: "Referencias consultadas",
    }

    def nueva(self, titulo, persona, seg, notas, tema=None, fuentes="", oscura=False):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(GRANATE if oscura else LIGHT)
        n = len(self.meta) + 1
        if not oscura:
            tx(s, 0.6, 0.3, 12.1, 0.65, titulo, size=29, bold=True, anchor="m", font=TITULO)
            sub = self.SUBTITULOS.get(n)
            if sub:
                tx(s, 0.6, 0.93, 12.1, 0.38, sub, size=13, color=SLATE, italic=True, anchor="m")
            if fuentes:
                tx(s, 0.6, 6.76, 11.6, 0.42, "Fuentes: " + fuentes, size=8.5, color=GRAY, anchor="t",
                   space_after=0)
            tx(s, 0.6, 7.2, 10.5, 0.24, PIE, size=7.5, color=GRAY, anchor="m", space_after=0)
            tx(s, 12.2, 7.2, 0.6, 0.24, str(n), size=8, color=GRAY, align="r", anchor="m", space_after=0)
        s.notes_slide.notes_text_frame.text = notas
        self.meta.append({"n": n, "titulo": titulo, "persona": persona, "seg": seg, "notas": notas})
        return s


def qr_png(url):
    """Devuelve un BytesIO con el QR si hay segno o qrcode instalado; si no, None."""
    try:
        import segno
        buf = io.BytesIO()
        segno.make(url, error="m").save(buf, kind="png", scale=8, border=2)
        buf.seek(0)
        return buf
    except ImportError:
        pass
    try:
        import qrcode
        buf = io.BytesIO()
        qrcode.make(url).save(buf, format="PNG")
        buf.seek(0)
        return buf
    except ImportError:
        return None


def enlace(slide, x, y, w, h, url, size=18, color=GRANATE):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = url
    r.font.size, r.font.name, r.font.bold = Pt(size), FONT, True
    r.font.color.rgb = rgb(color)
    tb.click_action.hyperlink.address = url  # no recolorea el texto (el de la run saldría azul)
    return tb


# ================================================================== DIAPOSITIVAS
def construir(d):
    # ---- 1 Portada
    s = d.nueva("Portada", "A", 15, oscura=True, notas=(
        "Buenas. Somos [nombres] y hoy os hablamos de RabbitMQ. En 20 minutos veréis qué es, cómo "
        "encaja en los cinco temas del curso y, sobre todo, lo veremos funcionando con un caso real "
        "inventado: una web de venta de entradas."))
    tx(s, 0.6, 0.55, 9, 0.35, "TRABAJO FINAL · SISTEMAS DE GESTIÓN DE DATOS Y DE LA INFORMACIÓN", size=10.5,
       color="F2C6CF", bold=True)
    tx(s, 0.6, 1.35, 7.6, 1.0, "RabbitMQ", size=58, color=WHITE, bold=True, font=TITULO)
    tx(s, 0.6, 2.45, 7.6, 1.1, "Mensajería fiable para mover datos entre sistemas", size=24,
       color="F6E3E7", italic=True, font=TITULO)
    nombres = [n.strip(" []") for n in d.autores.replace(" · ", ",").split(",") if n.strip(" []")]
    tx(s, 0.6, 3.75, 7.6, 0.3, "INTEGRANTES", size=10.5, color="F2C6CF", bold=True)
    tx(s, 0.6, 4.05, 7.6, 1.0, nombres, size=14, color=WHITE, bold=True, space_after=2)
    tx(s, 0.6, 5.2, 7.6, 0.8, ["Máster en Ingeniería Informática · Curso 2026/27",
                               "Facultad de Informática · Universidad Complutense de Madrid"],
       size=12, color="F6E3E7", space_after=2)
    tx(s, 0.6, 6.05, 7.6, 0.3, "Código y material completo", size=10.5, color="F2C6CF", bold=True)
    enlace(s, 0.6, 6.33, 8.0, 0.4, d.repo, size=13, color=WHITE)
    box(s, 8.75, 0.95, 4.0, 4.85, "", fill=VINO, radius=0.05)
    tx(s, 9.05, 1.2, 3.4, 0.35, "La pregunta de hoy", size=11, color="F2C6CF", bold=True)
    tx(s, 9.05, 1.65, 3.45, 2.3, "¿Qué pasa con los pedidos cuando diez mil personas compran a la vez?",
       size=20, color=WHITE, italic=True, font=TITULO)
    tx(s, 9.05, 4.1, 3.5, 1.5, ["**Pedido**   →   cola", "**Cola**   →   RabbitMQ",
                               "**Garantía**   →   al menos una vez"], size=12, color=WHITE, space_after=7)
    qr = qr_png(d.repo)
    if qr:
        s.shapes.add_picture(qr, Inches(10.3), Inches(5.95), Inches(1.2), Inches(1.2))
    tx(s, 0.6, 7.2, 10.5, 0.24, PIE, size=7.5, color="F2C6CF", anchor="m", space_after=0)

    # ---- 2 Gancho
    s = d.nueva("Viernes, 10:00: salen las entradas del concierto", "A", 45, notas=(
        "Imaginad TicketRush, una web de entradas. A las diez salen a la venta y entran diez mil personas "
        "a la vez. A la izquierda, el servidor recibe todo directamente: se satura, devuelve errores y "
        "se pierden pedidos. A la derecha ponemos RabbitMQ delante: los pedidos esperan en una cola y "
        "los procesadores los van cogiendo a su ritmo. Ese es el hilo de toda la charla."),
        fuentes="Caso ilustrativo propio (TicketRush), usado en todas las demos del repositorio.")
    box(s, 0.6, 1.5, 5.9, 4.1, "", fill=WHITE, line=RED, lw=2)
    box(s, 6.85, 1.5, 5.9, 4.1, "", fill=WHITE, line=GREEN, lw=2)
    pill(s, "SIN COLA", 0.85, 1.65, 1.5, 0.4, fill=RED)
    pill(s, "CON RABBITMQ", 7.1, 1.65, 2.2, 0.4, fill=GREEN)
    box(s, 0.9, 2.7, 2.0, 1.0, ["10.000", "clientes a la vez"], fill=CARD, size=16, bold=True)
    box(s, 4.0, 2.7, 2.2, 1.0, ["Servidor", "web + BD"], fill=RED_L, line=RED, size=16, bold=True)
    arrow(s, 2.95, 3.2, 3.95, 3.2, RED, 4)
    tx(s, 0.85, 4.1, 5.5, 1.3, ["**Error 500** · pedidos perdidos",
                               "El servidor no da abasto y los clientes se van"], size=17, color=RED,
       align="c")
    box(s, 7.1, 2.7, 1.55, 1.0, ["10.000", "clientes"], fill=CARD, size=15, bold=True)
    box(s, 9.1, 2.7, 1.75, 1.0, ["Cola", "RabbitMQ"], fill=ORANGE_L, line=ORANGE, size=16, bold=True)
    box(s, 11.3, 2.7, 1.25, 1.0, ["Workers", "+ BD"], fill=GREEN_L, line=GREEN, size=15, bold=True)
    arrow(s, 8.7, 3.2, 9.05, 3.2, GREEN, 3)
    arrow(s, 10.9, 3.2, 11.25, 3.2, GREEN, 3)
    tx(s, 7.1, 4.1, 5.5, 1.3, ["Los pedidos **esperan su turno**",
                              "Ninguno se pierde; se atienden a ritmo sostenible"], size=17, color=GREEN,
       align="c")
    box(s, 0.6, 5.85, 12.15, 0.8,
        "Idea clave: **un broker convierte un pico de tráfico en una fila ordenada**",
        fill=NAVY, color=WHITE, size=22)

    # ---- 3 Mapa
    s = d.nueva("Hoja de ruta: RabbitMQ y el temario del curso", "A", 20, notas=(
        "Esto es el mapa. Primero fundamentos, para que todos sepamos qué es una cola o un exchange, y "
        "luego recorremos los cinco temas del curso con una demo por tema. Todo el código está en el "
        "repositorio."), fuentes="Temario de la asignatura SGDI 2026–2027.")
    tabla(s, 0.6, 1.4, [4.6, 6.0, 1.55], [
        ["Parte del temario", "Qué veremos de RabbitMQ", "Demo"],
        ["Fundamentos", "Anatomía, exchanges y garantías de entrega", "01"],
        ["Evolución de las bases de datos", "Datos en reposo vs. datos en movimiento", "—"],
        ["BD en la web: captura y preprocesamiento", "Buffer de ingesta, validación y Dead Letter Queue", "02"],
        ["Almacenamiento y bases NoSQL", "Tipos de cola (classic, quorum, stream) y volcado a MongoDB", "03"],
        ["BD distribuidas, Spark y Hadoop", "Clúster con Raft, caída de un nodo, RabbitMQ + Spark", "04 · 05"],
        ["Extracción de información y minería", "Fraude y sentimiento en tiempo real; patrón RPC", "06"],
    ], size=15, row_h=0.68)
    tx(s, 0.6, 6.4, 12, 0.5, "Todo reproducible con  docker compose up -d  y los scripts de  demostraciones/", size=16,
       color=GRAY)

    # ---- 4 Tema 1
    s = d.nueva("De guardar datos a moverlos", "A", 75, notas=(
        "Resumen de la evolución: del modelo relacional, a NoSQL y Big Data. En paralelo nace la "
        "mensajería: AMQP surge en 2003 en JPMorgan y RabbitMQ aparece en 2007. En 2019 llegan las "
        "quorum queues y en 2021 los streams. En 2024, la versión 4.0 elimina el mirroring clásico y "
        "hace AMQP 1.0 protocolo nativo. Lo importante: una BD guarda datos en reposo, un broker "
        "mueve datos en movimiento. No compiten, se complementan."),
        fuentes="rabbitmq.com/blog/2024/08/05/native-amqp (AMQP 2003) · Videla y Williams (2012) · "
                "notas de versión 4.0 (github.com/rabbitmq/rabbitmq-server) · rabbitmq.com/docs/partitions (Raft en 4.3)")
    hitos = [("1970", "Modelo relacional (Codd): los datos viven en tablas"),
             ("2000s", "NoSQL y Big Data: más volumen y más variedad"),
             ("2003", "AMQP nace en JPMorgan: protocolo abierto de mensajería"),
             ("2007", "Primera versión de RabbitMQ (escrito en Erlang)"),
             ("2019–21", "Quorum queues (3.8) y streams (3.9)"),
             ("2024–26", "RabbitMQ 4.x: AMQP 1.0 nativo, sin mirroring clásico; en 4.3 todo lo replicado es Raft")]
    arrow(s, 1.55, 1.6, 1.55, 6.55, ORANGE, 3)
    for i, (a, t) in enumerate(hitos):
        y = 1.5 + i * 0.86
        pill(s, a, 0.62, y + 0.12, 1.2, 0.42, fill=ORANGE, size=13)
        tx(s, 2.05, y, 5.4, 0.8, t, size=16, anchor="m")
    box(s, 7.9, 1.6, 4.85, 1.9, ["**Datos EN REPOSO**", "Bases relacionales, NoSQL, HDFS",
                                "Se guardan y se consultan"], fill=BLUE_L, line=BLUE, size=17)
    box(s, 7.9, 3.7, 4.85, 1.9, ["**Datos EN MOVIMIENTO**", "Brokers de mensajes y streams",
                                "Viajan entre sistemas y se consumen"], fill=ORANGE_L, line=ORANGE, size=17)
    tx(s, 7.9, 5.8, 4.85, 1.0, "RabbitMQ **no sustituye** a una base de datos: es el repartidor que "
       "lleva los datos hasta ella.", size=16, color=SLATE)

    # ---- 5 Broker
    s = d.nueva("¿Para qué sirve un broker de mensajes?", "A", 45, notas=(
        "Tres ventajas. Desacopla: quien envía no necesita que quien recibe esté vivo en ese momento. "
        "Absorbe picos: la cola amortigua. Y reparte y enruta: varios consumidores en paralelo y reglas "
        "para decidir adónde va cada mensaje. Una advertencia: una cola no es una base de datos, los "
        "mensajes están de paso."),
        fuentes="Kleppmann (2017), cap. 11 «Stream Processing» · Videla y Williams (2012)")
    cards = [("Desacopla", "Productor y consumidor no se conocen ni tienen que estar vivos a la vez", BLUE, BLUE_L),
             ("Absorbe picos", "La cola amortigua la carga; los consumidores trabajan a su ritmo", GREEN, GREEN_L),
             ("Reparte y enruta", "Varios consumidores en paralelo y reglas para decidir el destino", PURPLE, PURPLE_L)]
    for i, (t, c, col, bg) in enumerate(cards):
        x = 0.6 + i * 4.1
        box(s, x, 1.6, 3.9, 3.0, "", fill=bg, line=col, lw=2)
        tx(s, x + 0.2, 1.8, 3.5, 0.7, t, size=26, bold=True, color=col)
        tx(s, x + 0.2, 2.7, 3.5, 1.8, c, size=21)
    box(s, 0.6, 5.0, 12.15, 1.2, "Ojo: **una cola no es una base de datos**. Los mensajes están de paso; "
        "lo que importa se persiste en una BD.", fill=NAVY, color=WHITE, size=20)

    # ---- 6 Anatomía
    s = d.nueva("Anatomía de RabbitMQ en 5 piezas", "A", 75, notas=(
        "La cadena completa: el productor nunca escribe directamente en una cola, publica en un "
        "exchange. El exchange mira la clave de enrutado y las reglas, llamadas bindings, y copia el "
        "mensaje a cero, una o varias colas. De la cola lo recoge el consumidor y, cuando termina, "
        "envía el ack. Detalle práctico: una conexión TCP por proceso y varios canales dentro."),
        fuentes="rabbitmq.com/tutorials/amqp-concepts · Especificación AMQP 0-9-1 (rabbitmq.com/resources/specs/amqp0-9-1.pdf)")
    xs = [0.6, 3.55, 6.7, 10.2]
    ws = [2.1, 2.3, 2.6, 2.5]
    nombres = [("Productor", "publica el mensaje", CARD, GRAY), ("Exchange", "decide a qué cola(s)", ORANGE_L, ORANGE),
               ("Cola", "guarda los mensajes", BLUE_L, BLUE), ("Consumidor", "procesa y confirma (ack)", GREEN_L, GREEN)]
    for (n_, sub, bg, col), x, w in zip(nombres, xs, ws):
        box(s, x, 1.7, w, 1.5, ["**" + n_ + "**", sub], fill=bg, line=col, size=17, lw=2)
    arrow(s, 2.7, 2.45, 3.5, 2.45, SLATE)
    arrow(s, 5.85, 2.45, 6.65, 2.45, SLATE)
    arrow(s, 9.3, 2.45, 10.15, 2.45, SLATE)
    tx(s, 2.5, 1.95, 1.2, 0.4, "routing key", size=11, color=GRAY, align="c")
    tx(s, 5.7, 1.95, 1.2, 0.4, "binding", size=11, color=GRAY, align="c")
    tx(s, 9.15, 1.95, 1.2, 0.4, "deliver", size=11, color=GRAY, align="c")
    for i in range(4):
        box(s, 7.0 + i * 0.5, 2.95, 0.38, 0.14, "", fill=BLUE, shape=MSO_SHAPE.RECTANGLE)
    infos = [("Conexión y canales", "Una conexión TCP por proceso y varios canales (ligeros) dentro. "
              "Nunca una conexión por mensaje."),
             ("Virtual host", "Espacio aislado de exchanges, colas y permisos. Útil para separar entornos."),
             ("Ack", "El mensaje no se borra de la cola hasta que el consumidor confirma. "
              "Si muere antes, se reentrega.")]
    for i, (t, c) in enumerate(infos):
        x = 0.6 + i * 4.1
        box(s, x, 3.9, 3.9, 2.6, "", fill=WHITE, line=LINEA)
        tx(s, x + 0.2, 4.05, 3.5, 0.5, t, size=20, bold=True, color=ORANGE)
        tx(s, x + 0.2, 4.65, 3.5, 1.8, c, size=17)

    # ---- 7 Exchanges
    s = d.nueva("Los 4 tipos de exchange", "A", 60, notas=(
        "Cuatro formas de enrutar. Direct: la clave tiene que coincidir exacta. Fanout: copia a todas "
        "las colas, como un grupo de WhatsApp. Topic: patrones; el asterisco es una palabra y la "
        "almohadilla, varias. Headers: mira atributos en lugar de la clave. En la demo 01 publicamos "
        "pedidos de Madrid y Sevilla y vemos en qué cola cae cada uno."),
        fuentes="rabbitmq.com/tutorials/amqp-concepts · Demo 01: demostraciones/01_intercambios/demo_intercambios.py")
    tipos = [("DIRECT", "Coincidencia exacta de la routing key",
              ["pago.ok → q.pagos", "pago.error →", "      q.errores", "pago.otro → ✗ sin ruta"], BLUE, BLUE_L),
             ("FANOUT", "Copia a todas las colas enlazadas",
              ["agotadas →", "q.email", "q.push", "q.analytics"], GREEN, GREEN_L),
             ("TOPIC", "Patrones: * una palabra, # varias",
              ["pedido.rock.madrid", "✓ pedido.*.madrid", "✓ pedido.#", "✗ pedido.jazz.*"], PURPLE, PURPLE_L),
             ("HEADERS", "Mira cabeceras (all / any), no la clave",
              ["tipo=vip y pais=ES", "  → q.vip", "canal=app o", "prioridad=alta", "  → q.app"], ORANGE, ORANGE_L)]
    for i, (n_, regla, ej, col, bg) in enumerate(tipos):
        x = 0.6 + i * 3.07
        box(s, x, 1.55, 2.9, 5.0, "", fill=bg, line=col, lw=2)
        tx(s, x + 0.15, 1.7, 2.6, 0.6, n_, size=24, bold=True, color=col)
        tx(s, x + 0.15, 2.35, 2.6, 1.2, regla, size=16)
        box(s, x + 0.15, 3.7, 2.6, 2.7, ej, fill=WHITE, size=13, font=MONO, align="l", anchor="m",
            space_after=8, margins=0.08)

    # ---- 8 Entrega fiable
    s = d.nueva("Entrega fiable: cuatro seguros", "A", 45, notas=(
        "Cuatro seguros para no perder mensajes. Publisher confirms: el broker avisa al productor de "
        "que ya se hizo cargo. Persistencia: cola durable y mensaje persistente. Ack del consumidor: "
        "no se borra hasta confirmar. Y límite de reentregas con Dead Letter para mensajes venenosos. "
        "La garantía resultante es al menos una vez: puede haber duplicados, así que los consumidores "
        "deben ser idempotentes."),
        fuentes="rabbitmq.com/docs/confirms · rabbitmq.com/docs/reliability · rabbitmq.com/docs/dlx · "
                "rabbitmq.com/docs/quorum-queues (delivery-limit)")
    seguros = [("1 · Publisher confirms", "El broker confirma al productor que se ha hecho cargo del mensaje"),
               ("2 · Persistencia", "Cola durable + mensaje persistente; quorum queues escriben en disco"),
               ("3 · Ack del consumidor", "El mensaje sigue en la cola hasta que se confirma; si el consumidor muere, se reentrega"),
               ("4 · Dead Letter + límite", "Lo rechazado o reintentado demasiadas veces va a otra cola, no se pierde")]
    for i, (t, c) in enumerate(seguros):
        x = 0.6 + i * 3.07
        box(s, x, 1.6, 2.9, 3.4, "", fill=WHITE, line=ORANGE, lw=2)
        tx(s, x + 0.15, 1.75, 2.6, 0.8, t, size=19, bold=True, color=ORANGE)
        tx(s, x + 0.15, 2.65, 2.6, 2.3, c, size=16)
    box(s, 0.6, 5.35, 12.15, 1.15, "Garantía real: **AL MENOS UNA VEZ**  →  puede haber duplicados  →  "
        "consumidores **idempotentes**", fill=NAVY, color=WHITE, size=22)

    # ---- 9 Tema 2
    s = d.nueva("Capturar datos de la web y limpiarlos en el camino", "B", 120, notas=(
        "Tema 2: captura y preprocesamiento. La web de TicketRush publica pedidos en RabbitMQ y el "
        "validador, que es el preprocesamiento, parsea el JSON, comprueba campos, normaliza fechas y "
        "ciudades y descarta duplicados. Lo bueno va a la cola limpia. Lo malo no ensucia la base de "
        "datos: se rechaza sin reencolar y RabbitMQ lo manda a la Dead Letter Queue para revisarlo. "
        "[Lanzar demo 02 o poner el vídeo de respaldo y enseñar estado_colas.py --dlq 5.]"),
        fuentes="rabbitmq.com/docs/dlx · Kleppmann (2017), cap. 11 · Demo 02: demostraciones/02_ingesta_validacion/")
    box(s, 0.5, 1.6, 2.1, 1.0, ["Web · app", "webhooks de pago"], fill=CARD, size=14, bold=True)
    box(s, 3.0, 1.6, 1.9, 1.0, "pedidos.raw", fill=BLUE_L, line=BLUE, size=15, bold=True, font=MONO)
    box(s, 5.3, 1.6, 2.2, 1.0, ["Validador", "(preprocesa)"], fill=ORANGE_L, line=ORANGE, size=15, bold=True)
    box(s, 7.9, 1.6, 2.0, 1.0, "pedidos.clean", fill=GREEN_L, line=GREEN, size=15, bold=True, font=MONO)
    box(s, 10.3, 1.6, 2.45, 1.0, ["MongoDB · Spark", "(destino final)"], fill=CARD, size=14, bold=True)
    for a, b in [(2.6, 3.0), (4.9, 5.3), (7.5, 7.9), (9.9, 10.3)]:
        arrow(s, a, 2.1, b, 2.1, SLATE, 2.5)
    arrow(s, 6.4, 2.6, 6.4, 3.3, RED, 2.5)
    box(s, 5.1, 3.3, 2.6, 0.9, "pedidos.dlq", fill=RED_L, line=RED, size=15, bold=True, font=MONO)
    tx(s, 7.8, 3.4, 4.9, 0.8, "nack(requeue=False) → exchange de dead letter → DLQ", size=14, color=RED)
    box(s, 0.6, 4.45, 5.9, 1.95, ["**El validador:**", "1. Parsear JSON  2. Comprobar campos",
                                 "3. Normalizar fechas y ciudades", "4. Descartar duplicados (order_id)"],
        fill=WHITE, line=LINEA, size=16, align="l", anchor="m", space_after=3, margins=0.2)
    box(s, 6.85, 4.45, 5.9, 1.95, ["**Qué acaba en la DLQ:**", "JSON roto · falta un campo",
                                  "precio negativo · «entradas: muchas»", "fecha imposible"],
        fill=WHITE, line=LINEA, size=16, align="l", anchor="m", space_after=3, margins=0.2)
    tx(s, 0.6, 6.4, 12.1, 0.3, "productor_web.py  →  validador.py  →  estado_colas.py --dlq 5", size=13,
       font=MONO, color=SLATE)

    # ---- 10 Tipos de cola
    s = d.nueva("Dónde viven los mensajes: classic, quorum y stream", "B", 75, notas=(
        "Tema 3: almacenamiento. Tres tipos de estructura. Classic: la original, en un solo nodo desde "
        "la 4.0. Quorum: cola replicada con Raft; el confirm solo se envía cuando la mayoría la ha "
        "guardado. Stream: un log de solo añadir; leer no borra, así que se puede releer desde el "
        "principio, como en los sistemas NoSQL orientados a log. En la demo 03 lo vemos: la segunda "
        "lectura de una cola sale vacía, la de un stream no."),
        fuentes="rabbitmq.com/docs/quorum-queues · rabbitmq.com/docs/streams · rabbitmq.com/docs/persistence-conf · "
                "rabbitmq.com/docs/compare/kafka")
    tabla(s, 0.6, 1.5, [2.4, 3.2, 3.3, 3.25], [
        ["", "Classic", "Quorum", "Stream"],
        ["Replicación", "No (un solo nodo en 4.x)", "Sí, con Raft", "Sí, log replicado"],
        ["Al consumir", "El mensaje se borra tras el ack", "El mensaje se borra tras el ack", "No se borra: se puede releer"],
        ["Almacenamiento", "Local, persistencia por mensaje", "Log replicado con Raft; fsync antes del confirm", "Log replicado de solo añadir"],
        ["Pensado para", "Colas transitorias, de mucha rotación, en un nodo", "Reparto de trabajo con seguridad y alta disponibilidad", "Fan-out, replay y grandes acumulaciones"],
    ], size=15, row_h=0.9)
    box(s, 0.6, 5.85, 12.15, 0.7, "Demo 03:  tipos_de_cola.py  →  2.ª lectura de classic/quorum = vacía · "
        "2.ª lectura del stream = sigue ahí", fill=NAVY, color=WHITE, size=18)

    # ---- 11 NoSQL
    s = d.nueva("RabbitMQ + NoSQL: forman equipo", "B", 75, notas=(
        "El patrón típico: un consumidor lee de la cola y guarda en una base NoSQL, en nuestro caso "
        "MongoDB. Dos detalles importantes. Primero, el ack se envía después de escribir; si el proceso "
        "cae a mitad, el mensaje se reentrega. Segundo, usamos upsert con índice único por order_id, "
        "así que una reentrega no crea un documento duplicado: el consumidor es idempotente. "
        "Dependiendo del caso, el destino podría ser Cassandra para mucha escritura o Neo4j para "
        "relaciones entre clientes."),
        fuentes="rabbitmq.com/docs/confirms · Documentación de MongoDB (update con upsert) · "
                "Demo 03: demostraciones/03_persistencia/consumidor_mongo.py")
    box(s, 0.6, 1.7, 2.7, 1.2, ["pedidos.clean", "(cola)"], fill=BLUE_L, line=BLUE, size=17, bold=True)
    box(s, 4.3, 1.7, 3.2, 1.2, ["Consumidor", "idempotente"], fill=ORANGE_L, line=ORANGE, size=17, bold=True)
    box(s, 8.5, 1.7, 4.25, 1.2, ["MongoDB", "upsert por order_id + índice único"], fill=GREEN_L, line=GREEN,
        size=16, bold=True)
    arrow(s, 3.3, 2.3, 4.25, 2.3, SLATE, 3)
    arrow(s, 7.5, 2.3, 8.45, 2.3, SLATE, 3)
    tx(s, 4.0, 3.0, 4.2, 0.5, "ack DESPUÉS de escribir", size=15, color=ORANGE, bold=True, align="c")
    box(s, 0.6, 3.8, 5.9, 2.6, ["**Por qué es seguro**", "Si el proceso cae antes del ack, el mensaje se reentrega",
                               "El upsert evita documentos duplicados",
                               "El mismo pedido dos veces = un solo documento"],
        fill=WHITE, line=LINEA, size=16, align="l", space_after=6, margins=0.25, bullets=False)
    box(s, 6.85, 3.8, 5.9, 2.6, ["**Y con el resto de NoSQL del curso**", "Cassandra: escritura masiva y sostenida",
                                "Neo4j: relaciones entre clientes y compras",
                                "CouchDB / Cosmos DB: documentos replicados"],
        fill=WHITE, line=LINEA, size=16, align="l", space_after=6, margins=0.25)

    # ---- 12 Clúster Raft
    s = d.nueva("Clúster y quorum queues: la mayoría decide", "C", 120, notas=(
        "Tema 4: sistemas distribuidos. Una quorum queue tiene un líder y seguidores. El productor "
        "habla con el líder, que replica el mensaje con Raft, y solo confirma cuando la mayoría, aquí "
        "dos de tres, lo tiene guardado. Si cae el líder, los seguidores eligen uno nuevo. Si se pierde "
        "la mayoría, la cola deja de aceptar operaciones: en términos de CAP, prioriza consistencia "
        "sobre disponibilidad. Para conectar sedes distintas existen Federation y Shovel. Y un dato de "
        "actualidad: desde la 4.3 todo lo replicado en RabbitMQ usa Raft."),
        fuentes="Ongaro y Ousterhout (2014), Raft, USENIX ATC · rabbitmq.com/docs/quorum-queues · "
                "rabbitmq.com/docs/clustering · rabbitmq.com/docs/partitions · rabbitmq.com/docs/shovel")
    box(s, 0.5, 1.8, 1.7, 1.0, "Productor", fill=CARD, size=16, bold=True)
    box(s, 3.7, 1.7, 2.7, 1.1, ["rabbit1", "LÍDER"], fill=ORANGE, color=WHITE, size=17, bold=True)
    box(s, 2.4, 4.0, 2.3, 1.0, ["rabbit2", "seguidor"], fill=TEAL_L, line=TEAL, size=16, bold=True)
    box(s, 5.1, 4.0, 2.3, 1.0, ["rabbit3", "seguidor"], fill=TEAL_L, line=TEAL, size=16, bold=True)
    arrow(s, 2.2, 2.3, 3.65, 2.3, SLATE, 3)
    arrow(s, 4.3, 2.8, 3.6, 3.95, TEAL, 3)
    arrow(s, 5.8, 2.8, 6.2, 3.95, TEAL, 3)
    tx(s, 6.4, 3.15, 1.4, 0.4, "replica (Raft)", size=13, color=TEAL, bold=True)
    box(s, 0.6, 5.4, 6.8, 1.15, "El **confirm** llega al productor cuando la **mayoría** (2 de 3) ya lo ha guardado",
        fill=NAVY, color=WHITE, size=17)
    tx(s, 7.85, 1.6, 4.95, 5.2, [
        "**Quórum = mayoría**: ⌊N/2⌋+1. Con 3 nodos se tolera 1 caída",
        "Si cae el líder, los seguidores **eligen otro** (Raft)",
        "Sin mayoría la cola **no acepta operaciones**: prioriza consistencia sobre disponibilidad (CAP)",
        "**Federation** y **Shovel** conectan clústeres o sedes distintas",
        "**4.3:** metadatos (Khepri), quorum queues y streams usan Raft"],
       size=17, bullets=True, space_after=10)

    # ---- 13 Demo caída
    s = d.nueva("Demo en directo: tumbamos un nodo", "C", 90, notas=(
        "Momento de la demo. Levantamos el clúster de tres nodos, lanzamos el publicador que manda "
        "trescientos mensajes numerados y, mientras corre, paramos un contenedor con docker stop. "
        "Veréis que el publicador detecta el fallo, reconecta a otro nodo y sigue. Al final el "
        "consumidor audita la secuencia: lo esperado es cero huecos y quizá algún duplicado, que es "
        "lo normal con entrega al menos una vez. Para más efecto, parad el nodo que es líder: "
        "se ve con rabbitmq-queues quorum_status. [Tener grabado el vídeo de respaldo.]"),
        fuentes="rabbitmq.com/docs/quorum-queues · Demo 04: demostraciones/04_cluster_quorum/")
    pasos = [("1", "Levantar el clúster de 3 nodos"), ("2", "Lanzar el publicador (300 mensajes numerados)"),
             ("3", "Parar un nodo: docker stop rabbit2"), ("4", "El publicador reconecta; el consumidor audita la secuencia")]
    for i, (n_, t) in enumerate(pasos):
        y = 1.6 + i * 1.12
        box(s, 0.6, y, 0.7, 0.85, n_, fill=ORANGE, color=WHITE, size=24, bold=True, shape=MSO_SHAPE.OVAL)
        tx(s, 1.5, y, 4.6, 0.9, t, size=17, anchor="m")
    box(s, 0.6, 6.1, 5.5, 0.6, "Esperado: **0 huecos** · duplicados = normales", fill=GREEN_L, line=GREEN, size=15)
    box(s, 6.4, 1.6, 6.35, 5.1, [
        "# 1. clúster",
        "docker compose -f docker-compose.cluster.yml up -d",
        "",
        "# 2. publicar y auditar (2 terminales)",
        "python demostraciones/04_cluster_quorum/publicador_cluster.py",
        "python demostraciones/04_cluster_quorum/consumidor_cluster.py",
        "",
        "# 3. ¿quién es el líder? y tumbar un nodo",
        "docker exec rabbit1 rabbitmq-queues \\",
        "    quorum_status pedidos.quorum",
        "docker stop rabbit2"],
        fill="1E1E1E", color="F2E4E7", size=11, font=MONO, align="l", anchor="m", space_after=2, margins=0.25)

    # ---- 14 Spark/Hadoop
    s = d.nueva("RabbitMQ + Spark + Hadoop: quién hace qué", "C", 75, notas=(
        "Cómo encaja RabbitMQ con Spark y Hadoop. RabbitMQ mueve y enruta; Spark y Hadoop calculan sobre "
        "volumen. Spark no trae una fuente nativa de RabbitMQ, así que usamos un patrón muy común: un "
        "consumidor vacía la cola en lotes y deja ficheros JSON en una zona de aterrizaje; en un clúster "
        "sería HDFS. Spark Structured Streaming vigila esa carpeta, agrega ventas por ciudad y concierto "
        "y escribe Parquet. El ack se hace tras cerrar el fichero y los ficheros se renombran al terminar, "
        "así Spark nunca lee a medias."),
        fuentes="Spark Structured Streaming Programming Guide (spark.apache.org/docs/latest/streaming) · "
                "Demo 05: demostraciones/05_spark/")
    etapas = [("Productores", CARD, GRAY), ("RabbitMQ\npedidos.clean", ORANGE_L, ORANGE),
              ("vaciar_a_\njsonl.py", BLUE_L, BLUE), ("Zona de aterrizaje\n(carpeta · HDFS)", PURPLE_L, PURPLE),
              ("Spark\nStructured\nStreaming", GREEN_L, GREEN), ("Parquet\ny cuadros", CARD, GRAY)]
    for i, (t, bg, col) in enumerate(etapas):
        x = 0.55 + i * 2.07
        box(s, x, 1.65, 1.8, 1.4, t.split("\n"), fill=bg, line=col, size=14, bold=True)
        if i:
            arrow(s, x - 0.25, 2.35, x - 0.02, 2.35, SLATE, 2.5)
    box(s, 0.6, 3.5, 7.3, 3.0, ["**Por qué este patrón**",
                               "Spark no incluye una fuente nativa de RabbitMQ (sí ficheros, Kafka, sockets…)",
                               "ack tras cerrar el fichero: si el proceso cae, no se pierde nada",
                               "Fichero oculto + renombrado: Spark nunca lee a medias"],
        fill=WHITE, line=LINEA, size=16, align="l", space_after=6, margins=0.25)
    box(s, 8.2, 3.5, 4.55, 3.0, ["**Y Hadoop**",
                                "HDFS haría de zona de aterrizaje",
                                "Mismo código: basta cambiar la ruta a hdfs://…",
                                "Spark/YARN reparten el cálculo entre nodos"],
        fill=WHITE, line=LINEA, size=16, align="l", space_after=6, margins=0.25)

    # ---- 15 Minería
    s = d.nueva("Minería de datos en tiempo real", "B", 90, notas=(
        "Tema 5: extracción de información y minería. Un topic exchange recibe compras y reseñas. Un "
        "consumidor detecta ráfagas con una ventana deslizante por IP: veinte compras en un minuto "
        "dispara una alerta de fraude. Otro hace análisis de sentimiento con un léxico sencillo y "
        "publica reseñas negativas o positivas. Y el patrón RPC permite pedir una predicción a un "
        "modelo por RabbitMQ. Honestidad: son técnicas sencillas para ilustrar el patrón; en producción "
        "usaríamos modelos entrenados, por ejemplo de HuggingFace."),
        fuentes="Kleppmann (2017), cap. 11 · rabbitmq.com/tutorials/tutorial-six-python (RPC) · "
                "Demo 06: demostraciones/06_mineria/")
    filas = [("tr.eventos\ncompra.*", "detector_fraude\nventana deslizante por IP", "alerta.fraude\n≥20 compras / 60 s", 1.55, ORANGE),
             ("tr.eventos\nresena.*", "analizador_resenas\nsentimiento (léxico)", "resena.negativa\nresena.positiva", 3.15, GREEN),
             ("cliente RPC\nreply_to + correlation_id", "servidor_rpc\nmodelo de predicción", "respuesta\nprob. de agotarse", 4.75, PURPLE)]
    for a, b, c, y, col in filas:
        box(s, 0.6, y, 3.4, 1.25, a.split("\n"), fill=CARD, size=15, bold=True, font=FONT)
        box(s, 4.6, y, 3.9, 1.25, b.split("\n"), fill=WHITE, line=col, lw=2.5, size=15, bold=True)
        box(s, 9.1, y, 3.65, 1.25, c.split("\n"), fill=WHITE, line=col, size=15, bold=True)
        arrow(s, 4.0, y + 0.62, 4.55, y + 0.62, SLATE, 2.5)
        arrow(s, 8.5, y + 0.62, 9.05, y + 0.62, SLATE, 2.5)
    tx(s, 0.6, 6.15, 12.1, 0.7, "Técnicas sencillas para ilustrar el patrón. En producción: modelos entrenados "
       "(p. ej. modelos de HuggingFace).", size=15, color=SLATE)

    # ---- 16 Kafka
    s = d.nueva("RabbitMQ vs. Kafka: ¿cuál elijo?", "C", 60, notas=(
        "La pregunta del millón. RabbitMQ es un broker de colas con enrutado flexible; Kafka es un log "
        "distribuido y particionado. En RabbitMQ una cola borra tras el ack; en Kafka se retiene según "
        "política. Pero ojo: desde la 3.9 RabbitMQ también tiene streams, que son un log, así que la "
        "frontera se difumina. Regla práctica: tareas, RPC y enrutado complejo, RabbitMQ; analítica "
        "masiva y reproducción de eventos, Kafka. Y una cautela: parte de esta comparativa viene de la "
        "documentación del propio RabbitMQ, así que conviene contrastarla."),
        fuentes="rabbitmq.com/docs/compare/kafka (fuente del fabricante: contrastar) · "
                "kafka.apache.org/documentation (Design) · Kleppmann (2017), cap. 11")
    tabla(s, 0.6, 1.5, [2.3, 5.0, 4.85], [
        ["", "RabbitMQ", "Apache Kafka"],
        ["Modelo", "Broker de colas y exchanges (+ streams)", "Log distribuido, particionado y replicado"],
        ["Tras consumir", "Cola: se borra tras el ack · Stream: se conserva", "Se conserva según la retención; cada grupo lleva su offset"],
        ["Enrutado", "Muy flexible: direct, topic, headers…", "Por topic y clave de partición"],
        ["Orden", "Por cola", "Por partición"],
        ["Encaja mejor", "Tareas, RPC, microservicios, rutas complejas", "Streaming de eventos, analítica, reproducción masiva"],
    ], size=15, row_h=0.72)
    box(s, 0.6, 5.95, 12.15, 0.65, "Desde la 3.9 RabbitMQ también tiene un **log** (streams): la frontera se difumina",
        fill=NAVY, color=WHITE, size=19)

    # ---- 17 Buenas prácticas
    s = d.nueva("Errores típicos y cómo evitarlos", "C", 45, notas=(
        "Seis errores que todo el mundo comete. Colas que crecen sin límite: poned límites y TTL y "
        "vigilad la profundidad. Olvidar el ack. Abrir una conexión por mensaje. No usar prefetch. "
        "Mensajes venenosos que se reintentan siempre: delivery-limit y dead letter. Y tratar la cola "
        "como una base de datos. Con el panel de gestión se ve casi todo esto."),
        fuentes="rabbitmq.com/docs/confirms (prefetch, ack) · rabbitmq.com/docs/quorum-queues (delivery-limit) · "
                "rabbitmq.com/docs/dlx · Roy (2017)")
    tabla(s, 0.6, 1.5, [4.7, 7.45], [
        ["Error típico", "Cómo evitarlo"],
        ["La cola crece sin control", "Límites de longitud, TTL, DLX y vigilar la profundidad en el panel"],
        ["Olvidar el ack", "ack manual tras procesar; si no, el mensaje queda «unacked»"],
        ["Una conexión por mensaje", "Una conexión por proceso y canales dentro"],
        ["Sin prefetch", "basic_qos: limita los mensajes en vuelo por consumidor"],
        ["Mensajes «venenosos» que se reintentan siempre", "delivery-limit (quorum) + dead letter"],
        ["Tratar la cola como una base de datos", "Persistir el resultado en una BD; la cola solo transporta"],
    ], size=15, row_h=0.72)

    # ---- 18 Cuándo sí / no
    s = d.nueva("¿Cuándo sí y cuándo no?", "C", 30, notas=(
        "Para cerrar el bloque técnico: RabbitMQ brilla en tareas en segundo plano, desacoplar "
        "microservicios, enrutado por reglas y picos de tráfico. No es lo mejor para un histórico "
        "reproducible a gran escala, ni como almacén de datos, ni para colas efímeras de latencia "
        "mínima con quorum."),
        fuentes="rabbitmq.com/docs/quorum-queues («When not to use quorum queues») · rabbitmq.com/docs/compare/kafka")
    box(s, 0.6, 1.6, 5.95, 4.9, ["**Sí, RabbitMQ**", "Tareas en segundo plano (correos, PDFs, pagos)",
                                "Desacoplar microservicios", "Enrutado por reglas", "RPC y colas de trabajo con garantías",
                                "Absorber picos de tráfico"], fill=GREEN_L, line=GREEN, lw=2, size=20, align="l",
        space_after=10, margins=0.3, anchor="m")
    box(s, 6.8, 1.6, 5.95, 4.9, ["**Mejor otra herramienta**", "Histórico reproducible a gran escala (streams o Kafka)",
                                "Almacenar datos para consultarlos (una BD)",
                                "Colas efímeras con latencia mínima (quorum no es lo ideal)",
                                "Orden global estricto"], fill=RED_L, line=RED, lw=2, size=20, align="l",
        space_after=10, margins=0.3, anchor="m")

    # ---- 19 Conclusiones
    s = d.nueva("Conclusiones", "A", 30, notas=(
        "Tres ideas para llevaros. Uno: RabbitMQ mueve datos, no los guarda. Dos: es fiable si lo "
        "configuras bien: confirms, ack, quorum y consumidores idempotentes. Tres: encaja en todo el "
        "curso, de la ingesta a la minería. Todo está en el repositorio: clonad, docker compose up y en "
        "dos minutos funciona. ¿Preguntas?"),
        fuentes="Repositorio del trabajo: " + d.repo)
    ideas = [("1", "Mueve datos, no los guarda", "El destino final son las BD, Spark o NoSQL"),
             ("2", "Fiable si lo configuras bien", "Confirms + ack + quorum + consumidores idempotentes"),
             ("3", "Encaja en todo el curso", "Ingesta, NoSQL, sistemas distribuidos, Spark y minería de datos")]
    for i, (n_, t, c) in enumerate(ideas):
        x = 0.6 + i * 4.1
        box(s, x, 1.55, 3.9, 3.0, "", fill=CARD)
        tx(s, x + 0.25, 1.7, 0.8, 0.9, n_, size=44, bold=True, color=GRANATE, font=TITULO)
        tx(s, x + 0.25, 2.65, 3.45, 0.8, t, size=19, bold=True)
        tx(s, x + 0.25, 3.5, 3.45, 1.0, c, size=14, color=SLATE)
    box(s, 0.6, 4.85, 8.2, 1.7, ["**Pruébalo en 2 minutos**", "git clone " + d.repo,
                               "docker compose up -d   →   http://localhost:15672",
                               "pip install -r requirements.txt"],
        fill="1E1E1E", color="F2E4E7", size=13, font=MONO, align="l", margins=0.3, space_after=5)
    qr = qr_png(d.repo)
    if qr:
        s.shapes.add_picture(qr, Inches(9.3), Inches(4.3), Inches(2.2), Inches(2.2))
    tx(s, 9.2 if not qr else 11.6, 5.2, 3.5, 1.0, "¿Preguntas?", size=36, bold=True, color=GRANATE, font=TITULO)

    # ---- 20 Fuentes
    s = d.nueva("Fuentes", "-", 0, notas="Diapositiva de referencia. No se presenta.")
    tx(s, 0.6, 1.4, 6.0, 5.3, [
        "**Documentación oficial de RabbitMQ**",
        "rabbitmq.com/docs/quorum-queues · /streams · /confirms",
        "/reliability · /dlx · /clustering · /partitions",
        "/shovel · /persistence-conf · /compare/kafka",
        "rabbitmq.com/tutorials/amqp-concepts",
        "rabbitmq.com/tutorials/tutorial-six-python",
        "Especificación AMQP 0-9-1 (rabbitmq.com/resources/specs)",
        "Notas de versión 4.0 · github.com/rabbitmq/rabbitmq-server"],
       size=14, space_after=5)
    tx(s, 6.9, 1.4, 5.9, 5.3, [
        "**Libros y artículos**",
        "Videla, A. y Williams, J. (2012). RabbitMQ in Action. Manning.",
        "Roy, G. M. (2017). RabbitMQ in Depth. Manning.",
        "Kleppmann, M. (2017). Designing Data-Intensive Applications. O'Reilly, cap. 11.",
        "Ongaro, D. y Ousterhout, J. (2014). In Search of an Understandable Consensus Algorithm (Raft). USENIX ATC.",
        "**Otras documentaciones**",
        "Apache Spark: Structured Streaming Programming Guide (spark.apache.org)",
        "Apache Kafka: Documentation, «Design» (kafka.apache.org)"],
       size=14, space_after=5)
    tx(s, 0.6, 6.5, 12, 0.4, "Material completo y código: " + d.repo, size=13, color=GRAY)


# ================================================================== guion.md
def escribir_guion(d, ruta):
    t = 0
    lineas = ["# Guion y escaleta (20 min)", "",
              "> Generado por `herramientas/generar_presentacion.py`. Tiempos orientativos; ensayad con cronómetro.", "",
              "| Diap. | Minuto | Duración | Quién | Título |", "|---|---|---|---|---|"]
    for m in d.meta:
        if m["seg"]:
            ini = f"{t // 60}:{t % 60:02d}"
            lineas.append(f"| {m['n']} | {ini} | {m['seg']} s | {m['persona']} | {m['titulo']} |")
            t += m["seg"]
    lineas += ["", f"**Total: {t // 60}:{t % 60:02d}** (el máximo permitido es 20:00 + turno de preguntas).",
               "", "Personas A, B y C = reparto sugerido entre los tres miembros del grupo.", "", "---", ""]
    for m in d.meta:
        if m["seg"]:
            lineas += [f"## {m['n']}. {m['titulo']}  ·  {m['persona']}  ·  {m['seg']} s", "", m["notas"], ""]
    lineas += ["---", "", "## Preguntas probables y respuesta corta", "",
               "- **¿Por qué no Kafka?** Depende del caso: para tareas, RPC y enrutado flexible encaja mejor "
               "RabbitMQ; para streaming masivo con reproducción, Kafka. Además RabbitMQ tiene streams desde la 3.9.",
               "- **¿Qué pasa si se cae el consumidor?** El mensaje no se ha confirmado (ack), así que "
               "RabbitMQ lo reentrega a otro consumidor.",
               "- **¿Garantiza *exactly-once*?** No: garantiza *al menos una vez*. Por eso los consumidores "
               "deben ser idempotentes (upsert por order_id en la demo 03).",
               "- **¿Y si se pierde la mayoría de nodos?** Las quorum queues dejan de aceptar operaciones: "
               "priorizan consistencia sobre disponibilidad.",
               "- **¿RabbitMQ sustituye a una base de datos?** No: transporta datos; el almacenamiento "
               "duradero es de la BD.",
               "- **¿Por qué el sentimiento es tan simple?** Es una ilustración del patrón; en producción "
               "se usarían modelos entrenados (HuggingFace).", ""]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-url", default="https://github.com/luchuya/rabbitmq-sgdi-2026")
    ap.add_argument("--autores", default="Luis Fernando Uchuya Contreras · Maryam Delfani Hidalgo · Gustavo Patricio Pérez Chávez")
    ap.add_argument("--salida", default=str(RAIZ / "presentacion" / "RabbitMQ_SGDI.pptx"))
    args = ap.parse_args()

    d = Deck(args.repo_url, args.autores)
    construir(d)
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    d.prs.save(args.salida)
    total = escribir_guion(d, RAIZ / "documentos" / "guion.md")
    print(f"{len(d.meta)} diapositivas -> {args.salida}")
    print(f"Duración estimada: {total // 60}:{total % 60:02d}")


if __name__ == "__main__":
    main()
