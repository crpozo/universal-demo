// Textos del recorrido. Salen de la demo original (CAP, INTRO, STEPS y NARR en src/index.html).
// Todas las cifras son de la empresa de ejemplo de la simulación, no resultados de clientes.
export const OBRAS = [
  {
    corto: 'IA aislada', titulo: 'Las personas mueven los datos a mano',
    alt: 'Oficina al atardecer: papeles que vuelan entre los puestos y trazos de luz ámbar que se enredan.',
    problema: 'Cuarenta personas y nueve sistemas sin conectar. Los datos viajan en papeles, copias y mensajes.',
    cambio: 'Ana ya usa IA, pero su cuenta personal no puede consultar los sistemas de la empresa.',
    ejemplo: 'Ana copia datos de un Excel a su cuenta personal de IA, que no está conectada a la empresa, y reenvía el resumen por correo.',
    resultado: 'Nadie sabe cuál es la última versión. Nadie ve la empresa completa.',
  },
  {
    corto: 'Conectada', titulo: 'Los sistemas se hablan entre sí',
    alt: 'La misma oficina por la mañana: corrientes de luz azul unen los puestos y todo está en orden.',
    problema: 'Las personas llevan cada dato de un sistema a otro. Conciliar los pagos toma tres días al mes.',
    cambio: 'Un agente de IA entra a los sistemas y hace el trabajo repetitivo.',
    ejemplo: 'Revisa las facturas, ve que a la solicitud 4471 le falta un documento y lo pide por correo.',
    resultado: 'En el ejemplo, los pagos se concilian en segundos y el equipo llega con el reporte listo para decidir.',
  },
  {
    corto: 'Ve', titulo: 'La empresa empieza a ver',
    alt: 'Una lámina de luz azul recorre documentos y objetos reales detrás de una lente de vidrio.',
    problema: 'Alguien digita cada factura y nadie cuenta la fila de recepción.',
    cambio: 'La IA lee fotos de documentos y entiende lo que ven las cámaras que ya existen.',
    ejemplo: 'Lee una factura con una nota a mano, la registra y avisa que hace falta abrir otro punto de atención.',
    resultado: 'En el ejemplo, nadie digita la factura y aparece un dato nuevo: la mitad de la fila viene solo a entregar un papel.',
  },
  {
    corto: 'Habla', titulo: 'Atiende a cualquier hora e idioma',
    alt: 'Escultura de varillas que ondula: llega una voz ámbar y vuelve una respuesta azul.',
    problema: 'Se atiende una llamada a la vez y solo en horario de oficina.',
    cambio: 'Un agente conversa con voz natural y llena el sistema mientras habla.',
    ejemplo: 'Un cliente pregunta si su solicitud está aprobada. El agente confirma y le envía el contrato.',
    resultado: 'En el ejemplo, el caso se cierra en 58 segundos y se atienden seis llamadas a la vez, en seis idiomas.',
  },
  {
    corto: 'Propone', titulo: 'Propone algo que nadie pidió',
    alt: 'De noche, miles de partículas se reúnen y forman una pieza de vidrio sobre una mesa.',
    problema: 'Cada área sabe una parte y nadie las ha puesto juntas.',
    cambio: 'De noche, la IA junta lo que sabe cada área y encuentra una oportunidad.',
    ejemplo: 'Une tres hallazgos, arma un prototipo de servicio en línea y lo prueba con 20 casos reales.',
    resultado: 'En el ejemplo, gerencia recibe algo que ya se puede probar. La decisión de lanzarlo la toma una persona.',
  },
  {
    corto: 'Toda la empresa', titulo: 'Un producto que antes no existía',
    alt: 'Amanecer sobre una maqueta: el edificio en corte y la ciudad unidos por una red azul.',
    problema: 'Las mismas personas que conocen el negocio pasaban el día copiando y pegando datos.',
    cambio: 'Toda la organización trabaja conectada y lanza el servicio nuevo.',
    ejemplo: 'Las mismas 40 personas cambian de trabajo: 12 diseñan, 9 deciden y 19 crean.',
    resultado: 'En el ejemplo, el servicio ya tiene clientes y la respuesta baja de 2 días a 4 minutos.',
  },
];
// Lo que dice el agente que acompaña el recorrido: al llegar, en cada estación y en el aro de salida.
export const SALUDO = 'Hola, soy el agente de MindfulTech. Te acompaño por las seis estaciones.';
export const DICE = [
  'Esta es la empresa de Ana. Ella ya usa IA, pero esa IA no ve los sistemas de la empresa.',
  'Aquí me conectaron. Ahora entro a los sistemas y hago el trabajo repetitivo.',
  'Aquí aprendí a ver. Leo una factura aunque tenga notas a mano.',
  'Aquí aprendí a hablar. Atiendo seis llamadas a la vez, en seis idiomas.',
  'De noche junto lo que sabe cada área y propongo algo que nadie pidió.',
  'Aquí toda la empresa trabaja conectada. El equipo dejó de copiar datos y ahora crea.',
  '¿Y tu empresa? El siguiente recorrido puede empezar aquí.',
];
export const APARTADOS = [['problema', 'El problema'], ['cambio', 'Qué cambia'], ['ejemplo', 'Un ejemplo'], ['resultado', 'El resultado']];
export const NOTA = 'Datos de ejemplo de una empresa simulada.';
export const dos = n => String(n).padStart(2, '0');
export const etapa = k => `../#etapa=${k + 1}`;
