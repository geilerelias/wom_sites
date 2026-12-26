# WOM · Consulta de sitios

Aplicación web progresiva (PWA) para consultar, editar y planificar desplazamientos a sitios WOM.

## Funciones

- Consulta de sitios por código, nombre, municipio, dirección, NIC y técnico.
- Ficha detallada con copia de cada campo.
- Mapa de ubicación y planificación de rutas.
- Exportación e importación de datos en Excel.
- Edición protegida mediante inicio de sesión con Google.
- Guardado remoto seguro con Supabase.
- Instalación en Android, iPhone/iPad y escritorio.
- Funcionamiento offline después de la primera carga.

## Tecnologías

- Vue 3
- Vite
- Vue Router
- Supabase Auth y PostgreSQL
- Leaflet / OpenStreetMap
- XLSX
- vite-plugin-pwa / Workbox
- Netlify

## Requisitos

- Node.js 20 o superior.
- Proyecto de Supabase.
- Cuenta de Google para autenticación.

## Instalación local

```bash
npm install
```

Crea un archivo `.env.local` basado en `.env.example`:

```env
VITE_SUPABASE_URL=https://TU_PROYECTO.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=TU_CLAVE_PUBLICA
```

Inicia el servidor:

```bash
npm run dev
```

## Configuración de Supabase

1. Crea un proyecto en Supabase.
2. Habilita Google como proveedor en **Authentication → Providers**.
3. Configura la URL de redirección de tu sitio:

   ```text
   https://TU_DOMINIO.netlify.app/login
   ```

4. Ejecuta la migración:

   ```text
   supabase/migrations/20261225_auth_and_sites.sql
   ```

   Puedes ejecutar el contenido desde **SQL Editor**.
5. Agrega los correos autorizados a la tabla `authorized_editors`.

La aplicación utiliza la clave pública `publishable` de Supabase. Nunca agregues la clave secreta `secret` al frontend ni al archivo `.env`.

## Seguridad

- `/editar` y `/datos` requieren sesión.
- Solo los correos registrados en `authorized_editors` pueden modificar datos.
- Las políticas RLS de Supabase impiden escrituras sin autorización.
- Los datos de consulta se cargan desde `public/sites.json`.
- Las modificaciones autorizadas se guardan en la tabla `sites`.

## Compilación

```bash
npm run build
```

La salida se genera en `dist/`.

Para revisar localmente la versión de producción:

```bash
npm run preview
```

## Despliegue en Netlify

El archivo `netlify.toml` ya contiene la configuración:

- Comando: `npm run build`
- Directorio publicado: `dist`
- Redirección SPA: `/* -> /index.html`

En Netlify agrega las variables de entorno:

```text
VITE_SUPABASE_URL
VITE_SUPABASE_PUBLISHABLE_KEY
```

Después conecta el repositorio GitHub y habilita despliegues automáticos.

## Despliegue en Cloudflare Pages

El archivo `wrangler.toml` configura el directorio `dist` para Cloudflare Pages.

En Cloudflare Pages crea un proyecto conectado al repositorio GitHub y usa:

```text
Comando de compilación: npm run build
Directorio de salida: dist
Versión de Node: 20
Deploy command: dejar vacío
```

Agrega las variables de entorno de Supabase en **Settings → Environment variables**:

```text
VITE_SUPABASE_URL
VITE_SUPABASE_PUBLISHABLE_KEY
```

La aplicación funciona con Cloudflare Pages porque `public/_redirects` mantiene las rutas SPA y `public/_headers` controla el caché del Service Worker, manifest y datos.

No uses `npx wrangler pages deploy dist` como Deploy command en el dashboard. Cloudflare Pages ya despliega el directorio `dist` automáticamente después del build. El comando adicional intenta usar el token de build para llamar a la API y falla si ese token no tiene permiso `Cloudflare Pages: Edit`.

Para probar o publicar desde la terminal:

```bash
npm run cloudflare:dev
npm run cloudflare:deploy
```

El despliegue directo requiere haber iniciado sesión en Wrangler:

```bash
npx wrangler login
```

Después del despliegue, agrega el dominio generado por Cloudflare a las URLs permitidas de Supabase y Google OAuth:

```text
https://TU_PROYECTO.pages.dev/login
```

## Instalar como aplicación

### Android / Chrome

1. Abre la aplicación publicada.
2. Usa **Descargar app** en el menú lateral.
3. Confirma la instalación.

### iPhone / iPad

1. Abre la aplicación en Safari.
2. Toca **Compartir**.
3. Selecciona **Agregar a pantalla de inicio**.

### Escritorio

Usa el botón **Descargar app** del menú lateral o el icono de instalación del navegador.

## Uso offline

La PWA guarda en caché la aplicación, los datos y los recursos necesarios. Después de abrirla una vez con conexión, puede consultarse sin internet.

Los mapas de OpenStreetMap solo estarán disponibles offline para las zonas visitadas previamente.

## Datos

El archivo principal de consulta es:

```text
public/sites.json
```

Las ediciones locales se guardan en `localStorage`. Las ediciones autorizadas también se sincronizan con Supabase.

## Repositorio

https://github.com/geilerelias/wom_sites
