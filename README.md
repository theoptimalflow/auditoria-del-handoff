# Lo que no se copia en el momento del handoff, no se recupera después

La respuesta llega a un sitio y el pipeline vive en otro. Entre los dos hay un salto, y todo lo
que no cruza ese salto (la atribución, el hilo, el motivo por el que contestaron) **se
reconstruye a mano, mal, o se pierde**.

Y no se arregla enriqueciendo después. Después ya no está en ningún sitio.

## 1. Qué hace

`handoff.py` cruza lo que llegó a tu CRM contra lo que había en el origen, y te dice qué se cae
por el camino. Mira dos disfraces del mismo problema, y el segundo es el que nadie ve:

| | |
|---|---|
| 🔴 **Campo vacío en el 100%** | No es un campo, es un hueco. Cualquier informe que dependa de él está construido sobre nada |
| 🔴 **Campo con un solo valor** | Parece relleno y no informa. En un informe de cobertura **sale al 100%** |
| ⚠️ **Campo a medias** | Llega a veces, y no sabes cuándo |
| ⚠️ **Deals huérfanos** | Están en el CRM y no se sabe de dónde salieron |

Sale con **1** si encuentra huecos, campos planos o huérfanos.

## 2. Qué necesita

**Python 3.8 o superior. Nada más.** Solo librería estándar. Sin cuentas, sin tokens, sin
conexión, y **sin tocar tu CRM**: le das dos exports.

Sirve con cualquier CRM y cualquier herramienta de outbound, porque las dos exportan CSV.

## 3. Cómo se usa

```bash
python3 handoff.py deals.csv origen.csv
python3 handoff.py deals.csv origen.csv --clave email --clave-origen correo
```

`deals.csv` es lo que llegó al CRM. `origen.csv` son tus respuestas o conversaciones. Si no le
dices por qué columna cruzar, busca una que se llame `email`, `correo`, `hilo` o similar, **y
si no la encuentra para**: cruzar por la columna equivocada te da un 0% de trazabilidad que no
significa nada.

## 4. Qué esperar la primera vez

Con las muestras, 43 deals contra 60 respuestas:

```
    Deals que se pueden seguir hasta su origen      40     93,0%
    Deals huérfanos (clave sin origen)               3      7,0%
    Respuestas que nunca llegaron a deal            20     33,3%

    🔴 hilo_origen         0,0%      0 valores distintos
    🔴 motivo_respuesta    0,0%      0 valores distintos
    🔴 fuente            100,0%      1 valores distintos
```

Fíjate en la última: **`fuente` está rellena en el 100% y no vale para nada**, porque vale
«Outbound» en todos. En cualquier panel de calidad de datos ese campo sale verde.

## 5. Modo de prueba y topes

**Solo lee.** No escribe en tu CRM, no sale a la red y no crea archivos. Su único efecto es el
informe y el código de salida.

## 6. Dónde NO funciona

- 🔴 **No hace el handoff, lo audita.** Copiar los campos en el momento del salto lo tiene que
  hacer tu integración; esto te dice qué no está copiando. Es deliberado: el CRM y la
  herramienta de outbound son dos sistemas, y una herramienta que prometiera unirlos
  necesitaría credenciales de los dos.
- **Cruza por una sola columna.** Si tu clave real es «email + campaña», esto junta de más.
- **Un campo con dos valores pasa el corte.** Solo marca el de valor único. Si tu campo `fuente`
  tiene «Outbound» y «outbound », parecerán dos y no saltará.
- **No sabe si el dato es correcto, solo si está.** Un campo relleno con datos inventados aquí
  cuenta como cobertura.
- **«Respuestas que nunca llegaron a deal» no es un fallo por sí solo.** No todas las respuestas
  merecen un deal. El número interesa cuando cambia, no en absoluto.

## 7. El disfraz que importa

De los dos campos rotos, **el vacío es el fácil**. Se ve en cualquier informe, alguien pregunta
por él y se arregla.

El caro es el otro: **el campo relleno al 100% con un solo valor**. Pasa todos los controles de
calidad de datos, sale verde en cualquier panel de cobertura, y no informa de nada. Es un valor
por defecto que se escribió en todos los registros, no un dato que viajó desde el origen.

La diferencia entre esos dos es la misma que hay entre un proceso que falla y uno que sale con
éxito sin hacer su trabajo. El primero se arregla el mismo día. El segundo puede estar años.

> Y la regla que se lleva uno de aquí: **medir cobertura no basta, hay que medir variedad.** Un
> campo al 100% con un valor distinto y otro al 100% con cuarenta valores distintos son cosas
> completamente diferentes, y la cobertura los cuenta igual.
