# Reglas de ejemplo para el envío del día

Esto es un ejemplo. Copialo a `$WEEKLY_SOCIAL_HOME/brands/<tu-marca>/outreach-rules.md` (o a donde diga `rules_file` en tu `outreach.json`) y cambialo para tu negocio. Los ejemplos usan un café inventado, "Café La Esquina", y una persona inventada, Juan Pérez.

Estas reglas las usan dos momentos del día: el repaso diario, que busca a quién escribirle y redacta los mensajes, y el envío del día (`daily-outreach`), que los revisa contra estas reglas antes de mostrártelos.

## 1. A quién escribirle

Escribile a alguien solo si se cumplen las cuatro cosas:

1. **Encaja con tu cliente ideal.** Lo que viste en su perfil o en su página coincide con el cliente que describiste para tu marca (rubro, tamaño, lugar). Si dudás, no entra.
   - Ejemplo: Café La Esquina vende granos de especialidad a cafeterías de barrio. Un bar de barrio que muestra su barra y su máquina de espresso encaja. Una cadena con 40 locales y proveedor propio, no.
2. **Está activo.** Publicó en las últimas semanas. Una cuenta sin publicaciones hace meses no va a leer el mensaje.
3. **Tiene el público mínimo, si sos de escribirle a personas.** Si es una persona o creadora, tiene al menos `min_followers` seguidores (en tu `outreach.json`). Si el número no se ve en lo que leíste, anotalo como `seguidores: a verificar` y `daily-outreach` lo revisa antes de mandar. A los negocios no se les pide mínimo.
4. **Se sabe dónde está**, si tu negocio depende del lugar. Una ciudad, una provincia, un teléfono con el código del país o una web con el dominio del país. Si no se sabe, no entra.

Además:

- **Nunca dos veces a la misma persona.** Si figura en `sent.csv` como `sent`, o en `seen.csv` como `sent` o `skipped`, no se le escribe de nuevo. Si figura en `seen.csv` como `proposed` (se propuso y no salió, por ejemplo porque el envío se cortó), se puede volver a proponer. Qué columnas tiene `seen.csv` y qué quiere decir cada estado está definido en un solo lugar: `weekly-social`, archivo `references/daily-review.md`, sección Output. Las respuestas a quien te escribió no cuentan como segundo mensaje.
- **Nunca a tu competencia** ni a cuentas ligadas a ella.
- **Pocos y buenos.** Si un día aparecen 4 que encajan, son 4. No se completa el número con perfiles dudosos.

## 2. Qué prueba hace falta

- Una página que abriste y que muestra al negocio o a la persona: su web, su perfil público, una nota de prensa, un listado público. El resumen que escribe el buscador no es prueba; el título y el enlace del resultado sí sirven para encontrar la página, pero hay que abrirla.
- Si el mensaje menciona algo que cambia (cómo trabaja el negocio, una novedad, una herramienta que usa), la fuente tiene que ser reciente: hasta 3 meses para temas de tecnología, hasta 6 meses para lo demás. Si no tiene fecha visible, tomala como vieja.
- Nunca adivines un cargo, un nombre o un dato. Si no lo leíste, no va.
- Nunca guardes el teléfono ni el mail personal de nadie.

## 3. Qué tiene un buen primer mensaje

1. **Está escrito para esa persona, de punta a punta.** El mismo texto mandado 10 veces por día parece spam y la red lo puede frenar. Dos mensajes del mismo día no comparten ninguna frase.
2. **Abre con un detalle real** de su página o de su trabajo, en una o dos frases cortas. Un dato, no un elogio.
   - Bien: "Hola Juan! Vi que los sábados abren temprano y sacan medialunas de manteca."
   - Mal: "Hola! Me encanta tu cuenta, tu contenido es increíble."
3. **Cuenta qué hacés y por qué le sirve a esa persona**, en dos a cuatro frases, con tus palabras. Solo datos de tu marca que estén aprobados y que puedas releer hoy en la fuente (tu web, tu lista de precios).
   - Ejemplo: "Tostamos café de especialidad en el barrio y se lo llevamos a cafeterías chicas todas las semanas. Si querés, te acerco una bolsa de prueba para que lo pruebes en la barra."
4. **Una sola forma de trato** en todo el mensaje: "vos" para una persona, "ustedes" para un negocio con equipo.
5. **Termina con algo fácil de contestar** o con un solo enlace a tu web. No más de un enlace.
6. **Es corto.** Que se lea entero en la pantalla del celular sin tocar "ver más". Como referencia, menos de 600 caracteres.
7. **Suena a persona.** Con la voz de tu marca (`voice.md`), sin lenguaje de folleto y sin emojis si tu voz no los usa.

## 4. Lo que nunca se hace

- Inventar algo: un contacto en común, una charla que no hubo, un dato que no leíste, un cliente, una cifra.
- Hablar mal de otra empresa o de la herramienta que usa la persona.
- Poner un precio o una promoción que no releíste hoy en la fuente.
- Insistir: a quien no contestó no se le manda un segundo mensaje sin que vos lo decidas. A quien dijo que no, nunca más.
- Mandar el mismo texto a varias personas.
- Escribirle a cuentas que parecen de menores de edad.
- Usar listas compradas o datos que la persona no hizo públicos.

## 5. Ejemplo de regla propia de un negocio

Cada negocio suma las suyas. Por ejemplo, si lo que ofrecés reemplaza una herramienta que la persona ya usa, mirá el enlace de su bio antes de mandar:

- Si usa la herramienta que reemplazás, se manda tal cual.
- Si usa otra parecida, se manda, pero el texto no puede nombrar la herramienta que ya no tiene: se cambia esa frase y te la muestro antes de mandar.
- Si tiene web propia o no tiene ningún enlace, no se manda: queda retenido, con el motivo.

## 6. Cómo tiene que venir cada propuesta en el repaso diario

`daily-outreach` lee `$WEEKLY_SOCIAL_HOME/outreach/reports/AAAA-MM-DD.md`. Cada propuesta, numerada:

````markdown
### 1. Café de la Plaza (marca-ejemplo, Instagram, primer mensaje)
Perfil: https://www.instagram.com/cafedelaplaza.ejemplo/
Por qué: cafetería de barrio, publica todos los días, muestra su barra. Fuente: <enlace a la página que abriste> (<fecha>)
Seguidores: 2.300 (visto en el perfil) | to-verify
Mensaje:
```
<texto completo, tal como saldría>
```
````

Para una respuesta a un mensaje recibido, en lugar de "Perfil" va el enlace a la conversación, y "primer mensaje" pasa a "respuesta".
