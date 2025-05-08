from sqlalchemy import create_engine, exc, text
import pandas as pd
import matplotlib.pyplot as plt


# Remplacer par vos infos de connexion
engine = create_engine("postgresql://doledemaze:achanger@londres/dbdoledemaze")


try:
    co = engine.connect()

    co.execute(text("""
        SELECT 
        ;
    """))

except exc.SQLAlchemyError as e:
    print("Erreur SQLAlchemy:", e)
finally:
    if co:
        co.close()

# Lecture des données avec Pandas
query = "SELECT * FROM ta_table"
df = pd.read_sql_query(query, engine)

# ➤ Graphique en ligne
df.plot(x="colonne_x", y="colonne_y", kind="line")
plt.title("Graphique en ligne")
plt.show()

# ➤ Graphique en barres
df.plot(x="colonne_x", y="colonne_y", kind="bar")
plt.title("Graphique en barres")
plt.show()

# ➤ Histogramme
df["colonne"].plot(kind="hist", bins=10)
plt.title("Histogramme")
plt.show()

# ➤ Camembert
df["colonne"].value_counts().plot(kind="pie", autopct="%1.1f%%")
plt.title("Camembert")
plt.ylabel("")  # pour enlever l'étiquette par défaut
plt.show()

# ➤ Nuage de points
df.plot(kind="scatter", x="colonne_x", y="colonne_y")
plt.title("Nuage de points")
plt.show()
