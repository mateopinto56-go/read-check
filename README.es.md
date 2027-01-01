[English](README.md) | Español

# read-check

Comprueba que un informe cita la versión *actual* de un archivo, como unas reglas, una especificación o una lista de control.

El informe debe contener una línea como `read 2026-02-01, sha 1a2b3c4d`. `read-check` compara ese sha con el SHA-1 del archivo: el valor que imprime `shasum ARCHIVO`, no un commit de Git.

No demuestra que alguien leyera el archivo ni compara la fecha con nada. Nunca imprime el contenido del archivo.

## Pruébalo

Pega esto. Crea dos archivos pequeños en la carpeta que clona, los comprueba, cambia las reglas y vuelve a comprobar:

```sh
git clone https://github.com/mateopinto56-go/read-check.git && cd read-check
echo "Wash your hands." > RULES.md
echo "read $(date +%F), sha $(bin/read-check sha RULES.md)" > report.md
bin/read-check check report.md RULES.md
echo "Dry them too." >> RULES.md
bin/read-check check report.md RULES.md
```

```text
OK: report cites current sha b68a6a65
WRONG: report cites b68a6a65, current is 266fbc7e
```

La primera comprobación sale con 0 y la segunda con 1. Necesitas Python 3.8+ y git; no hay que instalar nada más.

![Terminal: read-check acepta un informe, RULES.md cambia y la misma comprobación dice WRONG](docs/demo.gif)

## Úsalo con tus archivos

1. Quien lee el archivo corre `bin/read-check sha RULES.md`, que imprime su sha, como `1a2b3c4d`.
2. Escribe en el informe la fecha y ese sha: `read 2026-02-01, sha 1a2b3c4d`. La palabra `read` va en inglés.
3. Tú lo compruebas: `bin/read-check check report.md RULES.md`, primero el informe.

`check` sale con `0` si la lectura está vigente, con `3` si es antigua (solo con `--history`), con `1` si está mal o falta y con `2` si no se puede leer un archivo o la orden está mal escrita.

La línea puede llevar Markdown, como ``**read** 2026-02-01, sha `1a2b3c4d` ``, y comas, dos puntos o un paréntesis de apertura entre sus partes. Si el informe no tiene esa línea pero hay una que se le parece, por ejemplo con un sha de 7 caracteres, `check` dice cuál es.

Con [uv](https://docs.astral.sh/uv/) no hay que clonar nada:

```sh
uv run -q --script https://raw.githubusercontent.com/mateopinto56-go/read-check/v0.4.0/bin/read-check check report.md RULES.md
```

## Versiones anteriores con `--history`

- Con `--history` también reconoce una versión anterior guardada en git con la misma ruta, y dice un commit que la tiene: `git diff ESE_COMMIT -- RULES.md` enseña entonces lo que el informe no vio.
- No sigue cambios de nombre ni mira ramas sin fusionar, y necesita el historial completo: en un clon superficial (lo normal en GitHub Actions; usa `fetch-depth: 0`) una versión antigua puede salir como equivocada.

## Sobre el sha de 8 caracteres

El sha corto es un **marcador de vigencia, no una prueba de integridad**. Indica que el informe cita *esta* versión y no una anterior. No demuestra que alguien leyera el archivo: el sha se puede calcular sin abrirlo, y un resultado `WRONG` o `STALE` imprime el actual. 8 caracteres hexadecimales (32 bits) y SHA-1 no están pensados para resistir a quien falsifique un valor a propósito. Úsalo para detectar lecturas antiguas, no para autenticar personas.

El informe también puede citar un prefijo más largo del mismo SHA-1, hasta los 40 caracteres que imprime `shasum ARCHIVO`; se compara como prefijo, así que un valor más largo se comprueba en cada carácter que da.

## También en este repositorio

- [`cite-lines`](tools/cite-lines/README.md): comprueba que una cita como `` `app.py`, line 36 (`código`) `` apunta a una línea que tiene ese código (página en inglés).

## Pruebas

```sh
bash tests/run.sh
```

## Licencia

MIT, ver [LICENSE](LICENSE).

---

¿Lo quieres montado en tu equipo o negocio? → [Lo instalamos por ti](https://github.com/mateopinto56-go/agent-ops-toolkit/blob/main/docs/lo-instalamos.md?utm_source=github&utm_medium=readme&utm_campaign=read-check)
