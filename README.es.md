[English](README.md) | Español

# read-check

Comprueba que un informe cita la versión *actual* de un archivo, como unas reglas, una especificación o una lista de control.

El informe debe contener una línea como `read 2026-02-01, sha 1a2b3c4d`. `read-check` compara ese sha con el SHA-1 del archivo: el valor que imprime `shasum ARCHIVO`, no un commit de Git.

No demuestra que alguien leyera el archivo ni compara la fecha con nada. Nunca imprime el contenido del archivo.

## Pruébalo con una sola orden

```sh
uv run -q --script https://raw.githubusercontent.com/mateopinto56-go/read-check/v0.3.0/bin/read-check check report.md RULES.md
```

`RULES.md` y `report.md` son archivos tuyos. En la grabación, `report.md` tiene la línea `read 2026-12-29, sha b50a46e2`. La primera comprobación sale con 0; tras añadir una línea a `RULES.md`, la misma comprobación sale con 1. Necesitas [uv](https://docs.astral.sh/uv/); no hay que clonar nada.

![Terminal: read-check acepta un informe, RULES.md cambia y la misma comprobación dice WRONG](docs/demo.gif)

## Instalación

```sh
git clone https://github.com/mateopinto56-go/read-check.git && cd read-check
```

Python 3.8+ y git (solo para `--history`). Sin dependencias.

## Ejemplo

```sh
bin/read-check sha RULES.md
bin/read-check check report.md RULES.md --history
```

`RULES.md` y `report.md` son archivos tuyos (no están en este repositorio): cámbialos por el archivo que había que leer y el informe que quieres comprobar. El informe debe contener una línea como `read 2026-02-01, sha 1a2b3c4d`, con la fecha en que leíste el archivo y el valor que imprime `sha` (por ejemplo `1a2b3c4d`). `check` sale con `0` si la lectura está vigente, con `3` si es antigua, con `1` si está mal o falta y con `2` si no se puede leer un archivo o la orden está mal escrita.

## Versiones anteriores con `--history`

- Con `--history` también reconoce una versión anterior guardada en git con la misma ruta.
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
