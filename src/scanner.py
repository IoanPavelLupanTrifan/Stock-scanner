# importaciones
import csv
from pathlib import Path
from openpyxl import load_workbook
import sys
import mysql.connector
import os
from datetime import datetime
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# utilities
def read_csv(file_path):
    """
    Lee un archivo CSV y devuelve una lista de diccionarios.
    Cada diccionario representa una fila del archivo CSV, con las claves siendo los nombres de las columnas.
    """
    data = []
    with open(file_path, mode='r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            data.append(row)
    return data

def read_excel(file_path, sheet_name=None):
    """
    Lee un archivo Excel y devuelve una lista de diccionarios.
    Cada diccionario representa una fila del archivo Excel, con las claves siendo los nombres de las columnas.
    """
    workbook = load_workbook(file_path)
    if sheet_name is None:
        sheet = workbook.active
    else:
        sheet = workbook[sheet_name]

    data = []
    headers = [cell.value for cell in next(sheet.rows)]

    for row in sheet.iter_rows(min_row=2, values_only=True):
        data.append(dict(zip(headers, row)))
    return data 
def parse_decimal(value):
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip().replace(",", ".")
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None
def parse_iso_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None

# code
conn = mysql.connector.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
)
error_rows = []
# comprobar si la carpeta existe
root_folder = Path("data")
if not root_folder.exists():
    print(f"La carpeta '{root_folder}' no existe.")
    sys.exit(1)
    
if not root_folder.is_dir():
    print(f"La carpeta '{root_folder}' no es un directorio.")    
    sys.exit(1)

# hay archivos dentro de la carpeta?
if len(list(root_folder.iterdir())) == 0:
    print(f"La carpeta '{root_folder}' está vacía.")
    sys.exit(1)

valid_files = []
for file in root_folder.iterdir():
    if file.is_file() and file.suffix in ['.csv', '.xlsx']:
        valid_files.append(file.name)

# comprobaciones iniciales
with conn.cursor(dictionary=True) as cursor:
    cursor.execute("SELECT codigo_ean FROM productos")
    codigos_existentes = {
        str(row["codigo_ean"]).strip()
        for row in cursor.fetchall()
        if row["codigo_ean"] is not None
    }

    cursor.execute("SELECT nombre FROM proveedores")
    proveedores_existentes = {
        str(row["nombre"]).strip()
        for row in cursor.fetchall()
        if row["nombre"] is not None
    }

    cursor.execute("SELECT nombre FROM categorias")
    categorias_existentes = {
        str(row["nombre"]).strip()
        for row in cursor.fetchall()
        if row["nombre"] is not None
    }

while valid_files:
    for i, name in enumerate(valid_files, start=1):
        print(f"{i}.- {name}")

    file_option = input("Introduce el número del fichero que quieres usar: ").strip()
    try:
        option = int(file_option)
    except ValueError:
        continue

    if option < 1 or option > len(valid_files):
        print(f"Elige un número entre 1 y {len(valid_files)}.")
        continue

    scanning_file = valid_files.pop(option - 1)

    data=[]
    if scanning_file.endswith('.csv'):
        data = read_csv(root_folder / scanning_file)
    elif scanning_file.endswith('.xlsx'):
        data = read_excel(root_folder / scanning_file)

    # scanner
    for row in data:
        ean = str(row.get("codigo_ean") or "").strip()
        prov = str(row.get("proveedor") or "").strip()
        cat = str(row.get("categoria") or "").strip()
        unidad_val = str(row.get("unidad") or "").strip().lower()
        iva_val = str(row.get("iva") or "").strip()

        codigo_ean_ok = len(ean) == 13 and ean.isdigit()
        codigo_existe = ean in codigos_existentes   
        proveedor_existe = prov in proveedores_existentes
        categoria_existe = cat in categorias_existentes if cat else False

        unidad_ok = unidad_val in {"caja", "gr", "kg", "ud", "unidades"}
        precio_coste_val = parse_decimal(row.get("precio_coste"))
        precio_venta_val = parse_decimal(row.get("precio_venta"))
        stock_val = parse_decimal(row.get("stock"))
        stock_min_val = parse_decimal(row.get("stock_min"))
        iva_ok = iva_val in {"4", "10", "21"}
        caducidad_val = parse_iso_date(row.get("caducidad"))
        ubicacion_ok = bool(str(row.get("ubicacion") or "").strip())

        if not (
            codigo_ean_ok
            and proveedor_existe
            and unidad_ok
            and precio_coste_val is not None
            and precio_venta_val is not None
            and iva_ok
            and stock_val is not None
            and stock_min_val is not None
            and caducidad_val is not None
            and ubicacion_ok
        ):
            error_rows.append({"file": scanning_file, "row": row})
print(error_rows)
print(len(error_rows), "errores encontrados.")            
##el csv
