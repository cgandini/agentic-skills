// Permite correr `node --test tools/`: Node 22+ trata la carpeta como un archivo y carga este index.
// Solo importa las pruebas; no hace nada más.
import('./check-private.test.mjs');
