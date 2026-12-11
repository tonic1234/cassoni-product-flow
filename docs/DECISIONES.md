# Decisiones (ADR cortos)

Cada decisión con su fecha, su motivo y lo que se descartó. Si una decisión se
revierte, se agrega otra entrada; no se borra la anterior.

---

## D-001 · GSC sólo lectura
**2-nov-2026 · vigente desde el inicio**
El cliente no pidió nunca escribir en Search Console y un error ahí es
irreversible. `gsc.py` no expone ninguna función de escritura; el scope del
service account es `webmasters.readonly`.

---

## D-002 · El agente edita H1 y descripción larga, nada más
**18-sep-2026 · decisión de Antonio, textual: "el agente solo tiene que hacer h1 y
long description"**
`short_description`, meta title/description y ALT siguen siendo del n8n. Un solo
escritor por campo evita que dos procesos se pisen. `update_product()` acepta
`short_description=None` = no tocar.

---

## D-003 · La keyword principal se elige por OPORTUNIDAD, no por volumen
**2-nov-2026 · corrige el criterio anterior**
Antes: `candidates[0]` ordenado por volumen de DataForSEO. El problema: una consulta
con 5.000 impresiones en posición 2 ya está rankeando; no hay nada que ganar. La que
está en posición 12 con 300 impresiones sí. Ahora manda `opportunity_score` y el
volumen desempata. Cuando no hay datos de GSC (sólo volumen), se respeta el orden
viejo: la degradación está probada.

---

## D-004 · GSC se lee con 90 días y 200 filas, ordenado por impresiones
**2-nov-2026 · corrige un error de lectura**
La API ordena por clics. Con `rowLimit=10` las consultas con muchas impresiones y
cero clics —las oportunidades— quedaban afuera. Medido en la auditoría del 13-oct:
en `cas-ra-quartz-table-02`, 8 consultas con ≥150 impresiones quedaban fuera del
top-10.

---

## D-005 · El trabajo lo elige el sistema, no una lista a mano
**2-nov-2026**
El pipeline exigía `--urls archivo` y la lista que se pidió al equipo SEO el 31-ago
nunca llegó: el agente no podía arrancar solo. `--seleccionar N` arma el lote desde
GSC. Se descartó depender de una planilla externa: se desactualiza y nadie sabe qué
criterio usó.

---

## D-006 · La diversidad de palabras respeta la oportunidad
**2-nov-2026 · corrige una interacción**
`seleccionar_diversas` ordenaba por volumen para elegir una keyword por palabra
compartida, y revertía en silencio la elección por oportunidad hecha un paso antes.
Ahora ordena por `(opportunity_score, volume)`.

---

## D-007 · Una edición rechazada se registra como `rejected`, nunca como `processed`
**2-nov-2026 · hallazgo del primer piloto real**
El pipeline devolvía `processed` con `aprobado: false` y guardaba `processed` en la
DB, porque en dry-run `applied` se ponía en True sin mirar la validación. En un lote
nocturno eso es un reporte de éxito falso. Ahora `processed` exige aprobado **y**
aplicado.

---

## D-008 · El validador ve los atributos oficiales de la ficha
**2-nov-2026 · hallazgo del piloto**
El validador marcó como "inventadas" las medidas `62"3/8` y `122"W` y la colección
`New Glamour Collection`. Todas son atributos reales de WooCommerce (`Size`,
`Collection`). Sin los atributos, el validador produce falsos positivos y rebota
fichas correctas. Ahora recibe los mismos datos que el editor.

---

## D-009 · El re-trabajo conserva la ficha completa
**2-nov-2026 · hallazgo del piloto**
`Validator._rework` devolvía sólo `h1` y `description`; la segunda pasada se
auto-rechazaba con "falta la keyword principal" y "hay 0 secundarias" porque los
había borrado el propio validador.

---

## D-010 · Punto de partida y revisión obligatorios
**2-nov-2026**
Cada ficha editada guarda posición, impresiones, clics y CTR de su consulta objetivo
(`baseline_*`). Sin eso no se puede afirmar que la edición sirvió. `--revisar` mide a
14/28 días y guarda el veredicto en `cassoni_reviews`.

---

## Pendientes de decisión del cliente

1. **Marca en el H1**: la página ya renderiza "by X for Y" aparte. Sumar la marca al
   `name` la duplica visualmente. Hoy el agente la incluye porque la spec lo pide.
2. **60 caracteres**: el documento del cliente mezcla el H1 con el meta title, que
   escribe el n8n. Son dos campos distintos con dos dueños distintos.
3. **150 palabras en fichas de 55**: el 90% de las descripciones reales no llega a
   150 palabras y muchas no tienen atributos suficientes para expandir sin agregar
   texto genérico. Hay que decidir: ¿se permite texto de categoría, se baja el
   mínimo, o no se tocan esas fichas?

---

## D-011 · H1 por plantilla: `{Nombre} by {Marca}`
**3-nov-2026 · decisión del equipo SEO**
El H1 deja de ser una keyword elegida por el LLM. Es el nombre del producto más
el fabricante, siempre con la misma estructura, para dar consistencia visual. Lo
arma `cassoni/h1.py` sin LLM y se escribe en el campo `name`. Reemplaza la regla
"H1 ≤ 60 con la keyword principal exacta" (D-003 queda sin efecto para el H1).
Descartado: dejar que el LLM proponga el H1 (varía entre fichas).

---

## D-012 · Tres keywords que NO están en la descripción, con volumen
**3-nov-2026 · decisión del equipo SEO**
GSC trae las consultas de la ficha; DataForSEO les suma volumen; se eligen hasta 3
que tengan volumen y no estén ya (frase exacta) en la descripción larga. El LLM no
elige: solo las incorpora de forma coherente con el texto actual. Si DataForSEO no
informa volumen, alcanza con demanda real en GSC (≥30 impresiones): `None` no es 0.

---

## D-013 · DataForSEO como enriquecimiento con caché, no como filtro
**3-nov-2026**
El `KeywordMapper` original reemplazaba las keywords de GSC por las de DataForSEO y
tiraba todo lo de menos de 50 búsquedas: en fichas de producto eso deja la ficha
sin keywords. Ahora el volumen solo se suma, se pide una vez por lote (cuesta lo
mismo 10 keywords que 1.000) y queda en caché 30 días.

---

## D-014 · Si faltan keywords: el mismo producto en 3 competidores
**3-nov-2026 · paso ② de la pizarra**
Se busca "{Nombre} {Marca}" en la API de resultados orgánicos de DataForSEO (no se
scrapea Google), se toman las 3 primeras páginas de otros sitios por encima de
cassoni y se leen sus H1, H2 y texto. Las frases que repiten ≥2 competidores, que
son de este producto y que no tenemos, se validan con volumen. Al LLM no le llega
texto de la competencia. Se respeta `robots.txt`. Descartado: Playwright contra
Google (términos de uso, CAPTCHAs, bloqueos).

---

## D-015 · Anti-canibalización entre fichas ya escritas
**3-nov-2026 · "en la medida de lo posible"**
Las keywords escritas en una ficha quedan registradas. Otra ficha no la usa si hay
alternativas; si no las hay, la usa y queda marcada con `compartida_con` para que
SEO lo vea.

---

## D-016 · Goteo de 10 fichas por día desde la lista de SEO
**3-nov-2026 · pizarra: "5-10 URLs/día"**
El cupo baja de 50 a 10. La lista la arma SEO y crece día a día. Una ficha
rechazada o fallida se reintenta una vez; después queda abandonada (antes se
reintentaba para siempre y gastaba LLM en cada intento).

---

## D-017 · Medición por keyword con ventanas del mismo largo
**3-nov-2026 · corrige D-010**
Antes se comparaba la suma de 90 días previos contra 14 días posteriores: casi todo
salía "bajó". Ahora, para N días, se piden a GSC N días antes y N días después de
la edición, para cada una de las 3 keywords, y solo de fichas escritas de verdad.

---

## D-018 · Idempotencia y HTML seguro
**3-nov-2026 · auditoría externa**
Una ficha escrita no se vuelve a editar salvo `--forzar` (re-correr la lista
editaba encima y pisaba la línea base). La edición no puede agregar HTML que el
original no tenía (scripts, iframes, eventos, enlaces, imágenes): con claves de
admin, WordPress no filtra el contenido.

---

## D-019 · Lo que se agrega es la keyword: una oración por keyword, sin medidas ni relleno
**3-nov-2026 · prueba real en seco**
La primera prueba agregó 36 oraciones y solo 15 tenían una keyword; 11 eran
medidas que la ficha ya muestra en sus atributos. Ahora, en código: una oración
agregada por keyword, cada una con su keyword, sin medidas, con máximo 4 palabras
que la ficha no dice y sin frases de interiorismo genérico. El mínimo de 150
palabras deja de bloquear (pendiente de confirmar por SEO).

---

## D-020 · Las keywords nuevas salen de la competencia y de la investigación, no solo de GSC
**3-nov-2026 · equipo SEO**
GSC solo trae búsquedas por las que la ficha ya aparece: en productos de nicho, su
nombre, que el H1 nuevo ya cubre. Agregarlo a la descripción no suma. Las keywords
de valor son las que la ficha todavía no atrae: las que rankean en el top 20 las
3 páginas de la competencia con el mismo producto (DataForSEO `ranked_keywords`) y
las de tipo × material/acabado de la ficha (`keyword_ideas`). Piso de 50
búsquedas por mes y dificultad ≤ 60. Si nada lo supera, la ficha queda solo con
el H1. Descartado: leer el HTML de la competencia como fuente principal (adivina
frases; `ranked_keywords` es el dato real) — queda como respaldo.

---

## D-021 · Selección por oportunidad de la ficha
**3-nov-2026**
Se ordena por potencial de clics (demanda × CTR que se gana al top 3 desde la
posición actual; para competencia e investigación, volumen × dificultad). Fuera:
lo que ya cubre el H1, posición > 30, informativas, transaccionales, otra marca,
otro tipo de producto, palabras sensibles y tipeos.

---

## D-022 · DataForSEO: errores de cuenta visibles y tope de gasto
**3-nov-2026 · prueba real**
Sin saldo (402), cuenta sin verificar (403) o pausada (40201, con HTTP 200) se
informan con el mensaje de la API y no se reintentan. `CASSONI_DFS_PRESUPUESTO_USD`
corta los pedidos que pasarían el tope de la corrida.

---

## D-023 · Semillas de investigación con el tipo real y los materiales del texto
**13-nov-2026 · prueba en seco de la tanda nueva (v3.1 → v3.2)**
Con v3.1, 7 de 10 fichas nuevas quedaban sin keywords. La causa estaba antes de
los filtros: el tipo salía solo del nombre ('Salomé Valet Stand With Mirror' →
mirror; el metegol → table; set de baño y canastos sin tipo), entraban atributos
técnicos como estilo ('dali chandelier', 'triac chandelier') y los materiales que
la ficha dice solo en la descripción (latón, vidrio soplado, cuero) no se usaban.
Ahora:
- el tipo es el de EE. UU. que ya resuelve el H1 (`tipo_ee_uu`), que además corta
  en ' with ' y prefiere la categoría cuando es más precisa ('stool' → 'bar stool');
- las semillas son material/estilo × tipo, con los materiales de la descripción;
- las semillas mismas son candidatas con su volumen, pedido en el pedido único del
  lote (ficha por ficha costaba US$ 0,09 cada una y agotaba el presupuesto);
- `keyword_ideas` filtra por el núcleo del tipo ('%foosball%', '%lamp%' o '%light%');
- se descartan las ideas que buscan repuestos ('foosball table rods'), algo para el
  producto ('frame for mirror') o que parten el tipo ('ceiling living room light').
Resultado medido: tanda nueva 3 → 5 de 10 fichas con keywords; control 4 → 8 de 10.
Costo: ~US$ 0,09 por ficha en DataForSEO y ~US$ 0,007 en LLM. El tope por corrida
(`CASSONI_DFS_PRESUPUESTO_USD`) tiene que ser ≥ US$ 1,20 para 10 fichas; con 0,30
la corrida se corta y ninguna ficha recibe keywords.

---

## D-024 · Imitar el documento del SEO: sus fichas como ejemplos, probado sin ver la respuesta
**13-nov-2026 · pedido del equipo: "hacer lo mismo que el SEO en el resto de las fichas"**
El documento del SEO del 6-nov (pestaña "Cómo hacerlo por ficha") resuelve 10 fichas:
H1, 1–3 keywords y descripción. Su criterio de keywords no es el de v3.2: usa
variantes del nombre por las que la ficha ya aparece en GSC (sin piso de volumen),
marca + tipo y una genérica corta de material o tipo, y evita el nombre tal cual.
`CASSONI_MODO_KEYWORDS=seo` (por defecto):
- candidatas = GSC (posición ≤ 30, ≥ 2 impresiones, sin tipeos, otro idioma, precio
  ni navegación ajena) + genéricas armadas solo con datos de la ficha, con volumen;
- un LLM elige 1–3 viendo las elecciones reales del SEO (`evidencia/referencia-seo.json`,
  armada con `tools/armar_referencia_seo.py`);
- el redactor recibe las descripciones del SEO como ejemplo de estilo y largo
  (60–110 palabras).
Regla de la prueba: cada ficha ve como ejemplo las OTRAS nueve, nunca la propia, y las
instrucciones solo tienen ejemplos inventados (una primera corrida que citaba keywords
de estas fichas en el prompt se descartó por eso).
Medido en las 10 fichas (`tools/evaluar_vs_seo.py`): H1 idénticos 1 → 4; keywords del SEO
que elige el agente 2 → 7 de 22; largo 118 → 96 palabras (SEO 86).
Pendiente: más fichas resueltas por el SEO para que aprenda mejor el criterio de keywords.
`CASSONI_MODO_KEYWORDS=filtros` conserva la selección por reglas de v3.2.

---

## D-025 · Reglas del SEO en código; DeepSeek solo redacta. Agente diario autónomo
**17-nov-2026 · devolución de Alex (SEO)**
Alex: el H1 prioriza lo que la gente busca (si el nombre ya tiene volumen, nombre +
marca; si no, el rasgo más buscado), y las keywords que funcionan son las de Search
Console con impresiones y marca + tipo. Las genéricas de DeepSeek fallaban («leather
table» en Dandy, «marble table» en Palatial). `CASSONI_MODO_KEYWORDS=reglas` (por defecto):
- H1: si el nombre tiene ≥ `CASSONI_H1_UMBRAL_NOMBRE` búsquedas/mes (1.000: Club Sofa
  1.000 sí, Rock Coffee Table 480 no) va nombre + marca, fijo. Si no, el redactor elige
  el rasgo entre los materiales de la ficha con su volumen: el que tienen todas las
  versiones y, entre esos, el más buscado (el más buscado a secas tomaba opciones:
  «Wood» en Frog, «Fabric» en Cruise, «Gold Leaf» en Tiffany).
- Keywords en código: Search Console (primero variantes del nombre; sin el nombre
  tal cual ni recortado, sin la marca sola, sin símbolos, ≥5 impresiones si no nombra
  modelo ni marca), marca + tipo con volumen, y una genérica opcional solo si su
  material es el del H1 (el código lo controla). El redactor las usa todas.
- La tienda agrega «by {Marca}» con el logo al H1: el `name` se escribe sin la marca.
Medido en las 10 fichas del SEO: keywords del SEO 7 → 9 de 22, 2,1 por ficha (SEO 2,2);
19 de 20 aprobadas (la rechazada inventaba un dato y el validador la frenó). Costo:
US$ 0,005 de LLM y ~US$ 0,05 de DataForSEO por ficha.
`tools/agente_diario.py` corre solo: lista del SEO (o propuestas de Search Console si
se vacía), cupo diario, reporte del día en `evidencia/diario/`, medición los lunes.
En seco y escribiendo llevan estados separados. `scripts/instalar_tarea_windows.ps1`
lo registra en el Programador de tareas.
Pendiente con Alex: el umbral de 1.000; Rock sin «Marble» (la tapa también viene en
madera); Steinway, cuyo volumen es el de la marca Steinway, no el de esta pieza.

## D-026 · Opciones de la parte principal y marcas ajenas en el nombre
**18-nov-2026 · respuesta a los tres pendientes de D-025**
- **Umbral de 1.000 búsquedas/mes:** confirmado. Sin cambios.
- **Opciones (Rock):** cuando la ficha ofrece la parte principal como alternativa en una
  misma oración («top available in painted wood or in a wide range of marble options»),
  el H1 lleva la opción más buscada y queda fijo («Rock Marble Coffee Table by Rugiano»,
  33.100 > 27.100), y la descripción cubre **todas** las opciones, cada una con su
  genérica '{opción} {tipo}' como keyword objetivo («marble coffee table», «wood coffee
  table»). Con opciones entra una sola de Search Console para dejar lugar a las dos.
  `reglas_seo.opciones_de_material`, `keywords_de_opciones`; bloque OPCIONES del redactor.
- **Marca ajena (Steinway):** el volumen de «steinway piano» (27.100) es el de la marca
  Steinway, no el de la pieza de Riva Mobili D'Arte. Si el nombre trae una marca de otro
  fabricante (`reglas_seo.MARCAS_AJENAS`), su volumen no cuenta como «el nombre ya se
  busca» y va la regla del rasgo («Mother-of-Pearl»); las búsquedas que son solo esa
  marca (+ el tipo: «piano steinway») no se toman como keyword.
Descartado: ponerle al H1 las dos opciones («Rock Marble or Wood Coffee Table»): largo y
no es como escribe el SEO. Tests: `tests/test_opciones_y_marca_ajena.py`,
`tests/test_seleccion_reglas_opciones.py` (evidencia `2026-11-18-opciones-marca-ajena-*`).

## D-027 · El H1 no pierde términos del nombre; las fichas sin presupuesto se rehacen
**23-nov-2026 · revisión de la tanda de 30 del 18-nov (notas de TARS en EVALUACION-EN-SECO)**
TARS anotó H1 que pierden códigos de modelo y ediciones, y que el tope de DataForSEO
(US$ 2,00) se agotó al final del lote. Tres causas en el H1 y una en el presupuesto:
- **D-026 demasiado amplio:** la lista de marcas ajenas tenía marcas de autos y de moda
  (Hermes, Tiffany, Harley, Vespa) que en Cassoni son nombres de modelo; esas fichas
  pasaban a la regla del rasgo. Ahora solo fabricantes de pianos, y solo si el modelo
  ES la marca («19800 Steinway Piano»; «Aurora Steinway Grand Piano» no).
- **La regla del rasgo cortaba después del tipo** (viene de D-025): «Cleopatra Chair
  Limited Edition» → «Cleopatra Walnut Chair». Ahora el H1 conserva lo que el nombre dice
  después del tipo (`reglas_seo.sufijo_del_nombre`), y si lo arma el redactor, el
  control en código lo exige.
- **Presupuesto:** con el tope agotado, las keywords se descartan «sin datos de Google»
  y la ficha sale «sin keywords objetivo», igual que una a la que no le corresponde
  ninguna. Ahora cada ficha del lote lleva `dfs_sin_presupuesto` y
  `tools/rehacer_sin_presupuesto.py` las vuelve a correr (reconoce también lotes viejos
  por el motivo). `scripts/tanda_seo.sh` usa tope 3,50, base propia y rehace solo.
Como cambian las reglas del H1, el lote del 18-nov no representa el código actual: se
vuelven a correr **las mismas 30** (`URLS=elegidas.txt`).
Tests: `test_h1_conserva_nombre.py`, `test_rehacer_sin_presupuesto.py`,
`test_seleccion_reglas_opciones.py` (evidencia `2026-11-23-h1-conserva-nombre-*`).

**Ajuste del mismo día contra la referencia de Alex** (sus 10 fichas, `evidencia/referencia-seo.json`,
simuladas sin red ni LLM):
- **Opciones:** solo decide el H1 una opción **estructural única** (la tapa de Rock:
  «Rock Marble Coffee Table», igual que Alex). Si la opción es el **tapizado**, Alex no
  elige uno («Hermes Maxi **Upholstered** King Bed») y no suma keywords por opción; con
  **varios grupos** (Club Sofa: tubos de latón o bronce, cuero o tela) tampoco. En todos
  los casos el redactor cubre las opciones en la descripción (Alex: sección UPHOLSTERY).
  La versión del 18-nov fijaba «Leather» en Hermes, donde el agente ya coincidía con Alex.
- **Códigos:** se descartó conservar en el H1 los códigos que la gente busca: Alex saca
  «SC1019» y «19800».
- **Marca ajena:** sigue sin contar para el H1, pero la búsqueda de la marca **sí** puede
  ser keyword (Alex: «steinway and sons pianos»).
Resultado de la simulación: el H1 que decide el código coincide con Alex donde lo fija
(Rock, Club Sofa por nombre); keywords de Alex elegidas por el código: 10 de 22 (antes 9).
Lo que faltaba eran genéricas cortas de material + tipo: ver D-028.

## D-028 · Genéricas cortas como en la referencia de Alex
**23-nov-2026**
Alex nunca dijo «nunca marble table». El 17-nov marcó dos errores de DeepSeek: «marble
table» en **Palatial** (esa versión no tiene mármol: la keyword afirmaba algo falso) y
«leather table» en **Dandy** (es una mesa de pool: «leather table» es otro producto).
En D-025 lo generalizamos de más a «sin genéricas cortas», y su propia referencia las usa.
Regla nueva, en código:
- **Material exacto del H1 + tipo corto** (`cabeza_de`: 'coffee table' → 'table'), sin
  repetir el H1 tal cual y una por combinación de palabras (`genericas_para_h1`):
  Bakkarat «Glass Dining Table» → «dining table in glass», «glass table»; Cleopatra «Wood
  and Leather Dining Chair» → «wood and leather chair» (no «wood chair»). Hasta dos.
- **Opción estructural** (D-027): forma corta de cada opción si tiene volumen (Rock:
  «marble table», «wood table»).
- **Nunca** un material que la ficha no tiene (solo materiales del texto) ni un tipo que
  acortado es otro producto (`_NO_ACORTAR`: pool, billiard, foosball… → Dandy sin
  «leather table»).
- El redactor recibe la regla; el control en código rechaza la genérica de otro material
  y pide la del H1 si falta (salvo que el redactor la declare omitida por no entrar natural).
- **Marca ajena:** su nombre completo respalda las búsquedas («steinway and sons piano»),
  la marca sola no es keyword, y entre «&» y «and» va la forma escrita.
Simulación sobre las 10 fichas de Alex (`evidencia/2026-11-23-simulacion-vs-referencia-alex.txt`,
sin red ni LLM): keywords de Alex elegidas **16 de 22** con su H1 y **15 de 22** con el H1
que escribió el agente (antes 9 medido). Las 6 que faltan son elecciones puntuales («hermes
bed frame», «cleopatra's chair», «wall light», «wall sconce», «italian piano», «visionnaire
chair»): forzarlas sería ajustar a 10 fichas. Lo que hace el redactor con la regla nueva
se mide en la próxima tanda en seco.
**Medido el mismo día con DeepSeek real** (`tools/control_alex_sin_tienda.py`, deepseek-v4.1-flash
por OpenCode, en seco y sin atributos de WooCommerce;
`evidencia/2026-11-23-control-alex-sin-tienda*.json`): keywords de Alex **15 de 22** (17-nov: 9),
H1 idénticos 3 (antes 2), parecido 0,74 (antes 0,66), 10 de 10 aprobadas, 87 palabras promedio
(Alex 86). Diferencias que quedan: Cleopatra sale «Leather» y no «Wood and Leather» (por eso no
entra «wood and leather chair»); Illan suma dos genéricas del mismo material.
**Ajustes tras el control real:**
- **Rasgo combinado:** si la PRIMERA oración define el producto con dos materiales que no
  son opciones entre sí y la combinación se busca, el H1 la lleva en ese orden
  (`rasgo_combinado`): «Wooden chair with leather upholstery» → «Cleopatra Wood and Leather
  Dining Chair», como Alex. DeepSeek elegía «Leather» por ser el más buscado.
- **Genéricas que cuentan:** solo las que corresponden al H1 (`genericas_para_h1`): en
  Illan «wood wall sconce» ya está en el H1, queda «wood sconce».
- **La genérica del H1 fijo ocupa uno de los 3 lugares** (no se suma como cuarta) y el
  redactor sabe el nombre completo de una marca ajena («Steinway» = Steinway & Sons).

**Control final del 23-nov** (en seco, deepseek-v4.1-flash, sin atributos de WooCommerce;
`evidencia/2026-11-23-control-alex-sin-tienda-v3*.json`):

| | 17-nov | v1 | v2 | **v3** |
|---|---|---|---|---|
| Keywords de Alex elegidas (de 22) | 9 | 15 | 14 | **16** |
| H1 idénticos (de 10) | 2 | 3 | 4 | **4** |
| Parecido del H1 | 0,66 | 0,74 | 0,77 | **0,77** |
| Aprobadas | 10 | 10 | 9 | **10** |
| Palabras promedio (Alex 86) | 96 | 87 | 84 | **81** |

Costo de la corrida: ~US$ 0,14 a precio de lista (28 llamadas).

## D-029 · Objetivo 3 keywords, mínimo 2; la competencia completa
**23-nov-2026 · decisión de Antonio**
Las fichas nuevas quedaban con una sola keyword: Search Console + marca y tipo no
alcanzan cuando la ficha tiene pocas búsquedas propias. Y la consulta a la competencia
(D-014: el mismo producto en hasta 3 competidores, DataForSEO `ranked_keywords`) se
pagaba en la precarga (~26 min en 30 fichas) pero en modo reglas nunca llegaba a la
elección: el orquestador la tenía en una rama `elif` que el modo reglas no recorre.
- **Objetivo 3, mínimo 2, siempre coherentes.** Orden: Search Console, opciones, genérica
  del H1, marca + tipo y **lo que rankea la competencia** con el mismo producto
  (`candidatas_de_competencia`): nombra el tipo sin volverlo otro producto, no es el tipo
  suelto, la ficha respalda cada palabra, no repite el H1, volumen ≥ 50, primero las que
  rankean más competidores.
- **Mínimo 2:** si no llega, se afloja el umbral y nunca la coherencia: Search Console con
  2+ impresiones (en vez de 5) y competencia desde 10/mes.
- El redactor recibe «objetivo 3, mínimo 2». Si una no entra natural la omite con el
  motivo: dos integradas valen más que tres forzadas.
La competencia se consulta solo si después de las reglas quedan lugares (está en caché
desde la precarga). Tests: `test_competencia_rellena.py` y
`test_seleccion_reglas_opciones.py`. El control sin tienda no tiene datos de competencia:
el efecto se mide en la corrida del VPS.
**Ajuste del mismo día (decisión de Antonio): mínimo 3.** El objetivo y el mínimo son 3,
siempre coherentes. `elegir_keywords` devuelve también `reservas` (candidatas que pasaron
todos los filtros y no entraron, en el mismo orden de prioridad). Si el redactor omite una
por no entrar natural y la ficha queda debajo de 3, `Validator.redactar_hasta_minimo`
redacta UNA vez más con la siguiente reserva. Sin reserva válida, la ficha queda con menos:
la coherencia no se negocia.

## D-030 · Menos gasto en la competencia: solo cuando hace falta, menos resultados y caché
**23-nov-2026**
Precios vigentes de la cuenta (`/v3/appendix/user_data`): `ranked_keywords` US$ 0,012 por
pedido + US$ 0,00012 por resultado (solo live); SERP live US$ 0,002, en cola US$ 0,0006;
volumen Google Ads US$ 0,09 por pedido de hasta 1.000 keywords (solo live). La competencia
(3 `ranked_keywords` por ficha) es ~90% del gasto de DataForSEO.
Diagnóstico sobre las 10 fichas de Alex: solo 2 de 10 consultas devolvieron keywords. Google
no muestra el mismo producto de nicho en otras tiendas (Rock: Pinterest, otra mesa en
Wayfair), varias URLs llegan recortadas (el filtro por la página no acierta) y cuando la
encuentra, rankea para 0-1 búsquedas. Cuesta ~US$ 0,06 por ficha y casi no aporta.
Cambios:
- En modo reglas la competencia **no se precarga**: se consulta en la ficha solo si no llega
  a 3 keywords con Search Console, opciones, genérica del H1 y marca + tipo.
- `ranked_keywords` pide 40 resultados (antes 100): ya vienen ordenados por volumen.
- **Caché de 30 días** en la base (`cassoni_competencia_cache`), como los volúmenes.
- La keyword de la competencia tiene que **terminar en el tipo** («foam bed king» no).
Descartado: SERP en cola por lote: ahorra US$ 0,0014 por ficha y suma complejidad.
Pendiente: una fuente que rinda más para completar hasta 3 en productos de nicho.
**Ajuste (Antonio): 3 es el mínimo, no el máximo.** Se usan más keywords si son coherentes
y entran natural, con un techo práctico de 5 (`CASSONI_MAX_KEYWORDS`): con 60-110 palabras,
más que eso es un listado. Las fuentes pagas (nombre + fabricante, competencia) se consultan
solo si no se llega a 3; «italian + tipo» solo completa el mínimo. El tipo de producto suelto
no entra por encima de 100.000 búsquedas/mes (`MAX_VOL_TIPO`): «coffee table» (301.000) es
categoría; «wall sconce» (60.500) es la que usa Alex.


## D-031 · Lote de las 340 fichas de Alex: solo se paga lo que se usa
**9-dic-2026**
Alex mandó 340 fichas prioritarias en 10 categorías
(`evidencia/2026-12-09-alex-340/`). Antes de correrlas se contó, **sin gastar** (todo pedido
pago interceptado), qué pedía el agente a DataForSEO en cada una. Con el código del 23-nov:
- **Ideas de keywords (Labs `keyword_ideas`) en las 339 fichas**, ~US$ 0,03 cada una
  (~US$ 10): en modo reglas no entran a la selección (no tienen impresiones). Se pagaban y
  se descartaban.
- **55 pedidos de volumen de a una ficha** (US$ 0,09 cada uno): «material + tipo» no estaba
  en la precarga del lote.
- **Búsquedas con nombre y fabricante en 161 fichas** (2 consultas, US$ 0,032 por ficha):
  todas las que no llegaban a 3 keywords.
- 18 de las 32 fichas que cambiaron de dirección tienen su historia de Search Console en
  la dirección vieja, que el agente no leía.
En las 10 fichas de Alex, **ninguna** de sus keywords salió de una fuente paga por ficha:
salen de Search Console y de genéricas armadas con la ficha (marca + tipo, material + tipo,
tipo, «italian + tipo»), que solo necesitan el volumen del lote. Cambios:
- En modo reglas **no se piden ideas de keywords**.
- La precarga pide **exactamente** lo que la ficha usa (`Pipeline._consultas_reglas`): la
  ficha no hace un pedido de volumen propio.
- **Relleno pago por defecto `marca_modelo`**: UNA consulta «marca modelo» (como
  «luceplan illan» de Alex), solo si la ficha quedó con menos de
  `CASSONI_RELLENO_SI_MENOS_DE` keywords (1 = solo las que no tienen ninguna). El relleno
  anterior (`sugerencias`, dos consultas hasta llegar a 3) sigue disponible.
- **Redirecciones** (`CASSONI_REDIRECCIONES`, «url_vieja,url_nueva» por línea, o la vieja
  como segunda columna de la lista de `correr_lote.py`): Search Console suma las búsquedas
  de las dos direcciones.
- **Guía de secciones por tipo de producto** en el prompt del redactor
  (`redactor.GUIAS_DE_SECCIONES`): el esqueleto es fijo (apertura + 2 secciones) y el tema de
  cada sección cambia por tipo, como en las fichas de Alex (sofá: tamaño + UPHOLSTERY;
  lámpara: THE LIGHT + WHERE IT WORKS; espejo: cómo se cuelga + FRAME FINISHES...), con el
  ejemplo de Alex más parecido. Va después de los ejemplos: el comienzo del prompt sigue
  siendo igual para todas las fichas nuevas y DeepSeek lo puede reutilizar.
- `correr_lote.py --paralelo N`: N fichas a la vez (un pipeline por hilo); el volumen ya
  quedó en la caché de la base con la precarga.
- **Gasto de DataForSEO por tipo de pedido** en cada corrida (`costos.dfs_por_tipo`) y el
  relleno pago de cada ficha en `seleccion`.
Abierto con Alex: el mínimo de 3 keywords. Sus 10 fichas promedian 2,2 (Tiffany y Cruise
tienen una). Si prefiere 2 sólidas antes que una tercera forzada, el relleno pago queda solo
para las fichas sin ninguna.


## D-032 · Las keywords tienen que ser de ESTE producto (9-dic)

En la revisión de las 100 fichas de Alex salieron keywords de otra cosa: «crystal light» (una
bebida), «ceiling light» en una lámpara de pie, «oak console» en una consola de nogal de la
marca OAK, «velvet sectional sofas» en el sofá Velvet (tela o cuero), «italian stand»,
«painted feet», «moroso fabrics». Cuatro filtros (`cassoni/relacion.py`):

1. Reglas en código (gratis): nombra el producto o su tipo; no habla de otro tipo; cada
   material que dice está en la ficha sin contar el nombre de la marca o del modelo; la marca
   sola necesita el tipo; un tipo recortado («stand») no alcanza.
2. El tipo de una lámpara lo da la categoría (floor-lamps → floor lamp) y «TV» es parte del
   tipo («Totem TV Stand» → tv stand; el material ya no queda en el medio).
3. Una pregunta corta al LLM por ficha (~US$ 0,0006): atrapó «marble and wood table» (la
   tapa es de mármol O de madera) y «auto sofa».
4. `config/keywords-prohibidas.txt`, que mantienen Alex y el equipo.

Sobre las ~300 keywords de las 100 fichas, los filtros 1 y 2 sacan las 9 malas y ninguna
buena; las keywords de las 10 fichas de referencia de Alex siguen pasando. Una ficha puede
quedar con menos de 3 keywords: es preferible a rellenar con otra cosa.


## D-033 · Devolución de Alex sobre la tanda 2 (11-dic)

Alex revisó las 100 fichas contra cassoni.com, sus PDF y las fichas que se llaman igual.

Tres puntos eran de la página de revisión, no del agente:
- «la marca queda dos veces en el H1»: en la tienda se escribe el nombre sin «by Marca»
  (`nombre_para_woo`); la página ahora muestra «Se escribe en la tienda».
- «62 fichas cierran sin enlace»: las 96 tienen el enlace; la página sacaba las etiquetas.
- «&amp; sin limpiar»: la página escapaba dos veces.

Reglas nuevas del agente:
1. Formas y materiales, no solo cifras (`cassoni/control_texto.py` y el validador): toda
   forma o material del texto está en la ficha, contando familias (walnut → wood). Los
   filtros «Filter by …» de la tienda no respaldan cubetas combinadas («Curved &
   Elliptical» en la Hermes rectangular) ni rangos («47" - 55"» en Su&Giù).
2. Sin envíos ni plazos de entrega (la tienda los muestra junto al botón de compra).
3. Sin rayas (—): se cambian por coma en código.
4. H1 con rasgo siempre (`CASSONI_H1_SIEMPRE_RASGO`): modelo + tipo solo no alcanza,
   aunque el nombre ya se busque («Velvet Tufted Sectional», «Smart Armless Sofa»).
5. Fichas hermanas: misma marca, mismo modelo, misma clase de producto
   (`WooCommerce.mismo_nombre`, gratis): el H1 dice la variante («Hermes Rectangular
   Marble Dining Table»).
6. Tope de genéricas por lote (`--tope-genericas`, 3): «italian table» estaba en 18
   fichas. El tipo solo («pendant light») y las de la marca no cuentan.


## D-034 · H1 decididos por el equipo SEO, ficha por ficha (11-dic)

`config/h1-equipo.txt` (`CASSONI_H1_EQUIPO`): `slug = H1 sin «by Marca»`. El agente usa
ese H1 tal cual: no lo cambia el redactor, no lo objeta el validador y no le aplica las
reglas de rasgo ni de hermanas. Para lo que el equipo sabe y la ficha de la tienda no
dice («Square Vertical Glass Pendant Light»: «vertical» sale del PDF) o para decisiones
de criterio (Segno sin «Sofa»). Primeras cinco: Mami, Velis, Square, Segno, Aspettami.


## D-035 · Una genérica, una ficha, en toda la tienda (11-dic)

Reemplaza el tope de 3 por tanda de D-033. Alex: «no repetir la misma genérica en varias
fichas»; una vez usada, la ficha siguiente busca otra. Y sobre el volumen: «no le paremos
bola a las keywords de volumen 0; estos volúmenes en algunos casos no son así, y se miden
realmente en GSC».

1. Registro en la base (`cassoni_generica_asignada`): genérica, ficha, origen. Cuenta las
   corridas en seco (lo que espera la aprobación ya la reservó). Al rehacer una ficha se
   liberan las suyas; al terminar, el registro queda igual a sus keywords finales.
   `CASSONI_TOPE_GENERICAS` (1; 0 = sin registro).
2. Genérica = sin el modelo ni la marca, y no es el tipo solo («pendant light» y «wall
   mirror» quedan libres, como dijo Alex). «italian» no cuenta como tipo aunque lo diga la
   categoría.
3. Si falta para el mínimo, una variante específica armada con datos de la ficha (forma,
   función y material: «round marble dining table», «extendable dining table»), de 2 a 4
   palabras, con el tipo completo («folding table» no es una mesa de centro). La más
   específica primero; el volumen de DataForSEO solo desempata y 0 no descarta.
4. Search Console manda: una búsqueda que la ficha ya trae es suya aunque otra la tenga.
   Si no, gana la que llega antes, y el lote va en el orden de prioridad de Alex.
5. Con el lote en paralelo se reserva en un solo paso (en la prueba, «fabric sofa» quedó
   en dos fichas a la vez antes de este cambio).

Las 100 primeras quedaron cargadas tal como están (`--sembrar-genericas`): «italian table»
figura en 6 de ellas. Pendiente para cuando haya fichas publicadas: a los 60–90 días, la
variante sin impresiones en Search Console se libera y la ficha prueba otra.

Ajustes tras la tanda 2 (11-dic): el «tipo solo» se mide con el tipo de la ficha, no con sus
categorías («Round Dining Tables» no hace de «round wood dining table» un tipo), y las palabras
de forma, función o material no cuentan como modelo («Fang Round Table»). «italian table» quedó
solo en Sydney (primera en la lista de Alex); las otras 5 de la tanda 1 se rehicieron.
