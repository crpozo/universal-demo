# Genera la voz del narrador con AssemblyAI. Uso, en la terminal:
#   Mac o Linux:  export ASSEMBLYAI_API_KEY="tu clave"
#   Windows:      $env:ASSEMBLYAI_API_KEY="tu clave"
#   python3 voz_assemblyai.py            (o con otra voz:  python3 voz_assemblyai.py id_de_la_voz)
# Deja un archivo voz_narradora.zip. La clave no se guarda en ningún lado.
import json, os, sys, urllib.request, urllib.error, zipfile

VOZ = sys.argv[1] if len(sys.argv) > 1 else "aai-malvina"
CLAVE = os.environ.get("ASSEMBLYAI_API_KEY") or sys.exit("Falta la variable ASSEMBLYAI_API_KEY")
FRASES = [
    "Esta es una empresa sin inteligencia artificial en sus procesos. Las personas pasan los datos a mano, de un sistema a otro.",
    "Ana copia, pega y reenvía. Y nadie sabe cuál es la última versión.",
    "Primera mejora. La inteligencia artificial se conecta a los sistemas, y todo llega a un solo lugar.",
    "Ahora un agente revisa las facturas, y encuentra la que está incompleta.",
    "Cruza los pagos con el banco, le escribe al cliente, y envía el reporte. Todo en cuarenta y un segundos.",
    "Y descubre qué las frena: falta un documento.",
    "Después, aprende a ver. Las facturas y los paquetes pasan, y ella los lee.",
    "Lee una foto, incluso lo escrito a mano, y la registra sola.",
    "También mira la cámara y cuenta la fila. Avisa antes de que alguien se queje.",
    "La mitad viene solo a entregar un papel.",
    "Luego, aprende a hablar. Escucha esta llamada.",
    "Atiende a seis clientes a la vez, en seis idiomas.",
    "Y casi todos preguntan lo mismo: ¿ya está aprobado?",
    "Es de noche, y no hay nadie en la oficina. La inteligencia artificial junta todo lo que aprendió.",
    "Un papel que falta. Una fila. Una misma pregunta.",
    "La gente quiere hacerlo todo en línea.",
    "Entonces arma un producto, y lo prueba.",
    "Y ahí se detiene. Se lo propone a gerencia.",
    "La decisión la toma una persona.",
    "Esta es la misma empresa, con inteligencia artificial en todos sus procesos.",
    "Tiene un producto nuevo, y clientes nuevos.",
    "Las mismas cuarenta personas ya no copian datos. Diseñan, deciden y crean.",
    "La inteligencia artificial mejora cada mes. ¿Tu empresa también?"
]

with zipfile.ZipFile("voz_narradora.zip", "w") as z:
    for n, texto in enumerate(FRASES, 1):
        cuerpo = json.dumps({"text": texto, "voice_id": VOZ, "language": "spanish", "container": "wav"}).encode()
        pedido = urllib.request.Request("https://tts.us.assemblyai.com/v1/speech", cuerpo,
                                        {"Authorization": CLAVE, "Content-Type": "application/json"})
        try:
            audio = urllib.request.urlopen(pedido, timeout=60).read()
        except urllib.error.HTTPError as e:
            sys.exit(f"AssemblyAI respondió {e.code}: {e.read().decode(errors='ignore')[:400]}")
        z.writestr(f"{n:02d}.wav", audio)
        print(f"{n} de {len(FRASES)}", texto[:50])
print("Listo: voz_narradora.zip")
