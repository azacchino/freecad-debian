# FreeCAD para Debian 12

Compilación y empaquetado **no oficial** de las versiones estables de
[FreeCAD](https://github.com/FreeCAD/FreeCAD) para **Debian 12 Bookworm, amd64**.

La Action consulta diariamente la última versión estable. Si falta el paquete,
compila el código fuente del tag oficial dentro de Debian 12, genera el `.deb`,
lo instala y prueba en otro contenedor limpio y recién entonces publica una
[Release](https://github.com/azacchino/freecad-debian/releases).
También se puede iniciar desde **Actions → FreeCAD Debian 12 → Run workflow**.

## Instalar o actualizar

Descargar el `.deb` y `SHA256SUMS` de la misma Release. Desde esa carpeta:

```bash
sha256sum --ignore-missing --check SHA256SUMS
sudo apt install ./freecad-debian12_26.3-1_amd64.deb
freecad-debian12
```

En las siguientes versiones sólo cambia el nombre del archivo. APT actualiza
el mismo paquete `freecad-debian12`. Aparece **FreeCAD (Debian 12)** en el menú.
La terminal también dispone de `freecadcmd-debian12`.

Este repositorio publica archivos instalables; **no es un repositorio APT**.
Debian no descargará versiones nuevas mediante `apt upgrade` hasta que se
descargue e instale el próximo `.deb`.

Si hay una instalación manual previa, sus enlaces y accesos pueden seguir
apuntando a ella. Usar el nuevo lanzador o actualizarlos explícitamente.

Para desinstalar:

```bash
sudo apt remove freecad-debian12
```

Los documentos y las preferencias personales permanecen fuera del paquete.

## Qué incluye

FreeCAD 26.3 requiere Qt 6 y C++23. Para mantener la compatibilidad con Debian 12,
las herramientas y las bibliotecas se obtienen de **conda-forge**, usando las
versiones exactas del `pixi.lock` incluido por FreeCAD en su tag. No se usa un
binario precompilado de FreeCAD ni se convierte el AppImage.

El código de FreeCAD y sus submódulos se compilan desde sus fuentes. El paquete
incluye Python, Qt y las dependencias CAD en `/opt/freecad-debian12`, separadas
de las bibliotecas de Debian. Las herramientas de compilación quedan fuera
del entorno de ejecución. Por eso el `.deb` será mayor que un paquete que
dependa exclusivamente de las bibliotecas del sistema.

Se conservan las funciones configuradas por el preset oficial de Linux/Conda,
incluidos los bancos de trabajo y las dependencias opcionales de ese entorno.
No se instalan paquetes de otras versiones de Debian ni se cambian fuentes APT.
La arquitectura soportada es amd64; no hay paquete ARM por ahora.

Cada Release adjunta el commit fuente, los commits de los submódulos, los
manifiestos exactos de dependencias y los SHA-256. El paquete conserva además el
lock original y las licencias. Las bibliotecas empaquetadas se actualizan con
los paquetes de este proyecto, independientemente de las bibliotecas de Debian.

## Compilar localmente

Requiere Docker, varios GB de disco y tiempo de compilación. Usa hasta cuatro
procesos para limitar el consumo de RAM.

```bash
./scripts/build-local.sh 26.3 1
```

Los archivos quedan en `dist/<tag>-<revision>/`. `.work/` conserva las fuentes, el entorno de
compilación y ccache para las siguientes ejecuciones.

## Automatización

- Consulta diaria a las 07:23 UTC; sólo acepta releases estables y tags numéricos.
- Publica una vez por versión y revisión, por ejemplo `freecad-26.3-debian12-r1`.
- Antes de publicar verifica instalación, CLI, construcción de un sólido,
  guardado y reapertura de un documento, GUI con Qt/Pivy y Part Design,
  y desinstalación en un Debian 12 limpio.
- Una compilación o prueba fallida impide publicar. Las subidas incompletas
  permanecen como borradores para reintentarlas.
- Los logs y manifiestos quedan como artefactos de Actions durante 30 días.
- Para reconstruir una versión publicada, incrementar `revision` al ejecutar
  manualmente el workflow. Una publicación existente no se recompila a diario.

[GitHub suspende los workflows programados de repositorios públicos sin
actividad durante 60 días](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows).
Para mantener la consulta activa entre versiones, la Action registra una vez
por mes la versión consultada en `upstream-check.json`, mediante un commit
automático. Usa el `GITHUB_TOKEN` del repositorio; no requiere secretos personales.
Una versión futura puede
necesitar cambios en la receta o en su lock. En ese caso fallará la compilación
y habrá que adaptar la receta antes de publicar un nuevo paquete.

La licencia MIT cubre la receta de empaquetado. FreeCAD y cada dependencia
conservan sus propias licencias.
