"""Genera 50 imágenes sintéticas de fallas (pantallas de error, paneles, indicadores LED)
y su archivo de metadatos data/imagenes/imagenes.json.

Cada imagen queda asociada a una falla y a un caso técnico del dataset. Pueden
agregar fotografías reales: copien el archivo a data/imagenes/ y añadan una entrada
al JSON con los mismos campos (origen = "fotografia").

Uso: python -m scripts.generate_images
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

random.seed(7)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "imagenes"
W, H = 640, 480


def font(size, mono=False, bold=False):
    candidatos = (["DejaVuSansMono.ttf", "consola.ttf", "cour.ttf"] if mono else
                  (["DejaVuSans-Bold.ttf", "arialbd.ttf"] if bold else ["DejaVuSans.ttf", "arial.ttf"]))
    for nombre in candidatos:
        for base in ["/usr/share/fonts/truetype/dejavu/", "C:/Windows/Fonts/", "/Library/Fonts/", ""]:
            try:
                return ImageFont.truetype(base + nombre, size)
            except OSError:
                continue
    return ImageFont.load_default()


def ruido(img, cantidad=0.03):
    """Añade un poco de ruido y desenfoque para que no parezcan capturas perfectas."""
    px = img.load()
    for _ in range(int(W * H * cantidad)):
        x, y = random.randrange(W), random.randrange(H)
        r, g, b = px[x, y][:3]
        d = random.randint(-25, 25)
        px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def marco_monitor(d, color=(30, 30, 30)):
    d.rectangle([40, 30, 600, 380], fill=color)
    d.rectangle([290, 380, 350, 430], fill=(60, 60, 60))
    d.rectangle([220, 430, 420, 445], fill=(60, 60, 60))
    return (60, 50, 580, 360)


# ----------------------------------------------------------------------------- dibujos
def pantalla_texto(lineas, fondo, color, mono=True, tam=22):
    img = Image.new("RGB", (W, H), fondo)
    d = ImageDraw.Draw(img)
    y = 40 + random.randint(0, 30)
    for linea in lineas:
        d.text((30 + random.randint(0, 10), y), linea, fill=color, font=font(tam, mono=mono))
        y += tam + 12
    return img


def pantallazo_azul(codigo):
    img = Image.new("RGB", (W, H), random.choice([(16, 113, 170), (0, 90, 158), (20, 100, 180)]))
    d = ImageDraw.Draw(img)
    d.text((40, 60), "Se produjo un problema y el equipo", fill="white", font=font(26))
    d.text((40, 95), "debe reiniciarse.", fill="white", font=font(26))
    d.text((40, 160), f"{random.randint(10, 100)}% completado", fill="white", font=font(20))
    d.text((40, 300), "Código de detención:", fill="white", font=font(18))
    d.text((40, 330), codigo, fill="white", font=font(22, bold=True))
    return img


def bios(mensaje):
    return pantalla_texto(["BIOS POST v2.1  (C) Firmware", "", "CPU: detectado   Memory Test: OK", "", mensaje, "",
                           "Press F1 to Run SETUP"], (0, 0, 0), (200, 200, 200), tam=20)


def artefactos():
    img = Image.new("RGB", (W, H), (20, 20, 40))
    d = ImageDraw.Draw(img)
    for _ in range(120):
        x, y = random.randrange(W), random.randrange(H)
        d.rectangle([x, y, x + random.randint(4, 40), y + random.randint(2, 10)],
                    fill=random.choice([(0, 255, 0), (255, 0, 255), (0, 255, 255), (255, 255, 0)]))
    for _ in range(8):
        x = random.randrange(W)
        d.line([x, 0, x, H], fill=(0, 200, 0), width=2)
    return img


def portatil(pantalla_negra=True, popup=None, derrame=False):
    img = Image.new("RGB", (W, H), (225, 225, 220))
    d = ImageDraw.Draw(img)
    d.polygon([(120, 60), (520, 60), (520, 300), (120, 300)], fill=(40, 40, 40))
    d.rectangle([135, 72, 505, 288], fill=(5, 5, 5) if pantalla_negra else (70, 120, 180))
    d.polygon([(90, 300), (550, 300), (600, 400), (40, 400)], fill=(150, 150, 150))
    for fila in range(4):
        for col in range(13):
            x = 95 + col * 34 + fila * 6
            y = 312 + fila * 20
            d.rectangle([x, y, x + 28, y + 15], fill=(50, 50, 50))
    if derrame:
        d.ellipse([230, 315, 400, 385], fill=(110, 70, 30))
    if popup:
        d.rectangle([290, 200, 500, 280], fill=(240, 240, 240))
        d.text((298, 212), "Batería: 34 %", fill="black", font=font(14, bold=True))
        d.text((298, 240), popup, fill="black", font=font(11))
    if pantalla_negra:
        d.ellipse([505, 380, 515, 390], fill=(0, 200, 0))
    return img


def ventilador_polvo():
    img = Image.new("RGB", (W, H), (60, 60, 65))
    d = ImageDraw.Draw(img)
    cx, cy = 320, 240
    d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=(25, 25, 25))
    for i in range(9):
        import math
        a = i * 2 * math.pi / 9
        d.polygon([(cx, cy), (cx + 140 * math.cos(a), cy + 140 * math.sin(a)),
                   (cx + 140 * math.cos(a + 0.4), cy + 140 * math.sin(a + 0.4))], fill=(45, 45, 45))
    d.ellipse([cx - 35, cy - 35, cx + 35, cy + 35], fill=(80, 80, 80))
    for _ in range(2500):
        x, y = random.gauss(cx, 110), random.gauss(cy, 110)
        r = random.randint(1, 4)
        d.ellipse([x, y, x + r, y + r], fill=(170 + random.randint(0, 40),) * 3)
    for x in range(480, 620, 12):
        d.rectangle([x, 60, x + 6, 420], fill=(120, 110, 100))
    return img


def impresora(mensaje, leds=None):
    img = Image.new("RGB", (W, H), (235, 235, 235))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 120, 580, 400], 20, fill=random.choice([(40, 40, 45), (220, 220, 225)]))
    d.rectangle([120, 90, 520, 130], fill=(200, 200, 200))
    d.rectangle([380, 170, 560, 250], fill=(150, 190, 220))
    d.text((390, 180), mensaje[:22], fill="black", font=font(13, bold=True))
    d.text((390, 205), mensaje[22:44], fill="black", font=font(13))
    d.text((390, 225), mensaje[44:66], fill="black", font=font(13))
    for i, (nombre, color) in enumerate(leds or []):
        d.ellipse([400 + i * 45, 275, 418 + i * 45, 293], fill=color)
        d.text((395 + i * 45, 298), nombre, fill=(120, 120, 120), font=font(11))
    d.rectangle([150, 330, 490, 345], fill=(20, 20, 20))
    return img


def hoja(tipo):
    img = Image.new("RGB", (W, H), (200, 200, 195))
    d = ImageDraw.Draw(img)
    d.rectangle([140, 20, 500, 470], fill="white")
    if tipo == "rayas":
        for y in range(60, 440, 6):
            if random.random() > 0.25:
                d.line([170, y, 470, y], fill=random.choice([(20, 20, 20), (0, 160, 220), (220, 0, 140)]), width=4)
    elif tipo == "color":
        for i, c in enumerate([(0, 170, 230), (220, 0, 130), (240, 240, 240), (20, 20, 20)]):
            d.rectangle([170, 60 + i * 95, 470, 140 + i * 95], fill=c, outline=(200, 200, 200))
        d.text((175, 255), "Amarillo: sin impresión", fill=(150, 150, 150), font=font(14))
    else:  # tóner corrido
        for y in range(60, 430, 22):
            d.text((170, y), "Informe mensual de soporte técnico ....", fill=(60, 60, 60), font=font(14))
        for _ in range(30):
            x, y = random.randint(170, 450), random.randint(60, 430)
            d.line([x, y, x + random.randint(30, 80), y + random.randint(-4, 4)], fill=(140, 140, 140), width=6)
    return img


def router(estados):
    img = Image.new("RGB", (W, H), (210, 215, 220))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 170, 580, 320], 25, fill=random.choice([(250, 250, 250), (30, 30, 35)]))
    for i in range(3):
        d.rectangle([110 + i * 190, 40, 125 + i * 190, 175], fill=(40, 40, 40))
    for i, (nombre, color) in enumerate(estados):
        x = 110 + i * 70
        d.ellipse([x, 230, x + 22, 252], fill=color)
        d.text((x - 6, 262), nombre, fill=(120, 120, 120), font=font(12))
    return img


def consola(lineas):
    return pantalla_texto(lineas, (12, 12, 12), (210, 210, 210), tam=17)


def monitor(contenido):
    img = Image.new("RGB", (W, H), (230, 230, 230))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = marco_monitor(d)
    if contenido == "sin_senal":
        d.rectangle([x0, y0, x1, y1], fill=(0, 0, 0))
        d.rectangle([200, 170, 440, 240], outline=(200, 200, 200), width=2)
        d.text((235, 185), random.choice(["Sin señal", "No Signal"]), fill="white", font=font(24, bold=True))
        d.text((225, 215), "Revise el cable de " + random.choice(["HDMI", "DP", "VGA"]), fill=(180, 180, 180), font=font(13))
    elif contenido == "lineas":
        d.rectangle([x0, y0, x1, y1], fill=(70, 120, 170))
        for _ in range(random.randint(2, 6)):
            x = random.randint(x0, x1)
            d.line([x, y0, x, y1], fill=random.choice([(255, 0, 0), (0, 255, 0), (255, 0, 255), (255, 255, 255)]), width=random.randint(1, 3))
    elif contenido == "pixeles":
        d.rectangle([x0, y0, x1, y1], fill=(240, 240, 240))
        for _ in range(random.randint(4, 10)):
            x, y = random.randint(x0, x1), random.randint(y0, y1)
            d.rectangle([x, y, x + 3, y + 3], fill=(0, 0, 0))
    elif contenido == "borroso":
        sub = Image.new("RGB", (x1 - x0, y1 - y0), "white")
        sd = ImageDraw.Draw(sub)
        for i in range(10):
            sd.text((20, 15 + i * 28), "Documento de texto - resolución 1366x768", fill="black", font=font(16))
        sub = sub.filter(ImageFilter.GaussianBlur(1.8))
        img.paste(sub, (x0, y0))
    elif contenido == "apagado":
        d.rectangle([x0, y0, x1, y1], fill=(10, 10, 10))
        d.ellipse([560, 365, 572, 377], fill=(255, 160, 0))
    elif contenido == "parpadeo":
        d.rectangle([x0, y0, x1, y1], fill=(90, 140, 190))
        for y in range(y0, y1, 14):
            d.rectangle([x0, y, x1, y + 6], fill=(40, 60, 80))
    return img


def proyector(leds=None, proyeccion=None):
    img = Image.new("RGB", (W, H), (45, 45, 50))
    d = ImageDraw.Draw(img)
    if proyeccion:
        if proyeccion == "trapecio":
            d.polygon([(130, 30), (510, 30), (450, 230), (190, 230)], fill=(220, 220, 230))
        else:
            d.rectangle([150, 30, 490, 230], fill=(220, 220, 230))
            for _ in range(random.randint(6, 14)):
                x, y = random.randint(160, 480), random.randint(40, 220)
                r = random.randint(3, 12)
                d.ellipse([x, y, x + r, y + r], fill=random.choice([(255, 255, 255), (230, 230, 120), (150, 220, 150)]))
    d.rounded_rectangle([140, 280, 500, 420], 15, fill=(235, 235, 235))
    d.ellipse([170, 310, 250, 390], fill=(30, 30, 40))
    d.ellipse([190, 330, 230, 370], fill=(90, 110, 150))
    for i, (nombre, color) in enumerate(leds or []):
        d.ellipse([330 + i * 50, 320, 346 + i * 50, 336], fill=color)
        d.text((322 + i * 50, 342), nombre, fill=(90, 90, 90), font=font(11))
    for x in range(420, 490, 10):
        d.line([x, 360, x, 410], fill=(150, 150, 150), width=4)
    return img


VERDE, ROJO, NARANJA, APAGADO = (0, 210, 60), (230, 20, 20), (255, 150, 0), (90, 90, 90)

# (falla, función de dibujo, descripción, etiquetas extra)
PLAN = [
    ("POR-01", lambda: ventilador_polvo(), "Ventilador y disipador de portátil cubiertos de polvo", ["polvo", "ventilador"]),
    ("POR-01", lambda: ventilador_polvo(), "Ventilador obstruido por polvo visto desde la tapa inferior del portátil", ["polvo", "disipador"]),
    ("POR-01", lambda: bios("CPU Fan Error!"), "Pantalla de arranque con el mensaje CPU Fan Error", ["CPU Fan Error", "BIOS"]),
    ("POR-02", lambda: portatil(False, "Conectado, no se está cargando"), "Aviso de batería 'Conectado, no se está cargando' en el portátil", ["batería", "carga"]),
    ("POR-02", lambda: portatil(False, "Conectado, no se está cargando"), "Indicador de batería que no sube de porcentaje con el cargador conectado", ["batería"]),
    ("POR-03", lambda: portatil(True), "Portátil encendido con LED verde y pantalla completamente negra", ["pantalla negra"]),
    ("POR-03", lambda: portatil(True), "Pantalla de portátil sin imagen aunque el equipo está encendido", ["sin imagen"]),
    ("POR-04", lambda: portatil(False, derrame=True), "Teclado de portátil con derrame de café sobre las teclas", ["derrame", "teclado"]),
    ("POR-05", lambda: bios("S.M.A.R.T. Status Bad, Backup and Replace"), "Mensaje de arranque S.M.A.R.T. Status Bad del disco duro", ["SMART", "disco"]),
    ("POR-05", lambda: bios("Hard Disk 1 (3F1) - Error 301"), "Error 301 de disco duro en la pantalla de arranque", ["disco", "error 301"]),
    ("PC-02", lambda: bios("Memory error - long beep repeated"), "Pantalla de error de memoria tras pitidos de arranque", ["memoria", "pitidos"]),
    ("PC-03", lambda: pantallazo_azul("MEMORY_MANAGEMENT"), "Pantallazo azul con código MEMORY_MANAGEMENT", ["pantallazo azul", "BSOD"]),
    ("PC-03", lambda: pantallazo_azul("IRQL_NOT_LESS_OR_EQUAL"), "Pantallazo azul con código IRQL_NOT_LESS_OR_EQUAL", ["pantallazo azul", "BSOD"]),
    ("PC-03", lambda: pantallazo_azul("MEMORY_MANAGEMENT"), "Pantalla azul de Windows reiniciando por error de memoria", ["pantallazo azul"]),
    ("PC-04", lambda: pantalla_texto(["Reboot and Select proper Boot device", "or Insert Boot Media in selected Boot device", "and press a key_"], (0, 0, 0), (220, 220, 220), tam=18), "Mensaje Reboot and Select proper Boot device", ["arranque", "boot"]),
    ("PC-04", lambda: pantalla_texto(["No bootable device -- insert boot disk", "and press any key"], (0, 0, 0), (220, 220, 220), tam=20), "Mensaje No bootable device en pantalla negra", ["arranque"]),
    ("PC-05", lambda: artefactos(), "Artefactos de colores y rayas verdes por falla de la tarjeta gráfica", ["artefactos", "GPU"]),
    ("PC-05", lambda: artefactos(), "Imagen con bloques de colores por sobrecalentamiento de la GPU", ["artefactos"]),
    ("IMP-01", lambda: impresora("Atasco de papel E-02  Abra la cubierta trasera", [("Papel", NARANJA), ("Tinta", APAGADO)]), "Panel de impresora con error de atasco de papel E-02", ["atasco", "papel"]),
    ("IMP-01", lambda: impresora("13.A2.D2 Atasco en la  bandeja 2", [("Error", NARANJA)]), "Panel de impresora láser con atasco en la bandeja", ["atasco"]),
    ("IMP-02", lambda: hoja("rayas"), "Hoja impresa con rayas horizontales blancas por cabezal obstruido", ["rayas", "cabezal"]),
    ("IMP-02", lambda: hoja("color"), "Patrón de inyectores sin el color amarillo", ["inyectores", "color"]),
    ("IMP-02", lambda: hoja("rayas"), "Impresión con franjas y colores faltantes", ["franjas"]),
    ("IMP-03", lambda: impresora("Error de conexión      Wi-Fi E-11", [("Wi-Fi", NARANJA), ("Power", VERDE)]), "Impresora con error de conexión Wi-Fi E-11 y luz Wi-Fi parpadeando", ["wifi", "conexión"]),
    ("IMP-04", lambda: impresora("Almohadillas de tinta  al final de su vida   útil. Contacte soporte", [("Papel", ROJO), ("Tinta", ROJO)]), "Mensaje de almohadillas de tinta al final de su vida útil", ["almohadillas"]),
    ("IMP-04", lambda: impresora("Error de servicio      5B00", [("Papel", ROJO), ("Tinta", ROJO)]), "Luces de papel y tinta parpadeando alternadamente por almohadillas llenas", ["almohadillas", "luces"]),
    ("IMP-05", lambda: hoja("toner"), "Hoja con tóner corrido que se borra al tocarla", ["tóner", "fusor"]),
    ("IMP-05", lambda: impresora("50.1 Error del fusor   Apague y encienda", [("Atención", NARANJA)]), "Panel de impresora láser con error 50.1 del fusor", ["fusor"]),
    ("RTR-01", lambda: router([("PWR", VERDE), ("LOS", ROJO), ("PON", APAGADO), ("WLAN", VERDE), ("LAN", VERDE)]), "ONT con la luz LOS en rojo por pérdida de señal de fibra", ["LOS", "fibra"]),
    ("RTR-01", lambda: router([("PWR", VERDE), ("WAN", ROJO), ("2.4G", VERDE), ("5G", VERDE), ("LAN", VERDE)]), "Router con la luz WAN/Internet en rojo", ["WAN", "internet"]),
    ("RTR-01", lambda: router([("PWR", VERDE), ("INET", NARANJA), ("WLAN", VERDE), ("LAN1", VERDE), ("LAN2", APAGADO)]), "Router con indicador de internet en naranja sin navegación", ["internet"]),
    ("RTR-02", lambda: consola(["Redes Wi-Fi detectadas (2.4 GHz)", "Canal 6: 14 redes", "Canal 1: 3 redes", "Canal 11: 2 redes", "Señal: -48 dBm   Velocidad: 8 Mbps"]), "Análisis de canales Wi-Fi con el canal 6 saturado", ["canal", "interferencia"]),
    ("RTR-03", lambda: consola(["C:\\> ipconfig", "Adaptador de Ethernet:", "   Dirección IPv4 autoconfig.: 169.254.12.87", "   Máscara de subred: 255.255.0.0", "   Puerta de enlace: (vacío)"]), "Salida de ipconfig con dirección 169.254 por falla de DHCP", ["DHCP", "169.254"]),
    ("RTR-03", lambda: consola(["C:\\> ipconfig /renew", "Error: no se pudo contactar con el", "servidor DHCP. Tiempo de espera agotado."]), "Error al renovar la IP: no se pudo contactar con el servidor DHCP", ["DHCP"]),
    ("RTR-04", lambda: router([("PWR", NARANJA), ("WAN", APAGADO), ("WLAN", APAGADO), ("LAN", APAGADO)]), "Router reiniciándose con solo la luz de power encendida", ["reinicio"]),
    ("RTR-05", lambda: router([("PWR", VERDE), ("SYS", NARANJA), ("WAN", NARANJA), ("WLAN", NARANJA), ("LAN", NARANJA)]), "Router con todas las luces parpadeando tras firmware fallido", ["firmware"]),
    ("MON-01", lambda: monitor("sin_senal"), "Monitor mostrando el mensaje Sin señal", ["sin señal"]),
    ("MON-01", lambda: monitor("sin_senal"), "Monitor con aviso No Signal y revisión de cable", ["no signal", "cable"]),
    ("MON-01", lambda: monitor("sin_senal"), "Pantalla negra del monitor con mensaje de entrada sin señal", ["entrada"]),
    ("MON-02", lambda: monitor("parpadeo"), "Imagen de monitor con franjas por parpadeo", ["parpadeo"]),
    ("MON-03", lambda: monitor("lineas"), "Monitor con líneas verticales de colores fijas", ["líneas verticales"]),
    ("MON-03", lambda: monitor("pixeles"), "Pantalla blanca con píxeles muertos visibles", ["píxeles muertos"]),
    ("MON-04", lambda: monitor("borroso"), "Texto borroso en monitor por resolución incorrecta", ["borroso", "resolución"]),
    ("MON-05", lambda: monitor("apagado"), "Monitor apagado con LED ámbar encendido", ["LED ámbar"]),
    ("PRY-01", lambda: proyector([("LAMP", ROJO), ("TEMP", APAGADO), ("ON", VERDE)]), "Proyector con indicador de lámpara en rojo", ["lámpara"]),
    ("PRY-01", lambda: proyector([("LAMP", NARANJA), ("TEMP", APAGADO), ("ON", VERDE)], "manchas"), "Proyector con aviso de lámpara y brillo bajo", ["lámpara", "brillo"]),
    ("PRY-02", lambda: proyector([("LAMP", APAGADO), ("TEMP", NARANJA), ("ON", NARANJA)]), "Proyector con indicador de temperatura parpadeando", ["temperatura"]),
    ("PRY-02", lambda: ventilador_polvo(), "Filtro de aire de proyector saturado de polvo", ["filtro", "polvo"]),
    ("PRY-03", lambda: proyector([("ON", VERDE)], "trapecio"), "Imagen proyectada con deformación trapezoidal", ["trapezoidal", "keystone"]),
    ("PRY-05", lambda: proyector([("ON", VERDE)], "manchas"), "Imagen proyectada con puntos blancos y manchas de color", ["manchas", "DMD"]),
]


def main():
    from scripts.kb_fallas import FALLAS
    fallas = {f["id"]: f for f in FALLAS}
    docs = json.loads((ROOT / "data" / "documentos.json").read_text(encoding="utf-8"))
    casos_por_falla = {}
    for d in docs:
        if d["tipo_documento"] == "caso_tecnico":
            casos_por_falla.setdefault(d["falla_ref"], []).append(d["codigo"])
    OUT.mkdir(parents=True, exist_ok=True)
    metadatos, usados = [], {}
    for i, (falla_id, dibujo, descripcion, etiquetas) in enumerate(PLAN, start=1):
        falla = fallas[falla_id]
        archivo = f"img_{i:03d}_{falla_id.lower()}.png"
        ruido(dibujo()).save(OUT / archivo)
        # se reparte cada imagen entre los casos de la misma falla
        casos = casos_por_falla[falla_id]
        k = usados.get(falla_id, 0)
        usados[falla_id] = k + 1
        metadatos.append({
            "codigo": f"IMG-{i:03d}", "ruta_archivo": f"data/imagenes/{archivo}", "descripcion": descripcion,
            "etiquetas": etiquetas + falla["etiquetas"][:2], "tipo_equipo": falla["tipo"], "categoria": falla["categoria"],
            "doc_codigo": casos[k % len(casos)], "origen": "sintetica",
        })
    (OUT / "imagenes.json").write_text(json.dumps(metadatos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(metadatos)} imágenes generadas en {OUT}")


if __name__ == "__main__":
    main()
