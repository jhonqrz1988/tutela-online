# Plantillas de Correo y Guía de Outreach (B2G / B2B / B2B2C) — TutelApp

Estas plantillas están listas para importar en **Brevo** (plan gratuito: 300 correos/día) o **Resend** usando los archivos CSV generados por `scripts/extraer_directorio_outreach.py`.

Columnas disponibles como variables (`merge tags`):
- `{{nombre_entidad}}` — Nombre de la Personería, Universidad, Firma o Asociación.
- `{{contacto}}` — Nombre del director/representante (si existe).
- `{{ciudad}}` — Municipio o ciudad.
- `{{departamento}}` — Departamento.

---

## 1. Personerías Municipales (`personerias.csv`) — Ángulo B2G gratuito

> **Clave legal:** Nunca pidas a una Personería que le cobre \$29.000 al ciudadano (su atención es gratuita por ley). Ofréceles el **generador gratuito de PDF** para ahorrarles horas de redacción en Word a sus funcionarios y practicantes.

- **Asunto:** Herramienta gratuita para redactar tutelas de salud en 3 minutos ({{ciudad}})
- **Cuerpo:**

> Cordial saludo, equipo de **{{nombre_entidad}}**:
>
> Sabemos que gran parte de la carga diaria en las Personerías Municipales consiste en redactar acciones de tutela en salud (medicamentos, citas con especialista, cirugías e incapacidades) cuando las EPS incumplen sus plazos.
>
> Desarrollamos **TutelApp** (`https://tutelapp.co`), una herramienta tecnológica colombiana que genera el memorial completo de acción de tutela en salud en formato PDF **100% gratis por WhatsApp** en menos de 3 minutos, con estructura formal y normativa verificada (Art. 49 C.P., Ley Estatutaria 1751 de 2015 y Decreto 2591 de 1991).
>
> **¿Cómo puede ayudar a su despacho sin ningún costo?**
> - Sus funcionarios o practicantes pueden dictar los hechos por **nota de voz o texto** en WhatsApp y recibir el documento PDF listo para revisar y radicar, sin empezar desde cero en Word.
> - La generación del documento es **siempre gratuita** y no requiere registro ni instalación de software.
>
> Pueden probarla ahora mismo con un caso real o de prueba aquí:
> 👉 https://wa.me/573106386975?text=Hola%2C%20somos%20de%20una%20Personeria%20y%20queremos%20probar%20TutelApp
>
> Si les resulta útil para agilizar la atención en {{ciudad}}, con gusto podemos agendar una demostración breve de 10 minutos para su equipo.
>
> Atentamente,  
> **Equipo TutelApp**  
> https://tutelapp.co | WhatsApp: +57 310 638 6975
>
> *Si no deseas recibir más comunicaciones de este tipo, responde con "No contactar" o haz clic en el enlace de baja.*

---

## 2. Consultorios Jurídicos Universitarios (`consultorios.csv`)

- **Asunto:** Herramienta gratuita de apoyo para tutelas de salud — Consultorio Jurídico {{nombre_entidad}}
- **Cuerpo:**

> Cordial saludo, **{{contacto}}** / Dirección del Consultorio Jurídico de **{{nombre_entidad}}** ({{ciudad}}):
>
> En **TutelApp** (`https://tutelapp.co`) construimos un asistente en WhatsApp diseñado para redactar acciones de tutela en salud con fundamentación jurídica verificada (Constitución Política, Ley 1751 de 2015, Decreto 2591 de 1991 y jurisprudencia de la Corte Constitucional).
>
> La generación del documento en PDF es **100% gratuita** y funciona por texto o nota de voz. Creemos que puede ser una herramienta muy práctica para que los estudiantes del consultorio jurídico agilicen los borradores de tutelas de salud y dediquen más tiempo a la revisión jurídica y acompañamiento al usuario.
>
> Pueden probarlo directamente en 2 minutos desde WhatsApp:
> 👉 https://wa.me/573106386975?text=Hola%2C%20somos%20de%20un%20Consultorio%20Juridico%20y%20queremos%20probar%20TutelApp
>
> Quedamos atentos a sus comentarios o sugerencias académicas.
>
> Un saludo cordial,  
> **Equipo TutelApp**  
> https://tutelapp.co

---

## 3. Abogados y Firmas Jurídicas (`firmas_abogados.csv`) — Ángulo ahorro de tiempo

- **Asunto:** ¿Te piden tutelas de salud y no tienes 2 horas para redactar y radicar?
- **Cuerpo:**

> Hola, equipo de **{{nombre_entidad}}**:
>
> Cuando un cliente, amigo o familiar le pide a un abogado una acción de tutela de salud contra una EPS, suele consumir entre 1 y 2 horas entre redactar el escrito, adjuntar soportes y lidiar con el portal de Tutela En Línea de la Rama Judicial.
>
> En **TutelApp** (`https://tutelapp.co`) automatizamos ese flujo operativo por WhatsApp:
> 1. **Redacción del PDF con citas legales verificadas:** **Gratis** en menos de 3 minutos (por texto o audio).
> 2. **Radicación técnica ante la Rama Judicial + soporte de radicado en máximo 4 horas hábiles:** opcional por **\$29.000 COP** (tú mantienes tu relación y honorarios con tu cliente).
>
> *Nota: TutelApp es una plataforma tecnológica de gestión documental y radicación; no prestamos asesoría jurídica ni competimos con tu firma.*
>
> Pruébalo hoy con un caso desde WhatsApp:
> 👉 https://wa.me/573106386975?text=Hola%2C%20soy%20abogado%20y%20quiero%20probar%20TutelApp
>
> Saludos,  
> **Equipo TutelApp**  
> https://tutelapp.co

---

## 4. Asociaciones de Usuarios de EPS y Fundaciones de Pacientes (`asociaciones_eps_prioritarias.csv`) — Prioritario B2B2C

> **Tip de personalización:** En `asociaciones_eps_prioritarias.csv` tienes las variables `{{eps}}`, `{{ciudad}}`, `{{nombre_entidad}}` y `{{contacto}}`. Si {{contacto}} viene vacío en alguna fila, en Brevo usa un fallback como `{{ contact.CONTACTO | default:"equipo" }}`.

- **Asunto:** Apoyo gratuito por WhatsApp para afiliados de {{eps}} en {{ciudad}} (tutelas de salud)
- **Cuerpo:**

> Cordial saludo, **{{contacto}}** / **{{nombre_entidad}}** ({{eps}} — {{ciudad}}):
>
> Sabemos que muchos usuarios de **{{eps}}** acuden a ustedes buscando orientación urgente porque llevan semanas sin recibir un medicamento, una cita con especialista o una cirugía programada.
>
> En **TutelApp** (`https://tutelapp.co`) creamos un asistente 100% por WhatsApp para que cualquier paciente o familiar pueda:
> - **Generar su documento de acción de tutela GRATIS** en minutos (incluso contando su caso por nota de voz).
> - Si no sabe o no puede usar el portal de la Rama Judicial, solicitar que **nosotros la radiquemos por él por \$29.000 COP** y recibir el número oficial de radicado en máximo 4 horas hábiles.
>
> Si desean probar cómo funciona o compartir el enlace con los usuarios que necesiten radicar una tutela urgente sin pagar \$200.000 a tramitadores, aquí está el acceso directo:
> 👉 https://wa.me/573106386975?text=Hola%2C%20vengo%20de%20una%20asociacion%20de%20usuarios%20y%20quiero%20probar%20TutelApp
>
> Quedamos atentos si quieren que hagamos una prueba rápida con un caso real de su asociación.
>
> Un saludo cordial,  
> **Equipo TutelApp**  
> https://tutelapp.co

---

## Guía rápida para enviar sin caer en SPAM (Ley 1581 y entregabilidad)

1. **No envíes desde Gmail personal:** usa **Brevo** (plan gratis: 300 correos/día) autenticado con tu dominio `tutelapp.co` (registros DNS **SPF, DKIM y DMARC**).
2. **Empieza con volumen controlado:** envía **50 correos diarios** los primeros 5 días (primero a `consultorios.csv` y `personerias.csv` que tienen alta tasa de apertura) y luego sube a 100–200/día.
3. **Usa `--solo-institucionales` para firmas de abogados:** así evitas escribir a correos personales `@gmail.com` y mantienes cumplimiento estricto de Habeas Data (solo correos institucionales/empresariales públicos).
4. **Incluye siempre el enlace de baja** que agrega Brevo automáticamente en el pie de página.
