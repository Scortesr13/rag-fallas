"""Genera el dataset del proyecto en data/*.json.

- equipos.json          ~40 equipos con características distintas por tipo
- documentos.json       90 casos técnicos + 30 fichas de solución + 7 manuales largos
- usuarios.json         usuarios de prueba
- consultas_prueba.json las 10 consultas del experimento con respuesta esperada

Todo el contenido es sintético (creado para el proyecto) y se marca así en el
campo `fuente`. Uso:  python -m scripts.generate_dataset
"""
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from scripts.kb_fallas import EQUIPOS_CATALOGO, FALLAS, TECNOLOGIA

random.seed(42)
DATA = Path(__file__).resolve().parent.parent / "data"
FUENTE_SINTETICA = "Caso sintético creado para el proyecto"

NOMBRE_TIPO = {
    "portatil": "portátiles", "pc_escritorio": "computadores de escritorio", "impresora": "impresoras",
    "router": "routers y equipos de red", "monitor": "monitores", "proyector": "proyectores",
}
UBICACIONES = ["Sala de sistemas 1", "Sala de sistemas 2", "Biblioteca", "Laboratorio de electrónica",
               "Oficina de admisiones", "Decanatura", "Auditorio", "Sala de profesores"]
TECNICOS = ["Santiago Cortés", "Jhonatan Ocampo", "Técnico de turno"]
TIPO_LEGIBLE = {"portatil": "portátil", "pc_escritorio": "PC de escritorio", "impresora": "impresora",
                "router": "router", "monitor": "monitor", "proyector": "proyector"}
ETIQUETA_ATRIBUTO = {"ram_gb": "RAM (GB)", "temperatura_cpu_c": "temperatura CPU (°C)", "temperatura_gpu_c": "temperatura GPU (°C)",
                     "desgaste_bateria_pct": "desgaste de batería (%)", "voltaje_cargador_v": "voltaje del cargador (V)",
                     "voltaje_adaptador_v": "voltaje del adaptador (V)", "contador_tinta_residual_pct": "contador de tinta residual (%)",
                     "fuente_w": "fuente (W)", "frecuencia_hz": "frecuencia (Hz)", "altitud_msnm": "altitud (m s. n. m.)"}
APERTURAS = [
    "El usuario reporta que {s}.",
    "Se recibe solicitud de soporte: {s}.",
    "La persona encargada de la sala informa que {s}.",
    "Reporte telefónico: {s}.",
]


def rango(v):
    """Convierte la especificación de un atributo en un valor concreto."""
    if isinstance(v, tuple):
        return random.randint(v[0], v[1])
    if isinstance(v, list):
        return random.choice(v)
    return v


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


# ----------------------------------------------------------------------------- equipos
def caracteristicas_equipo(tipo: str, modelo: str) -> dict:
    if tipo == "portatil":
        return {"cpu": random.choice(["Intel Core i5-1135G7", "Intel Core i7-1255U", "AMD Ryzen 5 5500U"]),
                "ram_gb": random.choice([8, 16]), "almacenamiento": random.choice(["SSD 256GB", "SSD 512GB", "HDD 1TB"]),
                "pantalla_pulgadas": 15.6}
    if tipo == "pc_escritorio":
        return {"cpu": random.choice(["Intel Core i5-10500", "Intel Core i7-11700", "AMD Ryzen 5 5600G"]),
                "ram_gb": random.choice([8, 16, 32]), "fuente_w": random.choice([260, 450, 550]),
                "gpu": random.choice(["Integrada", "GTX 1650", "RTX 3060"])}
    if tipo == "impresora":
        tec = TECNOLOGIA[modelo]
        return {"tecnologia": tec, "color": tec == "inyeccion", "conexiones": ["usb", "wifi"] + (["ethernet"] if tec == "laser" else []),
                "ppm": 33 if tec == "inyeccion" else 40}
    if tipo == "router":
        return {"bandas": ["2.4GHz", "5GHz"], "puertos_lan": random.choice([3, 4]),
                "estandar": random.choice(["Wi-Fi 5 (802.11ac)", "Wi-Fi 6 (802.11ax)"]),
                "tipo_acceso": random.choice(["fibra (ONT)", "cable", "router neutro"])}
    if tipo == "monitor":
        return {"tamano_pulgadas": random.choice([23.8, 24, 27]), "panel": random.choice(["IPS", "VA"]),
                "resolucion_nativa": "1920x1080", "entradas": random.choice([["HDMI", "VGA"], ["HDMI", "DisplayPort", "VGA"]])}
    if tipo == "proyector":
        return {"tecnologia": TECNOLOGIA[modelo], "lumenes": random.choice([3300, 3600, 4000]),
                "resolucion": random.choice(["XGA 1024x768", "WXGA 1280x800"]), "vida_lampara_h": random.choice([6000, 10000])}
    return {}


def generar_equipos():
    equipos, n = [], 1
    for tipo, modelos in EQUIPOS_CATALOGO.items():
        for marca, modelo in modelos:
            for _ in range(2 if tipo != "proyector" else 3):
                equipos.append({
                    "codigo": f"EQ-{n:03d}", "tipo": tipo, "marca": marca, "modelo": modelo,
                    "serial": f"SN{random.randint(10**7, 10**8 - 1)}",
                    "ubicacion": random.choice(UBICACIONES),
                    "fecha_compra": iso(datetime(2020, 1, 1) + timedelta(days=random.randint(0, 1500))),
                    "caracteristicas": caracteristicas_equipo(tipo, modelo),
                })
                n += 1
    return equipos


# ----------------------------------------------------------------------------- casos
def atributos_caso(falla: dict, equipo: dict) -> dict:
    """Atributos técnicos medidos en el incidente: cambian según el tipo de equipo y la falla."""
    tipo, car = equipo["tipo"], equipo["caracteristicas"]
    if tipo == "portatil":
        base = {"sistema_operativo": random.choice(["Windows 10", "Windows 11"]), "ram_gb": car["ram_gb"],
                "almacenamiento": car["almacenamiento"]}
    elif tipo == "pc_escritorio":
        base = {"sistema_operativo": random.choice(["Windows 10", "Windows 11"]), "cpu": car["cpu"]}
    elif tipo == "impresora":
        base = {"tecnologia": car["tecnologia"], "contador_paginas": random.randint(3000, 40000),
                "conexion": random.choice(car["conexiones"])}
    elif tipo == "router":
        base = {"firmware": random.choice(["1.1.4 Build 2023", "3.0.2", "V5R020C10S115", "7.12.1"]),
                "bandas_activas": random.choice([["2.4GHz"], ["2.4GHz", "5GHz"]]),
                "isp": random.choice(["Claro", "Movistar", "ETB", "Tigo"])}
    elif tipo == "monitor":
        base = {"tamano_pulgadas": car["tamano_pulgadas"], "entrada": random.choice(car["entradas"])}
    else:  # proyector
        base = {"tecnologia": car["tecnologia"], "horas_lampara": random.randint(500, 4000)}
    for k, v in falla["atributos"].items():
        base[k] = rango(v)
    return base


def texto_caso(falla, equipo, sintoma, codigos, atributos, estado, pasos_txt):
    partes = [random.choice(APERTURAS).format(s=sintoma)]
    partes.append(f"Equipo afectado: {TIPO_LEGIBLE[equipo['tipo']]} {equipo['marca']} {equipo['modelo']} (ubicación: {equipo['ubicacion']}).")
    if codigos:
        partes.append("Mensaje o código observado: " + ", ".join(f"'{c}'" for c in codigos) + ".")
    detalles = ", ".join(f"{ETIQUETA_ATRIBUTO.get(k, k.replace('_', ' '))}: {v if not isinstance(v, list) else '/'.join(map(str, v))}" for k, v in atributos.items())
    partes.append(f"Datos técnicos registrados: {detalles}.")
    partes.append(f"Diagnóstico: {falla['diagnostico']}")
    if estado == "resuelto":
        partes.append(f"Causa raíz: {falla['causa']}.")
        partes.append("Solución aplicada: " + pasos_txt)
        partes.append(f"Resultado: {falla['resultado']}")
    else:
        partes.append(f"Causa probable: {falla['causa']}. El caso queda {estado.replace('_', ' ')} a la espera de repuesto o de nueva revisión.")
    return " ".join(partes)


def generar_casos(equipos):
    casos, n = [], 1
    for falla in FALLAS:
        compatibles = [e for e in equipos if e["tipo"] == falla["tipo"]
                       and ("tecnologia" not in falla or e["caracteristicas"].get("tecnologia") == falla["tecnologia"])]
        for variante in range(3):
            eq = random.choice(compatibles)
            sintoma = falla["sintomas"][variante]
            fecha = datetime(2025, 1, 6) + timedelta(days=random.randint(0, 690), hours=random.randint(7, 18))
            estado = random.choices(["resuelto", "en_proceso", "abierto"], weights=[8, 1, 1])[0]
            codigos = random.sample(falla["codigos"], k=min(len(falla["codigos"]), random.randint(1, 2))) if falla["codigos"] and random.random() < 0.8 else []
            atributos = atributos_caso(falla, eq)
            pasos = [{"orden": i + 1, "accion": p} for i, p in enumerate(falla["pasos"])]
            # en algunos casos se registran solo los pasos que realmente se hicieron
            if estado == "resuelto" and random.random() < 0.4:
                pasos = pasos[: random.randint(3, len(pasos))]
            pasos_txt = " ".join(f"{p['orden']}) {p['accion']}." for p in pasos)
            doc = {
                "codigo": f"CASO-{n:04d}",
                "titulo": falla["titulo"] + f" ({eq['marca']} {eq['modelo']})",
                "tipo_documento": "caso_tecnico",
                "idioma": "es",
                "fecha": iso(fecha),
                "fuente": FUENTE_SINTETICA,
                "contenido_texto": texto_caso(falla, eq, sintoma, codigos, atributos, estado, pasos_txt),
                "metadatos": {
                    "autor": random.choice(TECNICOS), "categoria": falla["categoria"], "tipo_equipo": falla["tipo"],
                    "marca": eq["marca"], "modelo": eq["modelo"], "etiquetas": falla["etiquetas"],
                },
                "equipo_codigo": eq["codigo"],
                "falla_ref": falla["id"],
                "sintomas": [sintoma],
                "atributos_tecnicos": atributos,
                "diagnostico": {"pruebas_realizadas": falla["pruebas"][: random.randint(1, len(falla["pruebas"]))]},
                "estado": estado,
            }
            if codigos:
                doc["codigos_error"] = codigos
            if estado == "resuelto":
                doc["diagnostico"]["causa_raiz"] = falla["causa"]
                doc["pasos_solucion"] = pasos
                doc["tiempo_resolucion_min"] = random.randint(20, 240)
            casos.append(doc)
            n += 1
    return casos


# ----------------------------------------------------------------------------- fichas
def generar_fichas():
    fichas = []
    for falla in FALLAS:
        pasos = " ".join(f"{i + 1}. {p}." for i, p in enumerate(falla["pasos"]))
        codigos = ("Códigos o mensajes asociados: " + ", ".join(f"'{c}'" for c in falla["codigos"]) + ". ") if falla["codigos"] else ""
        texto = (
            f"Ficha de solución: {falla['titulo']}. Aplica a {NOMBRE_TIPO[falla['tipo']]}. "
            f"Síntomas típicos: {'; '.join(falla['sintomas'])}. {codigos}"
            f"Causa más probable: {falla['causa']}. Pruebas recomendadas: {', '.join(falla['pruebas'])}. "
            f"Procedimiento: {pasos} Verificación: {falla['resultado']} Prevención: {falla['prevencion']}"
        )
        doc = {
            "codigo": f"FICHA-{falla['id']}",
            "titulo": f"Ficha de solución: {falla['titulo']}",
            "tipo_documento": "ficha_solucion",
            "idioma": "es",
            "fecha": iso(datetime(2024, 6, 1) + timedelta(days=random.randint(0, 200))),
            "fuente": FUENTE_SINTETICA,
            "contenido_texto": texto,
            "metadatos": {"autor": "Equipo de soporte", "categoria": falla["categoria"], "tipo_equipo": falla["tipo"],
                          "marca": "Varias", "etiquetas": falla["etiquetas"]},
            "falla_ref": falla["id"],
            "pasos_solucion": [{"orden": i + 1, "accion": p} for i, p in enumerate(falla["pasos"])],
            "estado": "vigente",
        }
        if falla["codigos"]:
            doc["codigos_error"] = falla["codigos"]
        if "tecnologia" in falla:
            doc["aplica_tecnologia"] = falla["tecnologia"]
        fichas.append(doc)
    return fichas


# ----------------------------------------------------------------------------- manuales
INTRO = {
    "portatil": "Los portátiles concentran en poco espacio el procesador, la batería, la pantalla y el sistema de refrigeración, por lo que una falla en un componente suele afectar a otros. Esta guía reúne las fallas más frecuentes registradas por el equipo de soporte y el procedimiento recomendado para cada una.",
    "pc_escritorio": "Los computadores de escritorio permiten reemplazar componentes con facilidad, lo que facilita el diagnóstico por sustitución: probar con una pieza en buen estado para aislar la falla. Esta guía describe las fallas más comunes y un orden de revisión que va de lo simple a lo complejo.",
    "impresora": "Las impresoras de oficina combinan partes mecánicas, consumibles y conexión de red. Muchas fallas se resuelven sin herramientas si se sigue un orden de diagnóstico. Esta guía cubre impresoras de inyección de tinta, de tanques de tinta y láser.",
    "router": "Los routers y equipos de red conectan la institución con el proveedor de internet y reparten la conexión entre los dispositivos. Antes de cambiar configuraciones conviene leer los indicadores LED, que permiten ubicar la falla en el proveedor, en el router o en el equipo del usuario.",
    "monitor": "Los monitores fallan con menos frecuencia que otros equipos, pero muchas fallas de imagen se atribuyen al monitor cuando en realidad están en el cable, en la configuración o en la tarjeta gráfica. Esta guía ayuda a distinguir esos casos.",
    "proyector": "Los proyectores de las salas y auditorios trabajan muchas horas seguidas y generan bastante calor. La mayoría de sus fallas se relacionan con la lámpara, la ventilación y la selección de la fuente de entrada.",
}
HERRAMIENTAS = {
    "portatil": "destornilladores de precisión, pulsera antiestática, aire comprimido, alcohol isopropílico, multímetro y un monitor externo",
    "pc_escritorio": "destornillador de estrella, pulsera antiestática, probador de fuentes, memoria USB de arranque y piezas de repuesto para pruebas por sustitución",
    "impresora": "paños sin pelusa, guantes, linterna, el software del fabricante y papel del gramaje recomendado",
    "router": "un computador con puerto de red, cable de red, el manual del fabricante, la clave de administración y un multímetro",
    "monitor": "cables HDMI, DisplayPort y VGA de prueba, un segundo equipo y pantallas de color sólido para pruebas",
    "proyector": "paño de microfibra, aire comprimido, lámpara y filtro de repuesto y un cable HDMI de prueba",
}
MANTENIMIENTO = {
    "portatil": "Se recomienda revisar cada seis meses el estado de la batería con el informe de batería, limpiar el teclado y las rejillas, actualizar el BIOS y los controladores, y verificar el estado del disco. Los usuarios deben evitar usar el equipo sobre la cama y transportarlo apagado.",
    "pc_escritorio": "Cada seis meses se debe abrir el chasis para retirar el polvo de ventiladores y disipadores, revisar que los cables internos estén asegurados, verificar los voltajes en el BIOS y aplicar las actualizaciones de Windows y de controladores. Los equipos deben estar conectados a una UPS o regulador.",
    "impresora": "Se recomienda imprimir una página de prueba semanal en las impresoras de tinta, limpiar los rodillos cada tres meses, revisar el nivel de consumibles y mantener actualizado el firmware. El papel debe almacenarse en un lugar seco.",
    "router": "Se recomienda revisar mensualmente el registro del sistema, actualizar el firmware cuando el fabricante publique correcciones de seguridad, cambiar la clave de administración por defecto y mantener un respaldo de la configuración.",
    "monitor": "Basta con limpiar la pantalla con un paño seco de microfibra, revisar el estado de los cables y mantener actualizados los controladores de video de los equipos conectados.",
    "proyector": "Se recomienda limpiar el filtro de aire cada 100 horas, revisar el contador de horas de la lámpara cada mes, limpiar el lente con microfibra y apagar siempre el proyector con el botón para que complete el ciclo de enfriamiento.",
}


def seccion_falla(i, falla):
    sintomas = "; ".join(falla["sintomas"])
    codigos = (" Los mensajes o códigos asociados son: " + ", ".join(f"'{c}'" for c in falla["codigos"]) + ".") if falla["codigos"] else ""
    pasos = "\n".join(f"{j + 1}. {p}." for j, p in enumerate(falla["pasos"]))
    return (
        f"### 3.{i} {falla['titulo']}\n\n"
        f"Síntomas. Los usuarios suelen reportar que {sintomas}.{codigos}\n\n"
        f"Causas. {falla['manual_extra']} En los casos registrados por el equipo de soporte la causa más común fue {falla['causa']}.\n\n"
        f"Diagnóstico. {falla['diagnostico']} Las pruebas recomendadas son: {', '.join(falla['pruebas'])}.\n\n"
        f"Procedimiento recomendado.\n{pasos}\n\n"
        f"Verificación. {falla['resultado']}\n\n"
        f"Prevención. {falla['prevencion']}\n"
    )


def generar_manuales():
    manuales = []
    for tipo in NOMBRE_TIPO:
        fallas = [f for f in FALLAS if f["tipo"] == tipo]
        secciones = "\n".join(seccion_falla(i + 1, f) for i, f in enumerate(fallas))
        texto = (
            f"# Guía de diagnóstico y mantenimiento de {NOMBRE_TIPO[tipo]}\n\n"
            f"## 1. Alcance\n\n{INTRO[tipo]} El documento está dirigido a técnicos de soporte y a las personas encargadas del mantenimiento de las salas.\n\n"
            f"## 2. Herramientas y precauciones\n\nPara seguir los procedimientos se necesitan {HERRAMIENTAS[tipo]}. Antes de abrir cualquier equipo se debe apagar, desconectar de la corriente y descargarse de electricidad estática. Se deben respaldar los datos del usuario antes de cualquier intervención que pueda afectar el almacenamiento.\n\n"
            f"## 3. Fallas frecuentes\n\n{secciones}\n"
            f"## 4. Mantenimiento preventivo\n\n{MANTENIMIENTO[tipo]}\n\n"
            f"## 5. Registro del caso\n\nToda intervención se debe registrar en el sistema con los síntomas, los códigos de error observados, las pruebas realizadas, la causa raíz y los pasos de solución, adjuntando fotografías cuando ayuden a entender la falla."
        )
        manuales.append({
            "codigo": f"MAN-{tipo.upper()}",
            "titulo": f"Guía de diagnóstico y mantenimiento de {NOMBRE_TIPO[tipo]}",
            "tipo_documento": "manual",
            "idioma": "es",
            "fecha": iso(datetime(2024, 3, 1) + timedelta(days=random.randint(0, 90))),
            "fuente": "Manual interno redactado para el proyecto",
            "contenido_texto": texto,
            "metadatos": {"autor": "Equipo de soporte", "categoria": "guia_diagnostico", "tipo_equipo": tipo,
                          "marca": "Varias", "etiquetas": ["manual", "diagnóstico", "mantenimiento"]},
            "secciones": ["Alcance", "Herramientas y precauciones"] + [f["titulo"] for f in fallas] + ["Mantenimiento preventivo", "Registro del caso"],
            "version": "1.0",
            "estado": "vigente",
        })
    # manual general de seguridad
    texto = (
        "# Guía general de seguridad eléctrica y protección contra descargas electrostáticas\n\n"
        "## 1. Por qué importa\n\nLa electricidad estática acumulada en el cuerpo puede superar varios miles de voltios y dañar componentes electrónicos sin que la persona lo note. Además, algunos equipos conservan energía en sus condensadores incluso desconectados.\n\n"
        "## 2. Antes de abrir un equipo\n\nApague el equipo desde el sistema operativo, desconecte el cable de poder y los periféricos y, en portátiles, retire la batería si es removible. Presione el botón de encendido durante diez segundos para descargar la energía residual. Use una pulsera antiestática conectada a una parte metálica del chasis o toque una superficie metálica conectada a tierra.\n\n"
        "## 3. Fuentes de poder y monitores\n\nNo abra fuentes de poder ni tarjetas de alimentación de monitores si no tiene formación en electrónica: sus condensadores pueden conservar carga peligrosa durante minutos. Las fuentes dañadas se reemplazan completas.\n\n"
        "## 4. Lámparas y fusores\n\nLas lámparas de proyector y los fusores de impresoras láser trabajan a altas temperaturas. Espere al menos 30 minutos después de apagar el equipo antes de manipularlos. Las lámparas de proyector contienen mercurio y deben desecharse como residuo peligroso.\n\n"
        "## 5. Instalación eléctrica\n\nConecte los equipos a tomacorrientes con polo a tierra y use reguladores de voltaje o UPS. En zonas con tormentas frecuentes desconecte los equipos que no estén en uso. Evite las regletas en cadena porque sobrecargan el circuito.\n\n"
        "## 6. Líquidos\n\nSi un equipo recibe un derrame de líquido, apáguelo de inmediato, desconéctelo y no lo vuelva a encender hasta que esté completamente seco y revisado."
    )
    manuales.append({
        "codigo": "MAN-SEGURIDAD", "titulo": "Guía general de seguridad eléctrica y protección contra descargas electrostáticas",
        "tipo_documento": "manual", "idioma": "es", "fecha": "2024-02-15T12:00:00Z",
        "fuente": "Manual interno redactado para el proyecto", "contenido_texto": texto,
        "metadatos": {"autor": "Equipo de soporte", "categoria": "seguridad", "tipo_equipo": "general", "marca": "Varias",
                      "etiquetas": ["seguridad", "ESD", "electricidad"]},
        "secciones": ["Por qué importa", "Antes de abrir un equipo", "Fuentes de poder y monitores", "Lámparas y fusores", "Instalación eléctrica", "Líquidos"],
        "version": "1.0", "estado": "vigente",
    })
    return manuales


# ----------------------------------------------------------------------------- usuarios y consultas de prueba
USUARIOS = [
    {"codigo": "USR-01", "nombre": "Santiago Cortés", "rol": "tecnico", "correo": "santiago.tecnico@demo.local"},
    {"codigo": "USR-02", "nombre": "Jhonatan Ocampo", "rol": "tecnico", "correo": "jhonatan.tecnico@demo.local"},
    {"codigo": "USR-03", "nombre": "Coordinación de salas", "rol": "coordinador", "correo": "salas@demo.local"},
]

CONSULTAS_PRUEBA = [
    {"id": "Q01", "pregunta": "¿Qué hago si el portátil se apaga solo después de un rato de uso y el ventilador suena muy fuerte?",
     "filtros": {"tipo_equipo": "portatil"}, "doc_esperado": "MAN-PORTATIL", "terminos_relevancia": ["pasta térmica"],
     "respuesta_esperada": "Es sobrecalentamiento: limpiar ventilador y disipador con aire comprimido, cambiar la pasta térmica y verificar temperaturas por debajo de 80 °C."},
    {"id": "Q02", "pregunta": "La batería del portátil dice conectado pero no se está cargando, ¿qué reviso?",
     "filtros": {"tipo_equipo": "portatil"}, "doc_esperado": "MAN-PORTATIL", "terminos_relevancia": ["cargador", "ACPI"],
     "respuesta_esperada": "Probar con un cargador original, generar powercfg /batteryreport, reinstalar el controlador de batería ACPI, actualizar BIOS y cambiar batería o cargador si están dañados."},
    {"id": "Q03", "pregunta": "Al prender el computador suenan pitidos largos y no sale imagen",
     "filtros": {"tipo_equipo": "pc_escritorio"}, "doc_esperado": "MAN-PC_ESCRITORIO", "terminos_relevancia": ["pitidos", "memoria"],
     "respuesta_esperada": "Es un error de memoria RAM: limpiar contactos, reasentar los módulos, probarlos uno por uno y ejecutar MemTest86."},
    {"id": "Q04", "pregunta": "Windows se reinicia con pantallazo azul MEMORY_MANAGEMENT",
     "filtros": {"tipo_equipo": "pc_escritorio"}, "doc_esperado": "MAN-PC_ESCRITORIO", "terminos_relevancia": ["MEMORY_MANAGEMENT"],
     "respuesta_esperada": "Revisar minidumps con BlueScreenView, desactivar XMP, actualizar el controlador de video, ejecutar sfc /scannow y el diagnóstico de memoria."},
    {"id": "Q05", "pregunta": "La impresora Epson dice que las almohadillas de tinta llegaron al final de su vida útil",
     "filtros": {"tipo_equipo": "impresora"}, "doc_esperado": "MAN-IMPRESORA", "terminos_relevancia": ["almohadillas"],
     "respuesta_esperada": "Reemplazar las almohadillas o instalar un depósito externo de tinta residual y reiniciar el contador con la herramienta de servicio."},
    {"id": "Q06", "pregunta": "Las hojas de la impresora láser salen con el tóner que se borra al pasar el dedo",
     "filtros": {"tipo_equipo": "impresora"}, "doc_esperado": "MAN-IMPRESORA", "terminos_relevancia": ["fusor", "tóner"],
     "respuesta_esperada": "Falla del fusor: verificar el tipo de papel, revisar la vida útil del fusor y reemplazarlo dejándolo enfriar antes."},
    {"id": "Q07", "pregunta": "El router tiene la luz de internet en rojo y ningún equipo navega",
     "filtros": {"tipo_equipo": "router"}, "doc_esperado": "MAN-ROUTER", "terminos_relevancia": ["WAN"],
     "respuesta_esperada": "Revisar LEDs y la luz LOS, verificar el cable de fibra o WAN, reiniciar ONT y router y, si persiste, reportar al proveedor."},
    {"id": "Q08", "pregunta": "Los computadores reciben una dirección 169.254 y no tienen red",
     "filtros": {"tipo_equipo": "router"}, "doc_esperado": "MAN-ROUTER", "terminos_relevancia": ["DHCP", "169.254"],
     "respuesta_esperada": "El servidor DHCP no asigna direcciones: verificar que esté habilitado, ampliar el rango, reducir la concesión y renovar con ipconfig."},
    {"id": "Q09", "pregunta": "El monitor muestra el mensaje Sin señal aunque el PC está encendido",
     "filtros": {"tipo_equipo": "monitor"}, "doc_esperado": "MAN-MONITOR", "terminos_relevancia": ["sin señal", "entrada"],
     "respuesta_esperada": "Verificar la entrada seleccionada en el monitor, conectar el cable a la tarjeta gráfica dedicada, probar otro cable y otro equipo."},
    {"id": "Q10", "pregunta": "El proyector se apaga en plena clase y el indicador de temperatura parpadea",
     "filtros": {"tipo_equipo": "proyector"}, "doc_esperado": "MAN-PROYECTOR", "terminos_relevancia": ["filtro", "temperatura"],
     "respuesta_esperada": "Limpiar o cambiar el filtro de aire, liberar las rejillas de ventilación y activar el modo de gran altitud."},
]


def main():
    DATA.mkdir(exist_ok=True)
    equipos = generar_equipos()
    documentos = generar_casos(equipos) + generar_fichas() + generar_manuales()
    for nombre, datos in [("equipos", equipos), ("documentos", documentos), ("usuarios", USUARIOS),
                          ("consultas_prueba", CONSULTAS_PRUEBA)]:
        (DATA / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    tipos = {}
    for d in documentos:
        tipos[d["tipo_documento"]] = tipos.get(d["tipo_documento"], 0) + 1
    print(f"equipos: {len(equipos)} | documentos: {len(documentos)} {tipos} | consultas de prueba: {len(CONSULTAS_PRUEBA)}")


if __name__ == "__main__":
    main()
