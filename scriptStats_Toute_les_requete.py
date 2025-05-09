from sqlalchemy import create_engine, exc, text
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

engine = create_engine("postgresql://doledemaze:achanger@londres/dbdoledemaze")

with engine.connect() as conn:

    # Query 1 : 
    query1 = """
        SELECT numberofengines, enginetype, COUNT(*) AS count
        FROM aircraft
        JOIN event USING (registrationnumber)
        WHERE numberofengines IS NOT NULL
          AND enginetype IS NOT NULL
          AND enginetype NOT IN ('Unknown', 'NONE', 'None', 'UNK')
        GROUP BY numberofengines, enginetype
        ORDER BY count DESC;
        """
    df1 = pd.read_sql_query(text(query1), conn)

    # Affichage du graphique pour le Query 1
    df1.pivot(index='enginetype', columns='numberofengines', values='count').plot(kind='bar', stacked=True)
    plt.title("Nombre d'événements selon le nombre et le type de moteur")
    plt.xlabel("Type de moteur")
    plt.ylabel("Nombre d'événements")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

    # Query 2 : 
    query2 = """
    SELECT 
        CASE 
            WHEN aircraft.amateurbuilt = TRUE THEN 'Amateur'
            WHEN aircraft.amateurbuilt = FALSE THEN 'Pro'
            ELSE 'Inconnu'
        END AS character,
        COUNT(*) AS event_count
    FROM aircraft
    JOIN event USING (registrationnumber)
    GROUP BY character
    ORDER BY event_count DESC;
    """
    df2 = pd.read_sql_query(text(query2), conn)

    # Affichage du graphique pour le Query 2
    df2.set_index('character')['event_count'].plot(kind='pie', autopct='%1.1f%%', startangle=90, legend=False)
    plt.title("Répartition des accidents par type (Amateur vs Pro)")
    plt.ylabel('')
    plt.tight_layout()
    plt.show()



    # 3. Délai moyen rapport-publication
    query3 = """
    SELECT AVG(publicationdate - eventdate) AS average_delay
    FROM event
    WHERE publicationdate IS NOT NULL AND eventdate IS NOT NULL;
    """
    df3 = pd.read_sql_query(text(query3), conn)

    # 4. Répartition par mois
    query4 = """
    SELECT EXTRACT(MONTH FROM eventdate) AS month, COUNT(*) AS count
    FROM event
    GROUP BY month
    ORDER BY month;
    """
    df4 = pd.read_sql_query(text(query4), conn)

    plt.bar(df4['month'], df4['count'])
    plt.title("Événements par mois")
    plt.xlabel("Mois")
    plt.ylabel("Nombre d'événements")
    plt.xticks(ticks=range(1, 13))
    plt.tight_layout()
    plt.show()

    # 5. Aéroports les plus concernés
    query5 = """
    SELECT airportname, COUNT(*) AS count
    FROM airport
    JOIN event ON airport.airportcode = event.airportcode
    GROUP BY airportname
    ORDER BY count DESC
    LIMIT 10;
    """
    df5 = pd.read_sql_query(text(query5), conn)

    plt.barh(df5['airportname'], df5['count'])
    plt.title("Top 10 aéroports avec le plus d'événements")
    plt.xlabel("Nombre d'événements")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.show()

    # 6. Répartition par compagnie aérienne
    query6 = """
    SELECT aircarrier, COUNT(*) AS count
    FROM flight
    JOIN event USING (flightid)
    WHERE aircarrier IS NOT NULL
    GROUP BY aircarrier
    ORDER BY count DESC
    LIMIT 10;
    """
    df6 = pd.read_sql_query(text(query6), conn)

    plt.barh(df6['aircarrier'], df6['count'])
    plt.title("Top 10 compagnies aériennes impliquées")
    plt.xlabel("Nombre d'événements")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.show()


    # 7. Répartition des événements par type et par année
    query7 = """
    SELECT EXTRACT(YEAR FROM eventdate) AS annee, reportstatus, COUNT(*) AS count
    FROM event
    WHERE reportstatus IS NOT NULL AND reportstatus NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY annee, reportstatus
    ORDER BY annee, reportstatus;
    """
    df7 = pd.read_sql_query(text(query7), conn)

    plt.barh(df7['annee'], df7['count'])
    plt.title("Répartition des événements par type et année")
    plt.xlabel("Nombre d'événements")
    plt.ylabel("Année")
    plt.tight_layout()
    plt.show()

    # 8. Liste des modèles d'avions les plus souvent impliqués
    query8 = """
    SELECT model, COUNT(*) AS count
    FROM aircraft
    JOIN event USING (registrationnumber)
    WHERE model IS NOT NULL AND model NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY model
    ORDER BY count DESC
    LIMIT 10;
    """
    df8 = pd.read_sql_query(text(query8), conn)

    plt.barh(df8['model'], df8['count'])
    plt.title("Top 10 des modèles d'avions les plus souvent impliqués")
    plt.xlabel("Nombre d'événements")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.show()

    # 9. Cartographie des zones géographiques à risque
    query9 = """
    SELECT latitude, longitude, COUNT(*) AS count
    FROM event
    JOIN airport ON event.airportcode = airport.airportcode
    WHERE latitude IS NOT NULL AND longitude IS NOT NULL
    GROUP BY latitude, longitude
    ORDER BY count DESC
    LIMIT 10;
    """
    df9 = pd.read_sql_query(text(query9), conn)

     # centre géographique approximatif des USA
    m = folium.Map(location=[39.8283, -98.5795], zoom_start=4)

    for _, row in df9.iterrows():
    folium.CircleMarker(
        location=[float(row['latitude']), float(row['longitude'])],
        radius=5 + row['count'],  # taille proportionnelle au nombre d’événements
        popup=f"Evenements: {row['count']}",
        color='crimson',
        fill=True,
        fill_color='crimson'
    ).add_to(m)

    # Enregistre la carte dans un fichier HTML
    m.save("map_etats_unis.html")


    # 10. Distribution des événements selon la phase de vol
    query10 = """
    SELECT phaseofflight, COUNT(*) AS count
    FROM flight
    JOIN event USING (flightid)
    WHERE phaseofflight IS NOT NULL AND phaseofflight NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY phaseofflight
    ORDER BY count DESC;
    """
    df10 = pd.read_sql_query(text(query10), conn)

    plt.barh(df10['phaseofflight'], df10['count'])
    plt.title("Répartition des événements par phase de vol")
    plt.xlabel("Nombre d'événements")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.show()

    # 11. Part des incidents liés à des conditions météorologiques défavorables
    query11 = """
    SELECT weathercondition, COUNT(*) AS count
    FROM weather
    JOIN event USING (eventid)
    WHERE weathercondition IS NOT NULL AND weathercondition NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY weathercondition
    ORDER BY count DESC;
    """
    df11 = pd.read_sql_query(text(query11), conn)

    plt.pie(df11['count'], labels=df11['weathercondition'], autopct='%1.1f%%')
    plt.title("Part des incidents liés à des conditions météorologiques défavorables")
    plt.tight_layout()
    plt.show()

    # 12. Analyse des corrélations entre facteurs contributifs et gravité des conséquences
    query12 = """
    WITH contributory_factors AS (
        SELECT
            e.eventid,
            w.weathercondition,
            a.aircraftdamage,
            f.phaseofflight,
            i.injuryseverity,
            i.fatalinjuries,
            i.seriousinjuries,
            i.minorinjuries,
            i.uninjured
        FROM event e
        JOIN weather w ON e.eventid = w.eventid
        JOIN aircraft a ON e.registrationnumber = a.registrationnumber
        JOIN flight f ON e.flightid = f.flightid
        JOIN injuries i ON e.eventid = i.eventid
    )
    SELECT
        weathercondition,
        aircraftdamage,
        phaseofflight,
        injuryseverity,
        COUNT(*) AS count,
        SUM(fatalinjuries) AS total_fatalities,
        SUM(seriousinjuries) AS total_serious_injuries,
        SUM(minorinjuries) AS total_minor_injuries,
        SUM(uninjured) AS total_uninjured
    FROM contributory_factors
    GROUP BY weathercondition, aircraftdamage, phaseofflight, injuryseverity
    ORDER BY count DESC;
    """
    df12 = pd.read_sql_query(text(query12), conn)

    plt.figure(figsize=(10, 6))
    df12.groupby(['weathercondition', 'injuryseverity'])['count'].sum().unstack().plot(kind='bar', stacked=True)
    plt.title("Corrélations entre facteurs contributifs et gravité des conséquences")
    plt.xlabel("Conditions météorologiques")
    plt.ylabel("Nombre d'incidents")
    plt.legend(title="Gravité des blessures")
    plt.tight_layout()
    plt.show()

    # 13. Modèles d’avions les plus impliqués dans des événements par type
    query13 = """
    SELECT model, reportstatus, COUNT(*) AS count
    FROM aircraft
    JOIN event USING (registrationnumber)
    WHERE model IS NOT NULL AND model NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY model, reportstatus
    ORDER BY count DESC;
    """
    df13 = pd.read_sql_query(text(query13), conn)

    df13.pivot(index='model', columns='reportstatus', values='count').plot(kind='bar', stacked=True)
    plt.title("Modèles d’avions les plus impliqués par type d’événement")
    plt.xlabel("Modèles d’avions")
    plt.ylabel("Nombre d'événements")
    plt.tight_layout()
    plt.show()

    # 14. Moyenne des blessures graves, moyennes, faibles et non blessés parmi tous les événements
    query14 = """
    SELECT reportstatus,
           AVG(fatalinjuries) AS avg_fatalinjuries,
           AVG(seriousinjuries) AS avg_seriousinjuries,
           AVG(minorinjuries) AS avg_minorinjuries,
           AVG(uninjured) AS avg_uninjured
    FROM event
    JOIN injuries ON event.eventid = injuries.eventid
    WHERE reportstatus IS NOT NULL AND reportstatus NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY reportstatus;
    """
    df14 = pd.read_sql_query(text(query14), conn)

    df14.plot(x='reportstatus', kind='bar', stacked=True, figsize=(10, 6))
    plt.title("Moyenne des blessures selon le type d'événement")
    plt.ylabel("Moyenne des blessures")
    plt.xlabel("Type d'événement")
    plt.tight_layout()
    plt.show()

    # 15. Distribution des accidents par type d’avion
    query15 = """
    SELECT model, reportstatus, COUNT(*) AS count
    FROM aircraft
    JOIN event USING (registrationnumber)
    WHERE model IS NOT NULL AND model NOT IN ('UNK', 'UNKNOWN', 'None', '')
    GROUP BY model, reportstatus
    ORDER BY count DESC;
    """
    df15 = pd.read_sql_query(text(query15), conn)

    df15.pivot(index='model', columns='reportstatus', values='count').plot(kind='bar', stacked=True)
    plt.title("Distribution des accidents par type d'avion")
    plt.xlabel("Modèles d'avion")
    plt.ylabel("Nombre d'événements")
    plt.tight_layout()
    plt.show()




# Fermeture de la connexion
conn.close()


