# Michal Wlazlo s160760 - Big Data zadanie 1

import os
import json
import sqlite3
from urllib.request import urlopen

import pandas as pd
import matplotlib.pyplot as plt

# sciezka do katalogu skryptu, zeby pliki zapisywaly sie zawsze obok niego
katalog_skryptu = os.path.dirname(os.path.abspath(__file__))


# Pobranie danych z API 

print("Pobieram dane z API...")

url = "https://restcountries.com/v3.1/all?fields=name,capital,region,subregion,population,area,currencies"
odpowiedz = urlopen(url, timeout=30)
dane = json.load(odpowiedz)

# funkcja do wyciagniecia kodu waluty
def wyciagnij_walute(slownik_walut):
    if slownik_walut:
        return list(slownik_walut.keys())[0]
    return None

# parsowanie danych do listy slownikow
lista = []
for kraj in dane:
    stolice = kraj.get("capital", [])
    stolica = stolice[0] if stolice else None

    waluta = wyciagnij_walute(kraj.get("currencies"))

    lista.append({
        "nazwa": kraj.get("name", {}).get("common"),
        "stolica": stolica,
        "region": kraj.get("region"),
        "subregion": kraj.get("subregion"),
        "populacja": kraj.get("population"),
        "powierzchnia": kraj.get("area"),
        "waluta": waluta,
    })

df = pd.DataFrame(lista)
df["populacja"] = pd.to_numeric(df["populacja"], errors="coerce").astype("Int64")
df["powierzchnia"] = pd.to_numeric(df["powierzchnia"], errors="coerce")

# wyswietlenie podstawowych info
print("\n--- head() ---")
print(df.head())
print(f"\nshape: {df.shape}")
print(f"\ndtypes:\n{df.dtypes}")


# Zapis do bazy SQLite

print("\nZapisuje do bazy SQLite...")
sciezka_bazy = os.path.join(katalog_skryptu, "kraje_swiata.db")
polaczenie = sqlite3.connect(sciezka_bazy)
df.to_sql("kraje", polaczenie, if_exists="replace", index=False)
print("Zapisano tabele 'kraje' w bazie kraje_swiata.db")


# Zapytania SQL 

print("\n--- Analiza SQL ---")

# 1. laczna populacja
q1 = pd.read_sql_query("SELECT SUM(populacja) AS laczna_populacja FROM kraje", polaczenie)
print("\n1) Laczna populacja swiata:")
print(q1)

# 2. top 10 krajow wg populacji
q2 = pd.read_sql_query("""
    SELECT nazwa, populacja 
    FROM kraje 
    ORDER BY populacja DESC 
    LIMIT 10
""", polaczenie)
print("\n2) Top 10 krajow - populacja:")
print(q2.to_string(index=False))

# 3. ile krajow w kazdym regionie i srednia populacja
q3 = pd.read_sql_query("""
    SELECT region, 
           COUNT(*) AS liczba_krajow, 
           ROUND(AVG(populacja)) AS srednia_populacja
    FROM kraje
    GROUP BY region
    ORDER BY liczba_krajow DESC
""", polaczenie)
print("\n3) Liczba krajow i srednia populacja wg regionow:")
print(q3.to_string(index=False))

# 4. kraje z powierzchnia wieksza niz Polska (~312679 km2)
q4 = pd.read_sql_query("""
    SELECT nazwa, powierzchnia
    FROM kraje
    WHERE powierzchnia > 312679
    ORDER BY powierzchnia DESC
""", polaczenie)
print(f"\n4) Kraje wieksze niz Polska ({len(q4)}):")
print(q4.to_string(index=False))

# 5. kraj o najwyzszej gestosci zaludnienia
q5 = pd.read_sql_query("""
    SELECT nazwa, populacja, powierzchnia,
           ROUND(CAST(populacja AS REAL) / powierzchnia, 2) AS gestosc
    FROM kraje
    WHERE powierzchnia > 0
    ORDER BY gestosc DESC
    LIMIT 1
""", polaczenie)
print("\n5) Kraj o najwyzszej gestosci zaludnienia:")
print(q5.to_string(index=False))


# Wykres

# pobieram dane do wykresu "populacja wg regionu"
dane_wykres = pd.read_sql_query("""
    SELECT region, SUM(populacja) AS populacja
    FROM kraje
    GROUP BY region
    ORDER BY populacja DESC
""", polaczenie)

polaczenie.close()

# rysuje wykres slupkowy
plt.figure(figsize=(10, 5))
plt.bar(dane_wykres["region"], dane_wykres["populacja"], color="steelblue")
plt.title("Populacja wg regionow swiata")
plt.xlabel("Region")
plt.ylabel("Populacja")
plt.ticklabel_format(style="plain", axis="y")
plt.xticks(rotation=30, ha="right")
plt.tight_layout()
sciezka_wykresu = os.path.join(katalog_skryptu, "wykres_populacja_regionow.png")
plt.savefig(sciezka_wykresu)
plt.show()

print(f"\nWykres zapisany jako: {sciezka_wykresu}")
print("Koniec programu.")
